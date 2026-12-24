#!/usr/bin/env python3
"""Deterministic, metadata-only skill discovery for AI-Skill-Library.

The router never executes skill content, accesses the network, or installs files.
"""
from __future__ import annotations

import argparse
import json
import math
import re
import sys
from collections import Counter
from pathlib import Path
from typing import Any

import yaml

ROOT = Path(__file__).resolve().parents[1]
TOKEN_RE = re.compile(r"[\w]+", re.UNICODE)
STOP_WORDS = {
    "a", "an", "and", "are", "as", "at", "be", "by", "for", "from",
    "how", "i", "in", "is", "it", "of", "on", "or", "please", "the",
    "this", "to", "use", "with", "you", "your", "gi", "cua", "cac",
    "cho", "co", "de", "duoc", "la", "mot", "nay", "nhu", "va", "ve",
    "voi", "trong", "tren", "hay", "giup", "lam", "toi", "minh",
}
DEFAULT_LIMIT = 5
DEFAULT_MIN_SCORE = 0.12
NEGATION_PENALTY = 0.10
NEGATORS = {"without", "no", "not", "never", "avoid", "avoiding", "exclude", "excluding", "except", "khong", "không", "chua", "chưa"}
NEGATION_BREAKERS = {"but", "however", "although"}


class RouterError(ValueError):
    """Raised when the catalogue or routing request is invalid."""


def _parse_query_tokens(text: str) -> tuple[list[str], set[str]]:
    """Split positive terms from short, explicit negated phrases."""
    normalized = text.casefold()
    normalized = re.sub(r"\b(?:don|does|did|is|are|was|were)n['’]t\b", "not", normalized)
    normalized = re.sub(r"\brather than\b", "not", normalized)
    normalized = re.sub(r"\binstead of\b", "not", normalized)

    positive: list[str] = []
    negated: set[str] = set()
    # Punctuation and contrast clauses terminate the local negation window.
    segments = re.split(r"[,.;!?]+|\b(?:but|instead|rather|however|although)\b", normalized)
    for segment in segments:
        words = TOKEN_RE.findall(segment)
        index = 0
        while index < len(words):
            token = words[index]
            if token in NEGATORS:
                # "not only" is an idiom, not a negative instruction.
                if token == "not" and index + 1 < len(words) and words[index + 1] == "only":
                    index += 1
                    continue
                index += 1
                consumed = 0
                while index < len(words) and consumed < 4:
                    following = words[index]
                    if following in NEGATION_BREAKERS:
                        break
                    if len(following) > 1 and following not in STOP_WORDS:
                        negated.add(following)
                    index += 1
                    consumed += 1
                continue
            if len(token) > 1 and token not in STOP_WORDS:
                positive.append(token)
            index += 1
    # A term explicitly requested elsewhere in the same task must remain
    # eligible. This avoids penalizing "review code ... without changing code".
    negated.difference_update(positive)
    return positive, negated


def tokenize(text: str) -> list[str]:
    """Return positive lowercase lexical tokens; retain Vietnamese Unicode letters."""
    return _parse_query_tokens(text)[0]


def negated_tokens(text: str) -> set[str]:
    """Return terms explicitly excluded by a nearby negative phrase."""
    return _parse_query_tokens(text)[1]


def _read_json(path: Path) -> dict[str, Any]:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        raise RouterError(f"Cannot read {path}: {exc}") from exc
    if not isinstance(value, dict):
        raise RouterError(f"{path} must contain a JSON object")
    return value


def _safe_skill_path(root: Path, skill_id: str, catalog_path: str) -> Path:
    expected = Path("skills") / skill_id / "SKILL.md"
    relative = Path(catalog_path)
    if relative != expected or relative.is_absolute() or ".." in relative.parts:
        raise RouterError(f"Unsafe or non-canonical skill path for {skill_id!r}")
    current = root
    for part in relative.parts:
        current = current / part
        if current.is_symlink():
            raise RouterError(f"Symlinked skill path is not allowed: {relative}")
    resolved = current.resolve()
    if not resolved.is_relative_to(root.resolve()) or not resolved.is_file():
        raise RouterError(f"Skill file is missing or outside repository: {relative}")
    return resolved


def _description(skill_file: Path) -> str:
    try:
        content = skill_file.read_text(encoding="utf-8-sig")
    except (OSError, UnicodeError) as exc:
        raise RouterError(f"Cannot read {skill_file}: {exc}") from exc
    lines = content.splitlines()
    if not lines or lines[0].strip() != "---":
        return ""
    try:
        closing = next(i for i in range(1, len(lines)) if lines[i].strip() == "---")
    except StopIteration:
        return ""
    try:
        # SafeLoader is intentional: some legacy skill files contain duplicate
        # metadata keys; routing needs only the description and never executes YAML.
        metadata = yaml.safe_load("\n".join(lines[1:closing]))
    except yaml.YAMLError:
        return ""
    if not isinstance(metadata, dict):
        return ""
    value = metadata.get("description", "")
    return value.strip() if isinstance(value, str) else ""


def load_documents(root: Path | str = ROOT) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    """Load catalog metadata and frontmatter descriptions; never load skill bodies."""
    root = Path(root).resolve()
    catalog = _read_json(root / "catalog" / "portable-skills-phase-1.json")
    adapters = _read_json(root / "adapters" / "host-adapters.json")
    records = catalog.get("skills")
    hosts = adapters.get("hosts")
    if not isinstance(records, list) or not isinstance(hosts, dict):
        raise RouterError("Catalogue skills and adapter hosts must be arrays/objects")

    documents: list[dict[str, Any]] = []
    seen: set[str] = set()
    for item in records:
        if not isinstance(item, dict):
            raise RouterError("Every catalogue skill record must be an object")
        skill_id = item.get("id")
        catalog_path = item.get("path")
        if not isinstance(skill_id, str) or not skill_id or skill_id in seen:
            raise RouterError(f"Missing or duplicate skill id: {skill_id!r}")
        if not isinstance(catalog_path, str):
            raise RouterError(f"Missing skill path for {skill_id!r}")
        seen.add(skill_id)
        skill_file = _safe_skill_path(root, skill_id, catalog_path)
        description = _description(skill_file)
        domain = item.get("domain", "")
        if not isinstance(domain, str):
            domain = ""
        # Apply field-aware term weights: distinctive ID tokens are strong,
        # descriptive prose is normal, and broad domain labels are weak.
        id_terms = tokenize(skill_id.replace("-", " "))
        description_terms = tokenize(description)
        domain_terms = set(tokenize(domain))
        weighted_terms: Counter[str] = Counter()
        for term in description_terms:
            weighted_terms[term] += 1.0
        for term in id_terms:
            weighted_terms[term] += 0.25 if term in domain_terms else 1.5
        for term in sorted(domain_terms):
            if term not in weighted_terms:
                weighted_terms[term] = 0.25
        documents.append({
            "id": skill_id,
            "domain": domain,
            "description": description,
            "status": item.get("status"),
            "license": item.get("license"),
            "terms": weighted_terms,
        })
    documents.sort(key=lambda document: document["id"])
    return documents, hosts


def _bm25(query_terms: list[str], document: dict[str, Any], idf: dict[str, float],
          average_length: float, total_documents: int) -> float:
    frequencies: Counter[str] = document["terms"]
    length = sum(frequencies.values())
    k1, b = 1.5, 0.75
    score = 0.0
    for term in query_terms:
        frequency = frequencies.get(term, 0)
        if not frequency:
            continue
        denominator = frequency + k1 * (1 - b + b * length / max(average_length, 1))
        score += idf.get(term, 0.0) * (frequency * (k1 + 1) / denominator)
    if not score:
        return 0.0
    # Bounded, comparable score for abstention and client display.
    return score / (score + math.sqrt(max(total_documents, 1)))


def rank_documents(query_terms: list[str], documents: list[dict[str, Any]], *,
                   negated_terms: set[str] | None = None) -> list[tuple[float, dict[str, Any]]]:
    """Return BM25-ranked documents with a penalty for explicitly negated concepts."""
    if not query_terms or not documents:
        return []
    document_frequency: Counter[str] = Counter()
    for document in documents:
        document_frequency.update(document["terms"].keys())
    count = len(documents)
    idf = {
        term: math.log(1 + (count - frequency + 0.5) / (frequency + 0.5))
        for term, frequency in document_frequency.items()
    }
    average_length = sum(sum(doc["terms"].values()) for doc in documents) / count

    ranked: list[tuple[float, dict[str, Any]]] = []
    for document in documents:
        score = _bm25(query_terms, document, idf, average_length, count)
        if score <= 0:
            continue
        if negated_terms and (negated_terms & set(document["terms"])):
            score *= NEGATION_PENALTY
        matched = sorted(set(query_terms) & set(document["terms"]))
        ranked.append((score, {**document, "matched_terms": matched}))
    ranked.sort(key=lambda pair: (-pair[0], pair[1]["id"]))
    return ranked


def route(query: str, *, root: Path | str = ROOT, host: str | None = None,
          allowed_skill_ids: set[str] | None = None, limit: int = DEFAULT_LIMIT,
          min_score: float = DEFAULT_MIN_SCORE) -> dict[str, Any]:
    """Rank relevant canonical skills, abstaining on empty or weak matches."""
    if not isinstance(query, str) or not query.strip():
        raise RouterError("query must be a non-empty string")
    if not 1 <= limit <= 20:
        raise RouterError("limit must be between 1 and 20")
    if not 0 <= min_score <= 1:
        raise RouterError("min_score must be between 0 and 1")

    documents, hosts = load_documents(root)
    catalog_skill_count = len(documents)
    if host is not None and host not in hosts:
        raise RouterError(f"Unknown host adapter: {host}")
    if allowed_skill_ids is not None:
        if not isinstance(allowed_skill_ids, set):
            raise RouterError("allowed_skill_ids must be a set of canonical skill IDs")
        unknown = allowed_skill_ids - {document["id"] for document in documents}
        if unknown:
            raise RouterError(f"Unknown skill IDs in scope: {', '.join(sorted(unknown))}")
        documents = [doc for doc in documents if doc["id"] in allowed_skill_ids]

    query_terms, blocked_terms = _parse_query_tokens(query)
    if not query_terms:
        return {
            "query": query,
            "matches": [],
            "abstained": True,
            "reason": "No searchable terms after normalization.",
            "catalog_skill_count": catalog_skill_count,
        }

    if not documents:
        return {
            "query": query,
            "matches": [],
            "abstained": True,
            "reason": "No skills are available in the requested scope.",
            "catalog_skill_count": catalog_skill_count,
        }

    ranked = rank_documents(query_terms, documents, negated_terms=blocked_terms)
    matches = []
    for score, document in ranked:
        if score < min_score or len(matches) >= limit:
            continue
        host_info = hosts.get(host, {}) if host else {}
        matches.append({
            "skill_id": document["id"],
            "score": round(score, 4),
            "matched_terms": document["matched_terms"],
            "description": document["description"],
            "domain": document["domain"],
            "license": document["license"],
            "host": host,
            "host_directory": host_info.get("directory") if host_info else None,
            "host_runtime_tested": host_info.get("runtime_tested") if host_info else None,
            "support_level": "discovery-not-runtime-tested" if host_info and not host_info.get("runtime_tested") else (
                "adapter-declared" if host_info else "host-not-selected"
            ),
        })

    abstained = not matches
    return {
        "query": query,
        "matches": matches,
        "abstained": abstained,
        "reason": "No skill met the relevance threshold." if abstained else None,
        "catalog_skill_count": catalog_skill_count,
    }

def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("query", help="Task description to route")
    parser.add_argument("--root", type=Path, default=ROOT)
    parser.add_argument("--host", choices=("codex", "claude", "gemini", "copilot", "grok"))
    parser.add_argument("--limit", type=int, default=DEFAULT_LIMIT)
    parser.add_argument("--min-score", type=float, default=DEFAULT_MIN_SCORE)
    args = parser.parse_args()
    try:
        result = route(args.query, root=args.root, host=args.host,
                       limit=args.limit, min_score=args.min_score)
    except RouterError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
