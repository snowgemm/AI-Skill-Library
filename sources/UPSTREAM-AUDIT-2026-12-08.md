# Upstream source audit — 2026-12-08

## Scope and result

The 13 repositories in `catalog/external-sources.json` were checked against their immutable recorded import commits. Ten repositories have upstream drift; three current HEADs still equal their recorded pins. The ahead counts below represent commits since each recorded import pin at the time of this audit.

**No source import pin was changed.** Current upstream HEADs are recorded separately from immutable imported revisions. Focused local guidance was updated only where the relevant files and release notes were reviewed.

| Repository | Recorded import pin | Current HEAD | Ahead | Disposition |
|---|---|---|---:|---|
| [`agentskills/agentskills`](https://github.com/agentskills/agentskills) | `83021e2be457a9b6679148719c1f6074f0ad975e` | `83021e2be457a9b6679148719c1f6074f0ad975e` | 0 | Unchanged |
| [`android/skills`](https://github.com/android/skills) | `bf68e2d66a992a1e6aeb7e9263293cc23fcbf475` | `34c494c3338b336e14c8b7af7f64da7c119a7884` | 9 | Compose guidance selectively adapted |
| [`chrisbanes/skills`](https://github.com/chrisbanes/skills) | `72628aea92c9081df0ba96600f24af3f07f4a87a` | `6ad5df4e34f5db8ee9602693d2617dfa628103ba` | 72 | Drift recorded; no content imported |
| [`Mojang/minecraft-creator-tools`](https://github.com/Mojang/minecraft-creator-tools) | `a8f2cd2fc7aa7e7e075dbf54a4597319aa8b71e1` | `87de99d4088885fea053e99779ef749d8703c720` | 4 | Creator Tools 0.23.0 guidance selectively adapted |
| [`majidmanzarpour/threejs-game-skills`](https://github.com/majidmanzarpour/threejs-game-skills) | `8286774b22a2566bf894dbc825825c16921866af` | `8cbda8bbfeb9b47b4c683bc32edb9bf04e3e16e2` | 2 | VFX lifecycle and unpaused QA selectively adapted |
| [`obra/superpowers`](https://github.com/obra/superpowers) | `22f0b463e7a5e579904dd6211a520321035526f7` | `22f0b463e7a5e579904dd6211a520321035526f7` | 0 | Unchanged |
| [`trailofbits/skills`](https://github.com/trailofbits/skills) | `470419e16f97e112d01fc32f4898aea1755015d9` | `149d7b21f4067765b82e67029730b42d228ef4b4` | 2 | Drift recorded; taint-trace/CVSS not imported |
| [`vercel-labs/agent-skills`](https://github.com/vercel-labs/agent-skills) | `1a2c79d4e6c4a2283dc2c614b6538cbe1ed5ca62` | `5a37a6329fbad3666c3207392a6a7c0110e92efb` | 4 | Drift recorded; no content imported |
| [`supabase/agent-skills`](https://github.com/supabase/agent-skills) | `c9be0e931b7930f7d02126d04774d904c381e7d7` | `c9be0e931b7930f7d02126d04774d904c381e7d7` | 0 | Unchanged |
| [`NVIDIA/SkillSpector`](https://github.com/NVIDIA/SkillSpector) | `62c2fe8622f580ac292d4078c3b71f790194dbbd` | `9af01233e8f77a83c230829787e243e56d5c24e7` | 1234 | Skill-import security guidance independently adapted |
| [`MicrosoftDocs/Agent-Skills`](https://github.com/MicrosoftDocs/Agent-Skills) | `6ecdaf59cde880d0ef3d1715357b6c0b0c6696d8` | `9b16b5c7c7716949c83fc4bbdc448e0ada7f93a3` | 1 | Drift recorded; no content imported |
| [`GoogleChrome/modern-web-guidance`](https://github.com/GoogleChrome/modern-web-guidance) | `4dd968349e54ca45a05dd5c818fb035c9054b022` | `583b65a74d801452949eee62242c1e432b804b1e` | 4 | v1.0.4 drift recorded; external reference only |
| [`GoogleChrome/modern-web-guidance-src`](https://github.com/GoogleChrome/modern-web-guidance-src) | `5e5cd33a7738f21281e3027732bcbd58cfa82bf1` | `20b5518138a004a68e2ff4d55c746210f0980148` | 109 | Drift recorded; authoring source not imported |

## Selective integrations

### Android — Jetpack Compose

Reviewed Android Skills' Compose performance skill as of 2026-12-02. The portable guide now documents the `items` versus `itemsIndexed` `contentType` lambda signatures and scopes the recommendation to lazy containers mixing structurally different item types. It does not make `contentType` an unconditional requirement for homogeneous content.

References: [Android Skills current commit](https://github.com/android/skills/commit/34c494c3338b336e14c8b7af7f64da7c119a7884) · [Android lazy lists and grids](https://developer.android.com/develop/ui/compose/lists).

### Minecraft Bedrock — Creator Tools

Reviewed the Creator Tools 0.23.0 changelog dated 2026-12-06. The portable guide now covers removed one-word CLI aliases, grouped render/export commands, single-document multi-project JSON, TypeScript export/deploy verification, HTTP MCP passcode enforcement, and the distinction between `-i` project scoping and a universal sandbox. It also calls out path/link containment and keeping passcodes out of URLs and logs.

Reference: [Creator Tools reviewed commit](https://github.com/Mojang/minecraft-creator-tools/commit/87de99d4088885fea053e99779ef749d8703c720).

### Three.js — VFX and QA

Reviewed updated QA/profiler guidance and the added VFX skill. The portable guides now cover effect lifecycle/disposal, deterministic motion tests, shader numerical safety, measured render-cost budgets, player/readability constraints, and unpaused multi-phase VFX evidence. No starter kit, binary, helper script, or bundled VFX asset was copied.

Reference: [Three.js Game Skills reviewed commit](https://github.com/majidmanzarpour/threejs-game-skills/commit/8cbda8bbfeb9b47b4c683bc32edb9bf04e3e16e2).

### Skill-import security

Reviewed NVIDIA SkillSpector 2.13.9's updated skill-inspector workflow. The library's import policy now requires matching the exact install artifact/channel, resolving tags to commits, scanning the installed subset, accounting for runtime-generated instruction text, and preserving scanner exit status separately from report writing. No SkillSpector code or host-managed skill body was imported.

Reference: [SkillSpector 2.13.9](https://github.com/NVIDIA/SkillSpector/commit/9af01233e8f77a83c230829787e243e56d5c24e7).

## Drift not imported in this pass

- Chris Banes Skills, Trail of Bits, Vercel Agent Skills, Microsoft Agent Skills, and Google Chrome guidance have newer commits. Their changed-file inventories were recorded, but their contents were not imported without task-specific file review and compatibility/license assessment.
- Agent Skills specification, Superpowers, and Supabase Agent Skills had no drift relative to their recorded pins.

## Integrity and licensing

- All 13 recorded import pins remain unchanged; current HEADs are observations, not automatic pin updates.
- No third-party skill body, starter kit, script, binary, or asset was copied.
- The portable guide count remains 155. The 147 `UNLICENSED` guides remain restricted from redistribution; this audit does not change any license status.
- The repository remains a private evaluation pre-release and is not approved for commercial distribution.
- Audit check time: `2026-12-07T19:00:00Z`.
