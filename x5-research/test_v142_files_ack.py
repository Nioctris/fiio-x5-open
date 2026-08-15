#!/usr/bin/env python3
"""Focused source/contract checks for the v142 recorder USB-storage ACK fix."""

from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "apps/fiiox5_usb_ui.c"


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


def source_contract() -> None:
    text = SOURCE.read_text()
    thread = function_body(text, "usb_recorder_thread")
    stop = function_body(text, "usb_recorder_stop_and_finalize")

    require("queue_init(&usb_recorder_queue, true);" in text,
            "recorder must remain an explicit USB broadcast consumer")
    require("queue_init(&usb_recorder_queue, false);" not in text,
            "v142 must not hide a disk-using recorder from USB broadcasts")

    connected = thread.find("if (event.id == SYS_USB_CONNECTED)")
    lock_files = thread.find("usb_recorder_storage_locked = true;", connected)
    cancel_start = thread.find("usb_recorder_status.state == USB_REC_STARTING", connected)
    cancel_state = thread.find("usb_recorder_publish_locked(USB_REC_ERROR", cancel_start)
    finish = thread.find("usb_recorder_stop_and_finalize", cancel_state)
    inactive = thread.find("active = false;", finish)
    ack = thread.find("usb_acknowledge(SYS_USB_CONNECTED_ACK, event.data);", connected)
    wait = thread.find("usb_wait_for_disconnect(&usb_recorder_queue);", ack)
    unlock_files = thread.find("usb_recorder_storage_locked = false;", wait)
    resume = thread.find("continue;", unlock_files)
    normal_drain = thread.find("if (active && event.id != USB_REC_EVENT_STOP")
    require(0 <= connected < lock_files < cancel_start < cancel_state < finish <
            inactive < ack < wait < unlock_files < resume < normal_drain,
            "Files must lock commands, cancel transients, close, ACK, and wait")
    require(thread.count("usb_recorder_stop_and_finalize") == 2,
            "USB connect and private STOP must share the same close/finalize path")

    start = function_body(text, "usb_recorder_start")
    start_lock = start.find("mutex_lock(&usb_recorder_mutex);")
    start_gate = start.find("!usb_recorder_storage_locked", start_lock)
    start_state = start.find("usb_recorder_publish_locked(USB_REC_STARTING", start_gate)
    start_post = start.find("queue_post(&usb_recorder_queue, USB_REC_EVENT_START", start_state)
    start_unlock = start.find("mutex_unlock(&usb_recorder_mutex);", start_post)
    require(0 <= start_lock < start_gate < start_state < start_post < start_unlock,
            "STARTING publication and queue post must be atomic against Files lock")

    stop_request = function_body(text, "usb_recorder_stop")
    stop_lock = stop_request.find("mutex_lock(&usb_recorder_mutex);")
    stop_gate = stop_request.find("!usb_recorder_storage_locked", stop_lock)
    stop_state = stop_request.find("usb_recorder_publish_locked(USB_REC_STOPPING", stop_gate)
    stop_post = stop_request.find("queue_post(&usb_recorder_queue, USB_REC_EVENT_STOP", stop_state)
    stop_unlock = stop_request.find("mutex_unlock(&usb_recorder_mutex);", stop_post)
    require(0 <= stop_lock < stop_gate < stop_state < stop_post < stop_unlock,
            "STOPPING publication and queue post must be atomic against Files lock")

    stop_capture = stop.find("usb_audio_record_stop();")
    drain = stop.find("usb_recorder_drain(")
    finalize = stop.find("usb_recorder_finalize(")
    close_state = stop.find("*fd = -1;")
    require(0 <= stop_capture < drain < finalize < close_state,
            "stop helper must stop capture, drain, finalize/close, then invalidate fd")
    require("*error = saved_errno;" in stop and
            "if (close(fd) < 0)" in function_body(text, "usb_recorder_finalize"),
            "finalization and close failures must be reported without leaking the file")


class RecorderModel:
    """Event/state model for command publication racing with Files."""

    def __init__(self, active: bool, finalize_ok: bool = True) -> None:
        self.active = active
        self.state = "ACTIVE" if active else "IDLE"
        self.fd_open = active
        self.finalize_ok = finalize_ok
        self.storage_locked = False
        self.trace: list[str] = []

    def publish_start_and_post(self) -> bool:
        if self.storage_locked or self.state in ("STARTING", "ACTIVE", "STOPPING"):
            self.trace.append("start-rejected")
            return False
        self.state = "STARTING"
        self.trace += ["publish-starting", "post-start"]
        return True

    def usb_connected(self, sequence: int) -> None:
        self.storage_locked = True
        self.trace.append("storage-lock")
        if not self.active and self.state in ("STARTING", "STOPPING"):
            self.state = "ERROR"
            self.trace.append("cancel-transient")
        if self.active:
            self.trace += ["capture-stop", "drain", "finalize", "close"]
            self.fd_open = False
            self.active = False
            self.state = "SAVED" if self.finalize_ok else "ERROR"
            if not self.finalize_ok:
                self.trace.append("publish-error")
        self.trace.append(f"ack:{sequence}")
        self.trace.append("wait-disconnect")

    def consume_private_start_while_files(self) -> None:
        require(self.storage_locked, "private command is consumed only in Files")
        self.trace.append("start-consumed-while-files")

    def usb_disconnected(self) -> None:
        self.storage_locked = False
        self.trace.append("disconnected")


def model_contract() -> None:
    idle = RecorderModel(active=False)
    idle.usb_connected(17)
    require(idle.trace == ["storage-lock", "ack:17", "wait-disconnect"],
            "idle recorder ACKs the exact request and waits")
    require(not idle.fd_open and idle.storage_locked,
            "idle recorder owns no file while Files is active")

    active = RecorderModel(active=True)
    active.usb_connected(23)
    require(active.trace.index("close") < active.trace.index("ack:23"),
            "active file closes before ACK")
    require(not active.publish_start_and_post(),
            "a new start is rejected after Files locks recorder commands")
    active.usb_disconnected()
    require(active.publish_start_and_post(),
            "a new start may be posted only after disconnect")

    # CONNECT was already ahead in the queue, while UI atomically published
    # STARTING and posted START before the recorder acquired the Files lock.
    raced = RecorderModel(active=False)
    require(raced.publish_start_and_post(), "pre-Files start is accepted")
    raced.usb_connected(29)
    raced.consume_private_start_while_files()
    require(raced.state == "ERROR" and not raced.fd_open,
            "discarded START reaches a terminal state instead of stale STARTING")
    raced.usb_disconnected()
    require(raced.publish_start_and_post(),
            "a canceled raced start can be retried after disconnect")

    failed = RecorderModel(active=True, finalize_ok=False)
    failed.usb_connected(31)
    require(not failed.fd_open and "publish-error" in failed.trace and
            failed.trace.index("publish-error") < failed.trace.index("ack:31"),
            "finalization failure still closes and reports before ACK")


if __name__ == "__main__":
    source_contract()
    model_contract()
    print("v142 Files ACK source/model checks passed")
