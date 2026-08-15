#!/usr/bin/env python3
"""Conservative range analysis for FiiO X5 headphone fingerprint CSV files."""

import argparse
import csv
from collections import defaultdict
from pathlib import Path
from statistics import mean, pstdev

CHANNELS = ("gpio0", "gpio1", "gpio2")
REQUIRED_LABELS = ("EMPTY", "PAIR_1", "PAIR_2")


def load(paths):
    groups = defaultdict(lambda: defaultdict(list))
    boots = defaultdict(set)
    for path in paths:
        with path.open(newline="", encoding="utf-8") as stream:
            rows = list(csv.DictReader(stream))
        if not rows:
            raise RuntimeError(f"empty dataset: {path}")
        for row in rows:
            label = row["label"]
            if label not in REQUIRED_LABELS:
                raise RuntimeError(f"unsupported label {label!r} in {path}")
            if row["original"] != row["final"]:
                raise RuntimeError(f"unrestored PMIC row in {path}")
            for channel in CHANNELS:
                groups[label][channel].append(int(row[channel]))
            boots[label].add(path.name.split("-", 1)[0])
    return groups, boots


def interval(values):
    return min(values), max(values)


def gap(first, second):
    a0, a1 = interval(first)
    b0, b1 = interval(second)
    if a1 < b0:
        return b0 - a1
    if b1 < a0:
        return a0 - b1
    return 0


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("paths", nargs="+", type=Path)
    args = parser.parse_args()
    groups, boots = load(args.paths)

    for label in REQUIRED_LABELS:
        if label not in groups:
            raise RuntimeError(f"missing label: {label}")
        print(f"{label}: boots={','.join(sorted(boots[label]))}")
        for channel in CHANNELS:
            values = groups[label][channel]
            print(f"  {channel}: n={len(values)} range={min(values)}..{max(values)} "
                  f"mean={mean(values):.2f} sd={pstdev(values):.2f}")

    print("pair separation gaps:")
    pair_gaps = []
    for channel in CHANNELS:
        value = gap(groups["PAIR_1"][channel], groups["PAIR_2"][channel])
        pair_gaps.append(value)
        print(f"  {channel}: {value}")

    connected = {
        channel: groups["PAIR_1"][channel] + groups["PAIR_2"][channel]
        for channel in CHANNELS
    }
    print("empty/connected separation gaps:")
    presence_gaps = []
    for channel in CHANNELS:
        value = gap(groups["EMPTY"][channel], connected[channel])
        presence_gaps.append(value)
        print(f"  {channel}: {value}")

    if max(pair_gaps) == 0:
        print("PAIR VERDICT: UNKNOWN (PAIR_1 and PAIR_2 overlap on every channel)")
    else:
        print("PAIR VERDICT: candidate separation exists; held-out validation required")
    if max(presence_gaps) > 0:
        print("PRESENCE VERDICT: separable in this dataset")
    else:
        print("PRESENCE VERDICT: UNKNOWN")


if __name__ == "__main__":
    try:
        main()
    except (KeyError, OSError, RuntimeError, ValueError) as error:
        raise SystemExit(f"analyze-headphone-fingerprints: {error}") from None
