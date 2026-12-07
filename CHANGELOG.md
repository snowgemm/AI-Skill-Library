# Changelog

All notable repository changes are documented here. A version is not considered released until a signed/tagged release points to a commit that passed its release gates.

## Unreleased — 0.7.0 pre-release restoration wave

### Changed
- Refreshed the 13-source upstream registry and added a dated audit report; current upstream HEADs are recorded separately from immutable import pins, and no source pin was changed.
- Updated Android Compose lazy-list `contentType` guidance against current Android documentation.
- Updated the Minecraft Bedrock guide for Creator Tools 0.23.0 CLI changes, HTTP MCP passcode enforcement, path containment, and TypeScript export verification.
- Added transferable Three.js VFX lifecycle, determinism, shader-safety, budget, and unpaused motion-QA practices without copying upstream kits or assets.
- Strengthened skill-import policy for exact installation artifacts, runtime-generated instruction text, and scanner exit/report integrity.
- Selectively strengthened `project-engineering-workflow` with specialist-skill and connected-tool routing, a security gate for third-party skills/agents, and rules for using durable project context without treating memory as evidence. Existing workflow sections and project guidance were retained; no third-party skill bodies or assets were copied.


### Added
- Added `sources/UPSTREAM-AUDIT-2026-12-08.md` with current HEAD observations, pinned revisions, drift counts, and selective integration decisions.
- Added the owner-defined cross-project engineering workflow distilled from saved working preferences; expanded Codex feature development, the Superpowers Git policy, and frontend guidance with explicit main-only rules and Modern Web Guidance integration.
- Fixed installer drift: skill IDs now load from the canonical portable catalogue instead of a duplicated hard-coded list; added tests for dynamic discovery and malformed catalogues.
- Added GoogleChrome Modern Web Guidance as a pinned, reference-only source (published skill packs plus linked authoring/evaluation repository); no upstream skill bodies or guide content copied.
- Strict Agent Skills frontmatter validation with duplicate-key detection.
- Repository consistency, provenance, immutable GitHub Actions pin and Git blob checksum validation.
- Failure-path tests for installer rollback and malformed skill metadata.
- Least-privilege quality CI for Python 3.12 and 3.13.
- Pinned zizmor workflow security analysis and explicit workflow-permission/automation invariants.
- Commercial readiness, per-component licensing, security, evaluation and compatibility documentation.
- Three specialist portable skills: Android Intent security, Three.js QA/release, and Supabase/PostgreSQL best practices.
- Three additional specialist portable skills and 80 routing cases (five positive and five negative for each initial skill set); fixtures do not claim host runtime activation.
- 23 independently authored Auth0/Render equivalents from public vendor documentation. Host-managed bodies were not copied; the new files are UNLICENSED pending a repository-level licensing decision.
- Current installed-skill inventory expanded from the preserved 125-item historical snapshot to 148 items after a live catalog comparison.
- 21 independently authored Data workflow guides and 25 Vibe Coder software-engineering guides were added; all 46 are UNLICENSED and not approved for redistribution.
- Portable installer, host adapters, catalog and routing fixtures expanded to 154 guides and 1,540 routing seed cases.
- Added 77 independent guides for Biohub ESM, Codex, GitHub/CodeRabbit, UsageTap/usage analysis, game development, plugin management, and Vercel.

### Changed
- Installer now excludes guides without reviewed redistribution terms by default; `--include-unlicensed` is an explicit evaluation-only opt-in and grants no redistribution rights.
- Repository validation now cross-checks manifest counters, source pin uniqueness, adapter ID uniqueness, license-status counts, and routing seed totals.
- Installer requires an existing project directory, stages selected guides before installation, refuses symlink paths and attempts rollback on failure.
- Upstream monitor checks only sources mapped to imported portable skills and fails closed if any monitored source cannot be checked.
- Upstream monitoring is read-only and compares upstream default-branch HEAD with immutable import pins; it creates or updates one GitHub Issue when drift is detected and never writes files, pins, branches, or PRs.
- Quality push checks are scoped to `main`.
- GitHub Actions are pinned to the verified commit behind their exact release tags.
- Host-support claims distinguish format compatibility, discovery, invocation and evaluation evidence.
- The completed pre-release hardening work is now on `main`; quality CI and the zizmor audit passed for commit `e98f79c74d96a4dd871f91e8e7451e369f3deeb6`.

- Android Compose and Minecraft Bedrock adaptations were reviewed against current upstream heads; the original imported source pins remain immutable.
- Minecraft guidance now covers current Creator Tools Node.js, `--dry-run`, EULA, command failure/interrupt, and API path-validation behavior.

- Installer and host adapter catalog expanded to 77 portable guides.

### Not yet verified
- Real host discovery and invocation for every advertised host/version and all 155 portable guides.
- Comprehensive security assessment and matched skill-effectiveness benchmark.
- SBOM, build provenance, signing and signature-verification process.
