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

### WP1 initial router slice

Implemented on the audit branch:

- `scripts/skill_router.py`: offline BM25 retrieval over canonical catalogue records and SKILL.md frontmatter descriptions.
- `router/schema.json`: JSON Schema contract for request and response objects.
- Root `AGENTS.md`: concise repository entrypoint, discovery guidance, licensing constraints, and required validation.
- `tests/test_skill_router.py`: ranking, abstention, host evidence, scope validation, invalid input, duplicate IDs, and canonical-path safety.
- Router output explicitly labels adapters whose `runtime_tested` value is false as `discovery-not-runtime-tested`.
- Routing does not load instruction bodies into the scoring index, access the network, execute scripts, or install files.

README now documents the router invocation and its limits. The root `AGENTS.md` gives agents the canonical source, discovery, licensing, and validation rules.\n\nThis is an initial implementation, not a calibrated production router. The default relevance threshold is provisional; the existing 1,550 seed cases must be used for offline retrieval evaluation before treating ranking quality as established. Host runtime activation remains untested.

### Validation finding and repair

The first PR CI run passed all 72 unit tests, including the 10 new router tests, but the Agent Skills format validator found duplicate YAML metadata keys in the Android Compose and Minecraft Bedrock guides. The earlier and later upstream review SHAs were retained as separate metadata fields (`previously-reviewed-upstream-head` and `reviewed-upstream-head`) so the history is preserved while the frontmatter remains valid YAML. The full CI suite must pass again on the repaired head before this slice is considered complete.
