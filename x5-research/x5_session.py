#!/usr/bin/env python3
"""Orchestrate a RAM-only FiiO X5 USB bring-up session on Linux."""

from __future__ import annotations

import argparse
import os
import re
import shutil
import subprocess
import sys
import time
from dataclasses import dataclass
from pathlib import Path


ROOT = Path(__file__).resolve().parent.parent
JZBOOT = ROOT / "x5-research" / "jzboot.py"
DIAG_READER = ROOT / "x5-research" / "read-x5-diag.py"
USB_TRACE_DECODER = ROOT / "x5-research" / "decode_usb_trace.py"
USB_TRACE_DUMP = ROOT / "x5-research" / "last-usb-trace.bin"
LCD_TRACE_DECODER = ROOT / "x5-research" / "decode_lcd_trace.py"
LCD_TRACE_DUMP = ROOT / "x5-research" / "last-lcd-trace.bin"
DDR_STAGE = ROOT / "release" / "recovery" / "ddr-hwstub-stage1-v4.bin"
HWSTUB = ROOT / "utils" / "hwstub" / "stub" / "jz4760b" / "build" / "hwstub.bin"
ROM_ID = "601a:4760"
HWSTUB_ID = "fee1:dead"
ROCKBOX_ID = "0525:a4a9"
DEVICE_LINE = re.compile(
    r"^Bus\s+(?P<bus>\d+)\s+Device\s+(?P<device_number>\d+):\s+"
    r"ID\s+(?P<vidpid>[0-9a-f]{4}:[0-9a-f]{4})\s*(?P<device>.*)$",
    re.IGNORECASE,
)


class SessionError(RuntimeError):
    pass


@dataclass(frozen=True)
class UsbDevice:
    busid: str
    vidpid: str
    device: str
    state: str


def run(command: list[str], *, timeout: int = 30) -> subprocess.CompletedProcess[str]:
    print("+", " ".join(command), flush=True)
    return subprocess.run(command, check=True, text=True, timeout=timeout)


def usb_devices() -> list[UsbDevice]:
    if shutil.which("lsusb") is None:
        raise SessionError("lsusb was not found; install the Linux usbutils package")
    result = subprocess.run(
        ["lsusb"], check=True, text=True, capture_output=True, timeout=10
    )
    devices = []
    for line in result.stdout.splitlines():
        match = DEVICE_LINE.match(line)
        if match:
            fields = match.groupdict()
            devices.append(
                UsbDevice(
                    busid=f"{fields.pop('bus')}-{fields.pop('device_number')}",
                    state="direct-linux",
                    **fields,
                )
            )
    return devices


def wait_for_device(vidpid: str, timeout: float = 12.0) -> UsbDevice:
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        for device in usb_devices():
            if device.vidpid.lower() == vidpid:
                return device
        time.sleep(0.2)
    raise SessionError(f"USB device {vidpid} did not appear within {timeout:g} seconds")


def attach(device: UsbDevice) -> None:
    if device.state != "direct-linux":
        raise SessionError(f"{device.vidpid} is not a directly visible Linux USB device")
    # Native Linux exposes the device directly through libusb; root or an
    # appropriate udev rule is required.
    time.sleep(0.2)


def jzboot(*arguments: str, timeout: int = 30) -> None:
    run([sys.executable, str(JZBOOT), *arguments], timeout=timeout)


def prepare_hwstub() -> None:
    print("[1/3] Attaching the JZ4760 USB ROM", flush=True)
    rom = wait_for_device(ROM_ID)
    attach(rom)
    jzboot("probe-rom")

    print("[2/3] Initializing DDR and starting hwstub", flush=True)
    jzboot(
        "run-stage1", str(DDR_STAGE), "--entry", "0x800000a0", "--wait-stub", "0"
    )
    stub = wait_for_device(HWSTUB_ID)
    attach(stub)

    print("[3/3] Capturing the initial machine state", flush=True)
    jzboot("stub-info")
    jzboot("snapshot-boot")
    jzboot("read-trace")


def recover_diagnostics() -> None:
    print("[recover 1/3] Starting hwstub directly, without DDR initialization", flush=True)
    rom = wait_for_device(ROM_ID)
    attach(rom)
    jzboot("probe-rom")
    jzboot(
        "run-stage1", str(HWSTUB), "--address", "0x80000000",
        "--entry", "0x80000000", "--wait-stub", "0",
    )
    stub = wait_for_device(HWSTUB_ID)
    attach(stub)

    print("[recover 2/3] Reading the preserved diagnostics", flush=True)
    jzboot("stub-info")
    jzboot("read-trace")
    jzboot("read32", "0xb0003034")
    print("[recover] Reading the preserved uncached SDRAM USB trace", flush=True)
    jzboot(
        "read-memory", "0xa3f00000", "0x800",
        "--output", str(USB_TRACE_DUMP),
    )
    run([sys.executable, str(USB_TRACE_DECODER), str(USB_TRACE_DUMP)])

    print("[recover 3/3] Restoring the stock RTC scratch value", flush=True)
    jzboot("restore-diagnostics")


def self_test_jump() -> None:
    print("[self-test] Jumping to hwstub from Rockbox's exact load address", flush=True)
    jzboot(
        "stub-load-run", str(HWSTUB), "--address", "0x80004000",
        "--entry", "0x80004000", timeout=60,
    )
    stub = wait_for_device(HWSTUB_ID)
    attach(stub)
    jzboot("stub-info")
    jzboot("snapshot-boot")
    jzboot("read-trace")
    print("[self-test] PASS: DDR upload, cache flush, EXEC and USB re-enumeration work", flush=True)


def run_beacon_ladder(image: Path, start_name: str | None = None) -> None:
    if not image.is_file():
        raise SessionError(f"Rockbox image not found: {image}")

    stages = [(f"crt0-{stage}", 0xB0000000 + stage) for stage in range(8)]
    stages += [(f"system-early-{stage:02x}", 0xB1000000 | stage)
               for stage in range(1, 0x0B)]
    stages += [("crt0-after-system-early", 0xB0000008)]
    stages += [(f"main-{stage:02x}", 0xB1000000 | stage)
               for stage in range(0x10, 0x3F)]
    if start_name:
        try:
            start_index = next(index for index, item in enumerate(stages)
                               if item[0] == start_name)
        except StopIteration as error:
            raise SessionError(f"unknown ladder stage: {start_name}") from error
        stages = stages[start_index:]

    print("[ladder] Parking the position-independent USB beacon at 0x82000000", flush=True)
    jzboot("stub-load", str(HWSTUB), "--address", "0x82000000")

    for index, (name, selector) in enumerate(stages, 1):
        print(f"[ladder {index:02d}/{len(stages)}] {name} ({selector:#010x})", flush=True)
        jzboot("select-beacon", hex(selector))
        jzboot(
            "stub-load-run", str(image), "--address", "0x80004000",
            "--entry", "0x80004000", timeout=180,
        )
        try:
            stub = wait_for_device(HWSTUB_ID, timeout=8.0)
            attach(stub)
            jzboot("stub-info")
        except (SessionError, subprocess.CalledProcessError) as error:
            raise SessionError(f"beacon did not return at {name} ({selector:#010x})") from error
        print(f"[ladder] PASS {name}", flush=True)

    print("[ladder] PASS: every instrumented startup stage returned", flush=True)


def launch_rockbox(image: Path, uncached_entry: bool) -> None:
    if not image.is_file():
        raise SessionError(f"Rockbox image not found: {image}")
    entry = "0xa0004000" if uncached_entry else "0x80004000"
    print("[rockbox] Parking the recovery hwstub at 0x82000000", flush=True)
    jzboot("stub-load", str(HWSTUB), "--address", "0x82000000")
    print(f"[rockbox] Uploading {image} and jumping to {entry}", flush=True)
    jzboot("prime-trace", "0x5052454a")
    jzboot("read-trace")
    jzboot(
        "stub-load-run", str(image), "--address", "0x80004000", "--entry", entry,
        timeout=180,
    )


def read_live_diagnostics(wait_seconds: float) -> None:
    print("[diagnose 1/3] Waiting for the Rockbox USB device", flush=True)
    device = wait_for_device(ROCKBOX_ID, timeout=20.0)
    print("[diagnose 2/3] Using the directly attached Linux USB device", flush=True)
    attach(device)
    print(
        f"[diagnose] Bus reset survived; waiting {wait_seconds:g} seconds "
        "for the LCD/backlight timeline",
        flush=True,
    )
    time.sleep(wait_seconds)
    run([sys.executable, str(DIAG_READER)], timeout=10)
    print("[diagnose 3/3] Leaving the device attached to Linux", flush=True)


def run_usb_trace(image: Path) -> None:
    if not image.is_file():
        raise SessionError(f"Rockbox image not found: {image}")

    print("[usb-trace] Parking hwstub at 0x82000000", flush=True)
    jzboot("stub-load", str(HWSTUB), "--address", "0x82000000")
    print("[usb-trace] Running Rockbox for eight seconds", flush=True)
    jzboot(
        "stub-load-run", str(image), "--address", "0x80004000",
        "--entry", "0x80004000", timeout=180,
    )
    stub = wait_for_device(HWSTUB_ID, timeout=20.0)
    attach(stub)
    jzboot("stub-info")
    print("[usb-trace] Reading the uncached SDRAM event log", flush=True)
    jzboot(
        "read-memory", "0xa3f00000", "0x800",
        "--output", str(USB_TRACE_DUMP),
    )
    run([sys.executable, str(USB_TRACE_DECODER), str(USB_TRACE_DUMP)])


def run_lcd_trace(image: Path) -> None:
    if not image.is_file():
        raise SessionError(f"Rockbox image not found: {image}")

    print("[lcd-trace] Parking hwstub at 0x82000000", flush=True)
    jzboot("stub-load", str(HWSTUB), "--address", "0x82000000")
    print("[lcd-trace] Running the bounded LCD timeline", flush=True)
    jzboot(
        "stub-load-run", str(image), "--address", "0x80004000",
        "--entry", "0x80004000", timeout=180,
    )
    stub = wait_for_device(HWSTUB_ID, timeout=45.0)
    attach(stub)
    jzboot("stub-info")
    print("[lcd-trace] Reading the uncached SDRAM snapshots", flush=True)
    jzboot(
        "read-memory", "0xa3f01000", "0x800",
        "--output", str(LCD_TRACE_DUMP),
    )
    run([sys.executable, str(LCD_TRACE_DECODER), str(LCD_TRACE_DUMP)])


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    subparsers = parser.add_subparsers(dest="command", required=True)
    subparsers.add_parser("recover", help="read a failed boot trace through direct hwstub")
    subparsers.add_parser("prepare", help="start hwstub and capture a boot snapshot")
    subparsers.add_parser("self-test", help="prove execution at Rockbox's load address")
    ladder = subparsers.add_parser("ladder", help="walk every startup beacon until one fails")
    ladder.add_argument("image", type=Path)
    ladder.add_argument("--start")
    rockbox = subparsers.add_parser("rockbox", help="run the self-test, then launch Rockbox")
    rockbox.add_argument("image", type=Path)
    rockbox.add_argument("--uncached-entry", action="store_true")
    rockbox.add_argument("--skip-self-test", action="store_true")
    diagnose = subparsers.add_parser(
        "diagnose",
        help="launch Rockbox, reset it into Linux, and read telemetry",
    )
    diagnose.add_argument("image", type=Path)
    diagnose.add_argument("--uncached-entry", action="store_true")
    diagnose.add_argument("--skip-self-test", action="store_true")
    diagnose.add_argument("--wait-seconds", type=float, default=65.0)
    usb_trace = subparsers.add_parser("usb-trace", help="capture EP0 events and return to hwstub")
    usb_trace.add_argument("image", type=Path)
    usb_trace_live = subparsers.add_parser(
        "usb-trace-from-stub",
        help="capture EP0 events when the diagnostic hwstub is already active",
    )
    usb_trace_live.add_argument("image", type=Path)
    lcd_trace_live = subparsers.add_parser(
        "lcd-trace-from-stub",
        help="run the bounded LCD timeline from hwstub and recover SDRAM snapshots",
    )
    lcd_trace_live.add_argument("image", type=Path)
    return parser


def main() -> int:
    args = build_parser().parse_args()
    if os.geteuid() != 0:
        raise SessionError("run this script as root so libusb can access the attached device")
    if shutil.which("lsusb") is None:
        raise SessionError("lsusb was not found; install the Linux usbutils package")

    if args.command == "recover":
        recover_diagnostics()
        return 0
    if args.command == "usb-trace-from-stub":
        run_usb_trace(args.image.resolve())
        return 0
    if args.command == "lcd-trace-from-stub":
        run_lcd_trace(args.image.resolve())
        return 0

    prepare_hwstub()
    if args.command == "prepare":
        return 0
    if args.command == "ladder":
        run_beacon_ladder(args.image.resolve(), args.start)
        return 0
    if args.command == "usb-trace":
        run_usb_trace(args.image.resolve())
        return 0
    if args.command == "self-test" or not args.skip_self_test:
        self_test_jump()
    if args.command in ("rockbox", "diagnose"):
        launch_rockbox(args.image.resolve(), args.uncached_entry)
    if args.command == "diagnose":
        read_live_diagnostics(args.wait_seconds)
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (SessionError, subprocess.CalledProcessError, subprocess.TimeoutExpired) as error:
        print(f"error: {error}", file=sys.stderr)
        raise SystemExit(1)
