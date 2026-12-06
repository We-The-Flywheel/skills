---
name: riff
description: >-
  Generate 3-5 far-apart, fully rendered design directions for one UI surface in one side-by-side compare artifact, then lock the winner via moodboard. Use for riff, show me directions, give me a few options, explore designs. Not for repos with a locked design system.
user-invocable: true
argument-hint: "[surface to riff on] [--n 3..5] [--include <aesthetic>] [--ref <url>]... [--anti <url>]... [--fidelity replica|close|loose]"
allowed-tools:
  - Read
  - Write
  - Edit
  - Glob
  - Grep
  - Bash
  - AskUserQuestion
  - Skill
  - WebFetch
uses:
  - skill: moodboard
    relation: delegates
    why: winning direction hands off to moodboard for tokens.json/DESIGN.md
department: design
---

# Riff — divergent design ideation

You are running the **Diverge** stage of the design lifecycle
(**Diverge → Lock → Enforce → Judge**, documented at
<https://design.tfw.bz/#lifecycle>). The deliverable is an *option space*: 3–5
genuinely far-apart, fully-rendered directions the human can compare in a
browser and pick from. You generate; the human judges; `wtf:moodboard` locks
the winner into design decisions; whatever design-system enforcement your repo
uses takes over from there.

**Local overlay.** If `~/.local/share/flywheel/house/riff.md` exists, read it before starting and apply it on top of this skill: it holds an organisation's own rules, tools and paths for this workflow. Where the two conflict, the overlay wins. No overlay, no change.

## Hard rules

1. **Gate-exempt, not craft-exempt.** Do NOT load `design/DESIGN.md`,
   `design/tokens.json`, or any brand stylesheet — escaping the existing
   system's gravity is the point. References are different: sites or samples
   the user names are binding input, not gravity to escape (Step 1b). But AI-slop is still slop, and it applies to
   every direction. If the repo ships an anti-slop baseline of its own, read it
   before building. Otherwise these are the floor, in ANY direction: no
   purple-pink (or violet-fuchsia) gradients · no Inter/Roboto/Arial as a
   default · no Space Grotesk as the reflex "designed" font · no
   `bg-clip-text` gradient headings · no blinking `animate-pulse` status dots
   unconnected to live data · no backdrop-blur glassmorphism as decoration ·
   no `border-l-4` side-stripe callouts · no indigo-500/600 default CTA · no
   three-identical-cards feature row · no "AI-powered" in the copy.

   **No generated look, even without a design system.** Before the first screen, read the DON'Ts in `~/.local/share/flywheel/tools/impeccable/SKILL.md` ("Template chrome", "Labels nobody needs", "Explaining instead of designing") and apply them. They also hold when the design system is deliberately skipped.
2. **Forced diversity.** No two directions from the same aesthetic family
   (list below). If two of your candidate directions could be described with
   the same three adjectives, throw one out and pull from a different family.
3. **Real code, real copy.** Every direction is a standalone, self-contained
   HTML file with actual content — the user's real copy and assets when they
   exist, honest placeholders when they don't. Never lorem ipsum, never
   wireframes, never "imagine a hero image here".
4. **One local compare artifact.** Output is a local file on disk, opened in
   the user's browser — not a hosted artifact. It must work from `file://`
   with no server: self-contained, assets inline or referenced by local path.
5. **Vary across invocations.** If you riffed for this user before, don't
   reuse the same family lineup. Two riffs should never rhyme.

## Step 1 — Brief (2 minutes, not 20)

Gather the minimum needed to make each direction *about this product*:

- **Surface**: what exactly is being riffed (hero, full landing, dashboard
  shell, pricing page, component)?
- **Audience + job**: who sees it and what should they feel/do? If the repo
  has a `PRODUCT.md`, read it for audience/tone — its *content* context is
  welcome; its design references are not binding here.
- **Raw material**: real copy (headline, value prop), real assets (logo,
  product shots, photography). Ask for what's missing — front-loading real
  assets is the single highest-leverage input (field note on design.tfw.bz).
- **References and anti-references**: sites or samples the user likes, how
  closely to follow them (**fidelity**: `replica`, `close` or `loose`), and
  sites this must not look like. Include the team's own recent work as
  anti-references, so a new client never gets a re-skin of the last one. A
  riff with no reference starts from the model's defaults, which is the
  generic look this skill exists to avoid: ask for at least one.
- **Hard constraints only**: framework, must-keep elements, legal copy.
  Other aesthetic preferences are NOT collected here — that's what the
  directions are for.

Batch all questions into one `AskUserQuestion` call. If the user gave enough
in the invocation, skip the questions; still run Step 1b whenever references
were given, then go to Step 2.

## Step 1b — Reference mode (when references were given)

A model treats a screenshot as loose inspiration and drifts back to its own
defaults. Before any direction, write each reference down as measured values:

- Open the reference in a browser and record, per role (H1, H2, body, nav,
  buttons): font family, weight, size and line height, letter-spacing and
  case. Record the page background, the main surface colours and text
  colours (as hex), corner radii, content width, and the section order from
  top to bottom. Save it as `references/<host>/BREAKDOWN.md` in the riff
  folder, with a desktop and a 390 px screenshot beside it.
- Name the two or three signature moves a visitor would remember.

Then apply the fidelity the user chose:

| Fidelity | What the directions may change |
| --- | --- |
| `replica` | Nothing structural. Every direction keeps the reference's type scale, colour roles, spacing rhythm and section order; directions differ only in imagery treatment, one signature interaction and copy emphasis. Use this when the user sent samples and wants them matched |
| `close` (default with references) | Stay in the reference's lane: same register, density and type character. Directions differ in composition, colour strategy and the signature moment |
| `loose` | References set tone and quality bar only; directions go far apart as in Step 2 |

Forced diversity (rule 2) applies inside the lane the fidelity allows. Every
anti-reference counts as a rejected family: no direction may resemble one.

## Step 2 — Direction selection (before any code)

Pick **N directions (default 4, range 3–5)** from far-apart families. For each,
write a **one-line thesis** naming what makes it unforgettable — e.g. *"The
headline IS the interface: 12rem variable-font type that responds to scroll
velocity."* If you can't write a sharp thesis, the direction is filler; replace
it.

Composition rules (with references, the fidelity from Step 1b wins over
every rule here and in Step 3: under `replica` the directions share the
reference's fonts, palette and grid, and only the allowed variations differ;
under `close` the family, wildcard and grid-breaking rules apply only inside
the reference's lane):

- Each direction from a **different family** (appendix below).
- **At least one wildcard**: something the user wouldn't have asked for —
  kinetic typography, an unexpected interaction model, a medium borrowed from
  print/film/hardware. Surprise is a feature, not a risk.
- Vary the **theme axis** too: don't ship four dark pages. Derive each
  direction's light/dark from its own physical-scene sentence (write one line of
  who uses it, where, under what ambient light), not from a default.
- Honor `--include <aesthetic>` by making one direction interpret that
  request; the rest still diverge.

State the N theses to the user in one short list as you start building — no
approval gate, just visibility.

## Step 3 — Build each direction

Each direction is `direction-<n>.html`: standalone, self-contained (inline
CSS/JS, Google Fonts links allowed, assets referenced by absolute path or
embedded). Craft bar per direction — applied per-direction rather
than per-system, and subordinate to the fidelity when references were given:

- **Typography**: distinctive, characterful pairing per direction; never the
  same display font in two directions; hierarchy through scale + weight
  (≥1.25 ratio).
- **Color**: commit. Pick a color strategy (restrained / committed / full
  palette / drenched) per direction and execute it; tinted neutrals, no pure
  `#000`/`#fff`.
- **Motion**: one orchestrated moment per direction (staggered load reveal,
  scroll-trigger, hover surprise) beats scattered micro-interactions.
  CSS-only where possible.
- **Composition**: at least one direction breaks the grid (asymmetry,
  overlap, diagonal flow); at least one uses restraint as its statement.
- **Complexity matches vision**: maximalist directions need elaborate code;
  minimal directions need precision. A timid maximalist page is worse than
  either.

## Step 4 — The compare artifact

Assemble everything in one folder — `<reports-dir>/riff-<slug>-<YYYY-MM-DD>/`,
where `<reports-dir>` is wherever this project keeps local review artifacts
(`~/reports/` is a fine default; create it if missing):

```
riff-<slug>-<date>/
├── index.html          ← compare shell (the thing you open)
├── direction-1.html
├── direction-2.html
├── …
└── LOCKED-DIRECTION.md ← written in Step 5
```

The `index.html` shell:

- **Tabs** (one per direction) labelled with family name + thesis line.
- Directions embedded via `<iframe src="direction-n.html">` — sibling-file
  iframes work from disk; don't inline via srcdoc.
- **Viewport toggle**: buttons for 390 / 768 / 1440 px that resize the iframe.
- A footer note: *"Diverge stage — gate-exempt. Winner locks via moodboard."*
- Keep the shell chrome neutral (system font, near-white) so it never competes
  with the directions it frames.

**Check before you show it.** Run the deterministic anti-slop scan your
project provides over the directions, if it has one (never fetch an
unreviewed package to fill the gap), and screenshot each direction at 390 px. Fix every
finding and every horizontal overflow before the user sees anything; a
direction that trips the floor in rule 1 is not ready. With references,
say in one line per direction which reference it follows and where that
shows.

Then open `riff-<slug>-<date>/index.html` in the browser (`open` on macOS,
`xdg-open` on Linux) and tell the user what
they're looking at in one sentence per direction.

## Step 5 — Pick and lock

Ask which direction wins via `AskUserQuestion` (one option per direction,
labels = family names). Merges are first-class: "2, but with 4's typography"
→ build the merged variant as `direction-final.html`, add it to the shell,
confirm.

On a pick, write `LOCKED-DIRECTION.md` into the riff folder:

- The winning thesis + family.
- The concrete decisions the winner embodies: background treatment, type
  pairing (exact font names), color strategy + key values, navigation scale,
  the signature interaction, and **anti-decisions** (what the rejected
  directions prove the user doesn't want — these become do-nots).

Then hand off: **suggest `wtf:moodboard` with `LOCKED-DIRECTION.md` as input** —
it converts the locked decisions into design tokens + a design doc, and from
that point your repo's design-system enforcement owns the project. Riff's job ends at
the handoff; never generate production components from a riff directly.

If the user picks nothing ("none of these"), treat it as signal: ask which
direction came *closest* and what repelled them about the rest, then re-riff
with fresh families — the rejected families are now anti-references.

## Appendix — aesthetic families (pick far apart)

Brutalist/raw · editorial/magazine serif · Swiss/international grid ·
retro-futurist/terminal · organic/hand-drawn · luxury/refined minimal ·
maximalist collage · art-deco/geometric · industrial/utilitarian ·
soft/pastel toy-like · kinetic-type-led · photography-led drenched ·
data-dense hacker · vintage print (risograph/newsprint) · neo-memphis playful.

The list is a starter, not a cage — invent families when the product calls
for one. What's non-negotiable is the *distance between* the ones you pick.
