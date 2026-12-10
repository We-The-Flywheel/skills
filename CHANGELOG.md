# Changelog

## 0.44.0 - Broken Links Auditor

Adds Akii’s MIT-licensed link audit skill with fixes to the shell examples for local extraction and parallel URL checks. Full-site mode requires the Ahrefs site-audit MCP.

## 0.43.1 — curiosity loops

- Viral adds an optional question-and-answer structure for narrative Reels.

## 0.43.0 — ad variant matrix and diagram explainer

- cinematic-ad: new `references/ad-variant-matrix.md` (hook × meat × CTA, hooks from five sources across three awareness levels, five meat formats, five-part CTA, video page before calendar for high-ticket offers), wired into Stage 0 and a new Stage 5 variants step.
- viral: new `references/diagram-explainer.md`, the faceless animated-diagram explainer Reel with a comment-keyword close, linked from Step 1.

## 0.42.0 — viral

- Added one Instagram skill for planning, reviewing and scoring posts by channel. It includes channel playbooks, Mosseri’s ranking guidance, a one-take expert Reel format and a post-performance review.

## 0.41.1 — mcp-server probe fixes

- mcp-server: the shell probes keep the `Mcp-Session-Id` and `MCP-Protocol-Version` headers from `initialize` and send `notifications/initialized`, so stateful Streamable HTTP servers are not misreported as broken.
- mcp-server: the registry example lists a hosted server under `remotes`; `packages` is only for runnable packages.

## 0.41.0 — mcp-server

- New skill mcp-server (community contribution, PR #22): register, verify and debug MCP servers over stdio and Streamable HTTP, with handshake and tools/list probes, a failure-mode table and the registry manifest pattern.

## 0.40.1 — Skill discovery

Clarified task descriptions and headings for planning, content review, architecture, design and session skills. Includes the cinematic ad and modern web guidance skills.

## 0.40.0 — websitegrounding evidence methods

- websitegrounding gains `references/evidence-methods.md`: cluster real visitor language into audiences, write and stress-test a positioning sentence, and turn approved evidence into proof units for supported claims. Adapted from Ootto's MIT claude-content-skills (attribution in NOTICE).

## 0.39.0 — modern-web-guidance

- New skill modern-web-guidance: the Chrome/Edge/Firefox/MDN Modern Web Guidance guides (Apache-2.0, upstream v1.0.2) vendored at a pinned revision, with an offline BM25 search/retrieve script in place of the upstream npx CLI. No package download, no telemetry. Top-5 hit rate about 93% on upstream's own agent query test split.
- scrub-check no longer flags the CSS `sin()` function as the internal host name.

## 0.38.0 — riff reference mode

- multillm council seats move to cheaper, newer models: DeepSeek V3.2, Mistral Small 3.2 and Llama 4 Maverick.
- riff takes reference sites with a fidelity (replica, close, loose) and anti-references, writes each reference down as measured values before any direction, and runs an anti-slop scan and a 390 px check before showing directions. Adds a local overlay hook (`house/riff.md`).

## 0.38.2 — Cinematic Ad montage planning

- Plan the transition from a spoken line to a music-led montage in the shot list, including the music cue and the first image that pays off the line.

## 0.38.1 — AEO / GEO defined in content-gate

- `content-gate` Step 9 now defines AEO, GEO and LLM optimization: the same commercial "best X" content written for SEO, one dedicated page per related topic, and an eight-point checklist for pages answer engines can quote.

## 0.38.0 — Cinematic Ad

- Add `cinematic-ad`: a five-stage pipeline for AI video ads and dialogue scenes (brief and characters, shot list and props, reference sheets and voices, 3D previs with 180-degree camera blocking, draft-then-upscale generation with an anti-robotic acting pass). Ships a scene-bible template and nine fill-in prompt templates.

## 0.37.2 — Resumable council with explicit coverage

- Save atomic, request-bound checkpoints and reuse answers and valid peer rankings on resume; completed runs return the original result metadata without new provider calls.
- Report every configured model, actual answer/ranking coverage, degraded results and retry times. Invalid rankings never invent a peer order; key-wide failures stop bounded retries and fallback.
- Include preflight usage and add maintained fake-gateway, failure/recovery and CLI subprocess regressions. Keep the canonical multillm command and multi-llm shortcut.

## 0.37.1 — Learn from interactions and mistakes

- Wrapup reviews user corrections and agent errors, including short interactions, and saves concrete prevention guidance with evidence in an authorized durable location.

## 0.37.0 — Approved skill names and combined website grounding

- Rename videoedit, architectureaudit and idiocycheck; combine site brief and charter/KPI grounding as websitegrounding. Preserve explicit legacy shortcuts.

## 0.36.2 — Restore multillm

- Restore `wtf:multillm` as the canonical command. Keep `wtf:multi-llm` as an explicit-only compatibility shortcut; clone upgrades back up the old implementation.

## [0.36.1] - 2026-10-20

- Rename the explicit `grill-me` shortcut to `grillme`; keep `grilling` as the automatic skill. Clone installs archive the previous alias.

## 0.36.0 - 2026-10-13

- Shorter descriptions for 12 skills (riff, mission, content-gate, premortem, moodboard, release-gate, knowledgepanel, og-meta-check, multi-llm, idiocy-check, humanizer, wrapup). The skill listing loads into every session, so this cuts a fixed cost.
- humanizer: SKILL.md drops from 46 KB to 22 KB. Before/after examples and the full text of the lower-tier patterns move verbatim into `references/`, and the body points to the file to read for each group.
- wrapup: SKILL.md drops from 36 KB to 23 KB. Templates and conditional steps (handoff and decision templates, memory health, project-map formats, metrics, error handling, manual mode) move verbatim into `references/`. Steps that run every time stay inline.

## 0.35.1 - 2026-10-10

- Make `grill-me` and `end` explicit shortcuts, leaving automatic selection to `grilling` and `wrapup`. Both aliases work in harnesses without a Skill tool; clone installs refresh old aliases with a backup.
- Move retired `diagnose` and `writing-for-agents` sources outside plugin discovery while preserving attribution. The clone installer archives their legacy copies and the former `skill-writing` name.

## 0.35.0 - 2026-10-06

- grilling gains an open-questions mode: it collects the questions and decisions already waiting on the user (thread, session handoff, design docs) and asks them. It replaces the separate internal `questions` skill.
- grilling asks choice-shaped questions through an interactive picker (Claude Code's `AskUserQuestion`) when one exists, in batches of 4, and records the answers.
- Add `grill-me` as an alias for grilling, matching the upstream name in mattpocock/skills.

## 0.34.0 - 2026-10-05

- Require wrapup to verify commits, the selected remote base, and deployment before reporting completion.
- Verify local and remote deletion of merged topic branches and completed temporary worktrees, including squash merges and earlier session merges. Preserve active work and report blocked cleanup.
- Scope commits to authorized session changes in shared checkouts. The end alias inherits these checks.

## 0.33.0 - 2026-10-05

- Link content-gate's warning-only internal-link coverage check to the internal-linking workflow, preserve existing PASS/FAIL checks, and report unavailable proposal workflows accurately.
- Clarify that eligible pilot links are approved autonomously and still pass through the normal build and pull-request lane.

## [2026-10-02] - Public distribution mirror
### Changed
- Documented the shared development and reviewed publication workflow. Existing marketplace URLs, skill names, and package version remain unchanged.
### Fixed
- The public leak check now handles Git worktree metadata while continuing to scan repository content.

## 0.32.0 - 2026-10-04

- Add `end` as an alias for `wrapup`, so `/end` (or `wtf:end`) closes a session
  the same way.

## 0.31.0 - 2026-10-01

- Let organisations add private closure, drift and documentation checks to
  `wrapup` through the existing house-overlay mechanism.

## 0.30.0 - 2026-10-01

- Reversibly archive pangram, ultrahumanizer and longterm outside active discovery.
- Clarify website-build discovery and the brief, disposable POC, design and
  editorial scaffold handoffs.
