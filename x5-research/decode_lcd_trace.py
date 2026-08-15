#!/usr/bin/env python3
"""Decode bounded FiiO X5 LCD snapshots recovered through hwstub."""

from __future__ import annotations

import argparse
import struct
from pathlib import Path


MAGIC = 0x31444C58
RECORD_WORDS = 40
MAX_RECORDS = 10
LCD_BUS_MASK = 0x000C30FC


def bit(value: int, number: int) -> int:
    return (value >> number) & 1


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("trace", type=Path)
    args = parser.parse_args()

    raw = args.trace.read_bytes()
    if len(raw) < 8:
        raise RuntimeError("LCD trace is shorter than its header")
    magic, count = struct.unpack_from("<II", raw)
    if magic != MAGIC:
        raise RuntimeError(f"bad LCD trace magic 0x{magic:08x}")
    if count > MAX_RECORDS:
        raise RuntimeError(f"invalid LCD trace count {count}")

    print(f"magic=XLD1 count={count}")
    previous_pc = None
    for index in range(count):
        offset = 8 + index * RECORD_WORDS * 4
        values = struct.unpack_from(f"<{RECORD_WORDS}I", raw, offset)
        (step, result, ready, probe, cpccr, clkgr0, lpcdr,
         lcd_cfg, lcd_ctrl, lcd_state, slcd_cfg, slcd_ctrl, slcd_state,
         pc_pin, pc_dat, pc_fun, pc_sel, pc_dir, pc_trg,
         pe_pin, pe_dat, pe_fun, pe_sel, pe_dir, pe_trg,
         pf_pin, pf_dat, pf_fun, pf_sel, pf_dir, pf_trg,
         tcu_ter, tcu_tsr, tcsr_tcnt, tdhr_tdfr,
         bl_pwm_state, bl_pwm_period, bl_pin, bl_dat, bl_mux) = values
        changed = 0 if previous_pc is None else (previous_pc ^ pc_pin) & LCD_BUS_MASK
        previous_pc = pc_pin
        print(
            f"{index:02d} step={step:2d} result=0x{result:08x} ready={ready} "
            f"LCTRL=0x{lcd_ctrl:08x} SCTRL=0x{slcd_ctrl:02x} "
            f"SSTATE=0x{slcd_state:02x} probe=0x{probe:08x}"
        )
        print(
            f"   PC pin=0x{pc_pin:08x} changed-bus=0x{changed:08x} "
            f"fun=0x{pc_fun:08x} sel=0x{pc_sel:08x} "
            f"dir=0x{pc_dir:08x} trg=0x{pc_trg:08x}"
        )
        print(
            f"   PF0 pin={bit(pf_pin, 0)} dat={bit(pf_dat, 0)} "
            f"PE1 pin={bit(pe_pin, 1)} dat={bit(pe_dat, 1)} "
            f"mux=0x{bl_mux:x} TER=0x{tcu_ter:08x} "
            f"TCSR/TCNT=0x{tcsr_tcnt:08x} TDHR/TDFR=0x{tdhr_tdfr:08x}"
        )
        if index == count - 1:
            print(
                f"   clocks CPCCR=0x{cpccr:08x} CLKGR0=0x{clkgr0:08x} "
                f"LPCDR=0x{lpcdr:08x} LCD_CFG=0x{lcd_cfg:08x} "
                f"LCD_STATE=0x{lcd_state:08x} SLCD_CFG=0x{slcd_cfg:08x}"
            )
            print(
                f"   backlight saved pwm=0x{bl_pwm_state:08x}/0x{bl_pwm_period:08x} "
                f"static pin=0x{bl_pin:08x} dat=0x{bl_dat:08x}"
            )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
