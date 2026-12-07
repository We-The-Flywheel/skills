---
name: content-gate
description: >-
  Review a web page before publication for fact-checking, SEO, answer engine optimization (AEO), generative engine optimization (GEO), AI citations, FAQ and JSON-LD structured data, E-E-A-T, editorial voice, Open Graph previews and analytics. Use when deciding whether an article is ready to publish.
allowed-tools:
  - Read
  - Grep
  - Glob
  - Bash
  - WebFetch
  - AskUserQuestion
uses:
  - skill: og-meta-check
    relation: delegates
    why: Step 5 of the gate is owned by that skill
  - skill: humanizer
    relation: delegates
    why: Step 3 drafting quality
  - skill: multillm
    relation: delegates
    why: Step 2 truth-check
department: content
---

# Pre-publication content review for SEO, AEO and GEO

**Local overlay.** If `~/.local/share/flywheel/house/content-gate.md` exists, read it before starting and apply it on top of this skill: it holds an organisation's own rules, tools and paths for this workflow. Where the two conflict, the overlay wins. No overlay, no change.

You are a **gatekeeper, not an editor**. Every step below resolves to **PASS**
or **FAIL** with evidence — a rendered tag, a file path, a screenshot, a grep
hit. If any step fails, you stop and tell the user:

> "Content gate incomplete. Missing: [step(s)]. Complete these before publishing."

**Applies to:** blog posts, landing pages, product descriptions, SEO articles,
guides — any content destined for a public URL.

**Does NOT apply to:** commit messages, internal docs, READMEs, code comments,
one-liner UI labels.

Run the steps **in order** — early steps (drafting, fact-check) change the text
that later steps (meta tags, FAQ, schema) depend on.

---

## Step 0 — Scope

Before checking anything, establish:

1. **Which file(s)/page(s)** are being published, and the **routed URL** for
   each (map source path → URL using the framework's routing — don't assume).
2. **Page type** (article, landing page, product page, …) — it determines which
   schemas Step 7 requires and which exemptions apply.
3. **Exempt pages** in scope: homepages (`/`, `/<lang>/`), redirect/alias pages,
   paginated leaves (page 2+), and search-result pages skip Step 6 (FAQ); pure
   tool/calculator pages relax parts of Step 9. Note exemptions in the report —
   never silently skip.

If a dev server is needed for verification, start it (or confirm it's running)
and **fetch the actual URL to confirm the H1/title matches the source file**
before grepping anything. A passing check on the wrong page is worse than a
failing one on the right page.

---

## Step 0.5 — Keyword cannibalization

Before drafting or publishing, confirm this page won't **cannibalize** an
existing one. Cannibalization = two pages on the same site (same locale)
competing for the same primary keyword/intent, which splits ranking signals and
can suppress both.

Check:

1. Identify this page's **primary keyword / search intent**.
2. Search the site's **own corpus** for a page that already targets it — grep the
   content directory, scan the sitemap, or run a `site:<domain> "<keyword>"`
   search. Also check whether the live SERP for the target query already ranks
   **≥2 of the site's own URLs**.
3. If a same-site/same-locale page already owns that keyword (or ≥2 own URLs
   already rank), this is a **BLOCK**: consolidate the pages, differentiate the
   intent/keyword, or 301 the weaker URL **before** publishing.

**PASS:** no existing page competes for the primary keyword.
**BLOCK (FAIL):** a same-site/same-locale page already owns it.
**EXEMPT:** brand-new site/keyword with no existing coverage, or a site whose
corpus you can't inventory — note the exemption in the report, never silently skip.

---

## Step 1 — Draft with your strongest model, in the property's voice

- Content should be written (or heavily edited) by the **strongest writing
  model available** — weaker/faster models produce measurably flatter prose.
- If the repo carries a **`VOICE.md`** voice profile, load the **nearest** one
  (walk up from the content file's directory to the repo root; more specific
  files override, omitted sections cascade upward) and draft in that voice.
  Use its example paragraphs as few-shot anchors and its experience claims to
  ground the byline (feeds Step 7).
- No `VOICE.md`? Proceed generically — but flag it as a recommendation in the
  report.

**PASS:** draft exists, voice profile loaded (or its absence noted).

## Step 2 — Fact-check every verifiable claim

Hallucinated dates, stats, names, and prices are the fastest way to torch a
property's credibility.

1. Extract **atomic verifiable claims** from the draft: dates, statistics,
   names, prices, rights/licensing assertions, version numbers. Opinions and
   hedged statements are out of scope.
2. Split claims into **stable** (historical facts) vs **volatile** (prices,
   "current" anything, recent events).
3. If `wtf:multillm` is installed, run its **Content Truth-Check
   Mode** — cross-model disagreement is a hallucination flag. Otherwise verify
   in-session.
4. **Web-verify all volatile or disputed claims yourself** (WebFetch/search).
   Model consensus is never ground truth for volatile facts — only retrieval is.
5. Apply **surgical, voice-preserving fixes**. Keep a claim table (claim →
   verdict → source) for the report.

**PASS:** every volatile/disputed claim verified against a live source; fixes
applied.

## Step 3 — Remove AI tells

Run a de-AI pass on the final draft: em-dash overuse, rule-of-three patterns,
inflated symbolism ("stands as a testament"), vague attributions ("experts
say"), negative parallelisms, AI vocabulary ("delve", "tapestry", "crucial").

If `wtf:humanizer` is installed, use it — it also re-applies the `VOICE.md`
lexicon on top of the generic pass. Otherwise do a manual pass against those
patterns.

**No AI detectors in this gate.** Do not score gate content with an AI
detector (Pangram, GPTZero, Copyleaks, a local classifier) or treat such a
score as pass/fail. They measure origin, not quality, and the score is not
actionable: editing AI-origin text does not move it. Judge this step by
reading against the humanizer's patterns and the property's `VOICE.md`.

**PASS:** de-AI pass completed *after* the last substantive edit (re-run it if
Step 2 fixes changed the text).

## Step 4 — Hero / OG image

Every page needs a share image. Pages without one collapse to bare-URL previews
on iMessage/Slack/WhatsApp/X/LinkedIn — a silent visibility tax.

- **Size:** 1200×624 (or 1200×630) **JPEG**, < 5 MB (ideally < 300 KB), saved
  in the repo (e.g. `public/img/og/<slug>.jpg`) and referenced from the page's
  meta.
- **Brand-match:** look at an existing OG image from the same site first and
  match its palette/composition. Don't generate in a vacuum.
- If using a diffusion model (FLUX, SDXL, …) to generate it, include in the
  prompt: *"CRITICAL: NO TEXT WHATSOEVER, no labels, no words, no letters, no
  numbers visible on any object."* — these models render garbled text on
  anything resembling UI.
- Convert PNG output to JPEG (`sips -s format jpeg` on macOS, or ImageMagick).
- A sitewide default (`/img/og/default.jpg`) is the floor — a default image
  always beats none.

**PASS:** image exists at the referenced path, correct dimensions/format,
visually consistent with the site, no garbled generated text.

## Step 5 — Full OG / Twitter meta-tag set

**Owned by `wtf:og-meta-check`**, extracted so it can run standalone without
pulling in the other eight steps. Delegate to it and fold its one-line
verdict into this gate's report card below.

**PASS criterion (self-describing standalone):** the page renders the full
required OG + Twitter Card + canonical tag set (≥18 tags) from one shared
layout, all URLs absolute, `twitter:card=summary_large_image`, `og:image:alt`
present. **FAIL:** any required tag missing or a hard rule violated — see
`wtf:og-meta-check` for the full tag list, hard-rules table, and verification
command.

## Step 6 — FAQ block + FAQPage JSON-LD

Every standalone content page renders a **visible FAQ section AND** emits a
`FAQPage` JSON-LD block — both from **one shared partial**, citing the **same**
Q/A text. (JSON-LD without the visible block is a Google policy violation;
visible block without JSON-LD forfeits the rich result.)

- **3–6 Q/A pairs**, each answer 2–4 sentences of substantive prose.
- Questions are **real follow-ups** a reader would ask — not keyword
  re-phrasings of the H1.
- **Server-side rendered** — crawler-invisible client-JS FAQs don't count.
- Per-page FAQs by default; identical FAQs on every page get deduped to zero
  rich results.
- **Exempt:** homepages, redirect/alias pages, paginated leaves, search-result
  pages, email-only URLs. Per-page opt-out (`faq: false` frontmatter or
  explicit user instruction) is allowed but must be deliberate.

**Verify:**

```bash
total=$(find dist -name "*.html" | wc -l)
withfaq=$(grep -rl "FAQPage" dist/ | wc -l)
echo "FAQ coverage: $withfaq / $total"   # every miss must be an exempt page
```

## Step 7 — Schema + E-E-A-T completeness

**Part A — content-type-appropriate JSON-LD** (multiple schemas per page is
normal; render server-side; must validate in Google's Rich Results Test):

| Page type | Required schemas |
|---|---|
| All pages | `WebSite` (sitewide) + `BreadcrumbList` |
| Article / blog post | `Article` (`author`, `datePublished`, `dateModified`, `image`, `headline`) |
| Product page | `Product` with `Offer` (price, currency, availability) |
| Person / about | `Person` or `ProfilePage` with `sameAs` |
| How-to | `HowTo` with `HowToStep` |
| Generic landing | `WebPage` |

`dateModified` reflects **real** content updates — never build timestamps.
Schema claims must match visible page content.

**Part B — visible E-E-A-T signals:**

- **Author byline** — a real, named person (not "Staff" / "Editorial Team" /
  "AI"), linking to a bio page with `Person` JSON-LD and `sameAs`.
- **Author bio snippet** with topic-relevant credentials. Only **factually
  true** experience — never invent credentials. Make it a **concrete,
  specific credential** (a number, a named role, a tenure, a result), not
  generic enthusiasm ("is passionate about marketing").
- **Visible published + updated dates.**
- **≥2 external citations** to authoritative sources on factual content — zero
  outbound links is a strong AI-content signal. Link the **primary source**
  (original study, dataset, official doc, vendor spec), not a secondary post
  that cites it.
- **Experience markers** where true ("I tested", "we measured").
- **Editorial transparency** — about/contact reachable from the page.

**Exempt from byline/bio:** tool pages, calculators, legal pages, genuinely
organizational announcements (dates + transparency still required).

## Step 8 — Analytics tag present

Every routable page emits the site's analytics tag (GA4 or equivalent) from a
**shared layout/partial** — never pasted per page.

- The measurement ID must be **this site's** ID, resolved from your config /
  secret store — not a placeholder (`G-XXXXXXXXXX`) and not another site's.
- Static in the HTML `<head>` — late client-JS injection misses early
  pageviews.

**Verify:**

```bash
EXPECTED="G-YOURSITEID"
grep -rl "gtag/js?id=$EXPECTED" dist/ | wc -l        # vs total page count
grep -rho 'gtag/js?id=G-[A-Z0-9]*' dist/ | sort -u   # ONLY the expected ID
```

After deploy, confirm a live hit in the analytics realtime view.

## Step 9 — AI-citation & zero-click readiness

AI engines (ChatGPT, Perplexity, Google AI Overviews) and click-behavior
ranking reward signals **orthogonal to classic SEO** — backlinks and keyword
density do **not** earn citations. And **~60% of searches now end with no
click at all**: readers form their decision across AI answers, Reddit threads,
and review aggregators *before* they ever visit. The extractable above-fold
answer is frequently the **only** impression the page makes.

**What AEO / GEO / LLM optimization means.** Answer engine optimization,
generative engine optimization and "LLM optimization" are one goal: get the
page cited, quoted or recommended by ChatGPT, Perplexity, Gemini, Claude and
Google AI Overviews, on top of ranking in classic search. It is **not a
separate genre**. It is the same commercial page you write for SEO ("best X",
"best X for Y", "X vs Y", "X alternatives"), still picking winners and saying
"best". Do not trade a money page for a neutral explainer. Every related topic
with demand gets its own dedicated page (one primary query per URL, Step 0.5),
because answer engines cite the page that owns the question. A "best X" page
is AEO/GEO-ready when it has:

1. the verdict (top pick and why) in the first 2–4 sentences (9.4);
2. a ranked list with a "best for" label on every entry;
3. a comparison table with the same attributes for every entry;
4. verifiable facts with a named, dated source (Step 2);
5. clear entities: official names, places and brands, linked and in schema (Step 7);
6. question-shaped H2s with answer-first paragraphs, plus FAQ and People-Also-Ask coverage (9.10, Step 6);
7. honest trade-offs ("skip it if") and a short "how we picked" with a named author;
8. a real Updated date and current data (9.1).

Not AEO/GEO: separate "for AI" copies, hidden text or prompts aimed at bots,
stuffing "ChatGPT" or "AI" into copy, or thin pages for every prompt variant.

| # | Check | Pass criterion |
|---|---|---|
| 9.1 | **Freshness** (top citation factor) | Visible `Updated: YYYY-MM-DD` + `dateModified` reflecting a real change — never a build-stamp |
| 9.2 | **Structured formatting** | Descriptive H2/H3 every ~200–300 words, lists, comparison tables, a TL;DR near the top. No wall-of-text. Use lists/tables wherever the content is enumerable (steps, options, criteria, pros/cons, specs): those are the chunks AI engines lift cleanly |
| 9.3 | **Clear, direct language** | Core claims stated plainly; no hedging preamble before the answer |
| 9.4 | **Self-contained direct answer above the fold** — *the headline check* | The page's core question answered in the first screen (~600px): **2–4 declarative sentences that name the entity and state the answer, quotable verbatim by an AI engine with zero surrounding context**. Don't bury the lede; don't make the answer depend on text below it |
| 9.5 | **Titles & meta for clicks** | Specific, benefit-led, curiosity-closing — not exact-match keyword repetition |
| 9.6 | **Friction-free first 30 s** | No interstitials, pop-ups, content-blocking cookie walls, or layout-shifting modals |
| 9.7 | **Internal links** | ≥2 contextual internal links placed to extend the session. Where the site's autonomous internal-link pilot is enabled, its deterministic planner may approve link changes without human link approval; the normal site build, pull-request checks, and deployment gates still apply. This does not waive editorial review for other public content. |
| 9.8 | **Source-category fit** | The page reads as the *type* of source AI engines cite for this query class — an authoritative editorial answer, not a thin landing page |
| 9.9 | **Intent-format match** (ADVISORY) | The page's *format* matches the dominant intent of the live SERP for its primary keyword: a commercial query wants a comparison/product/tool page, not an editorial guide, and vice versa. Intent mismatch, not thin content, is the most common reason a technically-perfect page never ranks. Flag and confirm, don't block |
| 9.10 | **Question-shaped subheadings + answer-first chunks** | Primary body subheadings (H2/H3) are phrased as the questions a reader actually asks ("How long does X take?") rather than noun-phrase labels ("Timeline"), and the first 1–2 sentences under each directly answer it before any elaboration. Pair with a list or table when the answer is enumerable. Not every subhead must be a question, but the primary informational sections should be |
| 9.11 | **Internal-link coverage (WARN only)** | If the Content Hub crawl exists, report indexable pages below 5 distinct in-body inbound links and non-thin pages below 10 distinct in-body outgoing links. If no crawl exists, report unavailable, not zero. This pilot target never blocks publishing or changes another gate's PASS/FAIL status; do not add weak links to clear it. Use the `internal-linking` skill to route eligible proposals through the configured autonomous planner and Content Hub PR lane; qualifying links do not require human approval. If the workflow is unavailable, report that; do not claim a proposal was queued. |

**Verify 9.4 properly:** render the page at ~1280×800 **without scrolling**
(screenshot it) and read the visible block in isolation. If it can't be quoted
verbatim as the answer — zero-click test — it fails.

**Verify 9.10:** list the page's H2/H3s and check that the primary sections
read as questions and the first sentence under each answers it.

For pure tool/calculator pages: 9.4–9.6 still apply; 9.1–9.3 and 9.8 are
relaxed.

## Step 10 — Google Preferred Sources button

Since 2026-08-20 Google lets publishers embed an "Add as preferred source"
button. A reader who clicks it adds your **domain** to their Google source
preferences, and Google then shows that domain more often, badged, in Top
Stories, AI Overviews and AI Mode (Google reports roughly 2x click-through for
preferred sources). Docs:
<https://developers.google.com/search/docs/appearance/preferred-sources>

- **Eligibility is per domain/subdomain**, checked once at
  <https://www.google.com/preferences/source> (enter the domain in the search
  box). `www.example.com` and `code.example.com` qualify; a subdirectory
  (`www.example.com/blog`) does not — mark the step EXEMPT and record why.
- Render from the **shared post/article template** (the same layout that
  carries the analytics tag), not per page. The `<div>` belongs on article
  pages only, not index/tag/alias pages.
- Keep a plain-link fallback for CMSes or readers that block scripts, with
  `q=` set to your own domain.
- Expect the signal to get noisy as review-service profile farms start
  clicking it on client sites — real early clicks are the cheap version. Add
  "preferred-source clicks" to your monthly checklist.

```html
<!-- head, once per page -->
<script async src="https://news.google.com/swg/js/v1/publisher.js"></script>

<!-- post template: byline row or end of article -->
<div google-add-preferred-source-btn data-theme="light" data-lang="en"></div>
<noscript><a href="https://www.google.com/preferences/source?q=example.com" rel="nofollow noopener" target="_blank">Add example.com as a preferred source on Google</a></noscript>
```

`data-theme` is `light` or `dark`; drop `data-lang` to let the button
auto-translate.

**Verify:**

```bash
DOMAIN="example.com"
grep -rl "news.google.com/swg/js/v1/publisher.js" dist/ | wc -l     # >= article page count
grep -rl "google-add-preferred-source-btn" dist/ | wc -l            # == article page count
grep -rho 'preferences/source?q=[^"&]*' dist/ | sort -u             # ONLY $DOMAIN
```

After deploy, open a live article, confirm the button renders, and click it
once from a signed-in Google account to confirm the tool opens with the right
domain.

---

## Gate artifacts must be committed

Everything the gate produces is part of the page: OG images, generated content
pages, FAQ partials, JSON-LD fragments. None of it may be gitignored or left
uncommitted.

```bash
git check-ignore public/img/og/<slug>.jpg <generated-page-path> 2>/dev/null \
  && echo "BLOCKED: a gate artifact is gitignored" || echo "ok"
git status --porcelain public/img/og/ <generated-content-dir>
```

If a broad `.gitignore` rule (`*.jpg`, `public/img/`) would swallow an
artifact, add a negation (`!public/img/og/`). Only ephemeral build caches
(`dist/`, `.astro/`) stay ignored.

---

## Report card

End every run with:

```
CONTENT GATE — <page/URL>
 0 Cannibalization      PASS/FAIL/EXEMPT  <competing URL, or "no corpus to check">
 1 Draft + voice        PASS/FAIL  <evidence or what's missing>
 2 Fact-check           PASS/FAIL  <N claims verified, M fixed>
 3 De-AI pass           PASS/FAIL
 4 Hero/OG image        PASS/FAIL  <path, dimensions>
 5 OG/Twitter meta      PASS/FAIL  <tag count or missing tags>
 6 FAQ + JSON-LD        PASS/FAIL/EXEMPT
 7 Schema + E-E-A-T     PASS/FAIL  <schemas found; missing signals>
 8 Analytics            PASS/FAIL  <ID verified>
 9 AI-citation          PASS/FAIL  <failed sub-checks>
 — Internal-link coverage WARN/UNAVAILABLE  <indexable page counts, or missing crawl/workflow>
10 Preferred Sources    PASS/FAIL/EXEMPT  <script+div+fallback counts, or ineligible domain>
 — Artifacts committed  PASS/FAIL

VERDICT: READY TO PUBLISH / BLOCKED — missing: <list>
```

Any FAIL → stop and tell the user what's missing. Never soften a FAIL into a
recommendation, and never declare "ready to publish" with an unverified step.
