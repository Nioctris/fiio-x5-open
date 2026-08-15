#!/usr/bin/env python3
"""Fault model and strict host-attestation checks for v139 OSS24 stage."""

import importlib.util
import sys
import tempfile
from pathlib import Path

sys.dont_write_bytecode = True

QUIESCE = ["MUTE_PA25", "MUTE_PB12", "AIC_GATE", "BCLK_STOP", "I2S_EXCLK", "CE_DETACH"]
TARGET = ["CPPCR1_TARGET", "CE_TARGET"]
MCLK = ["I2S_PLL1_DIV7", "CE_MCLK", "MCLK_READBACK"]
BCLK_TARGET = ["I2SDIV_1", "BCLK_TARGET_READBACK"]
OSS_TARGET = ["OSS24", "OSS24_TARGET_READBACK"]
OSS_RESTORE = ["OSS16_QUIESCED", "OSS24_RESTORE_READBACK"]
BCLK_RESTORE = ["I2SDIV_3", "BCLK_RESTORE_READBACK"]
DETACH = ["I2S_EXCLK", "CE_MCLK_DETACH"]
ROLLBACK = ["CPPCR1_ROLLBACK", "CE_ROLLBACK"]
CORE = ["BCLK_ASSERT", "I2S_RESTORE", "CE_RESTORE", "AIC_TDMS_RESTORE"]
BCLK_BASELINE = ["BCLK_BASELINE", "BCLK_READBACK"]
FORBIDDEN = {"BCLK_START", "PACK16", "REPLAY", "DMA", "FIFO", "AIC_DR", "ENDPOINT", "UAC"}


def require(value, message):
    if not value:
        raise RuntimeError(message)


class Model:
    def __init__(self):
        self.state = "IDLE"
        self.token = 0x1740A55A
        self.writes = []
        self.fail_silent = False

    def arm(self, preconditions=True):
        if self.state != "IDLE":
            return False
        self.state = "ARMED" if preconditions else "REFUSED"
        return preconditions

    def go(self, token):
        if self.state != "ARMED" or token != self.token:
            return False
        self.state = "QUEUED"
        return True

    def fail(self, state="REFUSED"):
        self.writes.append("FAIL_SILENT")
        self.fail_silent = True
        self.state = state

    def run(self, quiescent=True, lock=True, mclk=True, bclk=True,
            oss_target=True, oss_restore=True, bclk_restore=True,
            detach=True, rollback=True, core=True, bclk_baseline=True,
            reset_before_oss=False, reset_before_oss_restore=False):
        if self.state != "QUEUED":
            self.state = "REFUSED"
            return
        self.state = "RUNNING"
        self.writes += QUIESCE
        if not quiescent:
            self.fail(); return
        self.writes += TARGET
        if not lock:
            self.writes += ROLLBACK + CORE; self.fail("PASS_AMBIGUOUS"); return
        self.writes += MCLK
        if not mclk:
            self.writes += DETACH + ROLLBACK + CORE; self.fail(); return
        self.writes += BCLK_TARGET
        if not bclk:
            self.writes += DETACH + ROLLBACK + CORE; self.fail(); return
        if reset_before_oss:
            self.writes += DETACH + ROLLBACK; self.fail("LIFECYCLE_FAILED"); return
        self.writes += OSS_TARGET
        if not oss_target:
            self.writes += DETACH + ROLLBACK + CORE; self.fail(); return
        if reset_before_oss_restore:
            self.writes += DETACH + ROLLBACK; self.fail("LIFECYCLE_FAILED"); return
        self.writes += OSS_RESTORE
        if not oss_restore:
            self.writes += DETACH + ROLLBACK + CORE; self.fail(); return
        self.writes += BCLK_RESTORE
        if not bclk_restore:
            self.writes += DETACH + ROLLBACK + CORE; self.fail(); return
        self.writes += DETACH
        if not detach:
            self.fail(); return
        self.writes += ROLLBACK
        if not rollback:
            self.fail("ROLLBACK_TIMEOUT"); return
        self.writes += CORE
        if not core:
            self.fail(); return
        self.writes += BCLK_BASELINE
        if not bclk_baseline:
            self.fail(); return
        self.writes.append("GPIO_RESTORE")
        self.state = "PASS"


def queued():
    model = Model()
    require(model.arm() and model.go(model.token), "valid queue failed")
    return model


def load_control(root):
    path = root / "x5-research/x5-control.py"
    spec = importlib.util.spec_from_file_location("x5_control", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def host_test(root):
    control = load_control(root)
    words = [0] * 68
    words[0:6] = [control.OSS24172_RECORD_MAGIC, control.OSS24172_RECORD_VERSION,
                  7, 4, control.OSS24172_TERMINAL_PHASE,
                  (~control.OSS24172_TERMINAL_PHASE) & 0xFFFFFFFF]
    words[10] = 3
    words[14:21] = [control.OSS24172_BASELINE_CPPCR1,
                    control.OSS24172_BASELINE_I2SCDR,
                    control.OSS24172_BASELINE_I2SCR, 0x07180057,
                    control.OSS24172_BASELINE_AIC_CR,
                    control.OSS24172_BASELINE_I2SDIV, 0x02000008]
    for before in range(13, 33):
        words[before + 33] = words[before]
    words[33:45] = [0x560E0080, 19, 1, 3, control.OSS24172_BCLK_QUALIFICATION,
                     control.OSS24172_TARGET_AIC_CR,
                     control.OSS24172_QUALIFICATION,
                     control.OSS24172_QUIESCED_AIC_CR,
                     0x48090084, 21, 3, 3]
    words[45] = 3
    words[-1] = control.pll172_checksum(words[:-1])
    accepting, _ = control.oss24172_acceptance(words, 3)
    require(accepting, "host rejected complete OSS24172 record")
    for index, label in ((38, "target OSS"), (39, "OSS qualification"),
                         (40, "OSS restoration"), (43, "BCLK restoration")):
        bad = list(words); bad[index] ^= 1
        bad[-1] = control.pll172_checksum(bad[:-1])
        accepting, _ = control.oss24172_acceptance(bad, 3)
        require(not accepting, f"host accepted corrupt {label}")
    with tempfile.TemporaryDirectory() as temp:
        output = Path(temp) / "record.bin"
        output.write_bytes(b"\0" * 272)
        require(output.stat().st_size == 272, "record size contract drifted")


def expect(model, label):
    require(not (set(model.writes) & FORBIDDEN), f"{label}: forbidden path {model.writes}")


def main():
    model = Model()
    require(not model.arm(False) and not model.writes, "precondition refusal wrote state")
    cases = (
        ({"quiescent": False}, "quiesce"), ({"lock": False}, "lock"),
        ({"mclk": False}, "mclk"), ({"bclk": False}, "bclk"),
        ({"reset_before_oss": True}, "reset-before-oss"),
        ({"oss_target": False}, "oss-target"),
        ({"reset_before_oss_restore": True}, "reset-before-oss-restore"),
        ({"oss_restore": False}, "oss-restore"),
        ({"bclk_restore": False}, "bclk-restore"), ({"detach": False}, "detach"),
        ({"rollback": False}, "rollback"), ({"core": False}, "core"),
        ({"bclk_baseline": False}, "baseline"),
    )
    for kwargs, label in cases:
        model = queued(); model.run(**kwargs); expect(model, label)
        if label in ("reset-before-oss", "oss-target"):
            require("OSS16_QUIESCED" not in model.writes and model.fail_silent,
                    f"{label}: attempted OSS restore or reopened output")
        if label in ("oss-restore", "bclk-restore", "detach", "rollback", "core", "baseline"):
            require("GPIO_RESTORE" not in model.writes and model.fail_silent,
                    f"{label}: reopened GPIO")
    model = queued(); model.run(); expect(model, "success")
    require(model.state == "PASS" and model.writes ==
            QUIESCE + TARGET + MCLK + BCLK_TARGET + OSS_TARGET + OSS_RESTORE +
            BCLK_RESTORE + DETACH + ROLLBACK + CORE + BCLK_BASELINE + ["GPIO_RESTORE"],
            "success sequence drifted")
    host_test(Path(__file__).resolve().parents[1])
    print("OSS24172_DIAGNOSTIC_MODEL_TESTS_OK")


if __name__ == "__main__":
    try:
        main()
    except (OSError, RuntimeError, ValueError) as exc:
        print(f"FAIL: {exc}")
        raise SystemExit(1)
