#!/usr/bin/env python3
"""Fault-injection model and host-attestation checks for the MCLK-only stage."""

import importlib.util
import sys
import tempfile
from pathlib import Path

sys.dont_write_bytecode = True

TARGET = 0x560E0080
BASELINE_CPPCR1 = 0x480900C5
BASELINE_I2SCDR = 0xC000000E
MCLK_I2SCDR = 0xC0000006
BASELINE_I2SCR = 0x10
QUIESCE = ["MUTE_PA25", "MUTE_PB12", "AIC_GATE", "BCLK_STOP",
           "I2S_EXCLK", "CE_DETACH"]
TARGET_PATH = ["CPPCR1_TARGET", "CE_TARGET"]
MCLK_PATH = ["I2S_PLL1_DIV7", "CE_MCLK", "MCLK_READBACK"]
MCLK_DETACH = ["I2S_EXCLK", "CE_MCLK_DETACH"]
ROLLBACK_PATH = ["CPPCR1_ROLLBACK", "CE_ROLLBACK"]
CORE_RESTORE_STOPPED = ["BCLK_ASSERT", "I2S_RESTORE", "CE_RESTORE", "AIC_RESTORE"]
BCLK_BASELINE_RESTORE = ["BCLK_BASELINE", "BCLK_READBACK"]
FORBIDDEN = {"BCLK_DIV", "BCLK_START", "OSS", "DMA", "FIFO", "ENDPOINT", "AIC_DR"}
ALLOWED = set(QUIESCE + TARGET_PATH + MCLK_PATH + MCLK_DETACH +
              ROLLBACK_PATH + CORE_RESTORE_STOPPED + BCLK_BASELINE_RESTORE +
              ["GPIO_RESTORE", "FAIL_SILENT"])


def require(value, message):
    if not value:
        raise RuntimeError(message)


class MclkModel:
    def __init__(self):
        self.state = "IDLE"
        self.token = 0x1740A55A
        self.writes = []
        self.mclk_qualification = 0
        self.fail_silent = False

    def arm(self, preconditions=True):
        if self.state != "IDLE":
            return False
        self.state = "ARMED"
        if not preconditions:
            self.state = "REFUSED"
            return False
        return True

    def go(self, token):
        if self.state != "ARMED" or token != self.token:
            return False
        self.state = "QUEUED"
        return True

    def run(self, quiescent=True, target_fresh=True, mclk_stable=True,
            detach_ok=True, rollback_locked=True, core_restore_ok=True,
            bclk_restore_ok=True, reset_before_mclk=False):
        if self.state != "QUEUED":
            self.state = "REFUSED"
            return
        self.state = "RUNNING"
        self.writes += QUIESCE
        if not quiescent:
            self.writes.append("FAIL_SILENT")
            self.fail_silent = True
            self.state = "REFUSED"
            return
        self.writes += TARGET_PATH
        if reset_before_mclk:
            self.writes.append("FAIL_SILENT")
            self.fail_silent = True
            self.writes += ROLLBACK_PATH
            self.state = "LIFECYCLE_FAILED"
            return
        if target_fresh:
            self.writes += MCLK_PATH
            self.mclk_qualification = 0xF if mclk_stable else 0x5
            self.writes += MCLK_DETACH
            if not detach_ok:
                self.mclk_qualification = 0
        self.writes += ROLLBACK_PATH
        if not rollback_locked:
            self.writes.append("FAIL_SILENT")
            self.fail_silent = True
            self.state = "ROLLBACK_TIMEOUT"
            return
        self.writes += CORE_RESTORE_STOPPED
        if not core_restore_ok:
            self.writes.append("FAIL_SILENT")
            self.fail_silent = True
            self.state = "REFUSED"
            return
        if not target_fresh:
            self.writes.append("FAIL_SILENT")
            self.fail_silent = True
            self.state = "PASS_AMBIGUOUS"
            return
        if self.mclk_qualification != 0xF:
            self.writes.append("FAIL_SILENT")
            self.fail_silent = True
            self.state = "REFUSED"
            return
        self.writes += BCLK_BASELINE_RESTORE
        if not bclk_restore_ok:
            self.writes.append("FAIL_SILENT")
            self.fail_silent = True
            self.state = "REFUSED"
            return
        self.writes.append("GPIO_RESTORE")
        self.state = "PASS"


def load_control(root):
    path = root / "x5-research/x5-control.py"
    spec = importlib.util.spec_from_file_location("x5_control", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def host_parser_test(root):
    control = load_control(root)
    words = [0] * 64
    words[0] = control.MCLK172_RECORD_MAGIC
    words[1] = control.MCLK172_RECORD_VERSION
    words[2] = 7
    words[3] = 4
    words[4] = control.MCLK172_TERMINAL_PHASE
    words[5] = (~words[4]) & 0xFFFFFFFF
    words[10] = 3
    words[14] = BASELINE_CPPCR1
    words[15] = BASELINE_I2SCDR
    words[16] = BASELINE_I2SCR
    words[33] = TARGET
    words[34] = 19
    words[36] = 3
    words[37] = 0xF
    words[38] = 0x48090084
    words[39] = 21
    words[41] = 3
    words[42] = 3
    for before in range(13, 33):
        words[before + 30] = words[before]
    words[-1] = control.pll172_checksum(words[:-1])

    class Monitor:
        def __init__(self, bad_mclk=False):
            self.bad_mclk = bad_mclk

        def text(self, command):
            if command == "mclk172-status":
                return ("MCLK172 TERMINAL valid=1 magic=4d313734 version=2 seq=7 "
                        f"state=4 phase={words[4]} inv={words[5]:08x} "
                        f"err=00000000 sum={words[-1]:08x} words=64 livegen=3")
            parts = command.split()
            require(parts[0] == "mclk172-rec", "unexpected host command")
            offset, count = map(int, parts[1:])
            chunk = list(words[offset:offset + count])
            if self.bad_mclk and offset <= 37 < offset + count:
                chunk[37 - offset] ^= 1
            return "MCLK172REC off={} {}".format(
                offset, " ".join(f"{word:08x}" for word in chunk))

    with tempfile.TemporaryDirectory() as temp:
        output = Path(temp) / "record.bin"
        status, _, size = control.read_mclk172_record(Monitor(), output)
        require(size == 256 and len(output.read_bytes()) == 256 and
                "accepting=1" in status,
                "host did not attest the complete MCLK172 record")
        try:
            control.read_mclk172_record(Monitor(bad_mclk=True), output)
        except RuntimeError:
            pass
        else:
            raise RuntimeError("host accepted a mismatched record chunk")
        rejected = list(words)
        rejected[37] = 0x7
        rejected[-1] = control.pll172_checksum(rejected[:-1])
        accepting, _ = control.mclk172_acceptance(rejected, 3)
        require(not accepting, "host accepted incomplete BCLK-stop/MCLK evidence")


def expect(model, state, label):
    require(model.state == state, f"{label}: state={model.state}")
    require(set(model.writes) <= ALLOWED and not (set(model.writes) & FORBIDDEN),
            f"{label}: forbidden write path {model.writes}")


def queued():
    model = MclkModel()
    require(model.arm() and model.go(model.token), "valid queue failed")
    return model


def main():
    model = MclkModel()
    require(not model.arm(False) and not model.writes,
            "precondition refusal wrote hardware state")

    model = queued(); model.run(quiescent=False)
    expect(model, "REFUSED", "quiescence-failure")
    require("CPPCR1_TARGET" not in model.writes and model.fail_silent,
            "quiescence failure reached target")

    model = queued(); model.run(reset_before_mclk=True)
    expect(model, "LIFECYCLE_FAILED", "pre-mclk-reset")
    require("I2S_PLL1_DIV7" not in model.writes and model.fail_silent,
            "reset before MCLK stage still enabled MCLK")

    model = queued(); model.run(target_fresh=False)
    expect(model, "PASS_AMBIGUOUS", "stale-target")
    require("I2S_PLL1_DIV7" not in model.writes and
            "BCLK_BASELINE" not in model.writes and
            "GPIO_RESTORE" not in model.writes and model.fail_silent,
            "stale target lock did not retain full fail-silent state")

    model = queued(); model.run(mclk_stable=False)
    expect(model, "REFUSED", "mclk-readback-failure")
    require(model.fail_silent and "BCLK_BASELINE" not in model.writes and
            "GPIO_RESTORE" not in model.writes,
            "unqualified MCLK reopened BCLK or an analog latch")

    model = queued(); model.run(detach_ok=False)
    expect(model, "REFUSED", "mclk-detach-failure")
    require(model.fail_silent, "detach failure did not fail silent")

    model = queued(); model.run(rollback_locked=False)
    expect(model, "ROLLBACK_TIMEOUT", "rollback-failure")
    require(model.fail_silent, "rollback failure did not fail silent")

    model = queued(); model.run(core_restore_ok=False)
    expect(model, "REFUSED", "stopped-core-restore-failure")
    require(model.fail_silent and "BCLK_BASELINE" not in model.writes,
            "failed stopped-core restoration reopened BCLK")

    model = queued(); model.run(bclk_restore_ok=False)
    expect(model, "REFUSED", "bclk-baseline-readback-failure")
    require(model.fail_silent and "GPIO_RESTORE" not in model.writes,
            "failed BCLK baseline readback reopened analog latches")

    model = queued(); model.run()
    expect(model, "PASS", "success")
    require(model.writes == QUIESCE + TARGET_PATH + MCLK_PATH + MCLK_DETACH +
            ROLLBACK_PATH + CORE_RESTORE_STOPPED + BCLK_BASELINE_RESTORE +
            ["GPIO_RESTORE"],
            f"success write sequence drifted: {model.writes}")

    root = Path(__file__).resolve().parents[1]
    host_parser_test(root)
    print("MCLK172_DIAGNOSTIC_MODEL_TESTS_OK")


if __name__ == "__main__":
    try:
        main()
    except (OSError, RuntimeError, ValueError) as exc:
        print(f"FAIL: {exc}")
        raise SystemExit(1)
