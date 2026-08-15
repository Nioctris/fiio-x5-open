#!/usr/bin/env python3
"""Validate the compiled v121 UAC2 descriptor objects without running hardware."""

import argparse
import shutil
import struct
import subprocess
import tempfile
from pathlib import Path


def run(*args: str) -> str:
    return subprocess.check_output(args, text=True)


def symbols(nm: str, obj: Path) -> dict[str, tuple[int, int, str]]:
    result: dict[str, tuple[int, int, str]] = {}
    for line in run(nm, "-a", "-S", str(obj)).splitlines():
        fields = line.split()
        if len(fields) >= 4:
            try:
                address = int(fields[0], 16)
                size = int(fields[1], 16)
            except ValueError:
                continue
            result[fields[3]] = (address, size, fields[2])
    return result


def dump_section(objcopy: str, obj: Path, section: str) -> bytes:
    with tempfile.TemporaryDirectory() as directory:
        copied_object = Path(directory) / obj.name
        output = Path(directory) / section.lstrip(".")
        shutil.copy2(obj, copied_object)
        subprocess.check_call(
            [objcopy, f"--dump-section", f"{section}={output}",
             str(copied_object)]
        )
        return output.read_bytes()


def descriptor_bytes(data: bytes, table: dict[str, tuple[int, int, str]],
                     name: str) -> bytes:
    address, size, _ = table[name]
    return data[address:address + size]


def require(condition: bool, message: str) -> None:
    if not condition:
        raise RuntimeError(message)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--build-dir", type=Path, required=True)
    parser.add_argument("--source", type=Path, default=Path("."))
    parser.add_argument("--tool-prefix", default="mipsel-elf-")
    args = parser.parse_args()

    build = args.build_dir.resolve()
    source = args.source.resolve()
    config_text = (source / "firmware/export/config/fiiox5.h").read_text()
    microframes = "#define FIIO_X5_USB_AUDIO_HS_MICROFRAMES" in config_text
    direct24 = "#define FIIO_X5_USB_AUDIO_DIRECT_24" in config_text
    audio_obj = build / "firmware/usbstack/usb_audio.o"
    hid_obj = build / "firmware/usbstack/usb_hid.o"
    elf = build / "rockbox.elf"
    for path in (audio_obj, hid_obj, elf):
        require(path.is_file(), f"missing compiled artifact: {path}")

    newest_audio_source = max(
        (source / path).stat().st_mtime
        for path in (
            "firmware/usbstack/usb_audio.c",
            "firmware/usbstack/usb_audio_def.h",
            "firmware/usbstack/usb_audio_microframe.h",
            "firmware/usbstack/usb_audio_s24.h",
            "firmware/export/config/fiiox5.h",
        )
    )
    newest_link_source = max(
        (source / path).stat().st_mtime
        for path in (
            "firmware/usbstack/usb_core.c",
            "firmware/usb.c",
            "firmware/target/mips/ingenic_jz47xx/usb-jz4760.c",
        )
    )
    require(audio_obj.stat().st_mtime >= newest_audio_source,
            "usb_audio.o is older than the reviewed UAC2 source")
    require(elf.stat().st_mtime >= max(audio_obj.stat().st_mtime,
                                       newest_link_source),
            "rockbox.elf is older than reviewed USB source or usb_audio.o")

    nm = args.tool_prefix + "nm"
    objcopy = args.tool_prefix + "objcopy"
    audio_symbols = symbols(nm, audio_obj)
    hid_symbols = symbols(nm, hid_obj)
    data = dump_section(objcopy, audio_obj, ".data")
    rodata = dump_section(objcopy, audio_obj, ".rodata")

    expected = {
        "ac2_iad": bytes((8, 0x0b, 0, 2, 1, 0, 0x20, 0)),
        "ac_interface": bytes((9, 4, 0, 0, 0, 1, 1, 0x20, 0)),
        "ac_header": bytes((9, 0x24, 1, 0x00, 0x02, 0x06, 0, 0, 0)),
        "ac_playback_clock": bytes((8, 0x24, 0x0a, 4, 3, 3, 0, 0)),
        "ac_playback_input": bytes((
            17, 0x24, 2, 1, 0x01, 0x01, 0, 4, 2,
            3, 0, 0, 0, 0, 0, 0, 0,
        )),
        "ac_playback_output": bytes((
            12, 0x24, 3, 3, 0x02, 0x03, 0, 1, 4, 0, 0, 0,
        )),
        "as_interface_alt_idle_playback": bytes((
            9, 4, 0, 0, 0, 1, 2, 0x20, 0,
        )),
        "as_interface_alt_playback": bytes((
            9, 4, 0, 1, 1, 1, 2, 0x20, 0,
        )),
        "as_playback_cs_interface": bytes((
            16, 0x24, 1, 1, 0, 1, 1, 0, 0, 0, 2, 3, 0, 0, 0, 0,
        )),
        "as_playback_format_type_i": bytes((
            (6, 0x24, 2, 1, 3, 24) if direct24 else
            (6, 0x24, 2, 1, 2, 16)
        )),
        "as_iso_audio_out_ep": bytes((7, 5, 0, 0x09, 0, 0, 0)),
        "as_iso_ctrldata_samfreq": bytes((8, 0x25, 1, 0, 0, 0, 0, 0)),
    }
    order = tuple(expected)
    require("ac_playback_feature" not in audio_symbols,
            "compiled UAC2 object unexpectedly contains a Feature Unit")
    if microframes:
        expected_group_size = 1200 if direct24 else 416
        require(audio_symbols.get("hs_group_buffer", (0, 0, ""))[1] ==
                expected_group_size,
                "compiled microframe coalescer has the wrong 8-packet capacity")
    for name, value in expected.items():
        require(name in audio_symbols, f"compiled descriptor symbol missing: {name}")
        actual = descriptor_bytes(data, audio_symbols, name)
        require(actual == value,
                f"compiled descriptor {name} mismatch: {actual.hex()} != {value.hex()}")

    list_address, list_size, _ = audio_symbols["usb_descriptors_list"]
    require(list_size == 4 * len(order), "compiled UAC2 descriptor list size mismatch")
    pointer_addends = struct.unpack_from("<" + "I" * len(order), rodata,
                                         list_address)
    expected_addends = tuple(audio_symbols[name][0] for name in order)
    require(pointer_addends == expected_addends,
            "compiled UAC2 descriptor list order mismatch")

    require(hid_symbols.get("interface_descriptor", (0, 0, ""))[1] == 9 and
            hid_symbols.get("hid_descriptor", (0, 0, ""))[1] == 9 and
            hid_symbols.get("endpoint_descriptor", (0, 0, ""))[1] == 7,
            "compiled HID function is not the expected 25-byte interface")

    fixtures = (((True, 150, 1), (False, 294, 1)) if direct24 else
                ((True, 52, 1), (False, 388, 1))) if microframes else \
               ((True, 388, 4), (False, 388, 1))
    for high_speed, packet_size, interval in fixtures:
        runtime = {name: bytearray(value) for name, value in expected.items()}
        runtime["ac2_iad"][2] = 1
        runtime["ac_interface"][2] = 1
        runtime["ac_header"][6:8] = struct.pack("<H", 46)
        runtime["as_interface_alt_idle_playback"][2] = 2
        runtime["as_interface_alt_playback"][2] = 2
        runtime["as_iso_audio_out_ep"][2] = 1
        runtime["as_iso_audio_out_ep"][4:6] = struct.pack("<H", packet_size)
        runtime["as_iso_audio_out_ep"][6] = interval
        blob = b"".join(runtime[name] for name in order)
        require(len(blob) == 118, "runtime UAC2 Audio function is not 118 bytes")
        offset = 0
        lengths = []
        while offset < len(blob):
            length = blob[offset]
            require(length >= 2 and offset + length <= len(blob),
                    "runtime UAC2 descriptor walk is malformed")
            lengths.append(length)
            offset += length
        require(offset == len(blob) and lengths == [8, 9, 9, 8, 17, 12,
                                                     9, 9, 16, 6, 7, 8],
                "runtime UAC2 descriptor lengths/order mismatch")
        require(9 + 25 + len(blob) == 152,
                "composite HID+UAC2 configuration total is not 152 bytes")
        require(blob[2] == 1 and blob[23:25] == struct.pack("<H", 46),
                "runtime IAD/AC total patch mismatch")
        if microframes:
            expected_packet = ((150 if high_speed else 294) if direct24 else
                               (52 if high_speed else 388))
            require(interval == 1 and packet_size == expected_packet,
                    "microframe speed/MPS fixture mismatch")
        else:
            require((interval, packet_size) == ((4, 388) if high_speed else
                                                (1, 388)),
                    "v121 speed/interval fixture mismatch")

    print("UAC2_COMPILED_DESCRIPTOR_TESTS_OK")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (OSError, RuntimeError, subprocess.CalledProcessError) as exc:
        print(f"FAIL: {exc}")
        raise SystemExit(1)
