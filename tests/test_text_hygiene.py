from __future__ import annotations

import json
import tempfile
import unittest
import unicodedata
from contextlib import redirect_stderr, redirect_stdout
from io import StringIO
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import text_hygiene


class TextHygieneTests(unittest.TestCase):
    def test_precomposed_vietnamese_text_has_no_findings(self) -> None:
        report = text_hygiene.scan_text("Tiếng Việt có dấu: Trường học và Nguyễn Ái Quốc.")
        self.assertEqual(report["summary"]["finding_count"], 0)
        self.assertTrue(report["normalization"]["is_nfc"])

    def test_decomposed_vietnamese_is_reported_as_nfc_difference_only(self) -> None:
        text = unicodedata.normalize("NFD", "Tiếng Việt")
        report = text_hygiene.scan_text(text)
        self.assertTrue(report["normalization"]["nfc_preview_differs"])
        self.assertFalse(report["normalization"]["is_nfc"])
        self.assertEqual(report["summary"]["finding_count"], 0)

    def test_emoji_joiner_is_reported_as_preserve_not_remove(self) -> None:
        report = text_hygiene.scan_text("Developer: 👩‍💻")
        finding = next(item for item in report["findings"] if item["finding"] == "join-control")
        self.assertEqual(finding["codepoint"], "U+200D")
        self.assertEqual(finding["severity"], "info")
        self.assertIn("Preserve", finding["recommendation"])

    def test_zero_width_non_joiner_is_reported_as_join_control(self) -> None:
        report = text_hygiene.scan_text("x\u200cy")
        self.assertEqual(report["findings"][0]["codepoint"], "U+200C")
        self.assertEqual(report["findings"][0]["finding"], "join-control")

    def test_bidi_override_is_high_severity(self) -> None:
        report = text_hygiene.scan_text("safe\u202Etxt")
        finding = report["findings"][0]
        self.assertEqual(finding["finding"], "bidi-override")
        self.assertEqual(finding["severity"], "high")
        self.assertIn("\\\\u202E", finding["context_escaped"])

    def test_bidi_isolates_are_reported_as_context_dependent(self) -> None:
        report = text_hygiene.scan_text("abc\u2067مرحبا\u2069xyz")
        self.assertEqual([x["finding"] for x in report["findings"]], [
            "bidi-isolate", "bidi-isolate-terminator"
        ])
        self.assertTrue(all(x["severity"] == "info" for x in report["findings"]))

    def test_zero_width_space_requires_review(self) -> None:
        report = text_hygiene.scan_text("a\u200bb")
        self.assertEqual(report["findings"][0]["finding"], "zero-width-space")
        self.assertEqual(report["findings"][0]["severity"], "review")

    def test_unexpected_control_character_is_reported(self) -> None:
        report = text_hygiene.scan_text("a\u0000b")
        self.assertEqual(report["findings"][0]["finding"], "control-character")
        self.assertEqual(report["findings"][0]["severity"], "high")

    def test_tabs_and_line_breaks_are_allowed(self) -> None:
        report = text_hygiene.scan_text("line one\n\tline two\r\n")
        self.assertEqual(report["summary"]["finding_count"], 0)

    def test_noncharacter_is_reported(self) -> None:
        report = text_hygiene.scan_text("a\uFDD0b")
        self.assertEqual(report["findings"][0]["finding"], "noncharacter")

    def test_json_cli_emits_parseable_report(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            source = Path(temporary) / "note.txt"
            source.write_text("Hello, Tiếng Việt.", encoding="utf-8")
            output = StringIO()
            with redirect_stdout(output):
                result = text_hygiene.main([str(source), "--format", "json"])
        self.assertEqual(result, 0)
        report = json.loads(output.getvalue())
        self.assertEqual(report["source"], str(source))
        self.assertTrue(report["policy"]["scan_only_by_default"])

    def test_nfc_copy_requires_separate_output(self) -> None:
        error = StringIO()
        with redirect_stderr(error):
            result = text_hygiene.main(["-", "--normalize-nfc"])
        self.assertEqual(result, 2)
        self.assertIn("requires --output", error.getvalue())

    def test_nfc_copy_does_not_overwrite_input(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            source = Path(temporary) / "note.txt"
            output = Path(temporary) / "note.nfc.txt"
            original = unicodedata.normalize("NFD", "Tiếng Việt")
            source.write_text(original, encoding="utf-8")
            stdout = StringIO()
            with redirect_stdout(stdout):
                result = text_hygiene.main([
                    str(source), "--normalize-nfc", "--output", str(output)
                ])
            self.assertEqual(result, 0)
            self.assertEqual(source.read_text(encoding="utf-8"), original)
            self.assertEqual(output.read_text(encoding="utf-8"), unicodedata.normalize("NFC", original))
            report = json.loads(json.dumps(text_hygiene.scan_text(original)))
            self.assertFalse(report["normalization"]["is_nfc"])

    def test_existing_output_is_not_replaced_without_force(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            source = Path(temporary) / "note.txt"
            output = Path(temporary) / "out.txt"
            source.write_text("Text", encoding="utf-8")
            output.write_text("Keep me", encoding="utf-8")
            error = StringIO()
            with redirect_stderr(error):
                result = text_hygiene.main([
                    str(source), "--normalize-nfc", "--output", str(output)
                ])
            self.assertEqual(result, 2)
            self.assertEqual(output.read_text(encoding="utf-8"), "Keep me")

    def test_output_path_cannot_resolve_to_input(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            source = Path(temporary) / "note.txt"
            source.write_text("Text", encoding="utf-8")
            error = StringIO()
            with redirect_stderr(error):
                result = text_hygiene.main([
                    str(source), "--normalize-nfc", "--output", str(source)
                ])
            self.assertEqual(result, 2)
            self.assertEqual(source.read_text(encoding="utf-8"), "Text")


if __name__ == "__main__":
    unittest.main()
