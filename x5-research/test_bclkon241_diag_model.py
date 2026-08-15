#!/usr/bin/env python3
"""Fault model and strict host-attestation checks for v140 BCLKON241."""

import importlib.util
import struct
import sys
import tempfile
from pathlib import Path

sys.dont_write_bytecode = True

QUIESCE = ["MUTE_PA25", "MUTE_PB12", "AIC_GATE", "BCLK_STOP", "I2S_EXCLK", "CE_DETACH"]
TARGET = ["CPPCR1_TARGET", "CE_TARGET"]
MCLK = ["I2S_PLL1_DIV7", "CE_MCLK", "MCLK_READBACK"]
BCLK_DIV = ["I2SDIV_1", "BCLK_DIV_READBACK"]
OSS = ["OSS24", "OSS24_READBACK"]
BCLK_ON = ["BCLK_ON", "BCLK_ON_READBACK"]
BCLK_STOP = ["BCLK_STOP", "BCLK_STOP_READBACK"]
OSS_RESTORE = ["OSS16_QUIESCED", "OSS16_READBACK"]
BCLK_RESTORE = ["I2SDIV_3", "BCLK_RESTORE_READBACK"]
DETACH = ["I2S_EXCLK", "CE_MCLK_DETACH"]
ROLLBACK = ["CPPCR1_ROLLBACK", "CE_ROLLBACK"]
CORE = ["BCLK_ASSERT", "I2S_RESTORE", "CE_RESTORE", "AIC_TDMS_RESTORE"]
BCLK_BASELINE = ["BCLK_BASELINE", "BCLK_READBACK"]
FORBIDDEN = {"TDMS_ON", "REPLAY", "DMA", "FIFO", "AIC_DR", "PACK16", "ENDPOINT", "UAC", "STORAGE", "NAND"}


def require(value, message):
    if not value:
        raise RuntimeError(message)


class Model:
    def __init__(self):
        self.state = "IDLE"
        self.token = 0x1740A55A
        self.writes = []
        self.fail_silent = False

    def arm(self, okay=True):
        if self.state != "IDLE":
            return False
        self.state = "ARMED" if okay else "REFUSED"
        return okay

    def go(self, token):
        if self.state != "ARMED" or token != self.token:
            return False
        self.state = "QUEUED"
        return True

    def fail(self, state="REFUSED"):
        self.writes.append("FAIL_SILENT")
        self.fail_silent = True
        self.state = state

    def run(self, *, bclk_on=True, bclk_stop=True, reset_before_on=False,
            reset_before_stop=False, status_ok=True, pinmux_ok=True):
        if self.state != "QUEUED":
            self.state = "REFUSED"; return
        self.state = "RUNNING"; self.writes += QUIESCE + TARGET + MCLK + BCLK_DIV + OSS
        if reset_before_on:
            self.writes += DETACH + ROLLBACK; self.fail("LIFECYCLE_FAILED"); return
        self.writes += BCLK_ON
        if not bclk_on or not status_ok or not pinmux_ok:
            self.writes += DETACH + ROLLBACK + CORE; self.fail(); return
        if reset_before_stop:
            self.writes += DETACH + ROLLBACK; self.fail("LIFECYCLE_FAILED"); return
        self.writes += BCLK_STOP
        if not bclk_stop:
            self.writes += DETACH + ROLLBACK + CORE; self.fail(); return
        self.writes += OSS_RESTORE + BCLK_RESTORE + DETACH + ROLLBACK + CORE + BCLK_BASELINE
        self.writes.append("GPIO_RESTORE"); self.state = "PASS"


def load_control(root):
    path = root / "x5-research/x5-control.py"
    spec = importlib.util.spec_from_file_location("x5_control", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def host_test(root):
    c = load_control(root)
    words = [0] * 80
    words[0:6] = [c.BCLKON241_RECORD_MAGIC, c.BCLKON241_RECORD_VERSION,
                  7, 4, c.BCLKON241_TERMINAL_PHASE,
                  (~c.BCLKON241_TERMINAL_PHASE) & 0xFFFFFFFF]
    words[10] = 3
    words[14:22] = [c.BCLKON241_BASELINE_CPPCR1, c.BCLKON241_BASELINE_I2SCDR,
                    c.BCLKON241_BASELINE_I2SCR, 0x07180057,
                    c.BCLKON241_BASELINE_AIC_CR, c.BCLKON241_BASELINE_I2SDIV,
                    0x02000008, 0]
    words[33] = c.BCLKON241_I2S_PIN_STATE
    words[34:56] = [0x560E0080, 19, 1, 3, c.BCLKON241_BCLK_QUALIFICATION,
                     c.BCLKON241_TARGET_AIC_CR, c.BCLKON241_OSS_QUALIFICATION,
                     0x10, c.BCLKON241_TARGET_AIC_CR, 0x02000008, 0,
                     c.BCLKON241_STAGE_QUALIFICATION,
                     0x1010, c.BCLKON241_TARGET_AIC_CR, 0x02000008, 0,
                     c.BCLKON241_STAGE_QUALIFICATION,
                     c.BCLKON241_QUIESCED_AIC_CR, 0x48090084, 21, 3, 3]
    words[56] = 3
    for before in range(13, 34):
        words[before + 44] = words[before]
    words[-1] = c.pll172_checksum(words[:-1])
    accepting, _ = c.bclkon241_acceptance(words, 3)
    require(accepting, "host rejected complete BCLKON241 record")

    status = (
        "BCLKON241 TERMINAL valid=1 magic=42323431 version=1 "
        f"seq={words[2]} state={words[3]} phase={words[4]} "
        f"inv={words[5]:08x} err={words[7]:08x} sum={words[-1]:08x} "
        f"words={len(words)} livegen={words[10]}"
    )

    class FakeMonitor:
        def __init__(self, mutate=None, uppercase_words=False):
            self.mutate = mutate
            self.uppercase_words = uppercase_words

        def text(self, command):
            if command == "bclkon241-status":
                return status
            prefix = "bclkon241-rec "
            if not command.startswith(prefix):
                raise RuntimeError(f"unexpected fake BCLKON241 command: {command}")
            _, offset, count = command.split(" ")
            offset, count = int(offset), int(count)
            word_format = "08X" if self.uppercase_words else "08x"
            reply = (f"BCLKON241REC off={offset} " +
                     " ".join(format(word, word_format)
                              for word in words[offset:offset + count]))
            return self.mutate(reply) if self.mutate else reply

    with tempfile.TemporaryDirectory() as directory:
        output = Path(directory) / "record.bin"
        _, _, size = c.read_bclkon241_record(FakeMonitor(), output)
        require(size == 320 and output.read_bytes() == struct.pack("<80I", *words),
                "canonical fake BCLKON241 record retrieval was not accepted")
        upper_output = Path(directory) / "upper.bin"
        _, _, upper_size = c.read_bclkon241_record(
            FakeMonitor(uppercase_words=True), upper_output)
        require(upper_size == 320 and upper_output.read_bytes() == struct.pack("<80I", *words),
                "uppercase canonical BCLKON241 record retrieval was not accepted")
        for label, mutate in (
                ("plus", lambda reply: reply.replace("42323431", "+42323431", 1)),
                ("prefix", lambda reply: reply.replace("42323431", "0x42323431", 1)),
                ("short", lambda reply: reply.replace("42323431", "4232431", 1)),
                ("extra-space", lambda reply: reply.replace(" off=0 ", " off=0  ", 1)),
                ("tab", lambda reply: reply.replace(" off=0 ", " off=0\t", 1)),
                ("trailing", lambda reply: reply + " ")):
            output = Path(directory) / f"{label}.bin"
            try:
                c.read_bclkon241_record(FakeMonitor(mutate), output)
            except RuntimeError:
                require(not output.exists(),
                        f"{label} record wrote output before framing rejection")
            else:
                raise RuntimeError(f"host accepted noncanonical BCLKON241 {label} word framing")

    for index, label in ((33, "pinmux"), (41, "BCLK-on gate"),
                         (44, "BCLK-on I2S data-busy status"),
                         (45, "BCLK-on qualification"), (46, "BCLK-stop gate"),
                         (49, "BCLK-stop I2S data-busy status"),
                         (50, "BCLK-stop qualification"), (63, "final divider")):
        bad = list(words)
        if index in (44, 49):
            bad[index] |= 0x10
        else:
            bad[index] ^= 1
        bad[-1] = c.pll172_checksum(bad[:-1])
        accepting, _ = c.bclkon241_acceptance(bad, 3)
        require(not accepting, f"host accepted corrupt {label}")


def main():
    model = Model()
    require(not model.arm(False) and not model.writes, "precondition refusal wrote state")
    for kwargs, label in (
        ({"reset_before_on": True}, "reset-before-on"),
        ({"bclk_on": False}, "bclk-on"), ({"status_ok": False}, "status"),
        ({"pinmux_ok": False}, "pinmux"),
        ({"reset_before_stop": True}, "reset-before-stop"),
        ({"bclk_stop": False}, "bclk-stop"),
    ):
        model = Model(); require(model.arm() and model.go(model.token), f"{label}: queue")
        model.run(**kwargs)
        require(not (set(model.writes) & FORBIDDEN) and model.fail_silent and
                "GPIO_RESTORE" not in model.writes, f"{label}: unsafe failure path")
    model = Model(); require(model.arm() and model.go(model.token), "success queue")
    model.run()
    require(model.state == "PASS" and model.writes ==
            QUIESCE + TARGET + MCLK + BCLK_DIV + OSS + BCLK_ON + BCLK_STOP +
            OSS_RESTORE + BCLK_RESTORE + DETACH + ROLLBACK + CORE +
            BCLK_BASELINE + ["GPIO_RESTORE"], "success sequence drifted")
    host_test(Path(__file__).resolve().parents[1])
    print("BCLKON241_DIAGNOSTIC_MODEL_TESTS_OK")


if __name__ == "__main__":
    try:
        main()
    except (OSError, RuntimeError, ValueError) as exc:
        print(f"FAIL: {exc}")
        raise SystemExit(1)
