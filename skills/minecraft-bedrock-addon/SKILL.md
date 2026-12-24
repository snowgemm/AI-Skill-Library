---
name: minecraft-bedrock-addon
description: Create, debug, validate, and package Minecraft Bedrock behavior/resource packs, including manifests, dependencies, entities, blocks, items, localization, and Script API.
license: MIT
metadata:
  author: AI-Skill-Library contributors
  version: "1.2.0"
  upstream: https://github.com/Mojang/minecraft-creator-tools
  upstream-commit: a8f2cd2fc7aa7e7e075dbf54a4597319aa8b71e1
  previously-reviewed-upstream-head: 87de99d4088885fea053e99779ef749d8703c720
  reviewed-upstream-head: 114ebc99f31ba2fd37e7daf71643ea1c9f940fd6
---

# Minecraft Bedrock Add-on Engineering

This skill is for Minecraft: Bedrock Edition add-ons (behavior packs and resource packs). It does not apply to Java Edition mods, datapacks, or server plugins.

## 1. Inspect the project first

- Identify the project root and every behavior/resource pack. Locate each `manifest.json`.
- Read header/module UUIDs, version arrays, `min_engine_version`, module types, dependencies, and pack relationships.
- Check namespaces, referenced identifiers, file paths, format versions, and target Bedrock version.
- Preserve existing UUIDs and versioning unless a deliberate migration is requested. Randomizing UUIDs can break worlds and pack dependencies.
- Determine whether the pack uses Script API modules and inspect their declared versions and entry points.

## 2. Keep pack structure coherent

- Keep behavior and resource responsibilities separate.
- Ensure dependency UUIDs point to the correct pack header UUIDs and use compatible version values.
- Keep entity identifiers, component groups, events, loot tables, recipes, spawn rules, animations, controllers, geometry, textures, and localization references consistent.
- Use the correct namespace for custom content; reserve `minecraft:` identifiers for vanilla content.
- Avoid editing files inside the installed game's vanilla packs. Work only in the user's project.

## 3. Diagnose from evidence

1. Reproduce the issue and identify the affected pack/content identifier.
2. Run the current supported validator or inspect Content Log output.
3. Separate errors, warnings, recommendations, expected vanilla references, and possible false positives.
4. Trace each unresolved reference to its source file and verify spelling, namespace, case, and path.
5. For runtime-only issues (invisible entities, missing textures, raw localization keys, event failures), use Content Log and test in the target Bedrock version.
6. Change one root cause at a time and validate again.

Do not treat a successful static validation as proof that in-game behavior is correct.

## 4. Version and compatibility discipline

- Check current Microsoft/Mojang documentation, Creator Tools release notes, and the installed CLI help before using new components or Script API methods.
- Creator Tools currently documents Node.js 22 or later. Verify the installed Node.js and tool versions before running commands; do not assume an older environment is compatible.
- Prefer version-matched skills and references exposed by the installed Creator Tools package/MCP server when available. A skill printed from a different package version may describe different commands.
- Treat upstream HEAD moving beyond the recorded source pin as drift, not permission to update it automatically. Review the exact changed skill/schema/API files, dependencies, license notices and Minecraft EULA boundaries before changing a pin or importing material.
- Match schemas and API modules to the declared target version.
- Do not blindly rewrite every `format_version` or `min_engine_version`; confirm the schema migration and compatibility impact first.
- Prefer official validation output and current Creator Tools documentation over remembered command syntax.

## 5. Safe tool usage

- Inspect `mct --help` and the specific `mct <command> --help` before relying on a flag. A command that does not support `--dry-run` should fail rather than be treated as safely previewed; do not assume unsupported flags are ignored harmlessly.
- For reproducible automation, pin a reviewed Creator Tools package version. Do not use an unbounded `@latest` in CI or repeatable build scripts unless the user explicitly accepts that update policy.
- Use temporary output folders for generated reports so the user's project remains clean.
- Preview in-place fixes or make a backup/commit first. Explain destructive changes and ask before applying them.
- Never accept the Minecraft EULA for the user, set an environment variable that silently accepts it, or continue a workflow that requires acceptance before the user has accepted it themselves. Where the current CLI documents an explicit consent flow such as `mct eula --accept`, the user must run or confirm that action.
- Do not trust arbitrary file/folder paths supplied to an MCP or local tool. Confirm the command supports the operation, normalize paths, and keep writes within the selected project root.
- Creator Tools' HTTP API exposes only commands that explicitly opt in. Do not assume every CLI command is available through `mct serve`; validate inputs and handle unsupported operations as errors.
- A command that is interrupted or returns a non-zero exit status is not success. Check the actual output files and logs before reporting completion.
- Do not execute unreviewed scripts from downloaded packs or tools.

## 6. Creator Tools 0.23.0+ CLI and MCP compatibility

Creator Tools 0.23.0 (2026-12-06) includes breaking CLI and MCP security changes. Check the installed version before using remembered commands.

- Use grouped render/export commands: `mct render model`, `mct render structure`, `mct render vanilla`, `mct render batch`, `mct export addon`, and `mct export world`. The old one-word aliases were removed in 0.23.0 and fail; update scripts rather than relying on compatibility aliases.
- For multi-project `--json` commands, parse stdout as one JSON document and inspect its `results` and `failed` fields. Do not assume newline-delimited JSON records. Check the process exit code and stderr as well.
- HTTP MCP requests to `mct serve` now require an update/admin passcode in the `mctpc` header for every `/mcp` request, including localhost. A read-only passcode is not sufficient for tool calls. Keep passcodes out of URLs, source files, logs, and committed MCP configuration. For a local agent on the same machine, use the documented `mct mcp` transport when appropriate.
- Treat `-i <folder>` as a scope for specific project-creation tools, not as a universal sandbox for every MCP write tool. Other tools have their own project-path checks. Reject traversal (`..`), symlinks/junctions, unsafe hard-link situations, and UNC/network paths; keep operations inside the intended project and verify the resulting files.
- For TypeScript add-ons, confirm export/deploy actually includes the compiled entry script declared by the pack manifest. Missing imports or compilation errors must produce a failed command; check the exit code, error output, and archive contents rather than trusting a success-looking message or JSON fragment.

Always read the installed `mct` version's `mct skills`, `mct help <command>`, and command-specific help before automating. Upstream command contracts can change independently of the add-on's target Minecraft version.

## 7. Packaging and final checks

Before exporting a `.mcpack` or `.mcaddon`:
- Validate every included pack.
- Check manifest UUIDs, versions, dependencies, and minimum engine version.
- Confirm required icons, localization, textures, geometry, and referenced files exist.
- Test the add-on in the target Bedrock version when possible.
- Confirm the archive contains the intended BP/RP folders and no temporary reports or secrets.

Report the exact target version, validator/tool version, validation result, remaining warnings, and whether an in-game test was performed.

## References

- Minecraft Creator Tools: https://github.com/Mojang/minecraft-creator-tools
- Bedrock Creator documentation: https://learn.microsoft.com/minecraft/creator/
- Bedrock Wiki: https://wiki.bedrock.dev/

This is an independently edited portable workflow informed by Mojang's MIT-licensed Minecraft Creator Tools project. No vanilla assets or files under `res/latest/van` are included. See the accompanying license and EULA boundary notice.
