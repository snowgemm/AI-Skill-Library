from __future__ import annotations

import json
import sys
import tempfile
import unittest
from collections import Counter
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import skill_router


class SkillRouterTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        (self.root / "catalog").mkdir()
        (self.root / "adapters").mkdir()
        (self.root / "skills" / "android-compose").mkdir(parents=True)
        (self.root / "skills" / "minecraft-bedrock").mkdir(parents=True)
        (self.root / "skills" / "android-compose" / "SKILL.md").write_text(
            "---\nname: android-compose\ndescription: Build Android apps with Kotlin and Jetpack Compose.\n---\n\nPrivate body is not needed.",
            encoding="utf-8",
        )
        (self.root / "skills" / "minecraft-bedrock" / "SKILL.md").write_text(
            "---\nname: minecraft-bedrock\ndescription: Create and debug Minecraft Bedrock add-ons and resource packs.\n---\n\nPrivate body is not needed.",
            encoding="utf-8",
        )
        catalog = {
            "skills": [
                {"id": "android-compose", "domain": "Android", "path": "skills/android-compose/SKILL.md", "license": "MIT"},
                {"id": "minecraft-bedrock", "domain": "Minecraft", "path": "skills/minecraft-bedrock/SKILL.md", "license": "UNLICENSED"},
            ]
        }
        adapters = {"hosts": {"codex": {"directory": ".agents/skills", "runtime_tested": False}}}
        (self.root / "catalog" / "portable-skills-phase-1.json").write_text(json.dumps(catalog), encoding="utf-8")
        (self.root / "adapters" / "host-adapters.json").write_text(json.dumps(adapters), encoding="utf-8")

    def tearDown(self) -> None:
        self.temp.cleanup()

    def test_relevant_skill_ranks_first(self) -> None:
        result = skill_router.route("Build Android app using Kotlin Jetpack Compose", root=self.root)
        self.assertEqual(result["matches"][0]["skill_id"], "android-compose")
        self.assertGreater(result["matches"][0]["score"], 0)

    def test_unrelated_query_abstains(self) -> None:
        result = skill_router.route("Make sourdough bread", root=self.root)
        self.assertTrue(result["abstained"])
        self.assertEqual(result["matches"], [])

    def test_host_warning_is_explicit(self) -> None:
        result = skill_router.route("Android Compose", root=self.root, host="codex")
        self.assertFalse(result["matches"][0]["host_runtime_tested"])
        self.assertEqual(result["matches"][0]["support_level"], "discovery-not-runtime-tested")

    def test_scope_limits_candidates(self) -> None:
        result = skill_router.route("Minecraft Bedrock add-on", root=self.root,
                                    allowed_skill_ids={"minecraft-bedrock"})
        self.assertEqual([item["skill_id"] for item in result["matches"]], ["minecraft-bedrock"])

    def test_unknown_scope_id_is_rejected(self) -> None:
        with self.assertRaises(skill_router.RouterError):
            skill_router.route("Android", root=self.root, allowed_skill_ids={"missing"})

    def test_unknown_host_is_rejected(self) -> None:
        with self.assertRaises(skill_router.RouterError):
            skill_router.route("Android", root=self.root, host="unknown")

    def test_empty_query_is_rejected(self) -> None:
        with self.assertRaises(skill_router.RouterError):
            skill_router.route("  ", root=self.root)


    def test_tokenless_query_abstention_matches_response_schema(self) -> None:
        result = skill_router.route("!!! ???", root=self.root)
        self.assertTrue(result["abstained"])
        self.assertEqual(result["matches"], [])
        self.assertEqual(result["catalog_skill_count"], 2)

    def test_empty_scope_abstention_matches_response_schema(self) -> None:
        result = skill_router.route("Android Compose", root=self.root, allowed_skill_ids=set())
        self.assertTrue(result["abstained"])
        self.assertEqual(result["catalog_skill_count"], 2)

    def test_catalogue_is_loaded_once_per_route(self) -> None:
        original = skill_router.load_documents
        with mock.patch.object(skill_router, "load_documents", wraps=original) as loader:
            skill_router.route("Android Compose", root=self.root)
        self.assertEqual(loader.call_count, 1)


    def test_explicitly_negated_terms_are_separated_from_query_terms(self) -> None:
        query = "Configure a generic MCP server without Render."
        self.assertIn("mcp", skill_router.tokenize(query))
        self.assertNotIn("render", skill_router.tokenize(query))
        self.assertIn("render", skill_router.negated_tokens(query))

    def test_contrast_clause_keeps_following_positive_terms(self) -> None:
        query = "Do not use Render, but create a Minecraft Bedrock pack."
        self.assertNotIn("render", skill_router.tokenize(query))
        self.assertIn("minecraft", skill_router.tokenize(query))
        self.assertIn("render", skill_router.negated_tokens(query))


    def test_positive_terms_are_not_penalized_when_repeated_in_negation(self) -> None:
        query = "Review this code change for security without changing unrelated code."
        self.assertIn("code", skill_router.tokenize(query))
        self.assertNotIn("code", skill_router.negated_tokens(query))

    def test_unrequested_negated_domain_stays_blocked(self) -> None:
        query = "Configure generic MCP access without Render."
        self.assertNotIn("render", skill_router.tokenize(query))
        self.assertIn("render", skill_router.negated_tokens(query))

    def test_rather_than_negates_the_rejected_action(self) -> None:
        query = "Create a scheduled Render Cron Job rather than monitor it."
        self.assertNotIn("monitor", skill_router.tokenize(query))
        self.assertIn("monitor", skill_router.negated_tokens(query))

    def test_instead_of_negates_the_rejected_platform(self) -> None:
        query = "Configure public DNS instead of Render private networking."
        self.assertNotIn("render", skill_router.tokenize(query))
        self.assertIn("render", skill_router.negated_tokens(query))

    def test_domain_does_not_duplicate_terms_already_in_id_and_description(self) -> None:
        documents, _ = skill_router.load_documents(self.root)
        android = next(item for item in documents if item["id"] == "android-compose")
        self.assertAlmostEqual(android["terms"]["android"], 1.25)
        self.assertAlmostEqual(android["terms"]["compose"], 2.5)

    def test_specialist_identifier_terms_outweigh_broad_domain_terms(self) -> None:
        documents, _ = skill_router.load_documents(self.root)
        by_term = {}
        for query in ("Android", "Compose"):
            ranked = skill_router.rank_documents(skill_router.tokenize(query), documents)
            by_term[query] = ranked[0][0]
        self.assertGreater(by_term["Compose"], by_term["Android"])

    def test_negated_skill_concepts_are_downranked(self) -> None:
        documents = [
            {
                "id": "render-mcp",
                "domain": "Render",
                "description": "Set up Render MCP access for coding agents.",
                "license": "UNLICENSED",
                "terms": Counter(skill_router.tokenize("render-mcp Render Set up Render MCP access coding agents")),
            },
            {
                "id": "generic-mcp",
                "domain": "Developer tools",
                "description": "Configure generic MCP servers for local filesystem tools.",
                "license": "MIT",
                "terms": Counter(skill_router.tokenize("generic-mcp developer tools Configure generic MCP servers local filesystem tools")),
            },
        ]
        query = "Configure a generic MCP server for filesystem access without Render."
        ranked = skill_router.rank_documents(
            skill_router.tokenize(query),
            documents,
            negated_terms=skill_router.negated_tokens(query),
        )
        scores = {document["id"]: score for score, document in ranked}
        self.assertLess(scores["render-mcp"], scores["generic-mcp"])

    def test_invalid_limit_is_rejected(self) -> None:
        with self.assertRaises(skill_router.RouterError):
            skill_router.route("Android", root=self.root, limit=0)

    def test_noncanonical_catalog_path_is_rejected(self) -> None:
        catalog_path = self.root / "catalog" / "portable-skills-phase-1.json"
        catalog = json.loads(catalog_path.read_text(encoding="utf-8"))
        catalog["skills"][0]["path"] = "../outside/SKILL.md"
        catalog_path.write_text(json.dumps(catalog), encoding="utf-8")
        with self.assertRaises(skill_router.RouterError):
            skill_router.route("Android", root=self.root)

    def test_catalogue_skill_ids_are_unique(self) -> None:
        catalog_path = self.root / "catalog" / "portable-skills-phase-1.json"
        catalog = json.loads(catalog_path.read_text(encoding="utf-8"))
        catalog["skills"].append(dict(catalog["skills"][0]))
        catalog_path.write_text(json.dumps(catalog), encoding="utf-8")
        with self.assertRaises(skill_router.RouterError):
            skill_router.route("Android", root=self.root)


if __name__ == "__main__":
    unittest.main()
