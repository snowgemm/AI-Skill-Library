#!/usr/bin/env python3
"""Evaluate the lexical skill router against the repository's routing seed corpus.

These are offline fixture metrics, not AI-host activation or effectiveness tests.
"""
from __future__ import annotations

import argparse
import json
import sys
from collections import defaultdict
from pathlib import Path
from typing import Any, Iterable

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import skill_router  # noqa: E402
import validate_skill_evaluations  # noqa: E402


DEFAULT_THRESHOLDS = (0.03, 0.05, 0.08, 0.10, 0.12, 0.15, 0.20, 0.25, 0.30, 0.40, 0.50, 0.60)
POSITIVE_PROMPT_PREFIXES = (
    "A user has the following task: ",
    "Please review and help complete this request: ",
    "Investigate and resolve this problem: ",
    "Plan a safe, repeatable implementation for this requirement: ",
    "Prepare a verification checklist and evidence report for this capability: ",
)


def _strip_seed_wrapper(prompt: str) -> str:
    """Remove only the fixed leading templates used by the positive seed corpus."""
    for prefix in POSITIVE_PROMPT_PREFIXES:
        if prompt.startswith(prefix):
            return prompt[len(prefix):].strip()
    return prompt.strip()


class EvaluationError(ValueError):
    """Raised when routing seed data or evaluation parameters are invalid."""


def _ratio(numerator: int, denominator: int) -> float:
    return round(numerator / denominator, 6) if denominator else 0.0


def _threshold_metrics(
    positive_pairs: list[dict[str, Any]],
    negative_pairs: list[dict[str, Any]],
    *,
    threshold: float,
    top_k: int,
) -> dict[str, Any]:
    true_positive = sum(
        pair["rank"] is not None and pair["rank"] <= top_k and pair["score"] >= threshold
        for pair in positive_pairs
    )
    false_negative = len(positive_pairs) - true_positive
    false_positive = sum(
        pair["rank"] is not None and pair["rank"] <= top_k and pair["score"] >= threshold
        for pair in negative_pairs
    )
    true_negative = len(negative_pairs) - false_positive

    precision = _ratio(true_positive, true_positive + false_positive)
    recall = _ratio(true_positive, true_positive + false_negative)
    specificity = _ratio(true_negative, true_negative + false_positive)
    f1 = _ratio(2 * true_positive, 2 * true_positive + false_positive + false_negative)
    return {
        "threshold": round(threshold, 6),
        "top_k": top_k,
        "true_positive": true_positive,
        "false_positive": false_positive,
        "false_negative": false_negative,
        "true_negative": true_negative,
        "precision": precision,
        "recall": recall,
        "f1": f1,
        "specificity": specificity,
        "false_positive_rate": _ratio(false_positive, false_positive + true_negative),
        "negative_target_activation_rate": _ratio(false_positive, len(negative_pairs)),
    }


def _target_pairs(
    cases: list[dict[str, Any]],
    ranked_by_prompt: dict[str, dict[str, tuple[int, float]]],
    ranking_prompt_by_original: dict[str, str],
    *,
    expected_activation: bool,
) -> list[dict[str, Any]]:
    pairs: list[dict[str, Any]] = []
    for skill in cases:
        field = "positive_cases" if expected_activation else "negative_cases"
        for case in skill[field]:
            ranking_prompt = ranking_prompt_by_original[case["prompt"]]
            result = ranked_by_prompt[ranking_prompt].get(skill["skill_id"])
            rank, score = result if result is not None else (None, 0.0)
            pairs.append({
                "skill_id": skill["skill_id"],
                "case_id": case["id"],
                "prompt": case["prompt"],
                "rank": rank,
                "score": score,
            })
    return pairs


def evaluate(
    data: dict[str, Any],
    documents: list[dict[str, Any]],
    *,
    top_k: int = 5,
    thresholds: Iterable[float] = DEFAULT_THRESHOLDS,
    default_threshold: float = 0.12,
) -> dict[str, Any]:
    """Return reproducible positive retrieval and per-skill negative activation metrics."""
    if not 1 <= top_k <= 20:
        raise EvaluationError("top_k must be between 1 and 20")
    threshold_values = sorted(set(float(value) for value in thresholds))
    if not threshold_values or any(value < 0 or value > 1 for value in threshold_values):
        raise EvaluationError("thresholds must be non-empty, unique values between 0 and 1")
    if not 0 <= default_threshold <= 1:
        raise EvaluationError("default_threshold must be between 0 and 1")

    expected_ids = {document["id"] for document in documents}
    errors = validate_skill_evaluations.validate_data(data, expected_ids)
    if errors:
        raise EvaluationError("Invalid seed corpus: " + "; ".join(errors[:10]))

    ranked_by_prompt: dict[str, dict[str, tuple[int, float]]] = {}
    ranking_prompt_by_original: dict[str, str] = {}
    for skill in data["skills"]:
        for field in ("positive_cases", "negative_cases"):
            for case in skill[field]:
                original = case["prompt"]
                # Strip only known artificial positive-case wrappers; negative
                # prompts are preserved exactly as authored.
                canonical = _strip_seed_wrapper(original) if field == "positive_cases" else original
                ranking_prompt_by_original[original] = canonical

    all_prompts = set(ranking_prompt_by_original.values())
    for prompt in sorted(all_prompts):
        ranked = skill_router.rank_documents(
            skill_router.tokenize(prompt),
            documents,
            negated_terms=skill_router.negated_tokens(prompt),
        )
        ranked_by_prompt[prompt] = {
            item["id"]: (position, score)
            for position, (score, item) in enumerate(ranked, start=1)
        }

    positive_pairs = _target_pairs(
        data["skills"], ranked_by_prompt, ranking_prompt_by_original, expected_activation=True
    )
    negative_pairs = _target_pairs(
        data["skills"], ranked_by_prompt, ranking_prompt_by_original, expected_activation=False
    )
    positive_intents_by_skill = {
        skill["skill_id"]: {
            _strip_seed_wrapper(case["prompt"]) for case in skill["positive_cases"]
        }
        for skill in data["skills"]
    }
    distinct_positive_intent_bodies = {
        intent for intents in positive_intents_by_skill.values() for intent in intents
    }
    positive_count = len(positive_pairs)
    negative_count = len(negative_pairs)
    if not positive_count or not negative_count:
        raise EvaluationError("The corpus must contain positive and negative target pairs")

    positive_ranks = [pair["rank"] for pair in positive_pairs if pair["rank"] is not None]
    hit_count = sum(rank <= top_k for rank in positive_ranks)
    mrr = sum(1 / pair["rank"] if pair["rank"] is not None else 0 for pair in positive_pairs) / positive_count

    sweep = [
        _threshold_metrics(positive_pairs, negative_pairs, threshold=value, top_k=top_k)
        for value in threshold_values
    ]
    best = max(sweep, key=lambda row: (row["f1"], row["precision"], row["threshold"]))
    default_row = min(sweep, key=lambda row: abs(row["threshold"] - default_threshold))
    if default_row["threshold"] != round(default_threshold, 6):
        default_row = _threshold_metrics(
            positive_pairs, negative_pairs, threshold=default_threshold, top_k=top_k
        )

    per_skill: list[dict[str, Any]] = []
    for skill in data["skills"]:
        pos = [pair for pair in positive_pairs if pair["skill_id"] == skill["skill_id"]]
        neg = [pair for pair in negative_pairs if pair["skill_id"] == skill["skill_id"]]
        per_skill.append({
            "skill_id": skill["skill_id"],
            "positive_cases": len(pos),
            "positive_hit_at_k": _ratio(
                sum(pair["rank"] is not None and pair["rank"] <= top_k for pair in pos), len(pos)
            ),
            "positive_mrr": round(
                sum(1 / pair["rank"] if pair["rank"] is not None else 0 for pair in pos) / len(pos), 6
            ) if pos else 0.0,
            "negative_activation_rate_at_default": _ratio(
                sum(
                    pair["rank"] is not None and pair["rank"] <= top_k
                    and pair["score"] >= default_threshold for pair in neg
                ), len(neg)
            ),
        })

    false_examples = [
        pair for pair in negative_pairs
        if pair["rank"] is not None and pair["rank"] <= top_k and pair["score"] >= default_threshold
    ]
    false_examples.sort(key=lambda pair: (-pair["score"], pair["skill_id"], pair["case_id"]))

    hardest_positive_cases = []
    for pair in positive_pairs:
        ranked_for_prompt = ranked_by_prompt[ranking_prompt_by_original[pair["prompt"]]]
        top_candidates = sorted(
            ranked_for_prompt.items(),
            key=lambda item: (item[1][0], item[0]),
        )[:top_k]
        hardest_positive_cases.append({
            "skill_id": pair["skill_id"],
            "case_id": pair["case_id"],
            "rank": pair["rank"],
            "score": round(pair["score"], 6),
            "prompt": pair["prompt"],
            "top_candidates": [
                {"skill_id": skill_id, "rank": result[0], "score": round(result[1], 6)}
                for skill_id, result in top_candidates
            ],
        })
    hardest_positive_cases.sort(
        key=lambda pair: (
            pair["rank"] is not None,
            -(pair["rank"] or 0),
            pair["skill_id"],
            pair["case_id"],
        )
    )

    return {
        "evaluation_status": "seed_cases_only_not_runtime_tested",
        "method": "BM25 over canonical skill IDs, domains, and SKILL.md frontmatter descriptions, with a 0.10 score multiplier for explicitly negated terms not also present in positive query text",
        "top_k": top_k,
        "catalog_skill_count": len(documents),
        "corpus": {
            "skills": len(data["skills"]),
            "positive_target_pairs": positive_count,
            "negative_target_pairs": negative_count,
            "distinct_positive_prompts": len({
                case["prompt"] for skill in data["skills"] for case in skill["positive_cases"]
            }),
            "distinct_positive_scoring_queries": len({
                _strip_seed_wrapper(case["prompt"])
                for skill in data["skills"] for case in skill["positive_cases"]
            }),
            "positive_intent_bodies_after_template_strip": len(distinct_positive_intent_bodies),
            "skills_with_multiple_positive_intent_bodies": sum(
                len(intents) > 1 for intents in positive_intents_by_skill.values()
            ),
            "distinct_negative_prompts": len({
                case["prompt"] for skill in data["skills"] for case in skill["negative_cases"]
            }),
            "distinct_prompts_scored": len(ranked_by_prompt),
        },
        "positive_retrieval": {
            "hit_at_k": _ratio(hit_count, positive_count),
            "mean_reciprocal_rank": round(mrr, 6),
            "ranked_within_k": hit_count,
            "total": positive_count,
        },
        "default_threshold_metrics": default_row,
        "best_threshold_on_seed_corpus": {
            **best,
            "selection_warning": "Optimistic in-sample threshold selection; not a held-out estimate."
        },
        "threshold_sweep": sweep,
        "worst_positive_skills": sorted(
            per_skill, key=lambda row: (row["positive_hit_at_k"], row["positive_mrr"], row["skill_id"])
        )[:10],
        "hardest_positive_cases": hardest_positive_cases[:20],
        "highest_negative_activation_skills": sorted(
            per_skill, key=lambda row: (-row["negative_activation_rate_at_default"], row["skill_id"])
        )[:10],
        "strongest_negative_target_activations": [
            {key: pair[key] for key in ("skill_id", "case_id", "rank", "score", "prompt")}
            for pair in false_examples[:10]
        ],
        "limitations": [
            "Seed cases express intended per-skill activation, not measured AI-host behavior.",
            "Repeated prompt templates and shared negative prompts reduce independence of observations.",
            "Threshold sweep is exploratory; do not adopt the in-sample optimum without a held-out, task-diverse corpus.",
            "A negative target pair only says that one named skill should not activate; another skill may be appropriate."
        ],
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=ROOT)
    parser.add_argument("--top-k", type=int, default=5)
    parser.add_argument(
        "--thresholds",
        default=",".join(str(value) for value in DEFAULT_THRESHOLDS),
        help="Comma-separated score thresholds to compare.",
    )
    parser.add_argument("--default-threshold", type=float, default=0.12)
    parser.add_argument("--format", choices=("json", "text"), default="text")
    parser.add_argument("--output", type=Path, help="Optional path for a JSON report.")
    args = parser.parse_args()

    try:
        root = args.root.resolve()
        data = json.loads((root / "evaluations" / "skill-routing-cases.json").read_text(encoding="utf-8"))
        documents, _ = skill_router.load_documents(root)
        thresholds = [float(part.strip()) for part in args.thresholds.split(",") if part.strip()]
        report = evaluate(
            data, documents, top_k=args.top_k, thresholds=thresholds,
            default_threshold=args.default_threshold,
        )
    except (OSError, UnicodeError, json.JSONDecodeError, ValueError, skill_router.RouterError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2

    rendered = json.dumps(report, ensure_ascii=False, indent=2)
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(rendered + "\n", encoding="utf-8")
    if args.format == "json":
        print(rendered)
    else:
        corpus = report["corpus"]
        retrieval = report["positive_retrieval"]
        default = report["default_threshold_metrics"]
        best = report["best_threshold_on_seed_corpus"]
        print(f"Evaluated {corpus['positive_target_pairs']} positive and {corpus['negative_target_pairs']} negative target pairs across {corpus['skills']} skills.")
        print(
            f"Positive prompts: {corpus['distinct_positive_prompts']} original cases, "
            f"{corpus['distinct_positive_scoring_queries']} distinct task bodies after wrapper removal; "
            f"{corpus['distinct_negative_prompts']} distinct negative prompts; "
            f"{corpus['distinct_prompts_scored']} total canonical queries scored."
        )
        print(
            f"Positive task bodies after removing the five fixed seed wrappers: "
            f"{corpus['positive_intent_bodies_after_template_strip']} across "
            f"{corpus['skills']} skills; "
            f"{corpus['skills_with_multiple_positive_intent_bodies']} skills have multiple distinct bodies."
        )
        print(f"Positive retrieval: Hit@{args.top_k}={retrieval['hit_at_k']:.3f}; MRR={retrieval['mean_reciprocal_rank']:.3f}.")
        print(f"Default threshold {default['threshold']:.2f}: precision={default['precision']:.3f}, recall={default['recall']:.3f}, F1={default['f1']:.3f}, false-positive-rate={default['false_positive_rate']:.3f}.")
        print(f"Best in-sample threshold: {best['threshold']:.2f} (precision={best['precision']:.3f}, recall={best['recall']:.3f}, F1={best['f1']:.3f}); this is not held-out evidence.")
        print("Threshold sweep:")
        for row in report["threshold_sweep"]:
            print(
                f"  {row['threshold']:.2f}: P={row['precision']:.3f} "
                f"R={row['recall']:.3f} F1={row['f1']:.3f} "
                f"pair-FPR={row['false_positive_rate']:.3f}"
            )
        print("Lowest-recall skills:")
        for row in report["worst_positive_skills"][:5]:
            print(
                f"  {row['skill_id']}: Hit@{args.top_k}={row['positive_hit_at_k']:.2f}, "
                f"MRR={row['positive_mrr']:.3f}"
            )
        print("Hardest positive target cases:")
        for pair in report["hardest_positive_cases"][:5]:
            rank = str(pair["rank"]) if pair["rank"] is not None else "not ranked"
            top_ids = ", ".join(item["skill_id"] for item in pair["top_candidates"][:3])
            print(f"  {pair['skill_id']}: target-rank={rank}; top={top_ids}")
        print("Skills with the highest negative-target activation rates:")
        for row in report["highest_negative_activation_skills"][:5]:
            print(f"  {row['skill_id']}: {row['negative_activation_rate_at_default']:.2f}")
        print("Strongest negative target activations at the default threshold:")
        for pair in report["strongest_negative_target_activations"][:5]:
            prompt = " ".join(pair["prompt"].split())
            print(f"  {pair['skill_id']} (rank={pair['rank']}, score={pair['score']:.3f}): {prompt[:180]}")
        print("Status: seed cases only; no AI-host activation or effectiveness test was performed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
