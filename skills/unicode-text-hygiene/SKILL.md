---
name: unicode-text-hygiene
description: Audit UTF-8 text for suspicious Unicode format and bidirectional controls, unexpected control characters, and normalization differences without deleting legitimate joiners, diacritics, emoji sequences, or RTL formatting.
license: UNLICENSED
metadata:
  author: AI-Skill-Library original content
  version: "1.0.0"
  reviewed-on: "2026-12-25"
  source-type: independent-documentation-adaptation
---

# Unicode Text Hygiene

Use when inspecting pasted text, source files, logs, prompts, or documents for unexpected Unicode code points, hidden formatting characters, or normalization differences. Start with an audit. A character's invisibility is not proof that it is malicious.

## Core rules

- Report the exact code point, Unicode name, category, position, and a safely escaped context snippet.
- Do not remove all zero-width, format, combining, variation-selector, or bidirectional characters as a blanket rule.
- Preserve Vietnamese diacritics and combining marks, emoji variation selectors, ZWJ/ZWNJ join controls, and legitimate bidirectional marks or isolates unless the document's format owner specifies otherwise.
- Treat directional overrides, unexpected controls, noncharacters, and embedded byte-order marks as review signals. They still require context before changing.
- Do not claim complete UTS #39 confusable detection, complete bidi validation, malware detection, authorship identification, or invisible-watermark detection/removal.

## Audit workflow

1. Keep an untouched copy of the original input. Determine its encoding and whether the text is plain text, source code, markup, a filename, an identifier, or a user-facing document.
2. Run the repository scanner in read-only mode:

   \`\`\`bash
   python scripts/text_hygiene.py path/to/file.txt
   python scripts/text_hygiene.py path/to/file.txt --format json
   \`\`\`

3. Review findings by code point and context. Distinguish at least:
   - Bidi overrides and embeddings that can affect display order.
   - Bidi marks and isolates that may be required for legitimate mixed-direction text.
   - ZWJ/ZWNJ join controls that may affect shaping or emoji sequences.
   - Zero-width spaces and other format controls whose intent depends on context.
   - Unexpected control characters and Unicode noncharacters.
   - Canonical normalization differences, which are not automatically security defects.
4. Explain what each finding can do in this file's context. Do not label a character malicious solely because it is invisible or has category Cf.
5. If the user explicitly requests canonical normalization, create a separate NFC copy:

   \`\`\`bash
   python scripts/text_hygiene.py path/to/file.txt --normalize-nfc --output path/to/file.nfc.txt
   \`\`\`

   The scanner refuses to overwrite the input and refuses to replace an existing output unless \`--force\` is explicitly supplied. NFC preserves canonical equivalence. Do not substitute NFKC: compatibility normalization can remove semantic distinctions, formatting, or mathematical forms.
6. Compare the copy with the original and report every change before it is adopted. Keep the original until the user accepts the result.

## Unicode interpretation

- NFC and NFD address canonical equivalence. A difference from NFC can be normal and is not, by itself, evidence of tampering.
- NFKC and NFKD apply compatibility mappings. They are not safe default cleanup operations for general prose.
- Bidirectional marks, embeddings, overrides, and isolates influence display order. Isolates can be legitimate in mixed-direction text; overrides deserve closer inspection.
- Join controls and variation selectors can carry shaping or emoji meaning. Preserve them unless a format-specific rule justifies a change.
- Mixed-script and confusable-identifier analysis requires a Unicode security profile and is outside this scanner's current scope.

## References

- [UTS #39 — Unicode Security Mechanisms](https://www.unicode.org/reports/tr39/)
- [UAX #15 — Unicode Normalization Forms](https://www.unicode.org/reports/tr15/)
- [UAX #9 — Unicode Bidirectional Algorithm](https://www.unicode.org/reports/tr9/)

This guide is original repository content and remains UNLICENSED under the repository's current licensing policy. No redistribution rights are granted.
