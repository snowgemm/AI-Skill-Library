# AI-Skill-Library v2 — incremental implementation plan

## Product goal

Evolve the current repository into a maintainable, multi-host skill system while retaining its existing provenance, license boundaries, installer safety, and quality gates. The canonical source remains `skills/<skill-id>/SKILL.md`; all generated outputs must be reproducible derivatives, never competing sources of truth.

## Non-goals

- No wholesale rewrite of the 155 skills.
- No automatic import or redistribution of private/host-managed plugin skill bodies.
- No automatic license assignment.
- No claim of universal compatibility, watermark removal, or AI-detector evasion.
- No execution of skill-provided scripts during routing or installation.

## Target architecture

```text
AI-Skill-Library/
├── AGENTS.md                    # concise entrypoint and routing policy
├── skills/<canonical-id>/
│   └── SKILL.md                 # canonical authored guide
├── catalog/
│   ├── portable-skills-phase-1.json
│   ├── restoration-status-148.json
│   ├── aliases.json             # canonical ID, aliases, deprecation metadata
│   └── manifest.json            # schema/version/hash inventory
├── adapters/
│   └── host-adapters.json       # host paths + evidence-backed support level
├── router/
│   └── schema.json              # stable request/response contract
├── scripts/
│   ├── skill_router.py          # deterministic metadata-only retrieval/ranking
│   ├── build_universal.py       # deterministic, non-destructive packaging
│   └── security_gate.py         # composed existing validators + import checks
├── evaluations/
│   ├── skill-routing-cases.json # curated seeds (not runtime evidence)
│   └── runtime/                 # host/version-specific invocation evidence
├── tests/
└── dist/                        # generated, ignored/reproducible output
```

## Router contract

Input:
- User task text.
- Optional host and host version.
- Optional allowed skill-ID scope.
- Optional maximum result count.

Output:
- Ranked canonical skill IDs.
- Relevance score and concise match rationale.
- Required host adapter and support-evidence label.
- Warnings for unverified host/runtime support.

Safety and determinism:
- Read metadata and skill descriptions only during routing; load full skill bodies only after selection.
- No network calls, shell execution, package installation, or skill-script execution.
- Never install or overwrite files.
- Stable tie-breaking by canonical skill ID.
- Return no match when confidence is below a calibrated threshold; do not force a Top-3 result.
- Keep ranking explanations inspectable and testable.

## Support maturity labels

1. `format-compatible`: static metadata and folder contract pass.
2. `discovery-tested`: exact host/version lists the skill from the documented project directory.
3. `invocation-tested`: positive and negative trigger tests pass on that host/version.
4. `evaluation-tested`: matched baseline/skill-enabled benchmark meets the documented quality and safety threshold.

A support label is always scoped to exact host/version and skill revision.

## Work packages and acceptance criteria

### WP0 — rights, provenance, identifiers
- Keep the repository pre-release until original-content rights are resolved.
- Add aliases only for IDs with evidence of malformed or historical naming.
- Verify catalogues, adapter IDs, evaluation fixtures, and checksums update atomically.
- Acceptance: no unresolved ID references; all license notices and exclusions preserved; current validation suite passes.

### WP1 — routing foundation
- Define a compact metadata index derived from canonical frontmatter.
- Implement deterministic lexical retrieval first; introduce BM25 only if measured retrieval quality warrants the dependency/complexity.
- Evaluate positive/negative cases and ambiguous tasks; calibrate abstention.
- Acceptance: deterministic output, no false claim of host runtime activation, tests for ranking, aliases, empty input, and no-match.

### WP2 — bilingual text quality and hygiene
- Separate style editing from Unicode security hygiene.
- Humanizer preserves author intent, facts, citations, and voice; it must not optimize for evading AI detectors.
- Sanitizer reports suspicious code points and offers explicit normalization/removal policies; preserve legitimate script-specific marks and bidirectional text where required.
- Acceptance: Vietnamese/English regression corpus, round-trip tests, no silent destructive normalization, clear audit report.

### WP3 — reproducible host packaging
- Generate only host targets whose official format and version are documented.
- Keep generated artifacts out of canonical source and mark them as build output.
- Test install path, no-overwrite behavior, rollback, and uninstall safety.
- Acceptance: deterministic package hashes and exact host/version compatibility evidence.

### WP4 — runtime and release evidence
- Run positive/negative activation tests on real host versions.
- Add matched baseline-versus-skill evaluation with repeated runs for critical tasks.
- Produce SBOM, checksums, provenance, and release notes.
- Acceptance: published evidence bundle; no broad compatibility or effectiveness claims unsupported by measurements.

## Initial implementation boundary

This plan is intentionally staged. The first code change should be a metadata-only deterministic router and its tests, not a mass rewrite of skills or a generated distribution bundle. A separate change should add `AGENTS.md` once the router schema and canonical metadata source are stable.


## Implementation status — 2026-12-24

### WP1 — routing foundation (initial implementation)

Implemented on this branch:

- `scripts/skill_router.py`: offline BM25 retrieval over canonical catalogue IDs, domains, and SKILL.md frontmatter descriptions.
- `rank_documents()` exposes the same deterministic ranking pipeline to the router and evaluator.
- The router loads the catalogue/frontmatter once per request and returns a schema-consistent `catalog_skill_count` on every abstention path.
- `router/schema.json`: JSON Schema request/response contract.
- Root `AGENTS.md`: agent entrypoint, source-of-truth, licensing, discovery, and validation rules.
- `tests/test_skill_router.py`: ranking, abstention, host evidence, scope validation, invalid input, duplicate IDs, canonical path safety, response shape, and one-load behavior.
- Host adapters marked `runtime_tested: false` remain explicitly labeled `discovery-not-runtime-tested`.

### WP1 — seed-corpus evaluation

Implemented:

- `scripts/evaluate_skill_router.py` evaluates all positive and negative per-skill target pairs in `evaluations/skill-routing-cases.json`.
- Repeated prompts are scored once and then reused for each labeled target pair; per-skill labels are not collapsed.
- Reports positive Hit@K and MRR, precision/recall/F1, specificity, false-positive rate, per-skill metrics, and a relevance-threshold sweep.
- The best threshold is labeled as an in-sample exploratory result, not a held-out estimate.
- Six unit tests cover target-pair accounting, prompt deduplication, fixture validation, parameter bounds, and this calibration warning.
- The evaluator runs in the existing Python 3.12/3.13 quality workflow.

### Current constraints

- Seed examples are synthetic and contain repeated prompt templates; they are not independent samples of real user tasks.
- A negative pair means one named skill should not activate; a different skill may legitimately match the same prompt.
- No host runtime activation, end-user relevance, or effectiveness conclusion can be drawn from these metrics.
- The default router threshold remains provisional pending task-diverse held-out data and manual review of false activations.
- Router discovery remains read-only: no network, shell, skill-script execution, installation, or repository mutation.

### Validation history

The first PR CI run passed the original unit tests but surfaced duplicate YAML frontmatter keys in two existing skill guides. Both upstream review SHAs were preserved under distinct metadata keys. The checksum inventory was refreshed, and subsequent CI on commit `b01c5da99977cc2b838c378dadfd312c3d50ee3b` passed Python 3.12/3.13 unit tests, Agent Skills format, repository/checksum validation, routing fixture validation, workflow security, and zizmor. The new evaluator and its workflow integration require a fresh CI result on the latest PR head.
