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

### WP1 — routing foundation

Implemented on this branch:

- Offline, deterministic, metadata-only BM25 over canonical skill IDs, domains, and frontmatter descriptions.
- Distinctive ID terms receive more weight than broad domain labels; repeated domain words are not accidentally tripled.
- Explicit short negation phrases are handled with a bounded penalty. A term also present in the positive query is not treated as excluded.
- Stable tie-breaking by canonical skill ID, calibrated abstention left provisional, and consistent response shape on all return paths.
- No network access, shell execution, script execution, skill installation, or repository mutation during routing.

### WP1 — seed-corpus evaluation

- Evaluates 775 positive and 775 negative per-(prompt, target-skill) pairs across 155 skills.
- The five fixed positive wrappers are removed for an intent-diversity diagnostic; the seed set contains 467 distinct positive task bodies and 78 skills with multiple bodies.
- Repeated prompts are scored once, then expanded back into per-skill target pairs.
- Reports Hit@K, MRR, precision/recall/F1, pair-level false-positive rate, threshold sweep, per-skill failure rates, hardest positive target cases, and competing top-ranked skills.
- Evaluator shares the production router's tokenizer and ranking pipeline.
- Runs in CI on Python 3.12 and 3.13; deterministic metric parity is required.

### Observed seed baseline — CI run 51654857652

After stripping the five fixed positive-case wrappers, scoring 467 distinct positive task bodies and 203 distinct negative prompts (670 canonical queries total), both Python 3.12 and 3.13 produced identical metrics:

- 775 positive and 775 negative per-skill target pairs across 155 skills.
- Hit@5: 78.3%; MRR: 0.642.
- At the default threshold 0.12: precision 96.5%, recall 78.3%, F1 0.865, and negative-target pair FPR 2.8%.
- The best in-sample threshold was 0.25 (precision 97.4%, recall 78.2%, F1 0.868, pair-FPR 2.1%). The small F1 increase is not held-out evidence, so the default remains 0.12.
- Four descriptions were clarified against their actual guide workflows (UsageTap integration, Codex SDLC project delivery, Codex code review, and Vercel deployment verification). No license state or skill body was changed.
- Five skills still have zero Hit@5 in this seed run; the evaluator now reports hardest positive cases and competing ranked skills rather than hiding those failures in aggregate metrics.

### Current constraints

- Seed examples are synthetic and contain repeated prompt templates; they are not independent samples of real user tasks.
- A negative pair means one named skill should not activate; a different skill may legitimately match the same prompt.
- No host runtime activation, end-user relevance, or effectiveness conclusion can be drawn from these metrics.
- The default router threshold remains provisional pending task-diverse held-out data and manual review of false activations.
- Router discovery remains read-only: no network, shell, skill-script execution, installation, or repository mutation.

### Validation history

The first PR CI run surfaced duplicate YAML frontmatter keys in two existing skill guides. Both upstream review SHAs were preserved under distinct metadata keys. The checksum inventory is refreshed on every update. The latest CI run 51654857652 passed 92 unit tests on Python 3.12 and 3.13, Agent Skills format, repository/checksum validation, routing fixture validation, the full router evaluation, workflow security, and zizmor. Both Python versions produced identical benchmark metrics.
