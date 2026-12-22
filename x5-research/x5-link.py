#!/usr/bin/env python3
"""Send bounded now-playing metadata to the FiiO X5 DAC HID interface.

Normal device access needs the Python ``hid``/hidapi package. Packet generation,
``self-test``, and ``snapshot --dry-run`` have no external dependency and do not
open USB.
"""

from __future__ import annotations

import argparse
import asyncio
from dataclasses import dataclass, replace
import json
import struct
import sys
import time
from typing import Iterable, Sequence

VID = 0x0525
PID_DAC_LINK = 0xA4C0
PID_DAC_LINK_ADAPTIVE = 0xA4B6  # up to v142pure
USAGE_PAGE_X5_LINK = 0xFF31
REPORT_ID = 4
AUDIO_DIAG_REPORT_ID = 5
REPORT_SIZE = 64
AUDIO_DIAG_MAGIC = 0x41
AUDIO_DIAG_VERSION = 1
PAYLOAD_OFFSET = 10
PAYLOAD_SIZE = REPORT_SIZE - PAYLOAD_OFFSET
MAGIC = 0x58
VERSION = 1

OP_RESET = 1
OP_TEXT = 2
OP_STATE = 3
OP_COMMIT = 4

FIELD_TITLE = 1
FIELD_ARTIST = 2
FIELD_ALBUM = 3
FIELD_FILENAME = 4
FIELD_SOURCE = 5

STATE_PLAYING = 0x01
STATE_PAUSED = 0x02
STATE_STOPPED = 0x04

STATUS_NAMES = {
    0: "ok",
    1: "bad-report",
    2: "bad-version",
    3: "bad-opcode",
    4: "bad-sequence",
    5: "bad-field",
    6: "bad-offset",
    7: "too-long",
    8: "bad-text",
}

FIELD_LIMITS = {
    FIELD_TITLE: 95,
    FIELD_ARTIST: 63,
    FIELD_ALBUM: 63,
    FIELD_FILENAME: 127,
    FIELD_SOURCE: 47,
}


@dataclass(frozen=True)
class Metadata:
    title: str = ""
    artist: str = ""
    album: str = ""
    filename: str = ""
    source: str = ""
    duration_ms: int = 0
    position_ms: int = 0
    track_number: int = 0
    disc_number: int = 0
    state: int = STATE_STOPPED


@dataclass(frozen=True)
class LinkStatus:
    status: int
    published_sequence: int
    transaction_open: bool
    transaction_sequence: int
    max_payload: int
    generation: int
    state: int

    @property
    def status_name(self) -> str:
        return STATUS_NAMES.get(self.status, f"unknown-{self.status}")


@dataclass(frozen=True)
class AudioDiagnostics:
    active: bool
    playing: bool
    underflow: bool
    overflow: bool
    alloc_failed: bool
    alternate: int
    aic_i2sdiv: int
    prebuffered: int
    frequency: int
    bytes_received: int
    packets_received: int
    packet_status_errors: int
    bad_packets: int
    bad_microframe_groups: int
    ring_drops: int
    underflow_events: int
    frames_dropped: int
    cppcr1: int
    i2scdr: int
    aic_sr: int
    aic_i2ssr: int
    session: int


def _u8(value: int, name: str) -> int:
    if not 0 <= value <= 0xFF:
        raise ValueError(f"{name} outside uint8: {value}")
    return value


def _u16(value: int, name: str) -> int:
    if not 0 <= value <= 0xFFFF:
        raise ValueError(f"{name} outside uint16: {value}")
    return value


def _u32(value: int, name: str) -> int:
    if not 0 <= value <= 0xFFFFFFFF:
        raise ValueError(f"{name} outside uint32: {value}")
    return value


def _clean_text(value: str) -> bytes:
    # Match firmware policy: one line, valid Unicode scalar values, and no
    # Unicode noncharacters that the target rejects at COMMIT.
    cleaned: list[str] = []
    for ch in value:
        cp = ord(ch)
        invalid = (
            cp < 0x20
            or 0xD800 <= cp <= 0xDFFF
            or 0xFDD0 <= cp <= 0xFDEF
            or (cp & 0xFFFE) == 0xFFFE
        )
        cleaned.append(" " if invalid else ch)
    return "".join(cleaned).encode("utf-8")


def _truncate_text(value: str, limit: int) -> str:
    """Bound autonomous metadata by UTF-8 bytes without splitting a code point."""
    cleaned = _clean_text(value)
    if len(cleaned) <= limit:
        return cleaned.decode("utf-8")
    return cleaned[:limit].decode("utf-8", errors="ignore")


def normalize_metadata(metadata: Metadata) -> Metadata:
    return replace(
        metadata,
        title=_truncate_text(metadata.title, FIELD_LIMITS[FIELD_TITLE]),
        artist=_truncate_text(metadata.artist, FIELD_LIMITS[FIELD_ARTIST]),
        album=_truncate_text(metadata.album, FIELD_LIMITS[FIELD_ALBUM]),
        filename=_truncate_text(metadata.filename, FIELD_LIMITS[FIELD_FILENAME]),
        source=_truncate_text(metadata.source, FIELD_LIMITS[FIELD_SOURCE]),
    )


def make_report(
    opcode: int,
    sequence: int,
    *,
    field: int = 0,
    offset: int = 0,
    flags: int = 0,
    payload: bytes = b"",
) -> bytes:
    if len(payload) > PAYLOAD_SIZE:
        raise ValueError(f"payload exceeds {PAYLOAD_SIZE} bytes")
    report = bytearray(REPORT_SIZE)
    report[0] = REPORT_ID
    report[1] = MAGIC
    report[2] = VERSION
    report[3] = _u8(opcode, "opcode")
    report[4] = _u8(sequence, "sequence")
    report[5] = _u8(field, "field")
    struct.pack_into("<H", report, 6, _u16(offset, "offset"))
    report[8] = len(payload)
    report[9] = _u8(flags, "flags")
    report[PAYLOAD_OFFSET : PAYLOAD_OFFSET + len(payload)] = payload
    return bytes(report)


def metadata_reports(metadata: Metadata, sequence: int) -> list[bytes]:
    sequence = _u8(sequence, "sequence")
    if metadata.state not in (STATE_PLAYING, STATE_PAUSED, STATE_STOPPED):
        raise ValueError(f"invalid playback state: {metadata.state}")
    reports = [make_report(OP_RESET, sequence)]
    fields = (
        (FIELD_TITLE, metadata.title),
        (FIELD_ARTIST, metadata.artist),
        (FIELD_ALBUM, metadata.album),
        (FIELD_FILENAME, metadata.filename),
        (FIELD_SOURCE, metadata.source),
    )
    for field, value in fields:
        encoded = _clean_text(value)
        if len(encoded) > FIELD_LIMITS[field]:
            raise ValueError(
                f"field {field} is {len(encoded)} UTF-8 bytes; "
                f"limit is {FIELD_LIMITS[field]}"
            )
        for offset in range(0, len(encoded), PAYLOAD_SIZE):
            reports.append(
                make_report(
                    OP_TEXT,
                    sequence,
                    field=field,
                    offset=offset,
                    payload=encoded[offset : offset + PAYLOAD_SIZE],
                )
            )

    duration = _u32(metadata.duration_ms, "duration_ms")
    position = _u32(metadata.position_ms, "position_ms")
    if duration and position > duration:
        position = duration
    state_payload = struct.pack(
        "<IIHH",
        duration,
        position,
        _u16(metadata.track_number, "track_number"),
        _u16(metadata.disc_number, "disc_number"),
    )
    reports.append(
        make_report(
            OP_STATE,
            sequence,
            flags=metadata.state,
            payload=state_payload,
        )
    )
    reports.append(make_report(OP_COMMIT, sequence))
    return reports


def parse_status(raw: bytes | bytearray | Sequence[int]) -> LinkStatus:
    data = bytes(raw)
    # A few hidapi backends omit the requested report ID from GET_REPORT.
    if len(data) == REPORT_SIZE - 1 and data[:2] == bytes((MAGIC, VERSION)):
        data = bytes((REPORT_ID,)) + data
    if len(data) < 18 or data[0] != REPORT_ID or data[1] != MAGIC:
        raise RuntimeError(f"invalid X5 Link status report ({len(data)} bytes)")
    if data[2] != VERSION:
        raise RuntimeError(f"unsupported X5 Link version {data[2]}")
    return LinkStatus(
        status=data[3],
        published_sequence=data[4],
        transaction_open=bool(data[5]),
        transaction_sequence=data[6],
        max_payload=data[7],
        generation=struct.unpack_from("<I", data, 8)[0],
        state=data[12],
    )


def parse_audio_diagnostics(
    raw: bytes | bytearray | Sequence[int],
) -> AudioDiagnostics:
    data = bytes(raw)
    if (len(data) == REPORT_SIZE - 1 and
            data[:2] == bytes((AUDIO_DIAG_MAGIC, AUDIO_DIAG_VERSION))):
        data = bytes((AUDIO_DIAG_REPORT_ID,)) + data
    if (len(data) < REPORT_SIZE or data[0] != AUDIO_DIAG_REPORT_ID or
            data[1] != AUDIO_DIAG_MAGIC):
        raise RuntimeError(f"invalid X5 audio diagnostic report ({len(data)} bytes)")
    if data[2] != AUDIO_DIAG_VERSION:
        raise RuntimeError(f"unsupported X5 audio diagnostic version {data[2]}")
    values = struct.unpack_from("<14I", data, 8)
    flags = data[3]
    return AudioDiagnostics(
        active=bool(flags & 0x01),
        playing=bool(flags & 0x02),
        underflow=bool(flags & 0x04),
        overflow=bool(flags & 0x08),
        alloc_failed=bool(flags & 0x10),
        alternate=data[4],
        aic_i2sdiv=data[5],
        prebuffered=data[6],
        frequency=values[0],
        bytes_received=values[1],
        packets_received=values[2],
        packet_status_errors=values[3],
        bad_packets=values[4],
        bad_microframe_groups=values[5],
        ring_drops=values[6],
        underflow_events=values[7],
        frames_dropped=values[8],
        cppcr1=values[9],
        i2scdr=values[10],
        aic_sr=values[11],
        aic_i2ssr=values[12],
        session=values[13],
    )


def _import_hid():
    try:
        import hid  # type: ignore
    except ImportError as exc:
        raise RuntimeError(
            "hidapi is required for USB access; install the Python 'hid' "
            "package. Dry-run and self-test need no package."
        ) from exc
    return hid


class X5LinkDevice:
    def __init__(self) -> None:
        self._hid = _import_hid()
        self._device = None

    def open(self) -> None:
        candidates = [
            item
            for pid in (PID_DAC_LINK, PID_DAC_LINK_ADAPTIVE)
            for item in self._hid.enumerate(VID, pid)
        ]
        preferred = [
            item
            for item in candidates
            if item.get("usage_page") == USAGE_PAGE_X5_LINK
        ]
        errors: list[str] = []
        for item in preferred + [item for item in candidates if item not in preferred]:
            device = self._hid.device()
            try:
                device.open_path(item["path"])
                raw = device.get_feature_report(REPORT_ID, REPORT_SIZE)
                status = parse_status(raw)
                if status.max_payload != PAYLOAD_SIZE:
                    raise RuntimeError(
                        f"unexpected payload limit {status.max_payload}"
                    )
                self._device = device
                return
            except Exception as exc:  # Try the next top-level collection.
                errors.append(str(exc))
                try:
                    device.close()
                except Exception:
                    pass
        if not candidates:
            raise RuntimeError("X5 DAC Link 0525:a4c0 or 0525:a4b6 not found")
        raise RuntimeError("X5 Link HID collection not usable: " + "; ".join(errors))

    def close(self) -> None:
        if self._device is not None:
            self._device.close()
            self._device = None

    def __enter__(self) -> "X5LinkDevice":
        self.open()
        return self

    def __exit__(self, _type, _value, _traceback) -> None:
        self.close()

    def status(self) -> LinkStatus:
        if self._device is None:
            raise RuntimeError("device is not open")
        return parse_status(
            self._device.get_feature_report(REPORT_ID, REPORT_SIZE)
        )

    def audio_diagnostics(self) -> AudioDiagnostics:
        if self._device is None:
            raise RuntimeError("device is not open")
        return parse_audio_diagnostics(
            self._device.get_feature_report(AUDIO_DIAG_REPORT_ID, REPORT_SIZE)
        )

    def send_reports(self, reports: Iterable[bytes], sequence: int) -> LinkStatus:
        if self._device is None:
            raise RuntimeError("device is not open")
        for index, report in enumerate(reports):
            sent = self._device.send_feature_report(report)
            if sent not in (len(report), len(report) - 1):
                raise RuntimeError(
                    f"short feature report {index}: {sent}/{len(report)}"
                )
            status = self.status()
            if status.status != 0:
                raise RuntimeError(
                    f"device rejected report {index}: {status.status_name}"
                )
        status = self.status()
        if status.transaction_open or status.published_sequence != sequence:
            raise RuntimeError(
                "snapshot did not commit: "
                f"published={status.published_sequence} open={status.transaction_open}"
            )
        return status

    def send_metadata(self, metadata: Metadata, sequence: int) -> LinkStatus:
        return self.send_reports(metadata_reports(metadata, sequence), sequence)


def state_from_name(name: str) -> int:
    return {
        "playing": STATE_PLAYING,
        "paused": STATE_PAUSED,
        "stopped": STATE_STOPPED,
    }[name]


def metadata_from_args(args: argparse.Namespace) -> Metadata:
    return Metadata(
        title=args.title,
        artist=args.artist,
        album=args.album,
        filename=args.filename,
        source=args.source,
        duration_ms=args.duration_ms,
        position_ms=args.position_ms,
        track_number=args.track_number,
        disc_number=args.disc_number,
        state=state_from_name(args.state),
    )


def _status_requires_resend(status: LinkStatus, sequence: int) -> bool:
    return (
        status.published_sequence != sequence
        or status.state not in (STATE_PLAYING, STATE_PAUSED, STATE_STOPPED)
    )


def print_status(status: LinkStatus) -> None:
    print(
        f"status={status.status_name} generation={status.generation} "
        f"published_sequence={status.published_sequence} "
        f"transaction_open={int(status.transaction_open)} state=0x{status.state:02x}"
    )


def audio_clock_rates(diag: AudioDiagnostics) -> tuple[float, float, float, float]:
    m = (diag.cppcr1 >> 24) & 0x7F
    n = (diag.cppcr1 >> 18) & 0x0F
    od_index = (diag.cppcr1 >> 16) & 0x03
    od = (1, 2, 4, 8)[od_index]
    if m == 0 or n == 0:
        return (0.0, 0.0, 0.0, 0.0)
    pll1 = 12_000_000.0 * (2 * m) / (n * od)
    mclk = pll1 / ((diag.i2scdr & 0x1FF) + 1)
    bclk = mclk / ((diag.aic_i2sdiv & 0x0F) + 1)
    lrclk = bclk / 64.0
    return pll1, mclk, bclk, lrclk


def print_audio_diagnostics(diag: AudioDiagnostics) -> None:
    pll1, mclk, bclk, lrclk = audio_clock_rates(diag)
    ppm = 0.0 if not diag.frequency else \
        (lrclk - diag.frequency) * 1_000_000.0 / diag.frequency
    print(
        f"session={diag.session} freq={diag.frequency} active={int(diag.active)} "
        f"playing={int(diag.playing)} alt={diag.alternate} queue={diag.prebuffered} "
        f"bytes={diag.bytes_received} packets={diag.packets_received} "
        f"statuserr={diag.packet_status_errors} badpkt={diag.bad_packets} "
        f"badgroup={diag.bad_microframe_groups} ringdrop={diag.ring_drops} "
        f"underevents={diag.underflow_events} dropped={diag.frames_dropped} "
        f"underflow={int(diag.underflow)} overflow={int(diag.overflow)} "
        f"alloc_failed={int(diag.alloc_failed)}"
    )
    print(
        f"cppcr1={diag.cppcr1:08x} i2scdr={diag.i2scdr:08x} "
        f"i2sdiv={diag.aic_i2sdiv:02x} aic_sr={diag.aic_sr:08x} "
        f"aic_i2ssr={diag.aic_i2ssr:08x} pll1={pll1:.3f} "
        f"mclk={mclk:.3f} bclk={bclk:.3f} lrclk={lrclk:.6f} ppm={ppm:+.3f}"
    )


def run_self_test() -> None:
    sample = Metadata(
        title="T" * FIELD_LIMITS[FIELD_TITLE],
        artist="Artist ș",
        album="Album",
        filename="folder/file.flac",
        source="self-test",
        duration_ms=123456,
        position_ms=4567,
        track_number=7,
        disc_number=1,
        state=STATE_PLAYING,
    )
    reports = metadata_reports(sample, 0xA5)
    assert all(len(report) == REPORT_SIZE for report in reports)
    assert reports[0][3] == OP_RESET and reports[-1][3] == OP_COMMIT
    offsets: dict[int, int] = {}
    for report in reports:
        if report[3] != OP_TEXT:
            continue
        field = report[5]
        offset = struct.unpack_from("<H", report, 6)[0]
        assert offset == offsets.get(field, 0)
        offsets[field] = offset + report[8]
    assert offsets[FIELD_TITLE] == FIELD_LIMITS[FIELD_TITLE]
    try:
        metadata_reports(Metadata(title="x" * 96), 1)
    except ValueError:
        pass
    else:
        raise AssertionError("overlong title was accepted")
    print(f"X5_LINK_SELF_TEST_OK reports={len(reports)} report_size={REPORT_SIZE}")


def _milliseconds(value) -> int:
    if value is None:
        return 0
    if hasattr(value, "total_seconds"):
        return max(0, min(0xFFFFFFFF, int(value.total_seconds() * 1000)))
    # WinRT projections may expose Duration in 100 ns units.
    duration = getattr(value, "duration", value)
    try:
        return max(0, min(0xFFFFFFFF, int(duration) // 10_000))
    except (TypeError, ValueError):
        return 0


def _playback_state(value) -> int:
    name = getattr(value, "name", str(value)).lower()
    if "playing" in name:
        return STATE_PLAYING
    if "paused" in name:
        return STATE_PAUSED
    return STATE_STOPPED


async def watch_windows(interval: float) -> None:
    if sys.platform != "win32":
        raise RuntimeError("watch-windows must run in native Windows Python")
    try:
        from winsdk.windows.media.control import (  # type: ignore
            GlobalSystemMediaTransportControlsSessionManager as Manager,
        )
    except ImportError:
        try:
            from winrt.windows.media.control import (  # type: ignore
                GlobalSystemMediaTransportControlsSessionManager as Manager,
            )
        except ImportError as exc:
            raise RuntimeError(
                "install 'winsdk' (or a compatible winrt Windows.Media.Control "
                "projection) for watch-windows"
            ) from exc

    manager = await Manager.request_async()
    link: X5LinkDevice | None = None
    sequence = int(time.monotonic()) & 0xFF
    last_snapshot: Metadata | None = None
    last_sent_at = 0.0

    while True:
        try:
            session = manager.get_current_session()
            if session is None:
                snapshot = Metadata(source="Windows", state=STATE_STOPPED)
            else:
                properties = await session.try_get_media_properties_async()
                timeline = session.get_timeline_properties()
                playback = session.get_playback_info()
                snapshot = normalize_metadata(Metadata(
                    title=getattr(properties, "title", "") or "",
                    artist=getattr(properties, "artist", "") or "",
                    album=getattr(properties, "album_title", "") or "",
                    # GSMTC does not promise a local filename. Explicit CLI or
                    # a later browser/native adapter can populate this field.
                    filename="",
                    source=getattr(session, "source_app_user_model_id", "") or "",
                    duration_ms=_milliseconds(getattr(timeline, "end_time", None)),
                    position_ms=_milliseconds(getattr(timeline, "position", None)),
                    track_number=int(getattr(properties, "track_number", 0) or 0),
                    disc_number=0,
                    state=_playback_state(getattr(playback, "playback_status", "")),
                ))

            now = time.monotonic()
            # Metadata/state changes are immediate; playing position is
            # corrected at the requested bounded interval.
            should_send = snapshot != last_snapshot or (
                snapshot.state == STATE_PLAYING and now - last_sent_at >= interval
            )
            if link is None:
                link = X5LinkDevice()
                link.open()
                should_send = True
            elif not should_send:
                # A bounded heartbeat detects detach and firmware reconnect
                # clearing even while playback is paused or stopped.
                status = link.status()
                if _status_requires_resend(status, sequence):
                    should_send = True
            if should_send:
                sequence = (sequence + 1) & 0xFF
                status = link.send_metadata(snapshot, sequence)
                print(
                    f"X5 Link generation {status.generation}; "
                    f"source={snapshot.source or 'none'} state=0x{snapshot.state:02x}",
                    flush=True,
                )
                last_snapshot = snapshot
                last_sent_at = now
        except Exception as exc:
            # USB detach and DAC re-enumeration are normal. Drop the handle and
            # send a complete snapshot after reconnect; never log private text.
            if link is not None:
                link.close()
                link = None
            last_snapshot = None
            print(f"X5 Link waiting: {exc}", file=sys.stderr, flush=True)
        await asyncio.sleep(max(0.5, interval))


def add_metadata_arguments(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--title", default="")
    parser.add_argument("--artist", default="")
    parser.add_argument("--album", default="")
    parser.add_argument("--filename", default="")
    parser.add_argument("--source", default="")
    parser.add_argument("--duration-ms", type=int, default=0)
    parser.add_argument("--position-ms", type=int, default=0)
    parser.add_argument("--track-number", type=int, default=0)
    parser.add_argument("--disc-number", type=int, default=0)
    parser.add_argument(
        "--state", choices=("playing", "paused", "stopped"), default="stopped"
    )
    parser.add_argument("--sequence", type=lambda value: int(value, 0), default=1)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    subparsers = parser.add_subparsers(dest="command", required=True)

    snapshot_parser = subparsers.add_parser("snapshot", help="send one snapshot")
    add_metadata_arguments(snapshot_parser)
    snapshot_parser.add_argument(
        "--dry-run", action="store_true", help="print packets without opening USB"
    )

    subparsers.add_parser("clear", help="clear metadata with an empty snapshot")
    subparsers.add_parser("status", help="read X5 Link protocol status")
    subparsers.add_parser(
        "audio-diag", help="read live USB/AIC clock diagnostics while DAC is active"
    )
    subparsers.add_parser("self-test", help="test bounded packet generation offline")
    watch_parser = subparsers.add_parser(
        "watch-windows", help="mirror the current Windows GSMTC session"
    )
    watch_parser.add_argument("--interval", type=float, default=2.0)

    args = parser.parse_args()
    if args.command == "self-test":
        run_self_test()
        return 0
    if args.command == "watch-windows":
        asyncio.run(watch_windows(args.interval))
        return 0
    if args.command == "status":
        with X5LinkDevice() as link:
            print_status(link.status())
        return 0
    if args.command == "audio-diag":
        with X5LinkDevice() as link:
            print_audio_diagnostics(link.audio_diagnostics())
        return 0

    if args.command == "clear":
        metadata = Metadata(state=STATE_STOPPED)
        sequence = int(time.monotonic()) & 0xFF
    else:
        metadata = metadata_from_args(args)
        sequence = _u8(args.sequence, "sequence")

    reports = metadata_reports(metadata, sequence)
    if getattr(args, "dry_run", False):
        print(
            json.dumps(
                {
                    "sequence": sequence,
                    "report_size": REPORT_SIZE,
                    "reports": [report.hex() for report in reports],
                },
                indent=2,
            )
        )
        return 0

    with X5LinkDevice() as link:
        print_status(link.send_reports(reports, sequence))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
