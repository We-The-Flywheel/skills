---
name: modern-web-guidance
description: |
  Look up current web-platform best practice before writing front-end code, so the agent uses native
  HTML/CSS/JS (dialog, popover, anchor positioning, container queries, view transitions, :user-invalid,
  field-sizing, progress, passkeys, Core Web Vitals) instead of 2019-era patterns and heavy libraries.
  Use at the start of any HTML, CSS or client-side JS task: building or fixing UI components, layout,
  animation, forms, validation, dark mode, accessibility, performance, security. Not for backend,
  infra, build tooling or tests. Offline: searches the vendored guide set, no npx, no telemetry.
department: engineering
allowed-tools:
  - Bash
  - Read
---

# Modern Web Guidance

Expert-curated guides from the Chrome, Edge, Firefox and MDN teams
([GoogleChrome/modern-web-guidance](https://github.com/GoogleChrome/modern-web-guidance), Apache-2.0),
vendored here at a pinned revision under `guides/`. The guides are byte-identical to upstream.
This SKILL.md and `scripts/mwg.py` are local: they replace upstream's
`npx -y modern-web-guidance@latest` CLI with an offline search over the same files, so nothing is
downloaded, nothing auto-updates, and nothing is sent to anyone.

`<skill-dir>` below is the folder holding this SKILL.md. All commands are read-only.

## Step 1. Search

Run one search per capability, with a **2–5 word English query** naming the user-visible capability or
UI primitive. Leave out framework names (React, Astro, Tailwind) and app nouns (product, route, file names).

```sh
python3 <skill-dir>/scripts/mwg.py search "light dismiss dialog"
```

- Translate intent into the primitive: "confirm before delete" → `"confirmation modal dialog"`,
  "pick a date" → `"date picker input"`.
- Split compound tasks: `"responsive table"` and `"dark mode toggle"`, not `"responsive table dark mode"`.
- Output is JSON `[{"id", "category", "description"}]`, best first, up to 5. Judge by `description`.
- Empty result (exit 1) or unrelated descriptions: rephrase **once** with the concrete noun (`dialog`,
  `popover`, `table`, `form`), then `mwg.py list` (optionally `--category forms`) for a broad audit.
  If nothing matches after that, the topic isn't covered: carry on without a guide.

## Step 2. Retrieve

Retrieve the matching specific guide(s) plus any broad discipline guide that applies (`html`, `css`, `js`,
`forms`, `accessibility`, `color`, `typography`, `performance`, `security`, `privacy`). Comma-separate ids.

```sh
python3 <skill-dir>/scripts/mwg.py retrieve "light-dismiss-a-dialog,dialog"
```

- A guide over ~9.5 KB is not printed (agent harnesses truncate long output). The script prints its file
  path instead: read that file **in full** with the file-reading tool, every line range.
- Guides cross-reference each other as `npx -y modern-web-guidance@latest retrieve "<id>"`. That means
  `mwg.py retrieve "<id>"`. **Never run npx** for this skill.

## Step 3. Build and verify against the guide

Write the code, then check it against the retrieved guide before finishing:
- the modern pattern and any fallback the guide requires are applied, without adding features nobody asked for;
- the guide's DON'Ts are absent (for example no `role="dialog"` on a native `<dialog>`);
- the user's request is fully met.

Guides describe the platform, not a brand. They do not override a project's design tokens, DESIGN.md
or design-review gates; use them for how a component is built, not how it looks.

## Step 4. Disclose

End the response that delivers the change with a `### Modern Web Guidance` section:
- one bullet per guide that shaped the code: `- **\`<id>\`**: <the non-obvious choice or fallback and the
  pitfall it prevented> ("<short verbatim quote of the rule>")`, at most 75 words each;
- if you searched but no guide applied, one sentence naming what you checked and why none applied.

Never cite an id or quote from memory after context compaction: retrieve again.

## Not included

- Upstream's `legacy-scan` (a 5 MB compiled bundle) is not vendored. For a modernization audit of an
  existing codebase, search per pattern instead (`"native progress element"`, `"autocomplete password field"`).
- Upstream's dense-embedding ranking. Local search is BM25 with a small synonym table. On upstream's own
  agent query set (test split) the right guide is in the top 5 for about 93% of queries.

## Updating

Pinned revision and licence hash live in the marketplace `vendor.json` (`modern-web-guidance`). Update with
`scripts/vendor-sync.sh pull modern-web-guidance`; it prints a diff for review because this SKILL.md is local.
Re-run `python3 -m unittest discover -s <skill-dir>/tests` after any update.
