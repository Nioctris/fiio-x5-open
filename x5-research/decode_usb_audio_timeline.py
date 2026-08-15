#!/usr/bin/env python3
"""Decode the FiiO X5 USB-audio state timeline captured by diagnostic builds."""

from __future__ import annotations

import argparse
import struct
from pathlib import Path


MAGIC = 0x32554258  # "XBU2"
HEADER_WORDS = 8
RECORD_WORDS = 40

FIELDS = (
    "active",
    "playing",
    "interface",
    "alternate",
    "frequency",
    "out_ep",
    "feedback_ep",
    "prebuffer",
    "frames_dropped",
    "underflow",
    "overflow",
    "samples_per_frame",
    "samples_rx_per_frame",
    "aic_cr",
    "aic_sr",
    "aic_i2ssr",
    "dma_dccsr",
    "dma_dsar",
    "dma_dtcr",
    "gpio_pb",
    "gpio_pf",
    "gpio_pc",
    "pmu_reg12",
    "pmu_read_result",
    "tick",
    "out_rearms",
    "out_handlers",
    "out_irqs",
    "out_completions",
    "out_last_size",
    "out_type",
    "out_busy",
    "out_length",
    "out_received",
    "out_csr",
    "out_count",
    "out_max_packet",
    "out_irq_enable",
    "out_irq_pending",
    "usb_power",
)


def changed_state(record: dict[str, int]) -> tuple[int, ...]:
    """Return fields useful for suppressing identical adjacent records."""
    return tuple(record[name] for name in FIELDS[:-1])


def print_record(index: int, elapsed: float, record: dict[str, int]) -> None:
    print(
        f"{index:02d} {elapsed:6.2f}s "
        f"active={record['active']} alt={record['alternate']} "
        f"playing={record['playing']} freq={record['frequency']} "
        f"pre={record['prebuffer']:2d} drop={record['frames_dropped']} "
        f"under={record['underflow']} over={record['overflow']} "
        f"rx/frame={record['samples_rx_per_frame'] / 65536:.3f} "
        f"fb/frame={record['samples_per_frame'] / 65536:.3f} "
        f"dma=({record['dma_dccsr']:#010x},dtcr={record['dma_dtcr']}) "
        f"aic=({record['aic_cr']:#010x},{record['aic_sr']:#010x}) "
        f"pmu12={record['pmu_reg12']:#04x}/{record['pmu_read_result']} "
        f"usb=(arm={record['out_rearms']},handler={record['out_handlers']},"
        f"irq={record['out_irqs']},done={record['out_completions']},"
        f"last={record['out_last_size']},type/fifo={record['out_type']:#010x},"
        f"busy={record['out_busy']},"
        f"len={record['out_length']},rx={record['out_received']},"
        f"csr={record['out_csr']:#06x},count={record['out_count']},"
        f"req/reg-maxp={record['out_max_packet']:#010x},"
        f"ien={record['out_irq_enable']:#06x},"
        f"ipend={record['out_irq_pending']:#06x},power={record['usb_power']:#04x})"
    )


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("trace", type=Path, help="binary dump starting at 0xa3f00800")
    parser.add_argument(
        "--all", action="store_true", help="print every sample instead of transitions only"
    )
    args = parser.parse_args()

    data = args.trace.read_bytes()
    if len(data) < HEADER_WORDS * 4:
        raise ValueError("trace is shorter than its header")

    header = struct.unpack_from(f"<{HEADER_WORDS}I", data)
    magic, version, count, hz = header[:4]
    if magic != MAGIC:
        raise ValueError(f"bad trace magic {magic:#010x}, expected {MAGIC:#010x}")
    if version != 2:
        raise ValueError(f"unsupported trace version {version}")
    if hz == 0:
        raise ValueError("trace has an invalid zero tick frequency")

    required = (HEADER_WORDS + count * RECORD_WORDS) * 4
    if required > len(data):
        raise ValueError(f"trace declares {count} records but only {len(data)} bytes exist")

    print(f"version={version} records={count} tick_hz={hz}")
    first_tick = None
    previous = None
    for index in range(count):
        offset = (HEADER_WORDS + index * RECORD_WORDS) * 4
        values = struct.unpack_from(f"<{RECORD_WORDS}I", data, offset)
        record = dict(zip(FIELDS, values))
        if first_tick is None:
            first_tick = record["tick"]
        elapsed = (record["tick"] - first_tick) / hz
        state = changed_state(record)
        if args.all or state != previous or index == count - 1:
            print_record(index, elapsed, record)
        previous = state
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
