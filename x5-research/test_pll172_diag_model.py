#!/usr/bin/env python3
"""Executable fault-injection model for the v130 one-shot PLL172 contract."""

import importlib.util
import tempfile
from pathlib import Path

POLL_LIMIT = 1_000_000
TARGET = 0x560E0080
QUIESCE = ["MUTE_PA25", "MUTE_PB12", "AIC_GATE", "BCLK_STOP",
           "I2S_EXCLK", "CE_DETACH"]
TARGET_PATH = ["CPPCR1_TARGET", "CE_TARGET"]
ROLLBACK_PATH = ["CPPCR1_ROLLBACK", "CE_ROLLBACK"]
CORE_RESTORE = ["I2S_RESTORE", "CE_RESTORE", "AIC_RESTORE", "BCLK_RESTORE"]
ALLOWED_WRITES = set(QUIESCE + TARGET_PATH + ROLLBACK_PATH + CORE_RESTORE +
                     ["GPIO_RESTORE", "FAIL_SILENT"])
FORBIDDEN_WRITES = {"I2S_DIV", "AIC_I2SDIV", "DMA", "ENDPOINT", "FIFO", "AIC_DR"}


def require(value, message):
    if not value:
        raise RuntimeError(message)


class ProbeModel:
    def __init__(self):
        self.state = "IDLE"
        self.token = 0x1720A55A
        self.writes = []
        self.fail_silent = False
        self.generation = 3
        self.armed_generation = 3

    def arm(self, preconditions=True):
        if self.state != "IDLE":
            return False
        self.state = "ARMED"  # reservation is published first
        if not preconditions:
            self.state = "REFUSED"
            return False
        return True

    def go(self, token):
        if self.state != "ARMED" or token != self.token:
            return False
        self.state = "QUEUED"
        return True

    def usb_reset(self):
        self.generation += 1
        if self.writes:
            self.writes.append("FAIL_SILENT")
            self.fail_silent = True

    @staticmethod
    def qualify(samples, deadline=False):
        """Samples are (programming_matches, lock_high); second high is explicit."""
        polls = 0
        saw_low = False
        for index, (programming, high) in enumerate(samples):
            if polls >= POLL_LIMIT or deadline:
                break
            polls += 1
            if not programming:
                continue
            if not high:
                saw_low = True
                continue
            if index + 1 >= len(samples):
                return False, saw_low, polls
            second_programming, second_high = samples[index + 1]
            return bool(second_programming and second_high), saw_low, polls
        return False, saw_low, polls

    def run(self, queued_preconditions, target_samples, rollback_samples,
            quiescence_fail=None, core_restore_ok=True, gpio_restore_ok=True,
            reset_stage=None, saved_ie=True):
        if self.state != "QUEUED" or not queued_preconditions:
            self.state = "REFUSED"
            return
        self.state = "RUNNING"
        if reset_stage in ("armed", "queued", "during_capture"):
            self.generation += 1
            self.state = "REFUSED"
            return
        if not saved_ie:
            self.state = "REFUSED"
            return

        # The saved pre-mask IE state, not the deliberately cleared live IE,
        # qualifies the final check and first mute IRQ-masked edge.
        self.writes += QUIESCE[:2]
        if reset_stage == "after_first_mute":
            self.generation += 1
            self.writes.append("FAIL_SILENT")  # reset ISR after mutation edge
            self.fail_silent = True
        self.writes += QUIESCE[2:]
        if quiescence_fail or self.generation != self.armed_generation:
            self.writes.append("FAIL_SILENT")
            self.fail_silent = True
            self.state = "REFUSED"
            return
        if reset_stage == "before_target":
            self.usb_reset()  # ISR after readback's first generation sample
            self.writes.append("FAIL_SILENT")  # final masked target gate
            self.state = "LIFECYCLE_FAILED"
            return

        self.writes += TARGET_PATH
        target_ok, target_low, _ = self.qualify(target_samples)
        self.writes += ROLLBACK_PATH
        rollback_ok, rollback_low, _ = self.qualify(rollback_samples)
        if not rollback_ok:
            self.writes.append("FAIL_SILENT")
            self.fail_silent = True
            self.state = "ROLLBACK_TIMEOUT"
            return
        if reset_stage == "during_run":
            self.generation += 1
            self.writes += ["FAIL_SILENT", "FAIL_SILENT"]  # ISR + worker
            self.fail_silent = True
            self.state = "LIFECYCLE_FAILED"
            return
        self.writes += CORE_RESTORE
        if not core_restore_ok:
            self.writes.append("FAIL_SILENT")
            self.fail_silent = True
            self.state = "REFUSED"
            return
        self.writes.append("GPIO_RESTORE")
        if not gpio_restore_ok:
            self.writes.append("FAIL_SILENT")
            self.fail_silent = True
            self.state = "REFUSED"
            return
        if reset_stage == "before_terminal":
            self.generation += 1
            self.writes += ["FAIL_SILENT", "FAIL_SILENT"]  # ISR + publish check
            self.fail_silent = True
            self.state = "LIFECYCLE_FAILED"
        elif not target_ok:
            self.state = "TARGET_TIMEOUT"
        elif not target_low or not rollback_low:
            self.state = "PASS_AMBIGUOUS"
        else:
            self.state = "PASS"


def load_control_module(root):
    spec = importlib.util.spec_from_file_location(
        "x5_control", root / "x5-research/x5-control.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def host_parser_test(root):
    control = load_control_module(root)
    words = [0] * 63
    words[0] = 0x50313732
    words[1] = 1
    words[2] = 7
    words[3] = 4
    words[4] = 12
    words[5] = (~12) & 0xFFFFFFFF
    words[10] = 3
    words[14] = 0x480900C5  # exact accepted v130 inherited baseline
    words[33] = TARGET
    words[34] = 2
    words[36] = 3  # target low edge + stable second high
    words[37] = 0x48090084  # sanitized rollback programming
    words[38] = 2
    words[40] = 3  # rollback low edge + stable second high
    words[41] = 3  # terminal reset generation unchanged
    for before, after in zip(range(13, 33), range(42, 62)):
        words[after] = words[before]
    words[-1] = control.pll172_checksum(words[:-1])

    class FakeMonitor:
        def __init__(self, bad_chunk=False, busy=False, bad_status=False,
                     live_generation=3, reset_during_read=False):
            self.bad_chunk = bad_chunk
            self.busy = busy
            self.bad_status = bad_status
            self.live_generation = live_generation
            self.reset_during_read = reset_during_read
            self.status_calls = 0

        def text(self, command):
            if command == "pll172-status":
                if self.busy:
                    return "PLL172 BUSY state=3 phase=4 seq=7"
                self.status_calls += 1
                live_generation = self.live_generation
                if self.reset_during_read and self.status_calls > 1:
                    live_generation += 1
                sequence = 8 if self.bad_status else 7
                return (f"PLL172 TERMINAL valid=1 magic=50313732 version=1 "
                        f"seq={sequence} state=4 phase=12 inv={words[5]:08x} "
                        f"err=00000000 sum={words[-1]:08x} words=63 "
                        f"livegen={live_generation}")
            parts = command.split()
            require(parts[0] == "pll172-rec", "unexpected host command")
            offset, count = map(int, parts[1:])
            chunk = words[offset:offset + count]
            if self.bad_chunk and offset + count == len(words):
                chunk = list(chunk)
                chunk[-1] ^= 1
            payload = " ".join(f"{value:08x}" for value in chunk)
            return f"PLL172REC off={offset} {payload}"

    with tempfile.TemporaryDirectory() as tmp:
        output = Path(tmp) / "record.bin"
        status, _, size = control.read_pll172_record(FakeMonitor(), output)
        require(size == 252 and len(output.read_bytes()) == 252 and
                "accepting=1" in status,
                "host did not attest complete coherent accepting record")
        stale_status, _, _ = control.read_pll172_record(
            FakeMonitor(live_generation=4), output)
        require("accepting=0" in stale_status,
                "host accepted a post-terminal live reset")
        for bad in (FakeMonitor(bad_chunk=True), FakeMonitor(busy=True),
                    FakeMonitor(bad_status=True),
                    FakeMonitor(reset_during_read=True)):
            try:
                control.read_pll172_record(bad, output)
            except RuntimeError:
                pass
            else:
                raise RuntimeError("host accepted corrupt/nonterminal/incoherent evidence")


def queued_model(**kwargs):
    model = ProbeModel()
    require(model.arm() and model.go(model.token), "valid queue failed")
    model.run(True, [(True, False), (True, True), (True, True)],
              [(True, False), (True, True), (True, True)], **kwargs)
    return model


def assert_writes(model, expected, label):
    require(model.writes == expected, f"{label} write sequence: {model.writes}")
    require(model.writes and set(model.writes) <= ALLOWED_WRITES and
            not (set(model.writes) & FORBIDDEN_WRITES),
            f"{label} mutation allowlist violated")


def main():
    model = ProbeModel()
    require(not model.arm(False) and not model.writes,
            "arm precondition refusal performed MMIO")
    for stage in (None, "armed", "queued", "during_capture"):
        model = ProbeModel(); require(model.arm() and model.go(model.token), "queue")
        model.run(stage is not None, [], [], reset_stage=stage)
        require(model.state == "REFUSED" and not model.writes,
                f"{stage or 'queued refusal'} performed MMIO")
    model = ProbeModel(); model.arm(); model.go(model.token)
    model.run(True, [], [], saved_ie=False)
    require(model.state == "REFUSED" and not model.writes,
            "disabled saved IRQ state was not rejected before MMIO")

    success = queued_model()
    require(success.state == "PASS" and not success.fail_silent,
            "fresh two-sample locks did not pass")
    assert_writes(success, QUIESCE + TARGET_PATH + ROLLBACK_PATH +
                  CORE_RESTORE + ["GPIO_RESTORE"], "success")

    # Every safety-gate/readback fault refuses before the target and fails silent.
    for gate in ("PA25", "PB12", "AIC", "BCLK", "I2S", "DMA"):
        model = queued_model(quiescence_fail=gate)
        require(model.state == "REFUSED" and model.fail_silent and
                "CPPCR1_TARGET" not in model.writes,
                f"quiescence fault {gate} reached target")
        assert_writes(model, QUIESCE + ["FAIL_SILENT"], f"quiescence-{gate}")
    model = queued_model(reset_stage="after_first_mute")
    require("CPPCR1_TARGET" not in model.writes and model.fail_silent,
            "post-check reset reached target")
    pretarget_reset = queued_model(reset_stage="before_target")
    require(pretarget_reset.state == "LIFECYCLE_FAILED" and
            pretarget_reset.fail_silent and
            "CPPCR1_TARGET" not in pretarget_reset.writes,
            "reset after quiescence generation sample reached target")
    assert_writes(pretarget_reset, QUIESCE +
                  ["FAIL_SILENT", "FAIL_SILENT"], "pre-target-reset")

    # Programming mismatch and failed second samples cannot qualify either lock.
    for target_samples, rollback_samples, expected in (
        ([(True, True), (True, False)], [(True, False), (True, True), (True, True)],
         "TARGET_TIMEOUT"),
        ([(False, False), (False, True)], [(True, False), (True, True), (True, True)],
         "TARGET_TIMEOUT"),
        ([(True, False), (True, True), (True, True)], [(True, True), (False, True)],
         "ROLLBACK_TIMEOUT"),
        ([(True, False), (True, True), (True, True)], [(False, False), (False, True)],
         "ROLLBACK_TIMEOUT"),
    ):
        model = ProbeModel(); model.arm(); model.go(model.token)
        model.run(True, target_samples, rollback_samples)
        require(model.state == expected, "programming/second-sample fault accepted")

    # Stale highs are non-accepting; timeouts/restore faults have exact envelopes.
    model = ProbeModel(); model.arm(); model.go(model.token)
    model.run(True, [(True, True), (True, True)],
              [(True, False), (True, True), (True, True)])
    require(model.state == "PASS_AMBIGUOUS", "stale target high accepted")
    model = ProbeModel(); model.arm(); model.go(model.token)
    model.run(True, [(True, False), (True, True), (True, True)],
              [(True, True), (True, True)])
    require(model.state == "PASS_AMBIGUOUS", "stale rollback high accepted")

    target_timeout = ProbeModel(); target_timeout.arm(); target_timeout.go(target_timeout.token)
    target_timeout.run(True, [(True, False)],
                       [(True, False), (True, True), (True, True)])
    require(target_timeout.state == "TARGET_TIMEOUT", "target timeout policy")
    assert_writes(target_timeout, QUIESCE + TARGET_PATH + ROLLBACK_PATH +
                  CORE_RESTORE + ["GPIO_RESTORE"], "target-timeout")

    rollback_fail = ProbeModel(); rollback_fail.arm(); rollback_fail.go(rollback_fail.token)
    rollback_fail.run(True, [(True, False), (True, True), (True, True)],
                      [(True, False)])
    require(rollback_fail.state == "ROLLBACK_TIMEOUT" and rollback_fail.fail_silent,
            "rollback timeout containment")
    assert_writes(rollback_fail, QUIESCE + TARGET_PATH + ROLLBACK_PATH +
                  ["FAIL_SILENT"], "rollback-timeout")
    for args, expected in (({"core_restore_ok": False}, CORE_RESTORE),
                           ({"gpio_restore_ok": False}, CORE_RESTORE + ["GPIO_RESTORE"])):
        model = queued_model(**args)
        require(model.state == "REFUSED" and model.fail_silent,
                "restoration mismatch containment")
        assert_writes(model, QUIESCE + TARGET_PATH + ROLLBACK_PATH + expected +
                      ["FAIL_SILENT"], "restore-failure")
    lifecycle = queued_model(reset_stage="during_run")
    require(lifecycle.state == "LIFECYCLE_FAILED" and lifecycle.fail_silent and
            "I2S_RESTORE" not in lifecycle.writes,
            "running reset crossed the restore/unmute edge")
    assert_writes(lifecycle, QUIESCE + TARGET_PATH + ROLLBACK_PATH +
                  ["FAIL_SILENT", "FAIL_SILENT"], "running-reset")
    terminal_reset = queued_model(reset_stage="before_terminal")
    require(terminal_reset.state == "LIFECYCLE_FAILED" and
            terminal_reset.fail_silent,
            "pre-terminal reset was accepted")
    post_terminal = queued_model()
    post_terminal.usb_reset()
    require(post_terminal.state == "PASS" and post_terminal.fail_silent and
            post_terminal.writes[-1] == "FAIL_SILENT",
            "post-terminal reset did not reassert fail-silent")

    model = ProbeModel(); require(model.arm(), "arm")
    require(not model.go(0) and model.go(model.token) and
            not model.go(model.token) and not model.arm(),
            "one-shot/token state machine accepted a repeat")

    long_samples = [(True, False)] * (POLL_LIMIT + 1)
    ok, _, polls = ProbeModel.qualify(long_samples)
    require(not ok and polls == POLL_LIMIT, "poll cap failed")
    ok, _, polls = ProbeModel.qualify([(True, False), (True, True)], deadline=True)
    require(not ok and polls == 0, "deadline failed")

    host_parser_test(Path(__file__).resolve().parents[1])
    print("PLL172_DIAGNOSTIC_MODEL_TESTS_OK")


if __name__ == "__main__":
    try:
        main()
    except (OSError, RuntimeError, ValueError) as exc:
        print(f"FAIL: {exc}")
        raise SystemExit(1)
