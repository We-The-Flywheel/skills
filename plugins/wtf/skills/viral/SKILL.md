---
name: viral
description: >-
  Plan, write, score and improve Instagram posts (Reels, carousels, photos, Stories) for reach, per channel: hook, captions, translations, music, trial reels, sends, SEO captions, posting plan and the post-publish insights loop. Use to make a post more viral, audit a calendar or draft, or brief a Reel/carousel for a specific account.
department: media
---

# Viral

Make one post, or a whole calendar, travel further on Instagram for a specific
channel. The skill turns current platform guidance (Q4 2026) and the channel's
own evidence into concrete edits: what the first frame says, how the caption
reads, which distribution levers to pull, and what to measure afterwards.

**Announce at start:** "Using the Viral skill for <channel>, mode <create | improve | calendar>."

Virality is not promised. Instagram gives every post a test audience and widens
it when that audience watches, sends, saves and comments. This skill raises the
odds and makes each post a test you learn from. Never invent performance numbers
or claim a post "will go viral".

## Modes

| Mode | Input | Output |
|---|---|---|
| create | an idea, article, dataset or recording | format choice, frame-by-frame or slide-by-slide brief, caption, first comment, distribution plan, scorecard |
| improve | an existing draft (video, slides, caption) | scorecard before/after, ranked edits, rewritten hook and caption, distribution plan |
| calendar | a list of upcoming and recent posts | one row per post: score, top 3 edits, lever plan; plus gaps (formats or pillars missing this week) |

## Step 0: load the channel

A post is judged against its channel, not against Instagram in general.

1. **Local overlay.** If `~/.local/share/flywheel/house/viral.md` exists, read it first and apply it on top of this skill: it holds an organisation's own rules, data sources and paths. Where the two conflict, the overlay wins.
2. **Channel playbook.** Look for the account's playbook in, in order: the directory in `$VIRAL_CHANNELS_DIR`; `~/.local/share/flywheel/house/viral/channels/`; a `grounding/viral/` folder in the current repository. Files are named by handle without `@` (for example `examplebrand.md`). Read `README.md` in that folder if present.
3. **No playbook?** Pick the closest archetype in [references/channel-archetypes.md](references/channel-archetypes.md), say which one you picked, and offer to create a playbook from [templates/channel-playbook.md](templates/channel-playbook.md). Ask only for what changes the work: account handle, audience, follower count, what has worked before.
4. Note the channel's **evidence**: its own best posts (relative to its median), outlier posts from comparable accounts, and any owner decisions about voice, faces, claims or branding. Owner decisions beat general best practice.

## Step 1: choose the format from evidence

Read [references/instagram-2026.md](references/instagram-2026.md) for sourced platform facts and evidence grades.

- **Reel** when there is motion, a person, a before/after, a process or a result reveal. Reels reach more non-followers. Keep the first frame meaningful even when the post autoplays muted. For an expert explaining something, consider the one-take series format in [references/talking-head-series.md](references/talking-head-series.md). For a framework, system or number breakdown without footage (or a faceless account), consider the animated diagram explainer in [references/diagram-explainer.md](references/diagram-explainer.md).
- **Carousel** when the value is a list, a ranking, a framework, a breakdown or a reference people will save. Carousels tend to earn more engagement per follower and more saves; unseen slides can be re-served. Add music (photo and carousel posts accept it).
- **Photo** for a single strong image or a one-line statement with proof.
- **Story** for follow-up, polls, links and "new post" nudges to existing followers. Stories keep followers; they rarely find new ones.
- Copy a *structure* that worked for comparable accounts, never their wording, footage, likeness or claims.

## Step 2: the hook (frame 0 / slide 1)

The first frame or slide must give a reason to keep watching or to swipe.

- Open with the result, the number, the question or the recognisable situation. Skip intros, logos and greetings.
- Make it readable with sound off: on-screen text in the first second, large, inside the safe area.
- One promise per post. The rest of the post pays it off.
- Write three hook options, pick one, and keep the other two as trial-reel variants.

Hook patterns that fit most channels: result first ("I cut X by Y"), counter-intuitive claim with proof, numbered list ("5 ...") with the payoff visible, "what nobody shows you", direct question to a specific person ("Running your first marathon?"), myth vs reality.

**Open and close loops (retention):** keep a Reel watched by chaining questions. Each line answers the last question and raises the next, so the viewer never reaches a natural exit. Example from the source reel: "my brother went missing for two days" -> "we found his car at the airport" -> "he bought a one-way ticket to Vegas" -> "he flew there to marry a girl that week". Write the script as a list of questions, then give each line one answer plus one new question; end with the final answer, not a trailing question. One person's account of why retention works (grade C), so test it as a Trial Reel. Source: [references/instagram-2026.md](references/instagram-2026.md).

## Step 3: build the body

- **Reels:** one idea, trim every pause, a visual change every 1 to 3 seconds for edited formats, captions burned in or auto-captions on (about half of viewers watch muted), keep under 3 minutes (longer Reels are not recommended to non-followers), loopable end. Use original footage or your own edit; no other platform's watermark.
- **Chained curiosity loops (optional):** Use this for a story or demonstration where each discovery raises a natural question. Write the question a viewer has after the opening, then give a concrete answer that prompts the next question. Close the final loop. For example, a repair Reel opens on a bike wheel that wobbles. A close-up shows the rim runs true, so what is wobbling? A line on the tire dips below the rim. Reseat the tire and spin the wheel again to show the fix. If one reveal explains everything, end there. [Source Reel](https://www.instagram.com/reel/DgwBNw0RkcV/)
- **One-take expert series:** For a credible speaker, keep the continuous shot and natural pauses. A series-and-audience opening can carry the hook. Score pacing by clarity and delivery.
- **Carousels:** slide 1 hook, slide 2 payoff starts (it is the slide most often re-served), one point per slide, consistent layout, a final slide with one next action. Up to 20 slides; use as many as the content needs, not more.
- Keep key text above platform controls (bottom ~25% of a 9:16 Reel, right edge for buttons). Export at 1080 px wide; 4:5 for feed, 9:16 for Reels and Stories.
- Measurements, estimates and projections must look different and carry dates and units.

## Step 4: caption, keywords and the first comment

- **Line 1** names the topic in words people search for (Instagram search and external search index captions). No hashtag, emoji or link at the start.
- **Body**: 2 to 6 short paragraphs or a short list that adds what the visual cannot (context, steps, sources).
- **Call to action**: ask for the action that matches the goal. Sends drive reach to non-followers ("send this to the friend who ..."), saves signal reference value, comments work only with a real question. Use a comment keyword ("Comment GUIDE") only when you will actually send the item.
- **Hashtags**: 0 to 3 precise tags. Hashtags do not lift reach much in 2026 and studies disagree; never stuff them.
- **Links** are not clickable in feed captions: use bio, Stories link sticker or a DM keyword flow.
- **Alt text** on every image post. **Tag** collaborators, places and products truthfully; use **Collab** posts when a partner co-owns the content.

## Step 5: distribution levers

Pull the levers that fit; say which ones you pulled and why.

1. **Trial Reels** for new or small accounts, new formats and risky hooks: shown to non-followers first. Followers may encounter a trial through a share or an audio, location or filter page. To distribute it to followers generally, share it from Insights or enable automatic sharing for a successful trial. Test hook variants as separate trials, not reposts.
2. **Meta AI translations** (dubbing and lip sync) when the channel's audience or the topic travels across languages; check the dub before publishing.
3. **Music** from the Instagram library on Reels, photos and carousels; keep licensed audio only.
4. **Timing**: post when the channel's own Insights show followers are active; space posts so they do not compete; reply to comments in the first hour.
5. **Cross-surface**: share to Stories with a sticker, pin the best comment, answer DMs from the CTA. Follow a breakout with a related post within one to two days.
6. **Originality**: the account must post mostly original content (rolling 30 days) to stay eligible for recommendations. No watermarked reposts from other apps.
7. **Frequency**: consistent beats bursty. Respect the channel's posting ceiling and ramp rule if it has one.

## Step 6: score before publishing

Score each item 0, 1 or 2; report the total out of 20 and the top three fixes.

| # | Check |
|---|---|
| 1 | Frame 0 / slide 1 states the result, number or question, readable muted |
| 2 | One idea, paid off by the end |
| 3 | Audience fit: the channel playbook's audience would send this to someone |
| 4 | Proof: a real number, artifact, demonstration or source |
| 5 | Pacing (Reel), one point per slide (carousel), one focal point (photo) or one action per frame (Story); settled reading time |
| 6 | Sound-off legibility and safe areas |
| 7 | Caption line 1 is searchable; CTA asks for a send, save or real comment |
| 8 | Original asset, no foreign watermark, licensed music |
| 9 | Distribution levers chosen (trial, translation, music, Story, timing) |
| 10 | Owner rules respected (voice, faces, claims, disclosures, branding) |

16 or more: ship. 12 to 15: fix the top three. Under 12: rework the hook or format first.

## Step 7: measure and feed the loop

- Record metrics at **24 h, 72 h and 7 d**: views, reach, share of non-followers, average watch time / completion (Reels), likes, comments, **sends** and **saves**, and follows.
- Compare **rates, not totals** (Mosseri's first piece of advice to creators). When reach is zero, mark per-reach rates unavailable. Otherwise divide engagement counts by reach: likes, sends, saves and comments per reach. Keep average watch time and completion as they are, because they are already normalized. Compare all of them with the channel's median. Use the channel playbook’s winner criterion when its required data is available. For a median multiple, first check for at least about 10 comparable posts and a positive median. With a thin or zero baseline, report the observed counts and reach and leave the multiple unavailable. A first send after ten zero-send posts is worth recording. With an adequate baseline and no playbook criterion, use 3x the median for the metric tied to the post’s goal. Change one variable in the next test, such as the opening line, topic, length or setting.
- **Reverse from winners**: turn each winner into 3 to 5 derivatives (new hook, other format, deeper follow-up, translation, carousel recap of a Reel).
- Write the lesson back to the channel playbook ("What worked" / "What did not"), with dates. Weekly: review all posts, keep the best two patterns, drop the worst.

## Output format

For each post, return:

```
<channel> · <format> · <date/time> · score <n>/20 (before) -> <n>/20 (after)
Hook: <new frame-0 text>          (alts: <a> | <b>)
Edits: 1) ... 2) ... 3) ...
Caption: <full caption>
First comment / Story / DM flow: ...
Levers: trial <yes/no>, translation <langs/no>, music <yes/no>, timing <slot>
Measure: <what counts as a win for this channel>
```

In calendar mode, end with the week's gaps and one experiment to run.

## Guardrails

- Platform facts change: re-check [references/instagram-2026.md](references/instagram-2026.md) dates; where a claim is graded weak, present it as a test, not a rule.
- Do not fabricate engagement, follower counts, quotes or results; leave a placeholder and say what is missing.
- Publishing, scheduling and editing live posts need the account owner's approval unless they have already given it for that post.
- Health, finance, legal and medical topics follow the channel's claim rules and cite primary sources.
