#!/usr/bin/env python3
"""Focused offline checks for the v145 read-only power-presence diagnostic."""

from __future__ import annotations

import re
import subprocess
import tempfile
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
HEADER = ROOT / (
    "firmware/target/mips/ingenic_jz47xx/fiio_x5/"
    "power-presence-fiio-x5.h"
)
POWER = ROOT / (
    "firmware/target/mips/ingenic_jz47xx/fiio_x5/power-fiio_x5.c"
)
DEBUG = ROOT / (
    "firmware/target/mips/ingenic_jz47xx/fiio_x5/debug-fiio_x5.c"
)
CONTROL = ROOT / "x5-research/x5-control.py"
USB = ROOT / "firmware/target/mips/ingenic_jz47xx/usb-jz4760.c"


def require(condition: bool, message: str) -> None:
    if not condition:
        raise AssertionError(message)


def compile_and_run_header_model() -> str:
    source = r'''
#include "power-presence-fiio-x5.h"
#include <assert.h>
#include <stdint.h>
#include <stdio.h>

int main(void)
{
    unsigned int counts[FIIOX5_POWER_PRESENCE_CLASS_COUNT] = {0};
    unsigned int allowed = 0;
    struct fiiox5_power_presence_record record;

    for (unsigned int raw = 0; raw < 256; ++raw)
    {
        enum fiiox5_power_presence_class c =
            fiiox5_power_presence_classify(0, (uint8_t)raw);
        assert(c < FIIOX5_POWER_PRESENCE_CLASS_COUNT);
        counts[c]++;
        if (fiiox5_power_presence_sample_allows_shutdown(0, (uint8_t)raw))
            allowed++;
        assert(fiiox5_power_presence_classify(-1, (uint8_t)raw) ==
               FIIOX5_POWER_PRESENCE_UNKNOWN);
        assert(!fiiox5_power_presence_sample_allows_shutdown(-1,
                                                             (uint8_t)raw));
    }

    assert(counts[FIIOX5_POWER_PRESENCE_UNKNOWN] == 62);
    assert(counts[FIIOX5_POWER_PRESENCE_ABSENT] == 2);
    assert(counts[FIIOX5_POWER_PRESENCE_PRESENT] == 192);
    assert(allowed == 2);
    assert(fiiox5_power_presence_classify(0, 0xfb) ==
           FIIOX5_POWER_PRESENCE_PRESENT);
    assert(fiiox5_power_presence_classify(0, 0x40) ==
           FIIOX5_POWER_PRESENCE_UNKNOWN);
    assert(fiiox5_power_presence_classify(0, 0x10) ==
           FIIOX5_POWER_PRESENCE_UNKNOWN);
    assert(fiiox5_power_presence_classify(0, 0x02) ==
           FIIOX5_POWER_PRESENCE_UNKNOWN);
    assert(fiiox5_power_presence_classify(0, 0x03) ==
           FIIOX5_POWER_PRESENCE_UNKNOWN);

    fiiox5_power_presence_init(&record);
    assert(record.magic == FIIOX5_POWER_PRESENCE_MAGIC);
    assert(record.version == FIIOX5_POWER_PRESENCE_VERSION);
    assert(record.total_calls == 0);
    assert((record.latest_meta & FIIOX5_POWER_META_CLASS_MASK) ==
           FIIOX5_POWER_PRESENCE_UNKNOWN);
    assert((record.latest_meta & FIIOX5_POWER_META_VALID) == 0);

    /* Connected raw variations remain one PRESENT segment. */
    fiiox5_power_presence_note(&record, 10, 0, 0xfb, 0x11);
    fiiox5_power_presence_note(&record, 11, 0, 0xf7, 0x11);
    assert(record.ring_count == 1);
    assert(record.transition_count == 0);
    assert(record.ring[0].samples == 2);
    assert(FIIOX5_POWER_META_RAW_AND(record.ring[0].meta) == 0xf3);
    assert(FIIOX5_POWER_META_RAW_OR(record.ring[0].meta) == 0xff);

    /* A successful 01/00 unplug interval is retained after reconnect. */
    fiiox5_power_presence_note(&record, 20, 0, 0x01, 0);
    fiiox5_power_presence_note(&record, 25, 0, 0x00, 0);
    assert(record.ring_count == 2);
    assert(record.transition_count == 1);
    fiiox5_power_presence_note(&record, 30, 0, 0xfb, 0x11);
    assert(record.last_absent_generation == 1);
    assert(record.last_absent.start_tick == 20);
    assert(record.last_absent.end_tick == 25);
    assert(record.last_absent.samples == 2);
    assert(FIIOX5_POWER_META_RAW_AND(record.last_absent.meta) == 0x00);
    assert(FIIOX5_POWER_META_RAW_OR(record.last_absent.meta) == 0x01);

    /* An I2C error starts a distinct invalid UNKNOWN segment and never reuses
     * the preceding successful raw value. */
    fiiox5_power_presence_note(&record, 40, -1, 0xfb, 0);
    assert(record.read_errors == 1);
    assert((record.latest_meta & FIIOX5_POWER_META_CLASS_MASK) ==
           FIIOX5_POWER_PRESENCE_UNKNOWN);
    assert((record.latest_meta & FIIOX5_POWER_META_VALID) == 0);
    assert(FIIOX5_POWER_META_LAST_RAW(record.latest_meta) == 0);

    /* Exercise bounded overwrite accounting while preserving completed
     * ABSENT episodes independently of the ring. */
    for (unsigned int i = 0; i < 12; ++i)
    {
        uint8_t raw = (i & 1) ? 0xfb : 0x01;
        fiiox5_power_presence_note(&record, 50 + i, 0, raw, 0);
    }
    fiiox5_power_presence_note(&record, 70, 0, 0xfb, 0x11);
    assert(record.ring_count == FIIOX5_POWER_PRESENCE_RING_SIZE);
    assert(record.dropped_segments > 0);
    assert(record.last_absent_generation > 1);
    assert(record.last_absent.samples == 1);
    assert(record.total_calls == record.ok_reads + record.read_errors);
    assert(record.total_calls ==
           record.class_counts[FIIOX5_POWER_PRESENCE_UNKNOWN] +
           record.class_counts[FIIOX5_POWER_PRESENCE_ABSENT] +
           record.class_counts[FIIOX5_POWER_PRESENCE_PRESENT]);

    printf("classifier unknown=%u absent=%u present=%u allowed=%u "
           "record_calls=%u transitions=%u dropped=%u last_absent=%u\n",
           counts[0], counts[1], counts[2], allowed, record.total_calls,
           record.transition_count, record.dropped_segments,
           record.last_absent_generation);
    return 0;
}
'''
    with tempfile.TemporaryDirectory(prefix="v145-power-") as tmp:
        tmp_path = Path(tmp)
        c_file = tmp_path / "test.c"
        binary = tmp_path / "test"
        c_file.write_text(source, encoding="utf-8")
        subprocess.run(
            [
                "cc",
                "-std=c99",
                "-Wall",
                "-Wextra",
                "-Werror",
                "-I",
                str(HEADER.parent),
                str(c_file),
                "-o",
                str(binary),
            ],
            check=True,
            cwd=ROOT,
        )
        result = subprocess.run(
            [str(binary)], check=True, text=True, capture_output=True, cwd=ROOT
        )
        return result.stdout.strip()


def test_reply_bounds() -> None:
    max_u = 0xFFFFFFFF
    summary = (
        f"PWRP1 total={max_u} ok={max_u} err={max_u} "
        f"u={max_u} a={max_u} p={max_u} trans={max_u} drop={max_u} "
        f"latest={max_u:08x}/-2147483648/1/ff/U/{max_u:08x} "
        f"run={max_u:08x}/{max_u:08x}/{max_u}/U/1/ff/ff "
        f"lastabs={max_u}/{max_u:08x}/{max_u:08x}/{max_u}/ff/ff "
        f"lastp={max_u:08x} lastu={max_u:08x} ring=8\r\n"
    )
    segments = f"PWRSEG1 count=8 total={max_u} drop={max_u}"
    for index in range(8):
        segments += (
            f" s{index}={max_u:08x},{max_u:08x},{max_u},U,1,ff,ff"
        )
    segments += "\r\n"
    require(len(summary) < 448,
            f"worst-case summary reply is {len(summary)} bytes")
    require(len(segments) < 448,
            f"worst-case segment reply is {len(segments)} bytes")


def test_source_contract() -> None:
    header = HEADER.read_text(encoding="utf-8")
    power = POWER.read_text(encoding="utf-8")
    debug = DEBUG.read_text(encoding="utf-8")
    control = CONTROL.read_text(encoding="utf-8")
    usb = USB.read_text(encoding="utf-8")

    require("FIIOX5_POWER_PRESENCE_PRESENT_MASK 0xa0u" in header,
            "physical ACIN/VBUS presence mask drifted")
    require("raw == 0x00 || raw == 0x01" in header,
            "ABSENT whitelist drifted")
    require("read_result != 0" in header,
            "read failures are not classified first")
    require("FIIOX5_POWER_PRESENCE_RING_SIZE   8u" in header,
            "bounded retained ring size drifted")

    app_match = re.search(
        r"#ifndef BOOTLOADER\nunsigned int power_input_status\(void\)\n"
        r"\{(?P<body>.*?)\n\}\n#else",
        power,
        re.S,
    )
    require(app_match is not None, "instrumented application power path missing")
    app_body = app_match.group("body")
    require(app_body.count("axp192_read(") == 1,
            "v145 must reuse exactly one existing REG00 read")
    require("fiiox5_power_presence_record_sample(result, 0, input);" in app_body,
            "I2C failure is not retained as invalid UNKNOWN")
    require("fiiox5_power_presence_record_sample(result, status, input);" in app_body,
            "successful REG00 result is not retained")

    boot_match = re.search(
        r"#else\nunsigned int power_input_status\(void\)\n"
        r"\{(?P<body>.*?)\n\}\n#endif\n\nbool charging_state",
        power,
        re.S,
    )
    require(boot_match is not None, "unchanged bootloader power path missing")
    boot_body = boot_match.group("body")
    require("fiiox5_power_presence" not in boot_body,
            "diagnostic leaked into bootloader power path")
    require(boot_body.count("axp192_read(") == 1,
            "bootloader baseline read count changed")

    get_match = re.search(
        r"void fiiox5_power_presence_get\(.*?\n\{(?P<body>.*?)\n\}\n#endif",
        power,
        re.S,
    )
    require(get_match is not None, "retained GET function missing")
    require("axp192_" not in get_match.group("body"),
            "GET path performs a fresh PMIC transaction")
    require("disable_irq_save" in get_match.group("body") and
            "restore_irq" in get_match.group("body"),
            "retained snapshot is not copied coherently")

    for command in ("pwrpresence", "pwrsegments"):
        require(f'!strcmp(command, "{command}")' in debug,
                f"firmware command {command} missing")
        require(f'"{command}"' in control,
                f"host text command {command} missing")
    for command in ("pwrpresence", "pwrsegments"):
        block = re.search(
            rf'!strcmp\(command, "{command}"\)\).*?\n    \}}', debug, re.S
        )
        require(block is not None, f"cannot locate {command} handler")
        require("fiiox5_power_presence_get" in block.group(0),
                f"{command} does not use retained state")
        require("fiiox5_power_debug_state" not in block.group(0),
                f"{command} performs fresh power debug reads")

    require("return USB_INSERTED;" in usb,
            "v145 must not change the inherited USB detector")
    require("power-presence-fiio-x5" not in usb,
            "v145 classifier leaked into usb_detect")


def main() -> None:
    model = compile_and_run_header_model()
    test_reply_bounds()
    test_source_contract()
    print(model)
    print("V145_POWER_PRESENCE_OK")
    print("v145 power-presence focused tests: PASS")


if __name__ == "__main__":
    main()
