#!/usr/bin/env python3
"""Control the bounded FiiO X5 Rockbox monitor over raw USB bulk."""

import argparse
import csv
import hashlib
import re
import struct
import time
import zlib
from pathlib import Path
from pathlib import PurePosixPath

import usb.core
import usb.util


VID = 0x0525
DEBUG_PID = 0xA4AA
DAC_PID = 0xA4A9
COMBO_PIDS = (0xA4AB, 0xA4AC, 0xA4AD, 0xA4AE, 0xA4AF)
INTERFACE = 1
EP_OUT = 0x01
EP_IN = 0x81
LCD_WIDTH = 400
LCD_HEIGHT = 360
FB_CHUNK_PIXELS = 80
USB_PACKET_SIZE = 32
SYNC_WINDOW = 512
HPFP_SAMPLES = 100
HPFP_INTERVAL_S = 0.1
HPFPA_CYCLES = 13
HPFPA_SAMPLES_PER_CYCLE = 8

TEXT_COMMANDS = {
    "ping",
    "lcd",
    "storage",
    "sector0",
    "sdstate",
    "sdpower",
    "sdtrace",
    "sdprobe",
    "power",
    "pwrpresence",
    "pwrsegments",
    "hpfp",
    "hpfpa",
    "hpfps",
    "clock",
    "audio",
    "pll172-selftest",
    "pll172-arm",
    "pll172-status",
    "mclk172-arm",
    "mclk172-status",
    "bclk172-arm",
    "bclk172-status",
    "oss24172-arm",
    "oss24172-status",
    "bclkon241-arm",
    "bclkon241-status",
    "fast-on",
    "fast-off",
    "fb-info",
    "help",
}
KEYS = {"up", "down", "select", "back", "shortcut", "prev", "next"}
PLL172_BASELINE_CPPCR1 = 0x480900C5
MCLK172_BASELINE_CPPCR1 = 0x480900C5
MCLK172_BASELINE_I2SCDR = 0xC000000E
MCLK172_BASELINE_I2SCR = 0x00000010
MCLK172_RECORD_MAGIC = 0x4D313734
MCLK172_RECORD_VERSION = 2
MCLK172_RECORD_WORDS = 64
MCLK172_TERMINAL_PHASE = 18
BCLK172_BASELINE_CPPCR1 = 0x480900C5
BCLK172_BASELINE_I2SCDR = 0xC000000E
BCLK172_BASELINE_I2SCR = 0x00000010
BCLK172_BASELINE_I2SDIV = 0x00000003
BCLK172_TARGET_I2SDIV = 0x00000001
BCLK172_RECORD_MAGIC = 0x42313732
BCLK172_RECORD_VERSION = 1
BCLK172_RECORD_WORDS = 64
BCLK172_TERMINAL_PHASE = 26
BCLK172_QUALIFICATION = 0x3F3F
OSS24172_BASELINE_CPPCR1 = 0x480900C5
OSS24172_BASELINE_I2SCDR = 0xC000000E
OSS24172_BASELINE_I2SCR = 0x00000010
OSS24172_BASELINE_I2SDIV = 0x00000003
OSS24172_BASELINE_AIC_CR = 0x010C4000
OSS24172_QUIESCED_AIC_CR = 0x010C0000
OSS24172_TARGET_AIC_CR = 0x01240000
OSS24172_RECORD_MAGIC = 0x4F323431
OSS24172_RECORD_VERSION = 1
OSS24172_RECORD_WORDS = 68
OSS24172_TERMINAL_PHASE = 34
OSS24172_BCLK_QUALIFICATION = 0x3F3F
OSS24172_QUALIFICATION = 0x3F3F3F3F

BCLKON241_BASELINE_CPPCR1 = 0x480900C5
BCLKON241_BASELINE_I2SCDR = 0xC000000E
BCLKON241_BASELINE_I2SCR = 0x00000010
BCLKON241_BASELINE_I2SDIV = 0x00000003
BCLKON241_BASELINE_AIC_CR = 0x010C4000
BCLKON241_TARGET_AIC_CR = 0x01240000
BCLKON241_QUIESCED_AIC_CR = 0x010C0000
BCLKON241_I2S_PIN_STATE = 0x000002CD
BCLKON241_RECORD_MAGIC = 0x42323431
BCLKON241_RECORD_VERSION = 1
BCLKON241_RECORD_WORDS = 80
BCLKON241_TERMINAL_PHASE = 42
BCLKON241_BCLK_QUALIFICATION = 0x3F3F
BCLKON241_OSS_QUALIFICATION = 0x3F3F3F3F
BCLKON241_STAGE_QUALIFICATION = 0x03FF03FF



def pll172_parse_preflight(response):
    match = re.fullmatch(
        r"PLL172 PREFLIGHT first=([0-9a-fA-F]{8}) "
        r"second=([0-9a-fA-F]{8}) exact=([01])",
        response.strip())
    if not match:
        raise RuntimeError(f"malformed PLL172 preflight: {response}")
    first, second = (int(match.group(i), 16) for i in (1, 2))
    exact = int(match.group(3))
    accepting = (first == PLL172_BASELINE_CPPCR1 and
                 second == PLL172_BASELINE_CPPCR1 and exact == 1)
    return first, second, accepting


def pll172_checksum(words):
    value = 0x811C9DC5
    for word in words:
        value = ((value ^ word) * 0x01000193) & 0xFFFFFFFF
    return value


def pll172_acceptance(words, live_generation):
    """Return the strict accepting verdict; failure records remain downloadable."""
    if len(words) != 63 or words[3] != 4 or words[7] != 0:
        return False, "terminal state is not clean PASS"
    if words[10] != words[41] or words[41] != live_generation:
        return False, "USB reset generation changed"
    if words[14] != PLL172_BASELINE_CPPCR1:
        return False, "initial PLL state is not the exact v130 baseline"
    if (words[33] & ~0x47) != (0x560E0080 & ~0x47):
        return False, "target PLL programming mismatch"
    if words[36] != 3 or words[40] != 3:
        return False, "target/rollback lock qualification incomplete"
    if (words[37] & ~0x47) != (words[14] & ~0x47):
        return False, "rollback PLL programming mismatch"
    if not (0 < words[34] <= 1_000_000 and
            0 < words[38] <= 1_000_000):
        return False, "lock poll count out of bounds"
    for before in range(13, 33):
        after = before + 29
        mask = 0xFFFFFFFF
        if before == 13:  # CPCCR.CE is a write strobe/status bit.
            mask &= ~(1 << 22)
        elif before == 14:  # PLL1S/LOCK/OFF/ON are volatile status.
            mask &= ~0x47
        if (words[before] & mask) != (words[after] & mask):
            return False, f"restoration invariant {before} mismatched"
    return True, "strict unloaded PLL172 PASS"


def read_pll172_record(monitor, output):
    status = monitor.text("pll172-status")
    match = re.fullmatch(
        r"PLL172 TERMINAL valid=1 magic=50313732 version=1 seq=(\d+) "
        r"state=(\d+) phase=(\d+) inv=([0-9a-fA-F]{8}) "
        r"err=([0-9a-fA-F]{8}) sum=([0-9a-fA-F]{8}) words=(\d+) "
        r"livegen=(\d+)", status)
    if match is None:
        raise RuntimeError(f"PLL172 terminal status is not attestable: {status}")
    sequence = int(match.group(1))
    state = int(match.group(2))
    phase = int(match.group(3))
    phase_inv = int(match.group(4), 16)
    status_error = int(match.group(5), 16)
    expected_sum = int(match.group(6), 16)
    count = int(match.group(7))
    live_generation = int(match.group(8))
    if state < 4 or phase != 12 or phase_inv != ((~phase) & 0xFFFFFFFF):
        raise RuntimeError(f"PLL172 terminal state/phase invalid: {status}")
    if count != 63:
        raise RuntimeError(f"PLL172 record word count is not exactly 63: {count}")

    words = []
    for offset in range(0, count, 8):
        chunk_count = min(8, count - offset)
        reply = monitor.text(f"pll172-rec {offset} {chunk_count}")
        parts = reply.split()
        if len(parts) != chunk_count + 2 or parts[0] != "PLL172REC" or \
           parts[1] != f"off={offset}":
            raise RuntimeError(f"malformed PLL172 record chunk: {reply}")
        try:
            words.extend(int(item, 16) for item in parts[2:])
        except ValueError as exc:
            raise RuntimeError(f"non-hex PLL172 record chunk: {reply}") from exc

    if words[0] != 0x50313732 or words[1] != 1 or \
       words[2] != sequence or words[3] != state or words[4] != phase or \
       words[5] != phase_inv or words[7] != status_error:
        raise RuntimeError("PLL172 record header disagrees with terminal status")
    final_status = monitor.text("pll172-status")
    if final_status != status:
        raise RuntimeError("PLL172 terminal status changed during record retrieval")
    calculated = pll172_checksum(words[:-1])
    if words[-1] != expected_sum or calculated != expected_sum:
        raise RuntimeError(
            f"PLL172 checksum mismatch stored={words[-1]:08x} "
            f"status={expected_sum:08x} calculated={calculated:08x}")
    payload = struct.pack("<" + "I" * len(words), *words)
    Path(output).write_bytes(payload)
    accepting, reason = pll172_acceptance(words, live_generation)
    status += f"\nPLL172 ACCEPTANCE accepting={int(accepting)} reason={reason}"
    return status, hashlib.sha256(payload).hexdigest(), len(payload)


def mclk172_parse_preflight(response):
    match = re.fullmatch(
        r"MCLK172 PREFLIGHT cppcr1=([0-9a-fA-F]{8})/([0-9a-fA-F]{8}) "
        r"i2scdr=([0-9a-fA-F]{8})/([0-9a-fA-F]{8}) "
        r"i2scr=([0-9a-fA-F]{8})/([0-9a-fA-F]{8}) exact=([01])",
        response.strip())
    if not match:
        raise RuntimeError(f"malformed MCLK172 preflight: {response}")
    values = tuple(int(match.group(index), 16) for index in range(1, 7))
    exact = int(match.group(7))
    accepting = (
        values[0] == values[1] == MCLK172_BASELINE_CPPCR1 and
        values[2] == values[3] == MCLK172_BASELINE_I2SCDR and
        values[4] == values[5] == MCLK172_BASELINE_I2SCR and
        exact == 1
    )
    return values, accepting


def mclk172_acceptance(words, live_generation):
    """Require BCLK-stop evidence during MCLK plus exact final restoration."""
    if len(words) != MCLK172_RECORD_WORDS or \
       words[0] != MCLK172_RECORD_MAGIC or \
       words[1] != MCLK172_RECORD_VERSION:
        return False, "record format mismatch"
    if words[3] != 4 or words[7] != 0:
        return False, "terminal state is not clean PASS"
    if words[10] != words[42] or words[42] != live_generation:
        return False, "USB reset generation changed"
    if (words[14], words[15], words[16]) != (
            MCLK172_BASELINE_CPPCR1,
            MCLK172_BASELINE_I2SCDR,
            MCLK172_BASELINE_I2SCR):
        return False, "initial raw clock baseline differs"
    if (words[33] & ~0x47) != (0x560E0080 & ~0x47):
        return False, "target PLL programming mismatch"
    if words[36] != 3 or words[41] != 3:
        return False, "target/rollback lock qualification incomplete"
    if words[37] != 0xF:
        return False, "MCLK or BCLK-stop qualification incomplete"
    if (words[38] & ~0x47) != (words[14] & ~0x47):
        return False, "rollback PLL programming mismatch"
    if not (0 < words[34] <= 1_000_000 and
            0 < words[39] <= 1_000_000):
        return False, "lock poll count out of bounds"
    for before in range(13, 33):
        after = before + 30
        mask = 0xFFFFFFFF
        if before == 13:  # CPCCR.CE is a write strobe/status bit.
            mask &= ~(1 << 22)
        elif before == 14:  # PLL1S/LOCK/OFF/ON are volatile status.
            mask &= ~0x47
        if (words[before] & mask) != (words[after] & mask):
            return False, f"restoration invariant {before} mismatched"
    return True, "strict MCLK172 PASS; BCLK stopped during MCLK and restored exactly"


def read_mclk172_record(monitor, output):
    status = monitor.text("mclk172-status")
    match = re.fullmatch(
        r"MCLK172 TERMINAL valid=1 magic=4d313734 version=2 seq=(\d+) "
        r"state=(\d+) phase=(\d+) inv=([0-9a-fA-F]{8}) "
        r"err=([0-9a-fA-F]{8}) sum=([0-9a-fA-F]{8}) words=(\d+) "
        r"livegen=(\d+)", status)
    if match is None:
        raise RuntimeError(f"MCLK172 terminal status is not attestable: {status}")
    sequence = int(match.group(1))
    state = int(match.group(2))
    phase = int(match.group(3))
    phase_inv = int(match.group(4), 16)
    status_error = int(match.group(5), 16)
    expected_sum = int(match.group(6), 16)
    count = int(match.group(7))
    live_generation = int(match.group(8))
    if state < 4 or phase != MCLK172_TERMINAL_PHASE or \
       phase_inv != ((~phase) & 0xFFFFFFFF):
        raise RuntimeError(f"MCLK172 terminal state/phase invalid: {status}")
    if count != MCLK172_RECORD_WORDS:
        raise RuntimeError(f"MCLK172 record word count is not exactly {MCLK172_RECORD_WORDS}: {count}")

    words = []
    for offset in range(0, count, 8):
        chunk_count = min(8, count - offset)
        reply = monitor.text(f"mclk172-rec {offset} {chunk_count}")
        parts = reply.split()
        if len(parts) != chunk_count + 2 or parts[0] != "MCLK172REC" or \
           parts[1] != f"off={offset}":
            raise RuntimeError(f"malformed MCLK172 record chunk: {reply}")
        try:
            words.extend(int(item, 16) for item in parts[2:])
        except ValueError as exc:
            raise RuntimeError(f"non-hex MCLK172 record chunk: {reply}") from exc

    if words[0] != MCLK172_RECORD_MAGIC or words[1] != MCLK172_RECORD_VERSION or \
       words[2] != sequence or words[3] != state or words[4] != phase or \
       words[5] != phase_inv or words[7] != status_error:
        raise RuntimeError("MCLK172 record header disagrees with terminal status")
    final_status = monitor.text("mclk172-status")
    if final_status != status:
        raise RuntimeError("MCLK172 terminal status changed during record retrieval")
    calculated = pll172_checksum(words[:-1])
    if words[-1] != expected_sum or calculated != expected_sum:
        raise RuntimeError(
            f"MCLK172 checksum mismatch stored={words[-1]:08x} "
            f"status={expected_sum:08x} calculated={calculated:08x}")
    payload = struct.pack("<" + "I" * len(words), *words)
    Path(output).write_bytes(payload)
    accepting, reason = mclk172_acceptance(words, live_generation)
    status += f"\nMCLK172 ACCEPTANCE accepting={int(accepting)} reason={reason}"
    return status, hashlib.sha256(payload).hexdigest(), len(payload)


def bclk172_parse_preflight(response):
    match = re.fullmatch(
        r"BCLK172 PREFLIGHT cppcr1=([0-9a-fA-F]{8})/([0-9a-fA-F]{8}) "
        r"i2scdr=([0-9a-fA-F]{8})/([0-9a-fA-F]{8}) "
        r"i2scr=([0-9a-fA-F]{8})/([0-9a-fA-F]{8}) "
        r"i2sdiv=([0-9a-fA-F]{8})/([0-9a-fA-F]{8}) exact=([01])",
        response.strip())
    if not match:
        raise RuntimeError(f"malformed BCLK172 preflight: {response}")
    values = tuple(int(match.group(index), 16) for index in range(1, 9))
    exact = int(match.group(9))
    accepting = (
        values[0] == values[1] == BCLK172_BASELINE_CPPCR1 and
        values[2] == values[3] == BCLK172_BASELINE_I2SCDR and
        values[4] == values[5] == BCLK172_BASELINE_I2SCR and
        values[6] == values[7] == BCLK172_BASELINE_I2SDIV and
        exact == 1
    )
    return values, accepting


def bclk172_acceptance(words, live_generation):
    """Require stopped-BCLK divider /2 then restored /4 evidence."""
    if len(words) != BCLK172_RECORD_WORDS or \
       words[0] != BCLK172_RECORD_MAGIC or \
       words[1] != BCLK172_RECORD_VERSION:
        return False, "record format mismatch"
    if words[3] != 4 or words[7] != 0:
        return False, "terminal state is not clean PASS"
    if words[10] != words[42] or words[42] != live_generation:
        return False, "USB reset generation changed"
    if (words[14], words[15], words[16], words[19]) != (
            BCLK172_BASELINE_CPPCR1, BCLK172_BASELINE_I2SCDR,
            BCLK172_BASELINE_I2SCR, BCLK172_BASELINE_I2SDIV):
        return False, "initial raw clock baseline differs"
    if (words[33] & ~0x47) != (0x560E0080 & ~0x47):
        return False, "target PLL programming mismatch"
    if words[36] != 3 or words[41] != 3:
        return False, "target/rollback lock qualification incomplete"
    if words[35] != BCLK172_TARGET_I2SDIV:
        return False, "target BCLK divider raw readback differs"
    if words[37] != BCLK172_QUALIFICATION:
        return False, "stopped-BCLK divider qualification incomplete"
    if words[40] != BCLK172_BASELINE_I2SDIV:
        return False, "restored BCLK divider raw readback differs"
    if (words[38] & ~0x47) != (words[14] & ~0x47):
        return False, "rollback PLL programming mismatch"
    if not (0 < words[34] <= 1_000_000 and
            0 < words[39] <= 1_000_000):
        return False, "lock poll count out of bounds"
    for before in range(13, 33):
        after = before + 30
        mask = 0xFFFFFFFF
        if before == 13:  # CPCCR.CE is a write strobe/status bit.
            mask &= ~(1 << 22)
        elif before == 14:  # PLL1S/LOCK/OFF/ON are volatile status.
            mask &= ~0x47
        if (words[before] & mask) != (words[after] & mask):
            return False, f"restoration invariant {before} mismatched"
    return True, "strict BCLK172 PASS; divider /2 was stopped and restored /4"


def read_bclk172_record(monitor, output):
    status = monitor.text("bclk172-status")
    match = re.fullmatch(
        r"BCLK172 TERMINAL valid=1 magic=42313732 version=1 seq=(\d+) "
        r"state=(\d+) phase=(\d+) inv=([0-9a-fA-F]{8}) "
        r"err=([0-9a-fA-F]{8}) sum=([0-9a-fA-F]{8}) words=(\d+) "
        r"livegen=(\d+)", status)
    if match is None:
        raise RuntimeError(f"BCLK172 terminal status is not attestable: {status}")
    sequence = int(match.group(1))
    state = int(match.group(2))
    phase = int(match.group(3))
    phase_inv = int(match.group(4), 16)
    status_error = int(match.group(5), 16)
    expected_sum = int(match.group(6), 16)
    count = int(match.group(7))
    live_generation = int(match.group(8))
    if state < 4 or phase != BCLK172_TERMINAL_PHASE or \
       phase_inv != ((~phase) & 0xFFFFFFFF):
        raise RuntimeError(f"BCLK172 terminal state/phase invalid: {status}")
    if count != BCLK172_RECORD_WORDS:
        raise RuntimeError(f"BCLK172 record word count is not exactly {BCLK172_RECORD_WORDS}: {count}")

    words = []
    for offset in range(0, count, 8):
        chunk_count = min(8, count - offset)
        reply = monitor.text(f"bclk172-rec {offset} {chunk_count}")
        parts = reply.split()
        if len(parts) != chunk_count + 2 or parts[0] != "BCLK172REC" or \
           parts[1] != f"off={offset}":
            raise RuntimeError(f"malformed BCLK172 record chunk: {reply}")
        try:
            words.extend(int(item, 16) for item in parts[2:])
        except ValueError as exc:
            raise RuntimeError(f"non-hex BCLK172 record chunk: {reply}") from exc

    if words[0] != BCLK172_RECORD_MAGIC or words[1] != BCLK172_RECORD_VERSION or \
       words[2] != sequence or words[3] != state or words[4] != phase or \
       words[5] != phase_inv or words[7] != status_error:
        raise RuntimeError("BCLK172 record header disagrees with terminal status")
    final_status = monitor.text("bclk172-status")
    if final_status != status:
        raise RuntimeError("BCLK172 terminal status changed during record retrieval")
    calculated = pll172_checksum(words[:-1])
    if words[-1] != expected_sum or calculated != expected_sum:
        raise RuntimeError(
            f"BCLK172 checksum mismatch stored={words[-1]:08x} "
            f"status={expected_sum:08x} calculated={calculated:08x}")
    payload = struct.pack("<" + "I" * len(words), *words)
    Path(output).write_bytes(payload)
    accepting, reason = bclk172_acceptance(words, live_generation)
    status += f"\nBCLK172 ACCEPTANCE accepting={int(accepting)} reason={reason}"
    return status, hashlib.sha256(payload).hexdigest(), len(payload)


def oss24172_parse_preflight(response):
    match = re.fullmatch(
        r"OSS24172 PREFLIGHT cppcr1=([0-9a-fA-F]{8})/([0-9a-fA-F]{8}) "
        r"i2scdr=([0-9a-fA-F]{8})/([0-9a-fA-F]{8}) "
        r"i2scr=([0-9a-fA-F]{8})/([0-9a-fA-F]{8}) "
        r"i2sdiv=([0-9a-fA-F]{8})/([0-9a-fA-F]{8}) "
        r"aiccr=([0-9a-fA-F]{8})/([0-9a-fA-F]{8}) "
        r"txfifo=(\d+)/(\d+) exact=([01])",
        response.strip())
    if not match:
        raise RuntimeError(f"malformed OSS24172 preflight: {response}")
    values = tuple(int(match.group(index), 16) for index in range(1, 11))
    txfifo = tuple(int(match.group(index)) for index in (11, 12))
    exact = int(match.group(13))
    accepting = (
        values[0] == values[1] == OSS24172_BASELINE_CPPCR1 and
        values[2] == values[3] == OSS24172_BASELINE_I2SCDR and
        values[4] == values[5] == OSS24172_BASELINE_I2SCR and
        values[6] == values[7] == OSS24172_BASELINE_I2SDIV and
        values[8] == values[9] == OSS24172_BASELINE_AIC_CR and
        txfifo == (0, 0) and exact == 1
    )
    return values, txfifo, accepting


def oss24172_acceptance(words, live_generation):
    """Require stopped-BCLK OSS16->24->16 evidence and exact restoration."""
    if len(words) != OSS24172_RECORD_WORDS or \
       words[0] != OSS24172_RECORD_MAGIC or \
       words[1] != OSS24172_RECORD_VERSION:
        return False, "record format mismatch"
    if words[3] != 4 or words[7] != 0:
        return False, "terminal state is not clean PASS"
    if words[10] != words[45] or words[45] != live_generation:
        return False, "USB reset generation changed"
    if (words[14], words[15], words[16], words[18], words[19]) != (
            OSS24172_BASELINE_CPPCR1, OSS24172_BASELINE_I2SCDR,
            OSS24172_BASELINE_I2SCR, OSS24172_BASELINE_AIC_CR,
            OSS24172_BASELINE_I2SDIV):
        return False, "initial raw OSS24 baseline differs"
    if words[20] & 0x3F00:
        return False, "initial transmit FIFO is not empty"
    if (words[33] & ~0x47) != (0x560E0080 & ~0x47):
        return False, "target PLL programming mismatch"
    if words[35] != 1 or words[37] != OSS24172_BCLK_QUALIFICATION or \
       words[43] != OSS24172_BASELINE_I2SDIV:
        return False, "stopped-BCLK /2->/4 qualification incomplete"
    if words[38] != OSS24172_TARGET_AIC_CR or \
       words[39] != OSS24172_QUALIFICATION or \
       words[40] != OSS24172_QUIESCED_AIC_CR:
        return False, "OSS24 target or quiescent restoration mismatch"
    if words[36] != 3 or words[44] != 3:
        return False, "target/rollback lock qualification incomplete"
    if (words[41] & ~0x47) != (words[14] & ~0x47):
        return False, "rollback PLL programming mismatch"
    if not (0 < words[34] <= 1_000_000 and
            0 < words[42] <= 1_000_000):
        return False, "lock poll count out of bounds"
    if words[66] != 0:
        return False, "reserved record word is nonzero"
    for before in range(13, 33):
        after = before + 33
        mask = 0xFFFFFFFF
        if before == 13:  # CPCCR.CE is a write strobe/status bit.
            mask &= ~(1 << 22)
        elif before == 14:  # PLL1S/LOCK/OFF/ON are volatile status.
            mask &= ~0x47
        if (words[before] & mask) != (words[after] & mask):
            return False, f"restoration invariant {before} mismatched"
    return True, "strict OSS24172 PASS; OSS24 was stopped and restored OSS16"


def read_oss24172_record(monitor, output):
    status = monitor.text("oss24172-status")
    match = re.fullmatch(
        r"OSS24172 TERMINAL valid=1 magic=4f323431 version=1 seq=(\d+) "
        r"state=(\d+) phase=(\d+) inv=([0-9a-fA-F]{8}) "
        r"err=([0-9a-fA-F]{8}) sum=([0-9a-fA-F]{8}) words=(\d+) "
        r"livegen=(\d+)", status)
    if match is None:
        raise RuntimeError(f"OSS24172 terminal status is not attestable: {status}")
    sequence = int(match.group(1))
    state = int(match.group(2))
    phase = int(match.group(3))
    phase_inv = int(match.group(4), 16)
    status_error = int(match.group(5), 16)
    expected_sum = int(match.group(6), 16)
    count = int(match.group(7))
    live_generation = int(match.group(8))
    if state < 4 or phase != OSS24172_TERMINAL_PHASE or \
       phase_inv != ((~phase) & 0xFFFFFFFF):
        raise RuntimeError(f"OSS24172 terminal state/phase invalid: {status}")
    if count != OSS24172_RECORD_WORDS:
        raise RuntimeError(f"OSS24172 record word count is not exactly {OSS24172_RECORD_WORDS}: {count}")

    words = []
    for offset in range(0, count, 8):
        chunk_count = min(8, count - offset)
        reply = monitor.text(f"oss24172-rec {offset} {chunk_count}")
        parts = reply.split()
        if len(parts) != chunk_count + 2 or parts[0] != "OSS24172REC" or \
           parts[1] != f"off={offset}":
            raise RuntimeError(f"malformed OSS24172 record chunk: {reply}")
        try:
            words.extend(int(item, 16) for item in parts[2:])
        except ValueError as exc:
            raise RuntimeError(f"non-hex OSS24172 record chunk: {reply}") from exc

    if words[0] != OSS24172_RECORD_MAGIC or words[1] != OSS24172_RECORD_VERSION or \
       words[2] != sequence or words[3] != state or words[4] != phase or \
       words[5] != phase_inv or words[7] != status_error:
        raise RuntimeError("OSS24172 record header disagrees with terminal status")
    final_status = monitor.text("oss24172-status")
    if final_status != status:
        raise RuntimeError("OSS24172 terminal status changed during record retrieval")
    calculated = pll172_checksum(words[:-1])
    if words[-1] != expected_sum or calculated != expected_sum:
        raise RuntimeError(
            f"OSS24172 checksum mismatch stored={words[-1]:08x} "
            f"status={expected_sum:08x} calculated={calculated:08x}")
    payload = struct.pack("<" + "I" * len(words), *words)
    Path(output).write_bytes(payload)
    accepting, reason = oss24172_acceptance(words, live_generation)
    status += f"\nOSS24172 ACCEPTANCE accepting={int(accepting)} reason={reason}"
    return status, hashlib.sha256(payload).hexdigest(), len(payload)


def bclkon241_parse_preflight(response):
    match = re.fullmatch(
        r"BCLKON241 PREFLIGHT cppcr1=([0-9a-fA-F]{8})/([0-9a-fA-F]{8}) "
        r"i2scdr=([0-9a-fA-F]{8})/([0-9a-fA-F]{8}) "
        r"i2scr=([0-9a-fA-F]{8})/([0-9a-fA-F]{8}) "
        r"i2sdiv=([0-9a-fA-F]{8})/([0-9a-fA-F]{8}) "
        r"aiccr=([0-9a-fA-F]{8})/([0-9a-fA-F]{8}) "
        r"aicsr=([0-9a-fA-F]{8})/([0-9a-fA-F]{8}) "
        r"i2ssr=([0-9a-fA-F]{8})/([0-9a-fA-F]{8}) "
        r"txfifo=(\d+)/(\d+) dma=([0-9a-fA-F]{8})/([0-9a-fA-F]{8}):"
        r"([0-9a-fA-F]{8})/([0-9a-fA-F]{8}) "
        r"ipr=([0-9a-fA-F]{8})/([0-9a-fA-F]{8}) "
        r"pins=([0-9a-fA-F]{8})/([0-9a-fA-F]{8}) exact=([01])",
        response.rstrip("\r\n"))
    if not match:
        raise RuntimeError(f"malformed BCLKON241 preflight: {response}")
    raw = tuple(int(match.group(index), 16) for index in range(1, 15))
    fifo = tuple(int(match.group(index)) for index in (15, 16))
    dma = tuple(int(match.group(index), 16) for index in range(17, 23))
    pins = tuple(int(match.group(index), 16) for index in (23, 24))
    exact = int(match.group(25))
    accepting = (
        raw[0] == raw[1] == BCLKON241_BASELINE_CPPCR1 and
        raw[2] == raw[3] == BCLKON241_BASELINE_I2SCDR and
        raw[4] == raw[5] == BCLKON241_BASELINE_I2SCR and
        raw[6] == raw[7] == BCLKON241_BASELINE_I2SDIV and
        raw[8] == raw[9] == BCLKON241_BASELINE_AIC_CR and
        raw[10] == raw[11] and raw[12] == raw[13] and
        fifo == (0, 0) and dma == (0, 0, 0, 0, 0, 0) and
        pins == (BCLKON241_I2S_PIN_STATE, BCLKON241_I2S_PIN_STATE) and
        exact == 1
    )
    return raw, fifo, dma, pins, accepting


def bclkon241_acceptance(words, live_generation):
    """Strictly require BCLK-on then BCLK-stop OSS24 evidence and restoration."""
    if len(words) != BCLKON241_RECORD_WORDS or \
       words[0] != BCLKON241_RECORD_MAGIC or \
       words[1] != BCLKON241_RECORD_VERSION:
        return False, "record format mismatch"
    if words[3] != 4 or words[7] != 0:
        return False, "terminal state is not clean PASS"
    if words[10] != words[56] or words[56] != live_generation:
        return False, "USB reset generation changed"
    if (words[14], words[15], words[16], words[18], words[19]) != (
            BCLKON241_BASELINE_CPPCR1, BCLKON241_BASELINE_I2SCDR,
            BCLKON241_BASELINE_I2SCR, BCLKON241_BASELINE_AIC_CR,
            BCLKON241_BASELINE_I2SDIV):
        return False, "initial raw BCLKON241 baseline differs"
    if words[20] & 0x3F00 or words[33] != BCLKON241_I2S_PIN_STATE:
        return False, "initial FIFO or I2S pinmux precondition differs"
    if (words[34] & ~0x47) != (0x560E0080 & ~0x47):
        return False, "target PLL programming mismatch"
    if words[36] != 1 or words[38] != BCLKON241_BCLK_QUALIFICATION or \
       words[54] != BCLKON241_BASELINE_I2SDIV:
        return False, "stopped-BCLK /2->/4 qualification incomplete"
    if words[39] != BCLKON241_TARGET_AIC_CR or \
       words[40] != BCLKON241_OSS_QUALIFICATION or \
       words[51] != BCLKON241_QUIESCED_AIC_CR:
        return False, "OSS24 target or quiescent restoration mismatch"
    if (words[41], words[42], words[45]) != (
            BCLKON241_BASELINE_I2SCR, BCLKON241_TARGET_AIC_CR,
            BCLKON241_STAGE_QUALIFICATION):
        return False, "BCLK-on tuple or qualification missing"
    if (words[46], words[47], words[50]) != (
            BCLKON241_BASELINE_I2SCR | 0x1000, BCLKON241_TARGET_AIC_CR,
            BCLKON241_STAGE_QUALIFICATION):
        return False, "BCLK-stop tuple or qualification missing"
    if (words[43] | words[48]) & 0x60:
        return False, "BCLK phase latched AIC underrun/overrun"
    if (words[44] | words[49]) & 0x18:
        return False, "BCLK phase left I2S receive/transmit data busy"
    if words[37] != 3 or words[55] != 3:
        return False, "target/rollback lock qualification incomplete"
    if (words[52] & ~0x47) != (words[14] & ~0x47):
        return False, "rollback PLL programming mismatch"
    if not (0 < words[35] <= 1_000_000 and
            0 < words[53] <= 1_000_000):
        return False, "lock poll count out of bounds"
    if words[78] != 0:
        return False, "reserved record word is nonzero"
    for before in range(13, 34):
        after = before + 44
        mask = 0xFFFFFFFF
        if before == 13:
            mask &= ~(1 << 22)
        elif before == 14:
            mask &= ~0x47
        if (words[before] & mask) != (words[after] & mask):
            return False, f"restoration invariant {before} mismatched"
    return True, "strict BCLKON241 PASS; BCLK opened and re-stopped under OSS24"


def read_bclkon241_record(monitor, output):
    status = monitor.text("bclkon241-status")
    match = re.fullmatch(
        r"BCLKON241 TERMINAL valid=1 magic=42323431 version=1 seq=(\d+) "
        r"state=(\d+) phase=(\d+) inv=([0-9a-fA-F]{8}) "
        r"err=([0-9a-fA-F]{8}) sum=([0-9a-fA-F]{8}) words=(\d+) "
        r"livegen=(\d+)", status)
    if match is None:
        raise RuntimeError(f"BCLKON241 terminal status is not attestable: {status}")
    sequence = int(match.group(1)); state = int(match.group(2)); phase = int(match.group(3))
    phase_inv = int(match.group(4), 16); status_error = int(match.group(5), 16)
    expected_sum = int(match.group(6), 16); count = int(match.group(7)); live_generation = int(match.group(8))
    if state < 4 or phase != BCLKON241_TERMINAL_PHASE or phase_inv != ((~phase) & 0xFFFFFFFF):
        raise RuntimeError(f"BCLKON241 terminal state/phase invalid: {status}")
    if count != BCLKON241_RECORD_WORDS:
        raise RuntimeError(f"BCLKON241 record word count is not exactly {BCLKON241_RECORD_WORDS}: {count}")
    words = []
    for offset in range(0, count, 8):
        chunk_count = min(8, count - offset)
        reply = monitor.text(f"bclkon241-rec {offset} {chunk_count}")
        word = r"[0-9a-fA-F]{8}"
        chunk = re.fullmatch(
            rf"BCLKON241REC off={offset} ({word}(?: {word}){{{chunk_count - 1}}})",
            reply)
        if chunk is None:
            raise RuntimeError(f"malformed BCLKON241 record chunk: {reply}")
        words.extend(int(item, 16) for item in chunk.group(1).split(" "))
    if (words[0], words[1], words[2], words[3], words[4], words[5], words[7]) != (
            BCLKON241_RECORD_MAGIC, BCLKON241_RECORD_VERSION, sequence, state,
            phase, phase_inv, status_error):
        raise RuntimeError("BCLKON241 record header disagrees with terminal status")
    if monitor.text("bclkon241-status") != status:
        raise RuntimeError("BCLKON241 terminal status changed during record retrieval")
    calculated = pll172_checksum(words[:-1])
    if words[-1] != expected_sum or calculated != expected_sum:
        raise RuntimeError(f"BCLKON241 checksum mismatch stored={words[-1]:08x} status={expected_sum:08x} calculated={calculated:08x}")
    payload = struct.pack("<" + "I" * len(words), *words)
    Path(output).write_bytes(payload)
    accepting, reason = bclkon241_acceptance(words, live_generation)
    status += f"\nBCLKON241 ACCEPTANCE accepting={int(accepting)} reason={reason}"
    return status, hashlib.sha256(payload).hexdigest(), len(payload)


class X5Monitor:
    def __init__(self):
        self.device = usb.core.find(idVendor=VID, idProduct=DEBUG_PID)
        self.is_debug = self.device is not None
        if self.device is None:
            self.device = usb.core.find(idVendor=VID, idProduct=DAC_PID)
        for product_id in COMBO_PIDS:
            if self.device is not None:
                break
            self.device = usb.core.find(idVendor=VID, idProduct=product_id)
        if self.device is None:
            raise RuntimeError("FiiO X5 debug/DAC/storage USB device not found")
        self.rx_buffer = bytearray()
        self.claimed = False
        if self.is_debug:
            if self.device.is_kernel_driver_active(INTERFACE):
                self.device.detach_kernel_driver(INTERFACE)
            usb.util.claim_interface(self.device, INTERFACE)
            self.claimed = True

    def close(self):
        if self.claimed:
            usb.util.release_interface(self.device, INTERFACE)

    def write_bytes(self, payload):
        if not self.is_debug:
            raise RuntimeError("file/debug commands require the 0525:a4aa debug profile")
        for offset in range(0, len(payload), USB_PACKET_SIZE):
            packet = payload[offset:offset + USB_PACKET_SIZE]
            written = self.device.write(EP_OUT, packet, timeout=2000)
            if written != len(packet):
                raise RuntimeError(f"short USB write: {written}/{len(packet)}")

    def write(self, command):
        if not self.is_debug:
            raise RuntimeError(f"{command} requires the 0525:a4aa debug profile")
        payload = command.encode("ascii") + b"\n"
        self.write_bytes(payload)

    def read_exact(self, size, timeout_s=5):
        result = bytearray()
        if self.rx_buffer:
            count = min(size, len(self.rx_buffer))
            result.extend(self.rx_buffer[:count])
            del self.rx_buffer[:count]
        deadline = time.monotonic() + timeout_s
        while len(result) < size:
            if time.monotonic() >= deadline:
                raise TimeoutError(f"USB read timed out at {len(result)}/{size} bytes")
            try:
                packet = self.device.read(EP_IN, 512, timeout=500)
                needed = size - len(result)
                result.extend(packet[:needed])
                self.rx_buffer.extend(packet[needed:])
            except usb.core.USBTimeoutError:
                pass
        return bytes(result)

    def read_line(self, timeout_s=5):
        deadline = time.monotonic() + timeout_s
        while b"\n" not in self.rx_buffer:
            if time.monotonic() >= deadline:
                raise TimeoutError("USB text response timed out")
            try:
                self.rx_buffer.extend(self.device.read(EP_IN, 512, timeout=500))
            except usb.core.USBTimeoutError:
                pass
        end = self.rx_buffer.index(b"\n") + 1
        result = bytes(self.rx_buffer[:end])
        del self.rx_buffer[:end]
        return result.decode("ascii", errors="replace").rstrip("\r\n")

    def text(self, command):
        self.write(command)
        return self.read_line()

    def sync_stat(self, remote):
        response = self.text(f"fs-stat {remote}")
        if response.startswith("MISSING "):
            return None
        if not response.startswith("FILE size="):
            raise RuntimeError(f"fs-stat failed: {response}")
        fields = response.split()
        return int(fields[1].split("=", 1)[1]), int(fields[2].split("=", 1)[1], 16)

    def sync_info(self):
        response = self.text("fs-info")
        if not response.startswith("SYNC version=1 "):
            raise RuntimeError(f"fs-info failed: {response}")
        fields = dict(item.split("=", 1) for item in response.split()[1:])
        if fields.get("mounted") != "1":
            raise RuntimeError(
                "the SD card is detected but not mounted; reinsert it in Dev mode "
                "and retry once fs-info reports mounted=1"
            )
        return fields

    def sync_mkdir(self, remote):
        response = self.text(f"fs-mkdir {remote}")
        if not response.startswith("OK mkdir "):
            raise RuntimeError(f"fs-mkdir failed: {response}")

    def put_file(self, local, remote):
        local = Path(local)
        size = local.stat().st_size
        crc = 0
        with local.open("rb") as source:
            while chunk := source.read(64 * 1024):
                crc = zlib.crc32(chunk, crc)
        crc &= 0xFFFFFFFF

        self.write(f"fs-put {size} {crc:08x} {remote}")
        ready = self.read_line(timeout_s=15)
        if not ready.startswith(f"READY size={size} "):
            raise RuntimeError(f"fs-put did not start: {ready}")

        sent = 0
        with local.open("rb") as source:
            while sent < size:
                packet = source.read(min(USB_PACKET_SIZE, size - sent))
                if not packet:
                    raise RuntimeError(f"local file ended at {sent}/{size}")
                self.write_bytes(packet)
                sent += len(packet)
                if sent < size and sent % SYNC_WINDOW == 0:
                    ack = self.read_line(timeout_s=15)
                    if ack != f"ACK {sent}":
                        raise RuntimeError(f"unexpected sync acknowledgement: {ack}")

        saved = self.read_line(timeout_s=30)
        if not saved.startswith(f"SAVED size={size} crc={crc:08x} "):
            raise RuntimeError(f"fs-put failed: {saved}")
        return size, crc

    def sync_tree(self, local_root, remote_root=""):
        local_root = Path(local_root).resolve()
        if not local_root.is_dir():
            raise RuntimeError(f"sync source is not a directory: {local_root}")
        self.sync_info()

        remote_root = remote_root.strip("/")
        directories = [path for path in local_root.rglob("*") if path.is_dir()]
        if remote_root:
            parts = PurePosixPath(remote_root).parts
            for depth in range(1, len(parts) + 1):
                self.sync_mkdir(PurePosixPath(*parts[:depth]).as_posix())
        for directory in sorted(directories, key=lambda path: len(path.parts)):
            relative = directory.relative_to(local_root).as_posix()
            remote = PurePosixPath(remote_root, relative).as_posix()
            self.sync_mkdir(remote)

        copied = 0
        skipped = 0
        for local in sorted(path for path in local_root.rglob("*") if path.is_file()):
            relative = local.relative_to(local_root).as_posix()
            remote = PurePosixPath(remote_root, relative).as_posix()
            local_size = local.stat().st_size
            local_crc = 0
            with local.open("rb") as source:
                while chunk := source.read(64 * 1024):
                    local_crc = zlib.crc32(chunk, local_crc)
            local_crc &= 0xFFFFFFFF
            if self.sync_stat(remote) == (local_size, local_crc):
                print(f"skip {remote} ({local_size} bytes, unchanged)")
                skipped += 1
                continue
            size, crc = self.put_file(local, remote)
            print(f"put  {remote} ({size} bytes, crc={crc:08x})")
            copied += 1
        return copied, skipped

    def dump_framebuffer(self):
        info = self.text("fb-info")
        expected = (
            f"FB width={LCD_WIDTH} height={LCD_HEIGHT} "
            f"format=rgb565le chunk={FB_CHUNK_PIXELS}"
        )
        if info != expected:
            raise RuntimeError(f"unexpected framebuffer metadata: {info!r}")

        pixels = bytearray()
        total = LCD_WIDTH * LCD_HEIGHT
        for offset in range(0, total, FB_CHUNK_PIXELS):
            count = min(FB_CHUNK_PIXELS, total - offset)
            self.write(f"fb {offset}")
            pixels.extend(self.read_exact(count * 2))
        return bytes(pixels)


def save_png(rgb565, output):
    try:
        from PIL import Image
    except ImportError as error:
        raise RuntimeError("Pillow is required to save framebuffer PNG files") from error

    rgb = bytearray(LCD_WIDTH * LCD_HEIGHT * 3)
    for index in range(LCD_WIDTH * LCD_HEIGHT):
        pixel = rgb565[index * 2] | (rgb565[index * 2 + 1] << 8)
        red = (pixel >> 11) & 0x1F
        green = (pixel >> 5) & 0x3F
        blue = pixel & 0x1F
        rgb[index * 3] = (red * 255 + 15) // 31
        rgb[index * 3 + 1] = (green * 255 + 31) // 63
        rgb[index * 3 + 2] = (blue * 255 + 15) // 31

    image = Image.frombytes("RGB", (LCD_WIDTH, LCD_HEIGHT), bytes(rgb))
    image.save(output)


def parse_headphone_fingerprint(response):
    if not response.startswith("HPFP "):
        raise RuntimeError(f"invalid hpfp response: {response}")

    try:
        fields = dict(item.split("=", 1) for item in response.split()[1:])
        tick = int(fields["tick"])
        rc = [int(value) for value in fields["rc"].split("/")]
        gpio = [int(value) for value in fields["g"].split("/")]
        adc = fields["adc"]
        enable = fields["enable"]
        control = fields["control"]
        if len(rc) != 3 or len(gpio) != 4 or len(adc) != 16 or \
           len(enable) != 6 or len(control) != 16:
            raise ValueError
        int(adc + enable + control, 16)
    except (KeyError, ValueError) as error:
        raise RuntimeError(f"malformed hpfp response: {response}") from error

    return {
        "tick": tick,
        "rc_adc": rc[0],
        "rc_enable": rc[1],
        "rc_control": rc[2],
        "adc_hex": adc,
        "adc_enable1": int(enable[0:2], 16),
        "adc_enable2": int(enable[2:4], 16),
        "adc_rate": int(enable[4:6], 16),
        "control_hex": control,
        "gpio0": gpio[0],
        "gpio1": gpio[1],
        "gpio2": gpio[2],
        "gpio3": gpio[3],
        "raw_reply": response,
    }


def parse_active_headphone_fingerprint(response):
    if not (response.startswith("HPFPA ") or response.startswith("HPFPS ")):
        raise RuntimeError(f"invalid active fingerprint response: {response}")

    try:
        fields = dict(item.split("=", 1) for item in response.split()[1:])
        rc = [int(value, 16) for value in fields["rc"].split("/")]
        original = [int(value, 16) for value in fields["orig"].split("/")]
        active = [int(value, 16) for value in fields["active"].split("/")]
        final = [int(value, 16) for value in fields["final"].split("/")]
        samples = [
            [int(value, 16) for value in sample.split("/")]
            for sample in fields["adc"].split(",")
        ]
        if len(rc) != 3 or len(original) != 5 or len(active) != 5 or \
           len(final) != 5 or len(samples) != HPFPA_SAMPLES_PER_CYCLE or \
           any(len(sample) != 4 for sample in samples):
            raise ValueError
        tick = int(fields["tick"])
        held = int(fields["held"])
        input_range = int(fields["range"], 16)
    except (KeyError, ValueError) as error:
        raise RuntimeError(f"malformed hpfpa response: {response}") from error

    return {
        "tick": tick,
        "rc": rc,
        "held": held,
        "original": original,
        "range": input_range,
        "active": active,
        "final": final,
        "samples": samples,
        "raw_reply": response,
    }


def restore_active_headphone_probe(monitor, result):
    for _ in range(3):
        if not result["held"]:
            return result
        result = parse_active_headphone_fingerprint(monitor.text("hpfpa"))
    if result["held"]:
        raise RuntimeError("AXP192 headphone probe restoration remains pending")
    return result


def capture_active_headphone_fingerprints(monitor, label, output):
    if not label or len(label) > 32 or any(ord(char) < 0x20 for char in label):
        raise RuntimeError("hpfpa label must be 1..32 printable characters")

    preflight = parse_headphone_fingerprint(monitor.text("hpfp"))
    if any((preflight["rc_adc"], preflight["rc_enable"],
            preflight["rc_control"])):
        raise RuntimeError("read-only hpfp preflight failed")
    control = preflight["control_hex"]
    baseline = [
        preflight["adc_enable2"], int(control[0:2], 16),
        int(control[4:6], 16), int(control[6:8], 16),
        int(control[10:12], 16),
    ]
    expected_active = [
        baseline[0] | 0x0e,
        (baseline[1] & ~0x07) | 0x04,
        (baseline[2] & ~0x07) | 0x04,
        (baseline[3] & ~0x07) | 0x04,
        baseline[4],
    ]

    output.parent.mkdir(parents=True, exist_ok=True)
    fieldnames = [
        "host_time_ns", "label", "sample", "cycle", "cycle_sample",
        "tick", "input_range", "original", "active", "final",
        "gpio0", "gpio1", "gpio2", "gpio3", "raw_reply",
    ]
    captured = 0
    observed_range = None
    with output.open("x", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=fieldnames)
        writer.writeheader()
        for cycle in range(HPFPA_CYCLES):
            result = parse_active_headphone_fingerprint(monitor.text("hpfpa"))
            if result["held"]:
                restore_active_headphone_probe(monitor, result)
                raise RuntimeError("hpfpa required a restoration-only retry")
            if any(result["rc"]):
                raise RuntimeError(
                    f"hpfpa cycle {cycle} failed rc={result['rc']}")
            if result["original"] != baseline or result["final"] != baseline:
                raise RuntimeError(
                    f"hpfpa cycle {cycle} baseline/restore mismatch")
            if result["active"] != expected_active:
                raise RuntimeError(
                    f"hpfpa cycle {cycle} active readback mismatch")
            if observed_range is None:
                observed_range = result["range"]
            elif result["range"] != observed_range:
                raise RuntimeError("hpfpa input-range register changed")

            packed_original = "/".join(f"{value:02x}" for value in baseline)
            packed_active = "/".join(
                f"{value:02x}" for value in expected_active)
            for cycle_sample, values in enumerate(result["samples"]):
                writer.writerow({
                    "host_time_ns": time.time_ns(),
                    "label": label,
                    "sample": captured,
                    "cycle": cycle,
                    "cycle_sample": cycle_sample,
                    "tick": result["tick"],
                    "input_range": f"{result['range']:02x}",
                    "original": packed_original,
                    "active": packed_active,
                    "final": packed_original,
                    "gpio0": values[0],
                    "gpio1": values[1],
                    "gpio2": values[2],
                    "gpio3": values[3],
                    "raw_reply": result["raw_reply"],
                })
                captured += 1
            stream.flush()
            print(f"captured {captured}/{HPFPA_CYCLES * HPFPA_SAMPLES_PER_CYCLE}",
                  flush=True)

    print(f"saved {captured} active samples for {label} to {output}")


def capture_headphone_fingerprints(monitor, label, output):
    if not label or len(label) > 32 or any(ord(char) < 0x20 for char in label):
        raise RuntimeError("hpfp label must be 1..32 printable characters")

    output.parent.mkdir(parents=True, exist_ok=True)
    fieldnames = [
        "host_time_ns", "label", "sample", "tick",
        "rc_adc", "rc_enable", "rc_control", "adc_hex",
        "adc_enable1", "adc_enable2", "adc_rate", "control_hex",
        "gpio0", "gpio1", "gpio2", "gpio3", "raw_reply",
    ]
    with output.open("x", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=fieldnames)
        writer.writeheader()
        for sample in range(HPFP_SAMPLES):
            started = time.monotonic()
            values = parse_headphone_fingerprint(monitor.text("hpfp"))
            writer.writerow({
                "host_time_ns": time.time_ns(),
                "label": label,
                "sample": sample,
                **values,
            })
            if sample % 10 == 9:
                stream.flush()
                print(f"captured {sample + 1}/{HPFP_SAMPLES}", flush=True)
            delay = HPFP_INTERVAL_S - (time.monotonic() - started)
            if delay > 0:
                time.sleep(delay)

    print(f"saved {HPFP_SAMPLES} samples for {label} to {output}")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "command",
        choices=sorted(TEXT_COMMANDS | {
            "key", "dump", "hwstub", "pll172-preflight", "pll172-go",
            "pll172-record", "pll172-require-pass", "mclk172-preflight",
            "mclk172-go", "mclk172-record", "mclk172-require-pass",
            "bclk172-preflight", "bclk172-go", "bclk172-record",
            "bclk172-require-pass", "oss24172-preflight", "oss24172-go",
            "oss24172-record", "oss24172-require-pass",
            "bclkon241-preflight", "bclkon241-go", "bclkon241-record",
            "bclkon241-require-pass",
            "hpfp-csv", "hpfpa-csv",
            "fs-info", "fs-stat",
            "fs-mkdir", "put", "sync", "themes",
        }),
    )
    parser.add_argument("argument", nargs="?")
    parser.add_argument("extra", nargs="?")
    args = parser.parse_args()

    monitor = X5Monitor()
    try:
        if args.command == "bclkon241-preflight":
            if args.argument is not None or args.extra is not None:
                parser.error("bclkon241-preflight takes no argument")
            response = monitor.text(args.command)
            print(response)
            raw, fifo, dma, pins, accepting = bclkon241_parse_preflight(response)
            print("BCLKON241 PREFLIGHT accepting={} expected="
                  "cppcr1={:08x} i2scdr={:08x} i2scr={:08x} i2sdiv={:08x} "
                  "aiccr={:08x} pins={:08x} fifo=0/0 dma=0/0:0/0 observed={} {} {} {}".format(
                      int(accepting), BCLKON241_BASELINE_CPPCR1,
                      BCLKON241_BASELINE_I2SCDR, BCLKON241_BASELINE_I2SCR,
                      BCLKON241_BASELINE_I2SDIV, BCLKON241_BASELINE_AIC_CR,
                      BCLKON241_I2S_PIN_STATE, raw, fifo, dma, pins))
            if not accepting:
                raise RuntimeError("BCLKON241 baseline preflight is not accepting")
        elif args.command == "oss24172-preflight":
            if args.argument is not None or args.extra is not None:
                parser.error("oss24172-preflight takes no argument")
            response = monitor.text(args.command)
            print(response)
            values, txfifo, accepting = oss24172_parse_preflight(response)
            print("OSS24172 PREFLIGHT accepting={} expected="
                  "cppcr1={:08x} i2scdr={:08x} i2scr={:08x} i2sdiv={:08x} "
                  "aiccr={:08x} txfifo=0/0 observed="
                  "{:08x}/{:08x} {:08x}/{:08x} {:08x}/{:08x} "
                  "{:08x}/{:08x} {:08x}/{:08x} {}/{}".format(
                      int(accepting), OSS24172_BASELINE_CPPCR1,
                      OSS24172_BASELINE_I2SCDR, OSS24172_BASELINE_I2SCR,
                      OSS24172_BASELINE_I2SDIV, OSS24172_BASELINE_AIC_CR,
                      *values, *txfifo))
            if not accepting:
                raise RuntimeError("OSS24172 baseline preflight is not accepting")
        elif args.command == "bclk172-preflight":
            if args.argument is not None or args.extra is not None:
                parser.error("bclk172-preflight takes no argument")
            response = monitor.text(args.command)
            print(response)
            values, accepting = bclk172_parse_preflight(response)
            print("BCLK172 PREFLIGHT accepting={} expected="
                  "cppcr1={:08x} i2scdr={:08x} i2scr={:08x} i2sdiv={:08x} "
                  "observed={:08x}/{:08x} {:08x}/{:08x} {:08x}/{:08x} "
                  "{:08x}/{:08x}".format(
                      int(accepting), BCLK172_BASELINE_CPPCR1,
                      BCLK172_BASELINE_I2SCDR, BCLK172_BASELINE_I2SCR,
                      BCLK172_BASELINE_I2SDIV, *values))
            if not accepting:
                raise RuntimeError("BCLK172 baseline preflight is not accepting")
        elif args.command == "mclk172-preflight":
            if args.argument is not None or args.extra is not None:
                parser.error("mclk172-preflight takes no argument")
            response = monitor.text(args.command)
            print(response)
            values, accepting = mclk172_parse_preflight(response)
            print("MCLK172 PREFLIGHT accepting={} expected="
                  "cppcr1={:08x} i2scdr={:08x} i2scr={:08x} "
                  "observed={:08x}/{:08x} {:08x}/{:08x} {:08x}/{:08x}".format(
                      int(accepting), MCLK172_BASELINE_CPPCR1,
                      MCLK172_BASELINE_I2SCDR, MCLK172_BASELINE_I2SCR,
                      *values))
            if not accepting:
                raise RuntimeError("MCLK172 baseline preflight is not accepting")
        elif args.command == "pll172-preflight":
            if args.argument is not None or args.extra is not None:
                parser.error("pll172-preflight takes no argument")
            response = monitor.text(args.command)
            print(response)
            first, second, accepting = pll172_parse_preflight(response)
            print(f"PLL172 PREFLIGHT accepting={int(accepting)} "
                  f"expected={PLL172_BASELINE_CPPCR1:08x} "
                  f"first={first:08x} second={second:08x}")
            if not accepting:
                raise RuntimeError("PLL172 baseline preflight is not accepting")
        elif args.command in TEXT_COMMANDS:
            if args.argument is not None or args.extra is not None:
                parser.error(f"{args.command} takes no argument")
            print(monitor.text(args.command))
        elif args.command == "bclkon241-go":
            if args.argument is None or args.extra is not None:
                parser.error("bclkon241-go requires one hexadecimal token")
            try:
                token = int(args.argument, 16)
            except ValueError:
                parser.error("bclkon241-go token must be hexadecimal")
            if token < 0 or token > 0xFFFFFFFF:
                parser.error("bclkon241-go token must fit uint32")
            print(monitor.text(f"bclkon241-go {token:08x}"))
        elif args.command in ("bclkon241-record", "bclkon241-require-pass"):
            if args.extra is not None:
                parser.error(f"{args.command} takes at most one output path")
            output = Path(args.argument or "bclkon241-record.bin").resolve()
            status, digest, size = read_bclkon241_record(monitor, output)
            print(status)
            print(f"saved {output} ({size} bytes sha256={digest})")
            if args.command == "bclkon241-require-pass" and "accepting=1" not in status:
                raise RuntimeError("BCLKON241 record was saved but is not an accepting PASS")
        elif args.command == "oss24172-go":
            if args.argument is None or args.extra is not None:
                parser.error("oss24172-go requires one hexadecimal token")
            try:
                token = int(args.argument, 16)
            except ValueError:
                parser.error("oss24172-go token must be hexadecimal")
            if token < 0 or token > 0xFFFFFFFF:
                parser.error("oss24172-go token must fit uint32")
            print(monitor.text(f"oss24172-go {token:08x}"))
        elif args.command in ("oss24172-record", "oss24172-require-pass"):
            if args.extra is not None:
                parser.error(f"{args.command} takes at most one output path")
            output = Path(args.argument or "oss24172-record.bin").resolve()
            status, digest, size = read_oss24172_record(monitor, output)
            print(status)
            print(f"saved {output} ({size} bytes sha256={digest})")
            if args.command == "oss24172-require-pass" and "accepting=1" not in status:
                raise RuntimeError("OSS24172 record was saved but is not an accepting PASS")
        elif args.command == "bclk172-go":
            if args.argument is None or args.extra is not None:
                parser.error("bclk172-go requires one hexadecimal token")
            try:
                token = int(args.argument, 16)
            except ValueError:
                parser.error("bclk172-go token must be hexadecimal")
            if token < 0 or token > 0xFFFFFFFF:
                parser.error("bclk172-go token must fit uint32")
            print(monitor.text(f"bclk172-go {token:08x}"))
        elif args.command in ("bclk172-record", "bclk172-require-pass"):
            if args.extra is not None:
                parser.error(f"{args.command} takes at most one output path")
            output = Path(args.argument or "bclk172-record.bin").resolve()
            status, digest, size = read_bclk172_record(monitor, output)
            print(status)
            print(f"saved {output} ({size} bytes sha256={digest})")
            if args.command == "bclk172-require-pass" and "accepting=1" not in status:
                raise RuntimeError("BCLK172 record was saved but is not an accepting PASS")
        elif args.command == "mclk172-go":
            if args.argument is None or args.extra is not None:
                parser.error("mclk172-go requires one hexadecimal token")
            try:
                token = int(args.argument, 16)
            except ValueError:
                parser.error("mclk172-go token must be hexadecimal")
            if token < 0 or token > 0xFFFFFFFF:
                parser.error("mclk172-go token must fit uint32")
            print(monitor.text(f"mclk172-go {token:08x}"))
        elif args.command in ("mclk172-record", "mclk172-require-pass"):
            if args.extra is not None:
                parser.error(f"{args.command} takes at most one output path")
            output = Path(args.argument or "mclk172-record.bin").resolve()
            status, digest, size = read_mclk172_record(monitor, output)
            print(status)
            print(f"saved {output} ({size} bytes sha256={digest})")
            if args.command == "mclk172-require-pass" and "accepting=1" not in status:
                raise RuntimeError("MCLK172 record was saved but is not an accepting PASS")
        elif args.command == "pll172-go":
            if args.argument is None or args.extra is not None:
                parser.error("pll172-go requires one hexadecimal token")
            try:
                token = int(args.argument, 16)
            except ValueError:
                parser.error("pll172-go token must be hexadecimal")
            if token < 0 or token > 0xFFFFFFFF:
                parser.error("pll172-go token must fit uint32")
            print(monitor.text(f"pll172-go {token:08x}"))
        elif args.command in ("pll172-record", "pll172-require-pass"):
            if args.extra is not None:
                parser.error(f"{args.command} takes at most one output path")
            output = Path(args.argument or "pll172-record.bin").resolve()
            status, digest, size = read_pll172_record(monitor, output)
            print(status)
            print(f"saved {output} ({size} bytes sha256={digest})")
            if args.command == "pll172-require-pass" and "accepting=1" not in status:
                raise RuntimeError("PLL172 record was saved but is not an accepting PASS")
        elif args.command == "key":
            if args.argument not in KEYS:
                parser.error(f"key must be one of: {', '.join(sorted(KEYS))}")
            print(monitor.text(f"key-{args.argument}"))
        elif args.command == "dump":
            output = Path(args.argument or "x5-framebuffer.png").resolve()
            rgb565 = monitor.dump_framebuffer()
            save_png(rgb565, output)
            digest = hashlib.sha256(rgb565).hexdigest()
            print(f"saved {output} ({LCD_WIDTH}x{LCD_HEIGHT}, rgb565 sha256={digest})")
        elif args.command == "hpfp-csv":
            if args.argument is None or args.extra is None:
                parser.error("hpfp-csv requires LABEL OUTPUT.csv")
            capture_headphone_fingerprints(
                monitor, args.argument, Path(args.extra).resolve())
        elif args.command == "hpfpa-csv":
            if args.argument is None or args.extra is None:
                parser.error("hpfpa-csv requires LABEL OUTPUT.csv")
            capture_active_headphone_fingerprints(
                monitor, args.argument, Path(args.extra).resolve())
        elif args.command == "hwstub":
            if args.argument is not None or args.extra is not None:
                parser.error("hwstub takes no argument")
            if monitor.is_debug:
                monitor.write("hwstub")
            else:
                monitor.device.ctrl_transfer(0x40, 0x5B, 0x4857, 0, b"",
                                             timeout=3000)
            print("hwstub jump requested")
        elif args.command == "fs-info":
            if args.argument is not None or args.extra is not None:
                parser.error("fs-info takes no argument")
            print(monitor.text("fs-info"))
        elif args.command == "fs-stat":
            if args.argument is None or args.extra is not None:
                parser.error("fs-stat requires one remote relative path")
            print(monitor.text(f"fs-stat {args.argument}"))
        elif args.command == "fs-mkdir":
            if args.argument is None or args.extra is not None:
                parser.error("fs-mkdir requires one remote relative path")
            print(monitor.text(f"fs-mkdir {args.argument}"))
        elif args.command == "put":
            if args.argument is None or args.extra is None:
                parser.error("put requires LOCAL_FILE REMOTE_RELATIVE_PATH")
            size, crc = monitor.put_file(args.argument, args.extra)
            print(f"uploaded {size} bytes (crc={crc:08x}) to {args.extra}")
        elif args.command == "sync":
            if args.argument is None:
                parser.error("sync requires LOCAL_DIRECTORY [REMOTE_RELATIVE_ROOT]")
            copied, skipped = monitor.sync_tree(args.argument, args.extra or "")
            print(f"sync complete: copied={copied} unchanged={skipped}")
        elif args.command == "themes":
            if args.argument is not None or args.extra is not None:
                parser.error("themes takes no argument")
            source = Path(__file__).resolve().parent / "themes"
            copied, skipped = monitor.sync_tree(source)
            print(f"theme sync complete: copied={copied} unchanged={skipped}")
    finally:
        try:
            monitor.close()
        except usb.core.USBError:
            pass


if __name__ == "__main__":
    try:
        main()
    except (OSError, RuntimeError, TimeoutError, usb.core.USBError) as error:
        raise SystemExit(f"x5-control: {error}") from None
