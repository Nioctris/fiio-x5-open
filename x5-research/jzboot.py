#!/usr/bin/env python3
"""Load a JZ4760B payload into RAM and inspect a running Rockbox hwstub."""

from __future__ import annotations

import argparse
import hashlib
import struct
import sys
import time
from pathlib import Path

import usb.core
import usb.util

try:
    from libusb_package import get_libusb1_backend
except ImportError:
    get_libusb1_backend = None

ROM_VID = 0x601A
ROM_PID = 0x4760
HWSTUB_VID = 0xFEE1
HWSTUB_PID = 0xDEAD
VR_GET_CPU_INFO = 0
VR_SET_DATA_ADDRESS = 1
VR_PROGRAM_START1 = 4
HWSTUB_DT_VERSION = 0x41
HWSTUB_DT_LAYOUT = 0x42
HWSTUB_DT_TARGET = 0x43
HWSTUB_DT_JZ = 0x46
HWSTUB_READ = 0x41
HWSTUB_READ2 = 0x42
HWSTUB_WRITE = 0x43
HWSTUB_EXEC = 0x44
HWSTUB_READ2_ATOMIC = 0x45
HWSTUB_WRITE_ATOMIC = 0x46
HWSTUB_COPROCESSOR_OP = 0x47
NAND_READ_HELPER_SHA256 = "23b71bc4507052763fb1ac9b2cbd70c40a30468c66bdc41d4ee05939890b158b"
GPIO_BASE = 0xB0010000
GPIO_STRIDE = 0x100
GPIO_REGISTERS = {"PIN": 0x00, "DAT": 0x10, "IM": 0x20, "PE": 0x30, "FUN": 0x40,
                  "SEL": 0x50, "DIR": 0x60, "TRG": 0x70, "FLG": 0x80}
LCD_BASE = 0xB3050000
LCD_REGISTERS = {
    "CFG": 0x00, "VSYNC": 0x04, "HSYNC": 0x08, "VAT": 0x0C,
    "DAH": 0x10, "DAV": 0x14, "CTRL": 0x30, "STATE": 0x34,
    "DA0": 0x40, "SA0": 0x44, "FID0": 0x48, "CMD0": 0x4C,
    "DA1": 0x50, "SA1": 0x54, "FID1": 0x58, "CMD1": 0x5C,
    "OSDC": 0x100, "OSDCTRL": 0x104, "XYP0": 0x120, "SIZE0": 0x128,
}
DDRC_BASE = 0xB3020000
DDRC_REGISTERS = {
    "ST": 0x00, "CFG": 0x04, "CTRL": 0x08, "LMR": 0x0C,
    "TIMING1": 0x10, "TIMING2": 0x14, "REFCNT": 0x18,
    "DQS": 0x1C, "DQS_ADJ": 0x20, "MMAP0": 0x24, "MMAP1": 0x28,
    "DDELAY1": 0x2C, "DDELAY2": 0x30, "DSTRB": 0x34,
    "PMEMBS0": 0x50, "PMEMBS1": 0x54, "PMEMOSEL": 0x58,
}
TRACE_ADDRESS = 0xF4003FE0
TRACE_MAGIC = 0x58355452
BEACON_SELECTOR_ADDRESS = 0xF4003FC0
RTC_BASE = 0xB0003000
RTC_HSPR = RTC_BASE + 0x34
RTC_WENR = RTC_BASE + 0x3C


class DeviceError(RuntimeError):
    pass


def backend():
    if get_libusb1_backend is None:
        return None
    return get_libusb1_backend()


def find_device(vid: int, pid: int):
    return usb.core.find(idVendor=vid, idProduct=pid, backend=backend())


def require_device(vid: int, pid: int, name: str):
    device = find_device(vid, pid)
    if device is None:
        raise DeviceError(f"{name} not found ({vid:04x}:{pid:04x})")
    try:
        device.set_configuration()
    except usb.core.USBError as error:
        if "already configured" not in str(error).lower():
            raise
    return device


def vendor_out(device, request: int, value: int = 0) -> None:
    transferred = device.ctrl_transfer(0x40, request, value >> 16, value & 0xFFFF, None, timeout=1000)
    if transferred != 0:
        raise DeviceError(f"vendor request {request} returned {transferred}, expected 0")


def probe_rom(_args) -> None:
    device = require_device(ROM_VID, ROM_PID, "JZ4760 boot ROM")
    info = bytes(device.ctrl_transfer(0xC0, VR_GET_CPU_INFO, 0, 0, 8, timeout=1000))
    print(f"boot ROM: {device.idVendor:04x}:{device.idProduct:04x} cpu={info.rstrip(bytes(1))!r}")


def run_stage1(args) -> None:
    payload = args.payload.read_bytes()
    if not payload:
        raise DeviceError("payload is empty")
    if len(payload) > 16 * 1024:
        raise DeviceError(f"stage-1 payload is {len(payload)} bytes; cache/TCSM limit is 16384")
    device = require_device(ROM_VID, ROM_PID, "JZ4760 boot ROM")
    vendor_out(device, VR_SET_DATA_ADDRESS, args.address)
    transferred = device.write(0x01, payload, timeout=10000)
    if transferred != len(payload):
        raise DeviceError(f"bulk transfer wrote {transferred} of {len(payload)} bytes")
    entry = args.entry if args.entry is not None else args.address
    vendor_out(device, VR_PROGRAM_START1, entry)
    print(f"loaded {len(payload)}-byte stage 1 at {args.address:#010x} and executed "
          f"entry {entry:#010x} (RAM/cache only)")
    if args.wait_stub:
        usb.util.dispose_resources(device)
        deadline = time.monotonic() + args.wait_stub
        while time.monotonic() < deadline:
            if find_device(HWSTUB_VID, HWSTUB_PID) is not None:
                print(f"hwstub enumerated as {HWSTUB_VID:04x}:{HWSTUB_PID:04x}")
                return
            time.sleep(0.1)
        raise DeviceError("payload executed, but hwstub did not enumerate before timeout")


def get_descriptor(device, descriptor_type: int, size: int = 64) -> bytes:
    return bytes(device.ctrl_transfer(0x81, 6, descriptor_type << 8, 0, size, timeout=1000))


def stub_info(_args) -> None:
    device = require_device(HWSTUB_VID, HWSTUB_PID, "Rockbox hwstub")
    version = get_descriptor(device, HWSTUB_DT_VERSION)
    layout = get_descriptor(device, HWSTUB_DT_LAYOUT)
    target = get_descriptor(device, HWSTUB_DT_TARGET)
    jz = get_descriptor(device, HWSTUB_DT_JZ)
    if len(version) < 5 or len(layout) < 26 or len(target) < 6 or len(jz) < 5:
        raise DeviceError("hwstub returned a truncated descriptor")
    fields = struct.unpack_from("<IIIIII", layout, 2)
    print(f"hwstub protocol: {version[2]}.{version[3]}.{version[4]}")
    print(f"target: {target[6:].split(bytes(1), 1)[0].decode('ascii', errors='replace')}")
    print(f"JZ chip: {struct.unpack_from('<H', jz, 2)[0]:04x} revision={chr(jz[4])}")
    print(f"layout: code={fields[0]:#010x}+{fields[1]:#x} stack={fields[2]:#010x}+{fields[3]:#x} "
          f"buffer={fields[4]:#010x}+{fields[5]:#x}")


def hwstub_read(device, address: int, size: int, transaction: int = 1) -> bytes:
    request = struct.pack("<I", address)
    transferred = device.ctrl_transfer(0x21, HWSTUB_READ, transaction, 0, request, timeout=1000)
    if transferred != len(request):
        raise DeviceError(f"hwstub read setup transferred {transferred} bytes")
    read_request = HWSTUB_READ2_ATOMIC if size in (1, 2, 4) else HWSTUB_READ2
    return bytes(device.ctrl_transfer(0xA1, read_request, transaction, 0, size, timeout=1000))


def hwstub_write(device, address: int, data: bytes) -> None:
    request = struct.pack("<I", address) + data
    transferred = device.ctrl_transfer(0x21, HWSTUB_WRITE, 0, 0, request, timeout=5000)
    if transferred != len(request):
        raise DeviceError(f"hwstub write transferred {transferred} of {len(request)} bytes")


def hwstub_read_cp0(device, register: int, select: int = 0, transaction: int = 1) -> int:
    if not 0 <= register <= 31:
        raise DeviceError("CP0 register must be between 0 and 31")
    if not 0 <= select <= 7:
        raise DeviceError("CP0 select must be between 0 and 7")
    request = bytes((0, 0, register, select, 0, 0, 0, 0))
    transferred = device.ctrl_transfer(0x21, HWSTUB_COPROCESSOR_OP,
                                       transaction, 0, request, timeout=1000)
    if transferred != len(request):
        raise DeviceError(f"CP0 read setup transferred {transferred} bytes")
    data = bytes(device.ctrl_transfer(0xA1, HWSTUB_READ2, transaction, 0,
                                      4, timeout=1000))
    if len(data) != 4:
        raise DeviceError(f"CP0 read returned {len(data)} bytes")
    return struct.unpack("<I", data)[0]


def read_cp0(args) -> None:
    device = require_device(HWSTUB_VID, HWSTUB_PID, "Rockbox hwstub")
    value = hwstub_read_cp0(device, args.register, args.select)
    print(f"CP0 {args.register},{args.select}: {value:#010x}")


def snapshot_boot(_args) -> None:
    device = require_device(HWSTUB_VID, HWSTUB_PID, "Rockbox hwstub")
    cp0_registers = (
        ("PRId", 15, 0),
        ("EBase", 15, 1),
        ("Status", 12, 0),
        ("Cause", 13, 0),
        ("Config", 16, 0),
        ("Config1", 16, 1),
    )
    for transaction, (name, register, select) in enumerate(cp0_registers, 1):
        value = hwstub_read_cp0(device, register, select, transaction)
        print(f"CP0 {name:7s} ({register},{select}): {value:#010x}")

    memory_registers = (
        ("CPM_RSR", 0xB0000008),
        ("CPM_CPCCR", 0xB0000000),
        ("CPM_CPPCR0", 0xB0000010),
        ("CPM_CPPCR1", 0xB0000030),
        ("RTC_RTCCR", 0xB0003000),
        ("RTC_HWRSR", 0xB0003030),
        ("RTC_HSPR", 0xB0003034),
        ("DDRC_CFG", 0xB3020004),
        ("DDRC_CTRL", 0xB3020008),
        ("DDRC_MMAP0", 0xB3020024),
        ("DDRC_MMAP1", 0xB3020028),
    )
    for transaction, (name, address) in enumerate(memory_registers, 0x20):
        value = struct.unpack("<I", hwstub_read(device, address, 4, transaction))[0]
        print(f"{name:11s} {address:#010x}: {value:#010x}")


def read_trace(_args) -> None:
    device = require_device(HWSTUB_VID, HWSTUB_PID, "Rockbox hwstub")
    values = [
        struct.unpack("<I", hwstub_read(device, TRACE_ADDRESS + offset, 4,
                                        0x40 + offset // 4))[0]
        for offset in range(0, 16, 4)
    ]
    magic, marker, complement, stage_status = values
    valid = magic == TRACE_MAGIC and complement == (~marker & 0xFFFFFFFF)
    print(f"trace magic:  {magic:#010x}")
    print(f"trace marker: {marker:#010x}")
    print(f"trace check:  {complement:#010x} ({'valid' if valid else 'invalid'})")
    print(f"stage status: {stage_status:#010x}")


def prime_trace(args) -> None:
    device = require_device(HWSTUB_VID, HWSTUB_PID, "Rockbox hwstub")
    data = struct.pack("<III", TRACE_MAGIC, args.marker, ~args.marker & 0xFFFFFFFF)
    hwstub_write(device, TRACE_ADDRESS, data)
    for offset, expected in enumerate((TRACE_MAGIC, args.marker,
                                       ~args.marker & 0xFFFFFFFF)):
        actual = struct.unpack("<I", hwstub_read(device, TRACE_ADDRESS + 4 * offset,
                                                  4, 0x50 + offset))[0]
        if actual != expected:
            raise DeviceError(f"TCSM trace verification failed at word {offset}")
    print(f"primed TCSM trace at {TRACE_ADDRESS:#010x} with marker {args.marker:#010x}")


def select_beacon(args) -> None:
    device = require_device(HWSTUB_VID, HWSTUB_PID, "Rockbox hwstub")
    hwstub_write(device, BEACON_SELECTOR_ADDRESS, struct.pack("<I", args.selector))
    actual = struct.unpack(
        "<I", hwstub_read(device, BEACON_SELECTOR_ADDRESS, 4, 0x60)
    )[0]
    if actual != args.selector:
        raise DeviceError(f"beacon selector read back {actual:#010x}")
    print(f"selected beacon {args.selector:#010x}")


def rtc_write_hspr(device, value: int) -> None:
    hwstub_write(device, RTC_WENR, struct.pack("<I", 0xA55A))
    deadline = time.monotonic() + 1.0
    while time.monotonic() < deadline:
        wenr = struct.unpack("<I", hwstub_read(device, RTC_WENR, 4))[0]
        if wenr & 0x80000000:
            break
    else:
        raise DeviceError("RTC write-enable did not become ready")

    hwstub_write(device, RTC_HSPR, struct.pack("<I", value))
    deadline = time.monotonic() + 1.0
    while time.monotonic() < deadline:
        control = struct.unpack("<I", hwstub_read(device, RTC_BASE, 4))[0]
        if control & 0x80:
            return
    raise DeviceError("RTC write did not complete")


def restore_diagnostics(_args) -> None:
    device = require_device(HWSTUB_VID, HWSTUB_PID, "Rockbox hwstub")
    rtc_write_hspr(device, 0x00000108)
    hwstub_write(device, TRACE_ADDRESS, bytes(12))
    restored = struct.unpack("<I", hwstub_read(device, RTC_HSPR, 4))[0]
    if restored != 0x00000108:
        raise DeviceError(f"RTC HSPR restore read back {restored:#010x}")
    print("restored RTC HSPR to 0x00000108 and cleared the TCSM trace")


def hwstub_verify_payload(device, address: int, payload: bytes,
                          transaction: int = 1) -> int:
    """Read and compare every payload byte from RAM."""
    for offset in range(0, len(payload), 64):
        size = min(64, len(payload) - offset)
        actual = hwstub_read(device, address + offset, size, transaction)
        expected = payload[offset:offset + size]
        if actual != expected:
            mismatch = next(
                (i for i, (left, right) in enumerate(zip(actual, expected))
                 if left != right),
                min(len(actual), len(expected)),
            )
            raise DeviceError(
                f"RAM verification failed at payload offset "
                f"{offset + mismatch:#x}"
            )
        transaction = (transaction + 1) & 0xffff
        if transaction == 0:
            transaction = 1
        if offset and offset % 0x20000 == 0:
            print(f"verified {offset}/{len(payload)} bytes", flush=True)
    return transaction


def stub_load_call(args) -> None:
    payload = args.payload.read_bytes()
    if not payload:
        raise DeviceError("payload is empty")
    if len(payload) > args.max_size:
        raise DeviceError(f"payload is {len(payload)} bytes; limit at this TCSM address is {args.max_size}")

    device = require_device(HWSTUB_VID, HWSTUB_PID, "Rockbox hwstub")
    for offset in range(0, len(payload), 256):
        chunk = payload[offset:offset + 256]
        hwstub_write(device, args.address + offset, chunk)
    hwstub_verify_payload(device, args.address, payload)

    exec_request = struct.pack("<IH", args.address, 2)  # MIPS, call and return
    transferred = device.ctrl_transfer(0x21, HWSTUB_EXEC, 0, 0, exec_request,
                                       timeout=args.timeout * 1000)
    if transferred != len(exec_request):
        raise DeviceError(f"hwstub exec transferred {transferred}, expected {len(exec_request)}")
    print(f"loaded and called {len(payload)} bytes at {args.address:#010x} (RAM only)")


def stub_load_run(args) -> None:
    """Load a flat binary to initialized RAM, fully verify, and jump to it."""
    payload = args.payload.read_bytes()
    if not payload:
        raise DeviceError("payload is empty")
    if args.chunk <= 0 or args.chunk > 512:
        raise DeviceError("write chunk must be between 1 and 512 bytes")

    entry = args.entry if args.entry is not None else args.address
    device = require_device(HWSTUB_VID, HWSTUB_PID, "Rockbox hwstub")
    for offset in range(0, len(payload), args.chunk):
        hwstub_write(device, args.address + offset, payload[offset:offset + args.chunk])
        if offset and offset % 0x20000 == 0:
            print(f"uploaded {offset}/{len(payload)} bytes", flush=True)

    hwstub_verify_payload(device, args.address, payload)

    request = struct.pack("<IH", entry, 0)  # MIPS, jump without return
    transferred = device.ctrl_transfer(0x21, HWSTUB_EXEC, 0, 0, request, timeout=5000)
    if transferred != len(request):
        raise DeviceError(f"hwstub exec transferred {transferred}, expected {len(request)}")
    print(f"uploaded and fully verified {len(payload)} bytes at {args.address:#010x}; "
          f"jumped to {entry:#010x} (RAM only)")


def stub_load(args) -> None:
    """Load and fully verify a flat binary without executing it."""
    payload = args.payload.read_bytes()
    if not payload:
        raise DeviceError("payload is empty")
    if args.chunk <= 0 or args.chunk > 512:
        raise DeviceError("write chunk must be between 1 and 512 bytes")

    device = require_device(HWSTUB_VID, HWSTUB_PID, "Rockbox hwstub")
    for offset in range(0, len(payload), args.chunk):
        hwstub_write(device, args.address + offset, payload[offset:offset + args.chunk])

    hwstub_verify_payload(device, args.address, payload)
    print(f"uploaded and fully verified {len(payload)} bytes at "
          f"{args.address:#010x} (not executed)")


def stub_load_recovery_run(args) -> None:
    """Load a recovery stub and payload through one uninterrupted USB session."""
    recovery = args.recovery.read_bytes()
    payload = args.payload.read_bytes()
    if not recovery or not payload:
        raise DeviceError("recovery and payload binaries must not be empty")
    if args.chunk <= 0 or args.chunk > 512:
        raise DeviceError("write chunk must be between 1 and 512 bytes")

    recovery_end = args.recovery_address + len(recovery)
    payload_end = args.address + len(payload)
    if args.recovery_address < payload_end and args.address < recovery_end:
        raise DeviceError("recovery and payload address ranges overlap")

    device = require_device(HWSTUB_VID, HWSTUB_PID, "Rockbox hwstub")

    def load_and_verify(data: bytes, address: int, transaction: int) -> int:
        for offset in range(0, len(data), args.chunk):
            hwstub_write(device, address + offset, data[offset:offset + args.chunk])
        return hwstub_verify_payload(device, address, data, transaction)

    transaction = load_and_verify(recovery, args.recovery_address, 1)
    load_and_verify(payload, args.address, transaction)

    entry = args.entry if args.entry is not None else args.address
    request = struct.pack("<IH", entry, 0)  # MIPS, jump without return
    transferred = device.ctrl_transfer(0x21, HWSTUB_EXEC, 0, 0, request, timeout=5000)
    if transferred != len(request):
        raise DeviceError(f"hwstub exec transferred {transferred}, expected {len(request)}")
    print(f"uploaded and fully verified recovery ({len(recovery)} bytes) at "
          f"{args.recovery_address:#010x}, payload ({len(payload)} bytes) at "
          f"{args.address:#010x}, and jumped to "
          f"{entry:#010x} (RAM only)")


def read32(args) -> None:
    device = require_device(HWSTUB_VID, HWSTUB_PID, "Rockbox hwstub")
    value = struct.unpack("<I", hwstub_read(device, args.address, 4))[0]
    print(f"{args.address:#010x}: {value:#010x}")


def write32(args) -> None:
    device = require_device(HWSTUB_VID, HWSTUB_PID, "Rockbox hwstub")
    request = struct.pack("<II", args.address, args.value)
    transferred = device.ctrl_transfer(0x21, HWSTUB_WRITE_ATOMIC, 0, 0, request, timeout=1000)
    if transferred != len(request):
        raise DeviceError(f"atomic write transferred {transferred} of {len(request)} bytes")
    print(f"{args.address:#010x} <- {args.value:#010x}")


def write16(args) -> None:
    device = require_device(HWSTUB_VID, HWSTUB_PID, "Rockbox hwstub")
    request = struct.pack("<IH", args.address, args.value)
    transferred = device.ctrl_transfer(0x21, HWSTUB_WRITE_ATOMIC, 0, 0, request, timeout=1000)
    if transferred != len(request):
        raise DeviceError(f"atomic write transferred {transferred} of {len(request)} bytes")
    print(f"{args.address:#010x} <- {args.value:#06x}")


def write8(args) -> None:
    device = require_device(HWSTUB_VID, HWSTUB_PID, "Rockbox hwstub")
    request = struct.pack("<IB", args.address, args.value)
    transferred = device.ctrl_transfer(0x21, HWSTUB_WRITE_ATOMIC, 0, 0, request, timeout=1000)
    if transferred != len(request):
        raise DeviceError(f"atomic write transferred {transferred} of {len(request)} bytes")
    print(f"{args.address:#010x} <- {args.value:#04x}")


def read_memory(args) -> None:
    device = require_device(HWSTUB_VID, HWSTUB_PID, "Rockbox hwstub")
    chunks = []
    transaction = 1
    for offset in range(0, args.size, 64):
        size = min(64, args.size - offset)
        chunks.append(hwstub_read(device, args.address + offset, size, transaction))
        transaction = (transaction + 1) & 0xffff
    data = b"".join(chunks)
    if args.output:
        args.output.write_bytes(data)
        print(f"read {len(data)} bytes from {args.address:#010x} to {args.output}")
        return
    for offset in range(0, len(data), 16):
        chunk = data[offset:offset + 16]
        hexes = " ".join(f"{value:02x}" for value in chunk)
        print(f"{args.address + offset:08x}: {hexes}")


def dump_nand_pages(args) -> None:
    """Read raw NAND pages through a TCSM-only helper containing no write commands."""
    payload = args.payload.read_bytes()
    if not payload or len(payload) > 0x4f0:
        raise DeviceError(f"NAND helper size must be 1..1264 bytes, got {len(payload)}")
    payload_sha256 = hashlib.sha256(payload).hexdigest()
    if payload_sha256 != NAND_READ_HELPER_SHA256:
        raise DeviceError("refusing unpinned NAND helper: "
                          f"got SHA-256 {payload_sha256}, expected "
                          f"{NAND_READ_HELPER_SHA256}")
    chunk_size = 256 if args.pn else 512
    if args.page_size <= 0 or args.page_size % chunk_size:
        raise DeviceError(f"page size must be a positive multiple of {chunk_size}")
    if args.start_page < 0 or args.count <= 0 or args.page_step <= 0:
        raise DeviceError("start page must be nonnegative; count and page step must be positive")

    device = require_device(HWSTUB_VID, HWSTUB_PID, "Rockbox hwstub")
    transaction = 1
    pn_baseline = None
    if args.pn:
        pncr = struct.unpack("<I", hwstub_read(device, 0xB3410100, 4, transaction))[0]
        transaction += 1
        pndr = struct.unpack("<I", hwstub_read(device, 0xB3410104, 4, transaction))[0]
        transaction += 1
        pn_baseline = (pncr, pndr)
        if pn_baseline != (0, 0x5AA5):
            raise DeviceError(f"unexpected PN controller baseline: {pn_baseline!r}")
    for offset in range(0, len(payload), 256):
        hwstub_write(device, 0xF4003800 + offset, payload[offset:offset + 256])

    image = bytearray()
    pages = [args.start_page + index * args.page_step for index in range(args.count)]
    for page in pages:
        for column in range(0, args.page_size, chunk_size):
            use_pn = args.pn and not (args.pn_skip_first and
                                      page == args.start_page and column == 0)
            request_count = chunk_size | (0x80000000 if use_pn else 0)
            params = struct.pack("<IIII", 0x4E524450, page, column, request_count)
            hwstub_write(device, 0xF4003CF0, params)
            request = struct.pack("<IH", 0xF4003800, 2)
            transferred = device.ctrl_transfer(0x21, HWSTUB_EXEC, 0, 0, request,
                                               timeout=5000)
            if transferred != len(request):
                raise DeviceError(f"NAND helper exec transferred {transferred} bytes")
            status_data = bytearray()
            for offset in range(0, 16, 4):
                status_data.extend(hwstub_read(device, 0xF4003F00 + offset, 4,
                                                transaction))
                transaction = (transaction + 1) & 0xffff
            status = struct.unpack("<IIII", status_data)
            if status[0] != 0x4E524452 or not status[1] or status[2] != page:
                raise DeviceError(f"NAND read failed at page {page}, column {column}: {status!r}")
            for offset in range(0, chunk_size, 64):
                size = min(64, chunk_size - offset)
                image.extend(hwstub_read(device, 0xF4003D00 + offset, size, transaction))
                transaction = (transaction + 1) & 0xffff

    if args.pn:
        pncr = struct.unpack("<I", hwstub_read(device, 0xB3410100, 4, transaction))[0]
        transaction = (transaction + 1) & 0xffff
        pndr = struct.unpack("<I", hwstub_read(device, 0xB3410104, 4, transaction))[0]
        if (pncr, pndr) != pn_baseline:
            raise DeviceError(f"PN controller state was not restored: {(pncr, pndr)!r}")

    args.output.write_bytes(image)
    mode = "PN-decoded" if args.pn else "raw"
    print(f"read {len(image)} {mode} bytes from NAND pages "
          f"{pages[0]}..{pages[-1]} step {args.page_step} to {args.output} (read only)")


def dump_gpio(_args) -> None:
    device = require_device(HWSTUB_VID, HWSTUB_PID, "Rockbox hwstub")
    print("port " + " ".join(f"{name:>8s}" for name in GPIO_REGISTERS))
    transaction = 1
    for port in range(6):
        values = []
        for offset in GPIO_REGISTERS.values():
            address = GPIO_BASE + port * GPIO_STRIDE + offset
            values.append(struct.unpack("<I", hwstub_read(device, address, 4, transaction))[0])
            transaction = (transaction + 1) & 0xFFFF
        print(f" P{chr(ord('A') + port)}  " + " ".join(f"{value:08x}" for value in values))


def watch_gpio(args) -> None:
    device = require_device(HWSTUB_VID, HWSTUB_PID, "Rockbox hwstub")
    transaction = 1

    def read_pins():
        nonlocal transaction
        pins = []
        for port in range(6):
            address = GPIO_BASE + port * GPIO_STRIDE + GPIO_REGISTERS["PIN"]
            pins.append(struct.unpack("<I", hwstub_read(device, address, 4, transaction))[0])
            transaction = (transaction + 1) & 0xFFFF
        return pins

    previous = read_pins()
    started = time.monotonic()
    print("baseline " + " ".join(f"P{chr(65 + port)}={value:08x}"
                                  for port, value in enumerate(previous)), flush=True)
    while time.monotonic() - started < args.seconds:
        current = read_pins()
        elapsed = time.monotonic() - started
        for port, (old, new) in enumerate(zip(previous, current)):
            changed = old ^ new
            if not changed:
                continue
            fell = changed & old
            rose = changed & new
            print(f"{elapsed:8.4f}s P{chr(65 + port)} {old:08x}->{new:08x} "
                  f"changed={changed:08x} fell={fell:08x} rose={rose:08x}", flush=True)
        previous = current
        if args.interval:
            time.sleep(args.interval)


def dump_lcd(_args) -> None:
    device = require_device(HWSTUB_VID, HWSTUB_PID, "Rockbox hwstub")
    print(f"LCD controller base: {LCD_BASE:#010x}")
    transaction = 1
    for name, offset in LCD_REGISTERS.items():
        value = struct.unpack("<I", hwstub_read(device, LCD_BASE + offset, 4, transaction))[0]
        transaction = (transaction + 1) & 0xFFFF
        print(f"{name:8s} {LCD_BASE + offset:#010x}: {value:#010x}")


def dump_ddr(_args) -> None:
    """Read and decode the DDR controller without changing its state."""
    device = require_device(HWSTUB_VID, HWSTUB_PID, "Rockbox hwstub")
    values = {}
    transaction = 1
    print(f"DDR controller base: {DDRC_BASE:#010x} (read only)")
    for name, offset in DDRC_REGISTERS.items():
        value = struct.unpack("<I", hwstub_read(device, DDRC_BASE + offset, 4, transaction))[0]
        transaction = (transaction + 1) & 0xFFFF
        values[name] = value
        print(f"{name:8s} {DDRC_BASE + offset:#010x}: {value:#010x}")

    cfg = values["CFG"]
    memory_type = {2: "DDR1", 3: "mobile DDR", 4: "DDR2"}.get((cfg >> 12) & 7, "unknown")
    rows = 12 + ((cfg >> 10) & 3)
    columns = 8 + ((cfg >> 8) & 3)
    width_bits = 32 if cfg & 1 else 16
    banks = 8 if cfg & 2 else 4
    chip_selects = int(bool(cfg & (1 << 6))) + int(bool(cfg & (1 << 7)))
    size = (1 << (rows + columns)) * (width_bits // 8) * banks * chip_selects
    print(f"decoded: type={memory_type} rows={rows} columns={columns} "
          f"width={width_bits} banks={banks} chip-selects={chip_selects}")
    if chip_selects and memory_type != "unknown":
        print(f"geometry size: {size // (1024 * 1024)} MiB")
    else:
        print("geometry is not initialized in this state; do not derive stage-1 timings from it")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    probe = commands.add_parser("probe-rom")
    probe.set_defaults(function=probe_rom)
    run = commands.add_parser("run-stage1")
    run.add_argument("payload", type=Path)
    run.add_argument("--address", type=lambda value: int(value, 0), default=0x80000000)
    run.add_argument("--entry", type=lambda value: int(value, 0))
    run.add_argument("--wait-stub", type=float, default=5.0)
    run.set_defaults(function=run_stage1)
    info = commands.add_parser("stub-info")
    info.set_defaults(function=stub_info)
    cp0 = commands.add_parser("read-cp0")
    cp0.add_argument("register", type=lambda value: int(value, 0))
    cp0.add_argument("select", type=lambda value: int(value, 0), nargs="?", default=0)
    cp0.set_defaults(function=read_cp0)
    snapshot = commands.add_parser("snapshot-boot")
    snapshot.set_defaults(function=snapshot_boot)
    trace = commands.add_parser("read-trace")
    trace.set_defaults(function=read_trace)
    prime = commands.add_parser("prime-trace")
    prime.add_argument("marker", type=lambda value: int(value, 0), nargs="?",
                       default=0x5052454A)
    prime.set_defaults(function=prime_trace)
    beacon = commands.add_parser("select-beacon")
    beacon.add_argument("selector", type=lambda value: int(value, 0))
    beacon.set_defaults(function=select_beacon)
    restore = commands.add_parser("restore-diagnostics")
    restore.set_defaults(function=restore_diagnostics)
    call = commands.add_parser("stub-load-call")
    call.add_argument("payload", type=Path)
    call.add_argument("--address", type=lambda value: int(value, 0), default=0xF4003800)
    call.add_argument("--max-size", type=lambda value: int(value, 0), default=0x800)
    call.add_argument("--timeout", type=int, default=30)
    call.set_defaults(function=stub_load_call)
    run_binary = commands.add_parser("stub-load-run")
    run_binary.add_argument("payload", type=Path)
    run_binary.add_argument("--address", type=lambda value: int(value, 0),
                            default=0x80004000)
    run_binary.add_argument("--entry", type=lambda value: int(value, 0))
    run_binary.add_argument("--chunk", type=lambda value: int(value, 0), default=256)
    run_binary.set_defaults(function=stub_load_run)
    load_binary = commands.add_parser("stub-load")
    load_binary.add_argument("payload", type=Path)
    load_binary.add_argument("--address", type=lambda value: int(value, 0), required=True)
    load_binary.add_argument("--chunk", type=lambda value: int(value, 0), default=256)
    load_binary.set_defaults(function=stub_load)
    recovery_run = commands.add_parser("stub-load-recovery-run")
    recovery_run.add_argument("recovery", type=Path)
    recovery_run.add_argument("payload", type=Path)
    recovery_run.add_argument("--recovery-address", type=lambda value: int(value, 0),
                              default=0x82000000)
    recovery_run.add_argument("--address", type=lambda value: int(value, 0),
                              default=0x80004000)
    recovery_run.add_argument("--entry", type=lambda value: int(value, 0))
    recovery_run.add_argument("--chunk", type=lambda value: int(value, 0), default=256)
    recovery_run.set_defaults(function=stub_load_recovery_run)
    read = commands.add_parser("read32")
    read.add_argument("address", type=lambda value: int(value, 0))
    read.set_defaults(function=read32)
    write = commands.add_parser("write32")
    write.add_argument("address", type=lambda value: int(value, 0))
    write.add_argument("value", type=lambda value: int(value, 0))
    write.set_defaults(function=write32)
    write16_parser = commands.add_parser("write16")
    write16_parser.add_argument("address", type=lambda value: int(value, 0))
    write16_parser.add_argument("value", type=lambda value: int(value, 0))
    write16_parser.set_defaults(function=write16)
    write8_parser = commands.add_parser("write8")
    write8_parser.add_argument("address", type=lambda value: int(value, 0))
    write8_parser.add_argument("value", type=lambda value: int(value, 0))
    write8_parser.set_defaults(function=write8)
    memory = commands.add_parser("read-memory")
    memory.add_argument("address", type=lambda value: int(value, 0))
    memory.add_argument("size", type=lambda value: int(value, 0))
    memory.add_argument("--output", type=Path)
    memory.set_defaults(function=read_memory)
    nand = commands.add_parser("dump-nand-pages", help="read raw NAND pages without program/erase")
    nand.add_argument("payload", type=Path)
    nand.add_argument("output", type=Path)
    nand.add_argument("--start-page", type=lambda value: int(value, 0), default=0)
    nand.add_argument("--count", type=lambda value: int(value, 0), default=1)
    nand.add_argument("--page-size", type=lambda value: int(value, 0), default=2048)
    nand.add_argument("--page-step", type=lambda value: int(value, 0), default=1)
    nand.add_argument("--pn", action="store_true", help="reset and enable PN per 256-byte unit")
    nand.add_argument("--pn-skip-first", action="store_true",
                      help="leave the first 256-byte unit undecoded")
    nand.set_defaults(function=dump_nand_pages)
    gpio = commands.add_parser("dump-gpio")
    gpio.set_defaults(function=dump_gpio)
    watch = commands.add_parser("watch-gpio")
    watch.add_argument("--seconds", type=float, default=10.0)
    watch.add_argument("--interval", type=float, default=0.002)
    watch.set_defaults(function=watch_gpio)
    lcd = commands.add_parser("dump-lcd")
    lcd.set_defaults(function=dump_lcd)
    ddr = commands.add_parser("dump-ddr", help="read and decode DDR controller registers")
    ddr.set_defaults(function=dump_ddr)
    return parser


def main() -> int:
    args = build_parser().parse_args()
    try:
        args.function(args)
    except (DeviceError, OSError, usb.core.USBError) as error:
        print(f"error: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
