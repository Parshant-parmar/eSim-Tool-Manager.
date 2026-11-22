import sys
import os
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "app"))

from version_checker import extract_version_number, version_to_tuple, is_version_compatible


class TestExtractVersionNumber(unittest.TestCase):

    def test_version_with_two_parts(self):
        self.assertEqual(extract_version_number("KiCad 7.0"), "7.0")

    def test_version_with_three_parts(self):
        self.assertEqual(extract_version_number("KiCad version 7.0.10"), "7.0.10")

    def test_version_with_no_dot(self):
        self.assertEqual(extract_version_number("ngspice-34 (compiled)"), "34")

    def test_none_input(self):
        self.assertIsNone(extract_version_number(None))

    def test_empty_string(self):
        self.assertIsNone(extract_version_number(""))

    def test_no_number_present(self):
        self.assertIsNone(extract_version_number("no version here"))


class TestVersionToTuple(unittest.TestCase):

    def test_two_part_version(self):
        self.assertEqual(version_to_tuple("6.0"), (6, 0))

    def test_three_part_version(self):
        self.assertEqual(version_to_tuple("7.0.10"), (7, 0, 10))

    def test_single_number_version(self):
        self.assertEqual(version_to_tuple("34"), (34,))


class TestIsVersionCompatible(unittest.TestCase):

    def test_higher_version_is_compatible(self):
        compatible, message = is_version_compatible("KiCad version 7.0.10", "6.0")
        self.assertTrue(compatible)

    def test_lower_version_is_not_compatible(self):
        compatible, message = is_version_compatible("KiCad version 5.0.0", "6.0")
        self.assertFalse(compatible)

    def test_equal_version_is_compatible(self):
        compatible, message = is_version_compatible("ngspice-34", "34")
        self.assertTrue(compatible)

    def test_missing_version_text(self):
        compatible, message = is_version_compatible(None, "6.0")
        self.assertFalse(compatible)
        self.assertEqual(message, "Could not detect installed version.")


if __name__ == "__main__":
    unittest.main()
