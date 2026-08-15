#!/usr/bin/env python3
"""Decode retained v1 PLL172, v2 MCLK172, or BCLK172 breadcrumbs."""

import argparse
import struct
from pathlib import Path

COMMON_FIELDS = (
    "magic version sequence state phase phase_inv token error start_tick end_tick "
    "usb_reset_generation before_thread before_cp0_status before_cpccr before_cppcr1 "
    "before_i2scdr before_i2scr before_aic_fr before_aic_cr before_aic_i2sdiv "
    "before_aic_sr before_aic_i2ssr before_dma_dccsr before_dma_dsar "
    "before_dma_dtar before_dma_dtcr before_dma_drsr before_dma_dcmd "
    "before_dma_dmacr before_dma_ipr before_dma_cke before_dma_irq_mask "
    "before_gpio_state target_cppcr1 target_polls target_ticks target_qualification"
).split()
V1_FIELDS = (COMMON_FIELDS + (
    "rollback_cppcr1 rollback_polls rollback_ticks rollback_qualification "
    "after_usb_reset_generation after_cpccr after_cppcr1 after_i2scdr "
    "after_i2scr after_aic_fr after_aic_cr after_aic_i2sdiv after_aic_sr "
    "after_aic_i2ssr after_dma_dccsr after_dma_dsar after_dma_dtar "
    "after_dma_dtcr after_dma_drsr after_dma_dcmd after_dma_dmacr "
    "after_dma_ipr after_dma_cke after_dma_irq_mask after_gpio_state checksum"
).split())
V2_FIELDS = (COMMON_FIELDS + (
    "mclk_qualification rollback_cppcr1 rollback_polls rollback_ticks "
    "rollback_qualification after_usb_reset_generation after_cpccr after_cppcr1 "
    "after_i2scdr after_i2scr after_aic_fr after_aic_cr after_aic_i2sdiv "
    "after_aic_sr after_aic_i2ssr after_dma_dccsr after_dma_dsar after_dma_dtar "
    "after_dma_dtcr after_dma_drsr after_dma_dcmd after_dma_dmacr "
    "after_dma_ipr after_dma_cke after_dma_irq_mask after_gpio_state checksum"
).split())
BCLK_FIELDS = (COMMON_FIELDS + (
    "bclk_qualification rollback_cppcr1 rollback_polls bclk_restore_i2sdiv "
    "rollback_qualification after_usb_reset_generation after_cpccr after_cppcr1 "
    "after_i2scdr after_i2scr after_aic_fr after_aic_cr after_aic_i2sdiv "
    "after_aic_sr after_aic_i2ssr after_dma_dccsr after_dma_dsar after_dma_dtar "
    "after_dma_dtcr after_dma_drsr after_dma_dcmd after_dma_dmacr "
    "after_dma_ipr after_dma_cke after_dma_irq_mask after_gpio_state checksum"
).split())
# BCLK v1 reuses the v2 64-word physical layout: target_ticks is the immediate
# target-divider readback, mclk_qualification is packed target/restore divider
# qualification, and rollback_ticks is the immediate restored-divider readback.
BCLK_FIELDS[BCLK_FIELDS.index("target_ticks")] = "bclk_target_i2sdiv"
OSS24172_FIELDS = (COMMON_FIELDS + (
    "bclk_qualification oss24_target_aic_cr oss24_qualification "
    "oss24_restore_aic_cr rollback_cppcr1 rollback_polls "
    "bclk_restore_i2sdiv rollback_qualification after_usb_reset_generation "
    "after_cpccr after_cppcr1 after_i2scdr after_i2scr after_aic_fr "
    "after_aic_cr after_aic_i2sdiv after_aic_sr after_aic_i2ssr "
    "after_dma_dccsr after_dma_dsar after_dma_dtar after_dma_dtcr "
    "after_dma_drsr after_dma_dcmd after_dma_dmacr after_dma_ipr "
    "after_dma_cke after_dma_irq_mask after_gpio_state reserved checksum"
).split())
OSS24172_FIELDS[OSS24172_FIELDS.index("target_ticks")] = "bclk_target_i2sdiv"
BCLKON241_FIELDS = (COMMON_FIELDS[:33] + ["before_i2s_pin_state"] +
    COMMON_FIELDS[33:] + (
    "bclk_qualification oss24_target_aic_cr oss24_qualification "
    "bclk_on_i2scr bclk_on_aic_cr bclk_on_aic_sr bclk_on_aic_i2ssr "
    "bclk_on_qualification bclk_stop_i2scr bclk_stop_aic_cr "
    "bclk_stop_aic_sr bclk_stop_aic_i2ssr bclk_stop_qualification "
    "oss24_restore_aic_cr rollback_cppcr1 rollback_polls "
    "bclk_restore_i2sdiv rollback_qualification after_usb_reset_generation "
    "after_cpccr after_cppcr1 after_i2scdr after_i2scr after_aic_fr "
    "after_aic_cr after_aic_i2sdiv after_aic_sr after_aic_i2ssr "
    "after_dma_dccsr after_dma_dsar after_dma_dtar after_dma_dtcr "
    "after_dma_drsr after_dma_dcmd after_dma_dmacr after_dma_ipr "
    "after_dma_cke after_dma_irq_mask after_gpio_state after_i2s_pin_state "
    "reserved checksum"
).split())
BCLKON241_FIELDS[BCLKON241_FIELDS.index("target_ticks")] = "bclk_target_i2sdiv"

STATE = {
    0: "IDLE", 1: "ARMED", 2: "QUEUED", 3: "RUNNING", 4: "PASS",
    5: "PASS_AMBIGUOUS", 6: "TARGET_TIMEOUT", 7: "ROLLBACK_TIMEOUT",
    8: "REFUSED", 9: "LIFECYCLE_FAILED",
}
V1_PHASE = {
    0: "EMPTY", 1: "CAPTURED", 2: "QUIESCED", 3: "BEFORE_TARGET",
    4: "AFTER_TARGET", 5: "TARGET_LOCKED", 6: "TARGET_TIMEOUT",
    7: "BEFORE_ROLLBACK", 8: "AFTER_ROLLBACK", 9: "ROLLBACK_LOCKED",
    10: "ROLLBACK_TIMEOUT", 11: "RESTORED", 12: "TERMINAL",
}
V2_PHASE = {
    0: "EMPTY", 1: "CAPTURED", 2: "QUIESCED", 3: "BEFORE_TARGET",
    4: "AFTER_TARGET", 5: "TARGET_LOCKED", 6: "TARGET_TIMEOUT",
    7: "BEFORE_MCLK", 8: "AFTER_MCLK", 9: "MCLK_QUALIFIED",
    10: "MCLK_FAILED", 11: "BEFORE_MCLK_DETACH",
    12: "AFTER_MCLK_DETACH", 13: "BEFORE_ROLLBACK",
    14: "AFTER_ROLLBACK", 15: "ROLLBACK_LOCKED",
    16: "ROLLBACK_TIMEOUT", 17: "RESTORED", 18: "TERMINAL",
}
OSS24172_PHASE = {
    0: "EMPTY", 1: "CAPTURED", 2: "QUIESCED", 3: "BEFORE_TARGET",
    4: "AFTER_TARGET", 5: "TARGET_LOCKED", 6: "TARGET_TIMEOUT",
    7: "BEFORE_MCLK", 8: "AFTER_MCLK", 9: "MCLK_QUALIFIED",
    10: "MCLK_FAILED", 11: "BEFORE_BCLK_DIV", 12: "AFTER_BCLK_DIV",
    13: "BCLK_DIV_QUALIFIED", 14: "BCLK_DIV_FAILED",
    15: "BEFORE_OSS24", 16: "AFTER_OSS24", 17: "OSS24_QUALIFIED",
    18: "OSS24_FAILED", 19: "BEFORE_OSS24_RESTORE",
    20: "AFTER_OSS24_RESTORE", 21: "OSS24_RESTORE_QUALIFIED",
    22: "OSS24_RESTORE_FAILED", 23: "BEFORE_BCLK_RESTORE",
    24: "AFTER_BCLK_RESTORE", 25: "BCLK_RESTORE_QUALIFIED",
    26: "BCLK_RESTORE_FAILED", 27: "BEFORE_MCLK_DETACH",
    28: "AFTER_MCLK_DETACH", 29: "BEFORE_ROLLBACK",
    30: "AFTER_ROLLBACK", 31: "ROLLBACK_LOCKED",
    32: "ROLLBACK_TIMEOUT", 33: "RESTORED", 34: "TERMINAL",
}
BCLKON241_PHASE = {
    0: "EMPTY", 1: "CAPTURED", 2: "QUIESCED", 3: "BEFORE_TARGET",
    4: "AFTER_TARGET", 5: "TARGET_LOCKED", 6: "TARGET_TIMEOUT",
    7: "BEFORE_MCLK", 8: "AFTER_MCLK", 9: "MCLK_QUALIFIED",
    10: "MCLK_FAILED", 11: "BEFORE_BCLK_DIV", 12: "AFTER_BCLK_DIV",
    13: "BCLK_DIV_QUALIFIED", 14: "BCLK_DIV_FAILED", 15: "BEFORE_OSS24",
    16: "AFTER_OSS24", 17: "OSS24_QUALIFIED", 18: "OSS24_FAILED",
    19: "BEFORE_BCLK_ON", 20: "AFTER_BCLK_ON",
    21: "BCLK_ON_QUALIFIED", 22: "BCLK_ON_FAILED",
    23: "BEFORE_BCLK_STOP", 24: "AFTER_BCLK_STOP",
    25: "BCLK_STOP_QUALIFIED", 26: "BCLK_STOP_FAILED",
    27: "BEFORE_OSS24_RESTORE", 28: "AFTER_OSS24_RESTORE",
    29: "OSS24_RESTORE_QUALIFIED", 30: "OSS24_RESTORE_FAILED",
    31: "BEFORE_BCLK_RESTORE", 32: "AFTER_BCLK_RESTORE",
    33: "BCLK_RESTORE_QUALIFIED", 34: "BCLK_RESTORE_FAILED",
    35: "BEFORE_MCLK_DETACH", 36: "AFTER_MCLK_DETACH",
    37: "BEFORE_ROLLBACK", 38: "AFTER_ROLLBACK",
    39: "ROLLBACK_LOCKED", 40: "ROLLBACK_TIMEOUT", 41: "RESTORED",
    42: "TERMINAL",
}
BCLK_PHASE = {
    0: "EMPTY", 1: "CAPTURED", 2: "QUIESCED", 3: "BEFORE_TARGET",
    4: "AFTER_TARGET", 5: "TARGET_LOCKED", 6: "TARGET_TIMEOUT",
    7: "BEFORE_MCLK", 8: "AFTER_MCLK", 9: "MCLK_QUALIFIED",
    10: "MCLK_FAILED", 11: "BEFORE_BCLK_DIV", 12: "AFTER_BCLK_DIV",
    13: "BCLK_DIV_QUALIFIED", 14: "BCLK_DIV_FAILED",
    15: "BEFORE_BCLK_RESTORE", 16: "AFTER_BCLK_RESTORE",
    17: "BCLK_RESTORE_QUALIFIED", 18: "BCLK_RESTORE_FAILED",
    19: "BEFORE_MCLK_DETACH", 20: "AFTER_MCLK_DETACH",
    21: "BEFORE_ROLLBACK", 22: "AFTER_ROLLBACK",
    23: "ROLLBACK_LOCKED", 24: "ROLLBACK_TIMEOUT", 25: "RESTORED",
    26: "TERMINAL",
}


def fnv(words):
    value = 0x811C9DC5
    for word in words:
        value = ((value ^ word) * 0x01000193) & 0xFFFFFFFF
    return value


def format_record(raw):
    if len(raw) < 8:
        raise ValueError("short record header")
    magic, version = struct.unpack_from("<II", raw)
    if (magic, version) == (0x50313732, 1):
        fields, phases, exact = V1_FIELDS, V1_PHASE, False
    elif (magic, version) == (0x4D313734, 2):
        fields, phases, exact = V2_FIELDS, V2_PHASE, True
    elif (magic, version) == (0x42313732, 1):
        fields, phases, exact = BCLK_FIELDS, BCLK_PHASE, True
    elif (magic, version) == (0x4F323431, 1):
        fields, phases, exact = OSS24172_FIELDS, OSS24172_PHASE, True
    elif (magic, version) == (0x42323431, 1):
        fields, phases, exact = BCLKON241_FIELDS, BCLKON241_PHASE, True
    else:
        raise ValueError(f"unsupported record magic/version {magic:08x}/{version}")
    needed = len(fields) * 4
    if (len(raw) != needed if exact else len(raw) < needed):
        relation = "exactly" if exact else "at least"
        raise ValueError(f"record size {len(raw)} bytes, need {relation} {needed}")
    words = struct.unpack_from("<" + "I" * len(fields), raw)
    data = dict(zip(fields, words))
    return fields, phases, data, words


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("record", type=Path)
    args = parser.parse_args()
    try:
        fields, phases, data, words = format_record(args.record.read_bytes())
    except (OSError, ValueError) as exc:
        raise SystemExit(str(exc))
    print(f"magic={data['magic']:08x} version={data['version']} "
          f"sequence={data['sequence']}")
    print(f"state={data['state']}:{STATE.get(data['state'], 'UNKNOWN')} "
          f"phase={data['phase']}:{phases.get(data['phase'], 'UNKNOWN')} "
          f"token={data['token']:08x} error={data['error']:08x}")
    for prefix in ("before", "target", "mclk", "bclk", "oss24", "rollback", "after"):
        values = [f"{name}={data[name]:08x}" for name in fields
                  if name.startswith(prefix + "_")]
        if values:
            print(" ".join(values))
    phase_ok = data["phase_inv"] == ((~data["phase"]) & 0xFFFFFFFF)
    checksum = fnv(words[:-1])
    print(f"phase_inverse={'OK' if phase_ok else 'BAD'} "
          f"checksum={data['checksum']:08x} calculated={checksum:08x} "
          f"{'OK' if checksum == data['checksum'] else 'BAD'}")
    return 0 if phase_ok and checksum == data["checksum"] else 3


if __name__ == "__main__":
    raise SystemExit(main())
