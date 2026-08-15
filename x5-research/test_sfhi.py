import tempfile
import unittest
from pathlib import Path

import sfhi
import sysbin


class PathSafetyTests(unittest.TestCase):
    def test_normal_windows_path(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            self.assertEqual(
                sfhi.safe_output_path(root, r"litegui\theme1\bg.png"),
                root / "litegui" / "theme1" / "bg.png",
            )

    def test_parent_traversal_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            with self.assertRaises(sfhi.FormatError):
                sfhi.safe_output_path(Path(directory), r"..\outside.bin")


class SysBinTests(unittest.TestCase):
    def test_key_is_prime_sequence_modulo_256(self):
        self.assertEqual(sysbin.KEY[:6], bytes((2, 3, 5, 7, 11, 13)))
        self.assertEqual(sysbin.KEY[-1], 1021 & 0xFF)

    def test_transform_is_its_own_inverse(self):
        clear = bytes(range(256)) * 3
        self.assertEqual(sysbin.transform(sysbin.transform(clear)), clear)


class SfhiCrcTests(unittest.TestCase):
    def test_table_matches_known_ccitt_entries(self):
        self.assertEqual(sfhi.CRC_TABLE[:4], (0x0000, 0x1021, 0x2042, 0x3063))

    def test_all_known_stock_images_validate(self):
        root = Path(__file__).parent.parent / "x5fw"
        images = (root / "fw20" / "x5.fw", root / "fw26" / "x5.fw", root / "fw27" / "x5.fw")
        for path in images:
            if path.exists():
                with self.subTest(path=path):
                    self.assertTrue(sfhi.parse(path).footer_valid)


if __name__ == "__main__":
    unittest.main()
