from __future__ import annotations

import sys
import unittest
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import evaluate_skill_router
import skill_router


class EvaluateSkillRouterTests(unittest.TestCase):
    def setUp(self) -> None:
        self.documents = [
            {
                "id": "android-compose",
                "domain": "Android",
                "description": "Build Android apps with Kotlin and Jetpack Compose.",
                "license": "MIT",
                "terms": Counter(skill_router.tokenize(
                    "android-compose Android Build Android apps Kotlin Jetpack Compose"
                )),
            },
            {
                "id": "minecraft-bedrock",
                "domain": "Minecraft",
                "description": "Create Minecraft Bedrock add-ons and resource packs.",
                "license": "UNLICENSED",
                "terms": Counter(skill_router.tokenize(
                    "minecraft-bedrock Minecraft Bedrock add-ons resource packs"
                )),
            },
        ]
        self.data = {
            "schema_version": "1.0.0",
            "status": "seed_cases_only_not_runtime_tested",
            "description": "Small test fixture.",
            "requirements": {"positive_cases_per_skill": 5, "negative_cases_per_skill": 5},
            "skills": [],
        }
        for skill_id, relevant, irrelevant in (
            ("android-compose", "Build Android app with Kotlin Compose", "Create Minecraft Bedrock add-on"),
            ("minecraft-bedrock", "Create Minecraft Bedrock add-on", "Build Android app with Kotlin Compose"),
        ):
            self.data["skills"].append({
                "skill_id": skill_id,
                "positive_cases": [
                    {"id": f"{skill_id}-p-{i}", "prompt": relevant, "expected_activation": True, "rationale": "Relevant."}
                    for i in range(5)
                ],
                "negative_cases": [
                    {"id": f"{skill_id}-n-{i}", "prompt": irrelevant, "expected_activation": False, "rationale": "Not relevant."}
                    for i in range(5)
                ],
            })

    def test_report_measures_positive_and_negative_target_pairs(self) -> None:
        report = evaluate_skill_router.evaluate(self.data, self.documents, top_k=1)
        self.assertEqual(report["corpus"]["positive_target_pairs"], 10)
        self.assertEqual(report["corpus"]["negative_target_pairs"], 10)
        self.assertEqual(report["positive_retrieval"]["hit_at_k"], 1.0)
        self.assertEqual(report["default_threshold_metrics"]["false_positive"], 0)
        self.assertEqual(report["evaluation_status"], "seed_cases_only_not_runtime_tested")

    def test_repeated_prompts_are_scored_once_but_counted_per_target_pair(self) -> None:
        report = evaluate_skill_router.evaluate(self.data, self.documents, top_k=1)
        self.assertEqual(report["corpus"]["distinct_prompts_scored"], 2)
        self.assertEqual(report["corpus"]["positive_target_pairs"], 10)
        self.assertEqual(report["corpus"]["distinct_positive_prompts"], 2)

    def test_positive_template_wrappers_are_removed_before_scoring(self) -> None:
        prefixes = (
            "A user has the following task: ",
            "Please review and help complete this request: ",
            "Investigate and resolve this problem: ",
            "Plan a safe, repeatable implementation for this requirement: ",
            "Prepare a verification checklist and evidence report for this capability: ",
        )
        for skill in self.data["skills"]:
            base = skill["positive_cases"][0]["prompt"]
            for index, case in enumerate(skill["positive_cases"]):
                case["prompt"] = prefixes[index] + base

        report = evaluate_skill_router.evaluate(self.data, self.documents, top_k=1)
        self.assertEqual(report["corpus"]["distinct_positive_prompts"], 10)
        self.assertEqual(report["corpus"]["distinct_positive_scoring_queries"], 2)
        self.assertEqual(report["corpus"]["distinct_prompts_scored"], 2)

    def test_invalid_seed_corpus_is_rejected(self) -> None:
        self.data["skills"][0]["positive_cases"].pop()
        with self.assertRaises(evaluate_skill_router.EvaluationError):
            evaluate_skill_router.evaluate(self.data, self.documents)

    def test_invalid_thresholds_are_rejected(self) -> None:
        with self.assertRaises(evaluate_skill_router.EvaluationError):
            evaluate_skill_router.evaluate(self.data, self.documents, thresholds=[])

    def test_invalid_top_k_is_rejected(self) -> None:
        with self.assertRaises(evaluate_skill_router.EvaluationError):
            evaluate_skill_router.evaluate(self.data, self.documents, top_k=0)

    def test_hard_positive_cases_include_competing_ranked_skills(self) -> None:
        report = evaluate_skill_router.evaluate(self.data, self.documents, top_k=1)
        cases = report["hardest_positive_cases"]
        self.assertTrue(cases)
        self.assertIn("top_candidates", cases[0])
        self.assertTrue(cases[0]["top_candidates"])
        self.assertEqual(cases[0]["top_candidates"][0]["rank"], 1)

    def test_best_threshold_is_marked_as_in_sample(self) -> None:
        report = evaluate_skill_router.evaluate(self.data, self.documents)
        self.assertIn("not a held-out estimate", report["best_threshold_on_seed_corpus"]["selection_warning"])


if __name__ == "__main__":
    unittest.main()
