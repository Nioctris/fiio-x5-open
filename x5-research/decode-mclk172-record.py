#!/usr/bin/env python3
"""Decode and verify the retained v134 MCLK172 256-byte breadcrumb."""

import argparse
import struct
from pathlib import Path

FIELDS = (
    "magic version sequence state phase phase_inv token error start_tick end_tick "
    "usb_reset_generation before_thread before_cp0_status before_cpccr before_cppcr1 "
    "before_i2scdr before_i2scr before_aic_fr before_aic_cr before_aic_i2sdiv "
    "before_aic_sr before_aic_i2ssr before_dma_dccsr before_dma_dsar "
    "before_dma_dtar before_dma_dtcr before_dma_drsr before_dma_dcmd "
    "before_dma_dmacr before_dma_ipr before_dma_cke before_dma_irq_mask "
    "before_gpio_state target_cppcr1 target_polls target_ticks "
    "target_qualification mclk_qualification rollback_cppcr1 rollback_polls "
    "rollback_ticks rollback_qualification after_usb_reset_generation after_cpccr "
    "after_cppcr1 after_i2scdr after_i2scr after_aic_fr after_aic_cr "
    "after_aic_i2sdiv after_aic_sr after_aic_i2ssr after_dma_dccsr "
    "after_dma_dsar after_dma_dtar after_dma_dtcr after_dma_drsr after_dma_dcmd "
    "after_dma_dmacr after_dma_ipr after_dma_cke after_dma_irq_mask "
    "after_gpio_state checksum"
).split()

STATE = {
    0: "IDLE", 1: "ARMED", 2: "QUEUED", 3: "RUNNING", 4: "PASS",
    5: "PASS_AMBIGUOUS", 6: "TARGET_TIMEOUT", 7: "ROLLBACK_TIMEOUT",
    8: "REFUSED", 9: "LIFECYCLE_FAILED",
}

PHASE = {
    0: "EMPTY", 1: "CAPTURED", 2: "QUIESCED", 3: "BEFORE_TARGET",
    4: "AFTER_TARGET", 5: "TARGET_LOCKED", 6: "TARGET_TIMEOUT",
    7: "BEFORE_MCLK", 8: "AFTER_MCLK", 9: "MCLK_QUALIFIED",
    10: "MCLK_FAILED", 11: "BEFORE_MCLK_DETACH",
    12: "AFTER_MCLK_DETACH", 13: "BEFORE_ROLLBACK",
    14: "AFTER_ROLLBACK", 15: "ROLLBACK_LOCKED",
    16: "ROLLBACK_TIMEOUT", 17: "RESTORED", 18: "TERMINAL",
}


def fnv(words):
    value = 0x811C9DC5
    for word in words:
        value = ((value ^ word) * 0x01000193) & 0xFFFFFFFF
    return value


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("record", type=Path)
    args = parser.parse_args()
    raw = args.record.read_bytes()
    need = len(FIELDS) * 4
    if len(raw) != need:
        raise SystemExit(f"record size: {len(raw)} bytes, need exactly {need}")
    words = struct.unpack("<" + "I" * len(FIELDS), raw)
    data = dict(zip(FIELDS, words))
    print(f"magic={data['magic']:08x} version={data['version']} "
          f"sequence={data['sequence']}")
    print(f"state={data['state']}:{STATE.get(data['state'], 'UNKNOWN')} "
          f"phase={data['phase']}:{PHASE.get(data['phase'], 'UNKNOWN')} "
          f"token={data['token']:08x} error={data['error']:08x}")
    for prefix in ("before", "target", "mclk", "rollback", "after"):
        values = [f"{name}={data[name]:08x}" for name in FIELDS
                  if name.startswith(prefix + "_")]
        print(" ".join(values))
    phase_ok = data["phase_inv"] == ((~data["phase"]) & 0xFFFFFFFF)
    checksum = fnv(words[:-1])
    print(f"phase_inverse={'OK' if phase_ok else 'BAD'} "
          f"checksum={data['checksum']:08x} calculated={checksum:08x} "
          f"{'OK' if checksum == data['checksum'] else 'BAD'}")
    if data["magic"] != 0x4D313734 or data["version"] != 2:
        return 2
    return 0 if phase_ok and checksum == data["checksum"] else 3


if __name__ == "__main__":
    raise SystemExit(main())
