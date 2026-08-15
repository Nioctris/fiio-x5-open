#!/usr/bin/env python3
"""Focused source/compiled/model checks for the v144 Files local exit."""

from pathlib import Path
import os
import re
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[1]
USB_SCREEN = ROOT / "apps/gui/usb_screen.c"
PREDICATE = ROOT / "apps/gui/fiiox5_usb_exit.h"
RECORDER = ROOT / "apps/fiiox5_usb_ui.c"


def require(condition: bool, message: str) -> None:
    if not condition:
        raise AssertionError(message)


def function_body(text: str, name: str) -> str:
    match = re.search(r"\b" + re.escape(name) + r"\s*\([^;]*?\)\s*\{", text, re.S)
    require(match is not None, f"missing function {name}")
    start = match.end() - 1
    depth = 0
    for pos in range(start, len(text)):
        if text[pos] == "{":
            depth += 1
        elif text[pos] == "}":
            depth -= 1
            if depth == 0:
                return text[start : pos + 1]
    raise AssertionError(f"unterminated function {name}")


def numeric_define(path: Path, name: str) -> int:
    text = path.read_text()
    match = re.search(r"^#define\s+" + re.escape(name) +
                      r"\s+\(?(0x[0-9a-fA-F]+|[0-9]+)\)?\s*$", text, re.M)
    require(match is not None, f"missing numeric define {name} in {path}")
    return int(match.group(1), 0)


def compiled_predicate_contract() -> None:
    """Compile the actual predicate with constants read from Rockbox headers."""
    button_h = ROOT / "firmware/export/button.h"
    target_h = (ROOT / "firmware/target/mips/ingenic_jz47xx/fiio_x5" /
                "button-target.h")
    queue_h = ROOT / "firmware/kernel/include/queue.h"

    values = {
        "BUTTON_SELECT": numeric_define(target_h, "BUTTON_SELECT"),
        "BUTTON_BACK": numeric_define(target_h, "BUTTON_BACK"),
        "BUTTON_SHORTCUT": numeric_define(target_h, "BUTTON_SHORTCUT"),
        "BUTTON_SCROLL_FWD": numeric_define(target_h, "BUTTON_SCROLL_FWD"),
        "BUTTON_REL": numeric_define(button_h, "BUTTON_REL"),
        "BUTTON_REPEAT": numeric_define(button_h, "BUTTON_REPEAT"),
        "BUTTON_REDRAW": numeric_define(button_h, "BUTTON_REDRAW"),
    }
    cls_bits = numeric_define(queue_h, "SYS_EVENT_CLS_BITS")
    usb_cls = numeric_define(queue_h, "SYS_EVENT_CLS_USB")
    power_cls = numeric_define(queue_h, "SYS_EVENT_CLS_POWER")
    cls_shift = 31 - cls_bits
    sys_event = 1 << 31
    values["SYS_TIMEOUT"] = sys_event
    values["SYS_USB_DISCONNECTED"] = sys_event | (usb_cls << cls_shift) | 2
    values["SYS_CHARGER_DISCONNECTED"] = sys_event | (power_cls << cls_shift) | 2

    defines = "\n".join(
        f"#define {name} ((int)0x{value:08x}u)"
        for name, value in values.items()
    )
    source = "#include <stdbool.h>\n" + defines + r'''
#include "apps/gui/fiiox5_usb_exit.h"

struct vector { int value; bool exits; };
int main(void)
{
    static const struct vector cases[] = {
        { BUTTON_BACK, false },
        { BUTTON_BACK | BUTTON_REPEAT, false },
        { BUTTON_BACK | BUTTON_REL, true },
        { BUTTON_SELECT, false },
        { BUTTON_SELECT | BUTTON_REPEAT, false },
        { BUTTON_SELECT | BUTTON_REL, true },
        { BUTTON_BACK | BUTTON_SELECT | BUTTON_REL, false },
        { BUTTON_BACK | BUTTON_REL | BUTTON_REPEAT, false },
        { BUTTON_SHORTCUT | BUTTON_REL, false },
        { BUTTON_SCROLL_FWD | BUTTON_REL, false },
        { BUTTON_REDRAW, false },
        { SYS_TIMEOUT, false },
        { SYS_USB_DISCONNECTED, false },
        { SYS_CHARGER_DISCONNECTED, false },
        { 0, false },
        { -1, false },
    };
    for (unsigned int i = 0; i < sizeof(cases) / sizeof(cases[0]); ++i)
        if (fiiox5_usb_exit_button(cases[i].value) != cases[i].exits)
            return (int)i + 1;
    return 0;
}
'''
    cc = os.environ.get("CC", "cc")
    with tempfile.TemporaryDirectory(prefix="v144-files-exit-") as tmp:
        src = Path(tmp) / "predicate.c"
        exe = Path(tmp) / "predicate"
        src.write_text(source)
        subprocess.run(
            [cc, "-std=c99", "-Wall", "-Wextra", "-Werror", "-I", str(ROOT),
             str(src), "-o", str(exe)],
            check=True,
        )
        subprocess.run([str(exe)], check=True)


def source_contract() -> None:
    text = USB_SCREEN.read_text()
    predicate = PREDICATE.read_text()
    handle = function_body(text, "handle_usb_events")
    run = function_body(text, "gui_usb_screen_run")
    recorder = function_body(RECORDER.read_text(), "usb_recorder_thread")

    require("button == (BUTTON_BACK | BUTTON_REL)" in predicate and
            "button == (BUTTON_SELECT | BUTTON_REL)" in predicate,
            "predicate must accept only exact Back/Select release expressions")
    require("BUTTON_REPEAT" not in predicate and "button &" not in predicate,
            "predicate must not accept repeats or button combinations")

    raw_guard = handle.find("#ifdef FIIO_X5_USB_MODE_SELECTOR")
    raw_read = handle.find("button = button_get_w_tmo(HZ/2);", raw_guard)
    generic_hid = handle.find("if (global_settings.usb_hid)", raw_read)
    exit_check = handle.find("fiiox5_usb_exit_button(button)", raw_read)
    mode_setting = handle.find("global_settings.usb_mode = USB_MODE_CHARGE;", exit_check)
    mode_request = handle.find("usb_set_mode(USB_MODE_CHARGE);", mode_setting)
    latch = handle.find("mode_changed = true;", mode_request)
    disconnect = handle.find("if (button == SYS_USB_DISCONNECTED)", raw_read)
    require(0 <= raw_guard < raw_read < generic_hid,
            "X5 Files raw input must precede and bypass the generic HID path")
    require(0 <= raw_read < disconnect < exit_check < mode_setting < mode_request < latch,
            "real disconnect handling and one-shot Charging request ordering changed")
    require("&& !mode_changed" in handle,
            "Back/center must latch no more than one mode transition")
    require(all(forbidden not in handle for forbidden in (
                "usb_acknowledge(", "SYS_USB_DISCONNECTED,", "disk_mount_all(",
                "disk_unmount_all(", "usb_release_exclusive_storage(")),
            "Files input loop must not ACK, fabricate disconnect, or own storage teardown")

    ack = run.find("usb_acknowledge(SYS_USB_CONNECTED_ACK, seqnum);")
    draw = run.find("usb_screens_draw(usb_screen_vps_ar);", ack)
    events = run.find("handle_usb_events(title);", draw)
    mode_save_block = run.find(
        "#ifdef FIIO_X5_USB_MODE_SELECTOR\n    if (mode_changed)\n"
        "        settings_save();", events)
    require(0 <= ack < draw < events < mode_save_block,
            "UI exact ACK must precede input and conditional mode persistence")
    require(run.count("if (mode_changed)") == 1,
            "Charging persistence must have exactly one candidate condition")
    require('"BACK/CENTER: MODES"' in text,
            "Files screen must advertise both local exit buttons")

    rec_connect = recorder.find("if (event.id == SYS_USB_CONNECTED)")
    rec_close = recorder.find("usb_recorder_stop_and_finalize", rec_connect)
    rec_ack = recorder.find("usb_acknowledge(SYS_USB_CONNECTED_ACK, event.data);", rec_close)
    rec_wait = recorder.find("usb_wait_for_disconnect(&usb_recorder_queue);", rec_ack)
    require(0 <= rec_connect < rec_close < rec_ack < rec_wait,
            "v142 recorder release/ACK/wait ordering must remain present")


class UsbLifecycleModel:
    """Queue-level model of ACK, mode-change, teardown and reconnect order."""

    def __init__(self) -> None:
        self.acks_remaining = 2       # foreground UI + recorder
        self.requested = True
        self.enabled = False
        self.host_present = True
        self.mode_change_latched = False
        self.mode_change_queued = False
        self.teardown_queued = False
        self.disconnect_pending = False
        self.disconnect_broadcasts = 0
        self.recorder_waiting = False
        self.recorder_released = False
        self.remounts = 0

    def ui_ack(self) -> None:
        self._ack()

    def recorder_close_ack_wait(self) -> None:
        self._ack()
        if self.disconnect_pending:
            self.disconnect_pending = False
            self.recorder_released = True
        else:
            self.recorder_waiting = True

    def _ack(self) -> None:
        require(self.acks_remaining > 0, "ACK count underflow")
        self.acks_remaining -= 1
        if self.acks_remaining == 0 and self.host_present and self.requested:
            self.enabled = True

    def local_release(self, button: str) -> None:
        require(button in ("back-release", "select-release"), "unexpected modeled exit")
        if self.mode_change_latched:
            return
        self.mode_change_latched = True
        self.mode_change_queued = True

    def process_mode_changed(self) -> None:
        require(self.mode_change_queued, "mode change was not queued")
        self.mode_change_queued = False
        self.host_present = False
        self.teardown_queued = True

    def process_teardown_release(self) -> None:
        require(self.teardown_queued, "teardown was not queued")
        self.teardown_queued = False
        self.requested = False
        if self.enabled:
            self.enabled = False
            self.remounts += 1
        if self.recorder_waiting:
            self.recorder_waiting = False
            self.recorder_released = True
        else:
            self.disconnect_pending = True
        self.disconnect_broadcasts += 1

    def reconnect_charge(self) -> None:
        require(self.disconnect_broadcasts == 1, "reconnect preceded real disconnect")
        self.host_present = True
        require(not self.requested, "Charging reconnect must not request Files storage")


def run_interleaving(recorder_position: int) -> UsbLifecycleModel:
    model = UsbLifecycleModel()
    model.ui_ack()
    model.local_release("back-release")
    model.local_release("select-release")  # ignored after the one-shot latch
    steps = [model.process_mode_changed, model.process_teardown_release,
             model.reconnect_charge]
    for index in range(4):
        if index == recorder_position:
            model.recorder_close_ack_wait()
        if index < len(steps):
            steps[index]()
    return model


def model_contract() -> None:
    # Recorder ACK before mode handling may enable Files, so teardown remounts.
    # At every later insertion point host/request state prevents late enable.
    for recorder_position in range(4):
        model = run_interleaving(recorder_position)
        require(model.acks_remaining == 0 and not model.requested and not model.enabled,
                f"ordering {recorder_position} stranded ACK/exclusive state")
        require(model.disconnect_broadcasts == 1 and model.recorder_released,
                f"ordering {recorder_position} did not release the disconnect waiter")
        expected_remounts = 1 if recorder_position == 0 else 0
        require(model.remounts == expected_remounts,
                f"ordering {recorder_position} remount count mismatch")
        require(not model.mode_change_queued and not model.teardown_queued,
                f"ordering {recorder_position} left manager work queued")


if __name__ == "__main__":
    compiled_predicate_contract()
    source_contract()
    model_contract()
    print("V144_FILES_EXIT_OK")
