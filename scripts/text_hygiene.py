#!/usr/bin/env python3
"""Read-only Unicode text audit with an explicit, non-destructive NFC copy option.

This utility reports code points for review. It does not decide that a character is
malicious and never removes format controls, joiners, marks, or bidi characters.
"""
from __future__ import annotations

import argparse
import json
import sys
import unicodedata
from collections import Counter
from pathlib import Path
from typing import Any

BIDI_CONTROLS: dict[str, tuple[str, str, str]] = {
    "\u061c": ("bidi-mark", "info", "Preserve when required for Arabic text; verify surrounding directionality."),
    "\u200e": ("bidi-mark", "info", "Preserve when required for left-to-right text embedded in a right-to-left context."),
    "\u200f": ("bidi-mark", "info", "Preserve when required for right-to-left text embedded in a left-to-right context."),
    "\u202a": ("bidi-embedding", "review", "Check that the embedding has a matching terminator and is needed for display."),
    "\u202b": ("bidi-embedding", "review", "Check that the embedding has a matching terminator and is needed for display."),
    "\u202c": ("bidi-terminator", "review", "Check that this terminates the intended embedding or override."),
    "\u202d": ("bidi-override", "high", "Review carefully; directional overrides can reorder displayed text unexpectedly."),
    "\u202e": ("bidi-override", "high", "Review carefully; directional overrides can reorder displayed text unexpectedly."),
    "\u2066": ("bidi-isolate", "info", "Preserve when it intentionally isolates left-to-right text."),
    "\u2067": ("bidi-isolate", "info", "Preserve when it intentionally isolates right-to-left text."),
    "\u2068": ("bidi-isolate", "info", "Preserve when it intentionally isolates text using its first strong direction."),
    "\u2069": ("bidi-isolate-terminator", "info", "Check that it closes the intended directional isolate."),
}
JOIN_CONTROLS = {
    "\u200c": ("zero-width-non-joiner", "info"),
    "\u200d": ("zero-width-joiner", "info"),
}
ALLOWED_CONTROLS = {"\t", "\n", "\r"}


def _is_noncharacter(codepoint: int) -> bool:
    return 0xFDD0 <= codepoint <= 0xFDEF or (codepoint & 0xFFFF) in {0xFFFE, 0xFFFF}


def _escaped_context(text: str, index: int, radius: int = 12) -> str:
    fragment = text[max(0, index - radius): min(len(text), index + radius + 1)]
    output: list[str] = []
    for char in fragment:
        codepoint = ord(char)
        category = unicodedata.category(char)
        if char == "\n":
            output.append("\\n")
        elif char == "\r":
            output.append("\\r")
        elif char == "\t":
            output.append("\\t")
        elif char in BIDI_CONTROLS or char in JOIN_CONTROLS or category in {"Cf", "Cc", "Cs", "Co"}:
            output.append(f"\\u{codepoint:04X}")
        else:
            output.append(char)
    return "".join(output)


def _classify(char: str, index: int) -> tuple[str, str, str] | None:
    codepoint = ord(char)
    category = unicodedata.category(char)

    if _is_noncharacter(codepoint):
        return (
            "noncharacter",
            "high",
            "Unicode noncharacters are not intended for open interchange; verify the source.",
        )
    if char in BIDI_CONTROLS:
        return BIDI_CONTROLS[char]
    if char in JOIN_CONTROLS:
        kind, severity = JOIN_CONTROLS[char]
        return (
            "join-control",
            severity,
            "Preserve by default; join controls can be meaningful for script shaping and emoji sequences.",
        )
    if char == "\ufeff":
        if index == 0:
            return (
                "leading-bom",
                "info",
                "A leading BOM can be an encoding signature; do not remove it automatically.",
            )
        return (
            "embedded-bom",
            "review",
            "An embedded BOM may be unintended; inspect the source context before changing it.",
        )
    if char == "\u200b":
        return (
            "zero-width-space",
            "review",
            "Check whether a word-break opportunity is intended; do not remove it blindly.",
        )
    if category == "Cc" and char not in ALLOWED_CONTROLS:
        return (
            "control-character",
            "high",
            "Unexpected control character; inspect the source and format requirements.",
        )
    if category == "Cs":
        return (
            "surrogate-code-point",
            "high",
            "Unpaired surrogate code points are not valid Unicode scalar values.",
        )
    if category == "Cf":
        return (
            "format-control",
            "review",
            "Format controls can affect rendering or text processing; inspect context before changing them.",
        )
    if category == "Co":
        return (
            "private-use-character",
            "info",
            "Private-use characters require an agreed font or application-specific meaning.",
        )
    return None


def scan_text(text: str, *, source: str = "<memory>") -> dict[str, Any]:
    """Scan text without changing it; columns count Unicode code points, not graphemes."""
    findings: list[dict[str, Any]] = []
    line = 1
    column = 1

    for index, char in enumerate(text):
        classification = _classify(char, index)
        if classification is not None:
            category, severity, recommendation = classification
            findings.append({
                "index": index,
                "line": line,
                "column": column,
                "codepoint": f"U+{ord(char):04X}",
                "name": unicodedata.name(char, "<unnamed>"),
                "unicode_category": unicodedata.category(char),
                "bidi_class": unicodedata.bidirectional(char) or "Unknown",
                "finding": category,
                "severity": severity,
                "recommendation": recommendation,
                "context_escaped": _escaped_context(text, index),
            })

        if char == "\n":
            line += 1
            column = 1
        else:
            column += 1

    counts = Counter(item["finding"] for item in findings)
    severity_counts = Counter(item["severity"] for item in findings)
    nfc_text = unicodedata.normalize("NFC", text)
    return {
        "schema_version": "1.0.0",
        "source": source,
        "encoding": "UTF-8",
        "unicode_database_version": unicodedata.unidata_version,
        "character_count": len(text),
        "utf8_byte_count": len(text.encode("utf-8")),
        "normalization": {
            "form_checked": "NFC",
            "is_nfc": nfc_text == text,
            "nfc_preview_differs": nfc_text != text,
            "compatibility_normalization_applied": False,
        },
        "summary": {
            "finding_count": len(findings),
            "by_type": dict(sorted(counts.items())),
            "by_severity": dict(sorted(severity_counts.items())),
        },
        "findings": findings,
        "policy": {
            "scan_only_by_default": True,
            "automatic_character_removal": False,
            "join_controls_are_preserved": True,
            "bidi_controls_are_reported_not_removed": True,
            "nfkc_is_not_applied": True,
            "limitation": "This report is a conservative code-point audit, not full UTS #39 confusable analysis or a complete bidirectional-text validator.",
        },
    }


def _render_text(report: dict[str, Any]) -> str:
    norm = report["normalization"]
    summary = report["summary"]
    lines = [
        f"Unicode text audit: {report['source']}",
        f"Unicode database: {report['unicode_database_version']}",
        f"Characters: {report['character_count']} · UTF-8 bytes: {report['utf8_byte_count']}",
        f"NFC: {'already normalized' if norm['is_nfc'] else 'different NFC preview available (not applied)'}",
        f"Findings: {summary['finding_count']}",
    ]
    if not report["findings"]:
        lines.append("No configured Unicode hygiene findings.")
    for item in report["findings"]:
        lines.append(
            f"{item['severity'].upper():6} {item['finding']} "
            f"{item['codepoint']} {item['name']} "
            f"at {item['line']}:{item['column']} — {item['recommendation']}"
        )
        lines.append(f"       context: {item['context_escaped']!r}")
    lines.append(
        "Policy: scan-only; no characters were removed. Join controls and bidi formatting "
        "may be legitimate and require context-aware review."
    )
    return "\n".join(lines)


def _read_input(path: str) -> tuple[str, str, Path | None]:
    if path == "-":
        return sys.stdin.read(), "<stdin>", None
    source_path = Path(path)
    text = source_path.read_text(encoding="utf-8")
    return text, str(source_path), source_path


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", help="UTF-8 text file, or '-' for standard input")
    parser.add_argument("--format", choices=("text", "json"), default="text")
    parser.add_argument(
        "--normalize-nfc",
        action="store_true",
        help="Write a separate NFC-normalized copy; never changes the input file.",
    )
    parser.add_argument("--output", type=Path, help="Required destination for --normalize-nfc")
    parser.add_argument("--force", action="store_true", help="Allow replacing an existing output file")
    args = parser.parse_args(argv)

    if args.normalize_nfc and args.output is None:
        print("ERROR: --normalize-nfc requires --output; the input is never overwritten.", file=sys.stderr)
        return 2
    if args.output is not None and not args.normalize_nfc:
        print("ERROR: --output is only valid with --normalize-nfc.", file=sys.stderr)
        return 2
    if args.force and args.output is None:
        print("ERROR: --force requires --normalize-nfc and --output.", file=sys.stderr)
        return 2

    try:
        text, source_label, source_path = _read_input(args.input)
        report = scan_text(text, source=source_label)

        if args.normalize_nfc:
            assert args.output is not None
            output_path = args.output
            if output_path.is_symlink():
                raise ValueError("output path must not be a symlink")
            if source_path is not None and output_path.resolve() == source_path.resolve():
                raise ValueError("output path must differ from the input path")
            if not output_path.parent.is_dir():
                raise ValueError("output directory does not exist")
            mode = "wb" if args.force else "xb"
            with output_path.open(mode) as handle:
                handle.write(unicodedata.normalize("NFC", text).encode("utf-8"))
            report["nfc_copy"] = {
                "written": True,
                "path": str(output_path),
                "overwrote_existing_output": bool(args.force),
            }

        rendered = json.dumps(report, ensure_ascii=False, indent=2) if args.format == "json" else _render_text(report)
        print(rendered)
        return 0
    except (OSError, UnicodeError, ValueError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
