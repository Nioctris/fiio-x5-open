#!/usr/bin/env python3
"""Fault model and host-attestation checks for v138 BCLK-divider stage."""

import importlib.util
import sys
import tempfile
from pathlib import Path

sys.dont_write_bytecode = True

TARGET = 0x560E0080
BASELINE_CPPCR1 = 0x480900C5
BASELINE_I2SCDR = 0xC000000E
BASELINE_I2SCR = 0x10
BASELINE_I2SDIV = 3
TARGET_I2SDIV = 1
QUIESCE = ["MUTE_PA25", "MUTE_PB12", "AIC_GATE", "BCLK_STOP",
           "I2S_EXCLK", "CE_DETACH"]
TARGET_PATH = ["CPPCR1_TARGET", "CE_TARGET"]
MCLK_PATH = ["I2S_PLL1_DIV7", "CE_MCLK", "MCLK_READBACK"]
BCLK_TARGET = ["I2SDIV_1", "BCLK_TARGET_READBACK"]
BCLK_RESTORE = ["I2SDIV_3", "BCLK_RESTORE_READBACK"]
MCLK_DETACH = ["I2S_EXCLK", "CE_MCLK_DETACH"]
ROLLBACK_PATH = ["CPPCR1_ROLLBACK", "CE_ROLLBACK"]
CORE_RESTORE_STOPPED = ["BCLK_ASSERT", "I2S_RESTORE", "CE_RESTORE", "AIC_RESTORE"]
BCLK_BASELINE_RESTORE = ["BCLK_BASELINE", "BCLK_READBACK"]
FORBIDDEN = {"BCLK_START", "OSS", "DMA", "FIFO", "ENDPOINT", "AIC_DR"}
ALLOWED = set(QUIESCE + TARGET_PATH + MCLK_PATH + BCLK_TARGET + BCLK_RESTORE +
              MCLK_DETACH + ROLLBACK_PATH + CORE_RESTORE_STOPPED +
              BCLK_BASELINE_RESTORE + ["GPIO_RESTORE", "FAIL_SILENT"])


def require(value, message):
    if not value:
        raise RuntimeError(message)


class BclkModel:
    def __init__(self):
        self.state = "IDLE"
        self.token = 0x1740A55A
        self.writes = []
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

    def fail(self, state="REFUSED"):
        self.writes.append("FAIL_SILENT")
        self.fail_silent = True
        self.state = state

    def run(self, quiescent=True, target_fresh=True, mclk_stable=True,
            bclk_target_stable=True, bclk_restore_stable=True,
            detach_ok=True, rollback_locked=True, core_restore_ok=True,
            bclk_baseline_ok=True, reset_before_divider=False,
            reset_before_restore=False):
        if self.state != "QUEUED":
            self.state = "REFUSED"
            return
        self.state = "RUNNING"
        self.writes += QUIESCE
        if not quiescent:
            self.fail()
            return
        self.writes += TARGET_PATH
        if not target_fresh:
            self.writes += ROLLBACK_PATH + CORE_RESTORE_STOPPED
            self.fail("PASS_AMBIGUOUS")
            return
        self.writes += MCLK_PATH
        if not mclk_stable:
            self.writes += MCLK_DETACH + ROLLBACK_PATH + CORE_RESTORE_STOPPED
            self.fail()
            return
        if reset_before_divider:
            self.writes += MCLK_DETACH + ROLLBACK_PATH
            self.fail("LIFECYCLE_FAILED")
            return
        self.writes += BCLK_TARGET
        if not bclk_target_stable:
            self.writes += MCLK_DETACH + ROLLBACK_PATH + CORE_RESTORE_STOPPED
            self.fail()
            return
        if reset_before_restore:
            self.writes += MCLK_DETACH + ROLLBACK_PATH
            self.fail("LIFECYCLE_FAILED")
            return
        self.writes += BCLK_RESTORE + MCLK_DETACH
        if not detach_ok:
            self.fail()
            return
        self.writes += ROLLBACK_PATH
        if not rollback_locked:
            self.fail("ROLLBACK_TIMEOUT")
            return
        self.writes += CORE_RESTORE_STOPPED
        if not bclk_restore_stable or not core_restore_ok:
            self.fail()
            return
        self.writes += BCLK_BASELINE_RESTORE
        if not bclk_baseline_ok:
            self.fail()
            return
        self.writes.append("GPIO_RESTORE")
        self.state = "PASS"


def queued():
    model = BclkModel()
    require(model.arm() and model.go(model.token), "valid queue failed")
    return model


def expect(model, state, label):
    require(model.state == state, f"{label}: state={model.state}")
    require(set(model.writes) <= ALLOWED and not (set(model.writes) & FORBIDDEN),
            f"{label}: forbidden write path {model.writes}")


def load_control(root):
    path = root / "x5-research/x5-control.py"
    spec = importlib.util.spec_from_file_location("x5_control", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def host_parser_test(root):
    control = load_control(root)
    words = [0] * 64
    words[0:6] = [control.BCLK172_RECORD_MAGIC,
                  control.BCLK172_RECORD_VERSION, 7, 4,
                  control.BCLK172_TERMINAL_PHASE,
                  (~control.BCLK172_TERMINAL_PHASE) & 0xFFFFFFFF]
    words[10] = 3
    words[14:17] = [BASELINE_CPPCR1, BASELINE_I2SCDR, BASELINE_I2SCR]
    words[19] = BASELINE_I2SDIV
    for before in range(13, 33):
        words[before + 30] = words[before]
    words[33:42] = [TARGET, 19, TARGET_I2SDIV, 3, 0x3F3F,
                     0x48090084, 21, BASELINE_I2SDIV, 3]
    words[42] = 3
    words[-1] = control.pll172_checksum(words[:-1])

    class Monitor:
        def __init__(self, bad_divider=False):
            self.bad_divider = bad_divider

        def text(self, command):
            if command == "bclk172-status":
                return ("BCLK172 TERMINAL valid=1 magic=42313732 version=1 seq=7 "
                        f"state=4 phase={words[4]} inv={words[5]:08x} "
                        f"err=00000000 sum={words[-1]:08x} words=64 livegen=3")
            parts = command.split()
            require(parts[0] == "bclk172-rec", "unexpected host command")
            offset, count = map(int, parts[1:])
            chunk = list(words[offset:offset + count])
            if self.bad_divider and offset <= 37 < offset + count:
                chunk[37 - offset] ^= 1
            return "BCLK172REC off={} {}".format(
                offset, " ".join(f"{word:08x}" for word in chunk))

    with tempfile.TemporaryDirectory() as temp:
        output = Path(temp) / "record.bin"
        status, _, size = control.read_bclk172_record(Monitor(), output)
        require(size == 256 and len(output.read_bytes()) == 256 and
                "accepting=1" in status,
                "host did not attest complete BCLK172 record")
        try:
            control.read_bclk172_record(Monitor(bad_divider=True), output)
        except RuntimeError:
            pass
        else:
            raise RuntimeError("host accepted incomplete divider qualification")
        rejected = list(words)
        rejected[35] = BASELINE_I2SDIV
        rejected[-1] = control.pll172_checksum(rejected[:-1])
        accepting, _ = control.bclk172_acceptance(rejected, 3)
        require(not accepting, "host accepted wrong target divider")


def main():
    model = BclkModel()
    require(not model.arm(False) and not model.writes,
            "precondition refusal wrote hardware state")

    model = queued(); model.run(quiescent=False)
    expect(model, "REFUSED", "quiescence-failure")
    require("CPPCR1_TARGET" not in model.writes and model.fail_silent,
            "quiescence failure reached target")

    model = queued(); model.run(target_fresh=False)
    expect(model, "PASS_AMBIGUOUS", "stale-target")
    require("I2SDIV_1" not in model.writes and "BCLK_BASELINE" not in model.writes and
            "GPIO_RESTORE" not in model.writes and model.fail_silent,
            "stale target lock reached divider or restoration")

    model = queued(); model.run(mclk_stable=False)
    expect(model, "REFUSED", "mclk-failure")
    require("I2SDIV_1" not in model.writes and model.fail_silent,
            "failed MCLK stage reached divider")

    model = queued(); model.run(reset_before_divider=True)
    expect(model, "LIFECYCLE_FAILED", "reset-before-divider")
    require("I2SDIV_1" not in model.writes and model.fail_silent,
            "reset before divider still wrote divider")

    model = queued(); model.run(bclk_target_stable=False)
    expect(model, "REFUSED", "divider-target-failure")
    require("I2SDIV_3" not in model.writes and "BCLK_BASELINE" not in model.writes and
            "GPIO_RESTORE" not in model.writes and model.fail_silent,
            "unqualified target divider restored BCLK or GPIO")

    model = queued(); model.run(reset_before_restore=True)
    expect(model, "LIFECYCLE_FAILED", "reset-before-divider-restore")
    require("I2SDIV_3" not in model.writes and model.fail_silent,
            "reset before divider restore attempted another write")

    model = queued(); model.run(bclk_restore_stable=False)
    expect(model, "REFUSED", "divider-restore-failure")
    require("BCLK_BASELINE" not in model.writes and "GPIO_RESTORE" not in model.writes and
            model.fail_silent, "failed divider restoration reopened BCLK or GPIO")

    model = queued(); model.run(detach_ok=False)
    expect(model, "REFUSED", "mclk-detach-failure")
    require("BCLK_BASELINE" not in model.writes and "GPIO_RESTORE" not in model.writes and
            model.fail_silent, "failed MCLK detach reopened BCLK or GPIO")

    model = queued(); model.run(rollback_locked=False)
    expect(model, "ROLLBACK_TIMEOUT", "rollback-timeout")
    require("BCLK_BASELINE" not in model.writes and "GPIO_RESTORE" not in model.writes and
            model.fail_silent, "rollback timeout reopened BCLK or GPIO")

    model = queued(); model.run(core_restore_ok=False)
    expect(model, "REFUSED", "stopped-core-restore-failure")
    require("BCLK_BASELINE" not in model.writes and model.fail_silent,
            "failed stopped-core restoration reopened BCLK")

    model = queued(); model.run(bclk_baseline_ok=False)
    expect(model, "REFUSED", "baseline-stpbk-failure")
    require("GPIO_RESTORE" not in model.writes and model.fail_silent,
            "failed baseline STPBK readback reopened GPIO")

    model = queued(); model.run()
    expect(model, "PASS", "success")
    require(model.writes == QUIESCE + TARGET_PATH + MCLK_PATH + BCLK_TARGET +
            BCLK_RESTORE + MCLK_DETACH + ROLLBACK_PATH +
            CORE_RESTORE_STOPPED + BCLK_BASELINE_RESTORE + ["GPIO_RESTORE"],
            f"success write sequence drifted: {model.writes}")

    host_parser_test(Path(__file__).resolve().parents[1])
    print("BCLK172_DIAGNOSTIC_MODEL_TESTS_OK")


if __name__ == "__main__":
    try:
        main()
    except (OSError, RuntimeError, ValueError) as exc:
        print(f"FAIL: {exc}")
        raise SystemExit(1)
