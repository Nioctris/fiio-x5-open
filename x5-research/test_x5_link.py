#!/usr/bin/env python3
"""Offline packet tests for x5-link.py; no USB device is opened."""

from __future__ import annotations

import importlib.util
from pathlib import Path
import struct
import sys
import unittest


MODULE_PATH = Path(__file__).with_name("x5-link.py")
SPEC = importlib.util.spec_from_file_location("x5_link", MODULE_PATH)
assert SPEC is not None and SPEC.loader is not None
x5 = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = x5
SPEC.loader.exec_module(x5)


class X5LinkPacketTests(unittest.TestCase):
    def test_snapshot_is_transactional_and_fixed_size(self) -> None:
        reports = x5.metadata_reports(
            x5.Metadata(
                title="Titlu ș",
                artist="Artist",
                album="Album",
                filename="Music/file.flac",
                source="Browser",
                duration_ms=1000,
                position_ms=2000,
                track_number=3,
                disc_number=1,
                state=x5.STATE_PLAYING,
            ),
            0x44,
        )
        self.assertEqual(reports[0][3], x5.OP_RESET)
        self.assertEqual(reports[-1][3], x5.OP_COMMIT)
        self.assertTrue(all(len(report) == 64 for report in reports))
        state = next(report for report in reports if report[3] == x5.OP_STATE)
        duration, position, track, disc = struct.unpack_from(
            "<IIHH", state, x5.PAYLOAD_OFFSET
        )
        self.assertEqual((duration, position, track, disc), (1000, 1000, 3, 1))
        self.assertEqual(state[9], x5.STATE_PLAYING)

    def test_long_field_chunks_are_contiguous(self) -> None:
        reports = x5.metadata_reports(x5.Metadata(title="a" * 95), 7)
        text = [report for report in reports if report[3] == x5.OP_TEXT]
        self.assertEqual([report[8] for report in text], [54, 41])
        self.assertEqual(
            [struct.unpack_from("<H", report, 6)[0] for report in text],
            [0, 54],
        )

    def test_overlong_and_integer_overflow_are_rejected(self) -> None:
        with self.assertRaises(ValueError):
            x5.metadata_reports(x5.Metadata(title="a" * 96), 1)
        with self.assertRaises(ValueError):
            x5.metadata_reports(x5.Metadata(duration_ms=0x1_0000_0000), 1)
        with self.assertRaises(ValueError):
            x5.metadata_reports(x5.Metadata(state=0), 1)
        with self.assertRaises(ValueError):
            x5.metadata_reports(
                x5.Metadata(state=x5.STATE_PLAYING | x5.STATE_PAUSED), 1
            )

    def test_autonomous_normalization_respects_utf8_byte_limits(self) -> None:
        metadata = x5.normalize_metadata(
            x5.Metadata(
                title="ș" * 96,
                artist="a" * 96,
                album="😀" * 40,
                filename="f" * 200,
                source="s" * 78 + "\ufdd0\ud800",
            )
        )
        values = (
            (metadata.title, x5.FIELD_TITLE),
            (metadata.artist, x5.FIELD_ARTIST),
            (metadata.album, x5.FIELD_ALBUM),
            (metadata.filename, x5.FIELD_FILENAME),
            (metadata.source, x5.FIELD_SOURCE),
        )
        for value, field in values:
            self.assertLessEqual(len(value.encode("utf-8")), x5.FIELD_LIMITS[field])
            value.encode("utf-8").decode("utf-8")
        self.assertNotIn("\ufdd0", metadata.source)
        self.assertNotIn("\ud800", metadata.source)
        self.assertTrue(all(len(report) == 64 for report in x5.metadata_reports(metadata, 2)))

    def test_reset_status_forces_paused_or_stopped_resend(self) -> None:
        committed = x5.LinkStatus(
            status=0,
            published_sequence=8,
            transaction_open=False,
            transaction_sequence=8,
            max_payload=x5.PAYLOAD_SIZE,
            generation=99,
            state=x5.STATE_PAUSED,
        )
        cleared_same_generation = x5.LinkStatus(
            status=0,
            published_sequence=0,
            transaction_open=False,
            transaction_sequence=0,
            max_payload=x5.PAYLOAD_SIZE,
            generation=99,
            state=0,
        )
        self.assertFalse(x5._status_requires_resend(committed, 8))
        self.assertTrue(x5._status_requires_resend(cleared_same_generation, 8))

    def test_status_report(self) -> None:
        raw = bytearray(64)
        raw[0:4] = bytes((x5.REPORT_ID, x5.MAGIC, x5.VERSION, 0))
        raw[4:8] = bytes((9, 0, 9, x5.PAYLOAD_SIZE))
        struct.pack_into("<I", raw, 8, 123)
        raw[12] = x5.STATE_PAUSED
        status = x5.parse_status(raw)
        self.assertEqual(status.published_sequence, 9)
        self.assertEqual(status.generation, 123)
        self.assertEqual(status.state, x5.STATE_PAUSED)

    def test_audio_diagnostic_report_and_clock_decode(self) -> None:
        raw = bytearray(64)
        raw[0:8] = bytes((
            x5.AUDIO_DIAG_REPORT_ID, x5.AUDIO_DIAG_MAGIC,
            x5.AUDIO_DIAG_VERSION, 0x03, 1, 1, 42, 0,
        ))
        values = (
            96000, 384000, 8000, 0, 0, 0, 0, 0, 0,
            (43 << 24) | (2 << 18) | (2 << 16),
            0xC0000006, 0x00000020, 0x00000014, 7,
        )
        struct.pack_into("<14I", raw, 8, *values)
        diag = x5.parse_audio_diagnostics(raw)
        self.assertTrue(diag.active and diag.playing)
        self.assertEqual(diag.frequency, 96000)
        self.assertEqual(diag.prebuffered, 42)
        self.assertEqual(diag.packets_received, 8000)
        pll1, mclk, bclk, lrclk = x5.audio_clock_rates(diag)
        self.assertAlmostEqual(pll1, 129_000_000.0)
        self.assertAlmostEqual(mclk, 129_000_000.0 / 7.0)
        self.assertAlmostEqual(bclk, 129_000_000.0 / 14.0)
        self.assertAlmostEqual(lrclk, 129_000_000.0 / 896.0)


if __name__ == "__main__":
    result = unittest.main(exit=False)
    if result.result.wasSuccessful():
        print("X5_LINK_UNIT_TESTS_OK")
