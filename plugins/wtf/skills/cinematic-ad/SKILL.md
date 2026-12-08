---
name: cinematic-ad
description: >-
  Plan and produce a cinematic AI video ad or dialogue scene: brief, characters, shot list, reference sheets, voices, 3D camera blocking, draft-then-upscale generation, natural acting. Use for AI commercials, branded short films, talking-character spots.
department: media
---

# Cinematic Ad

Five-stage pipeline for AI-generated ads and dialogue scenes that hold together
across shots: the same faces, the same props in the same hands, a camera that
obeys screen direction, and actors who do not sound like they are reading.

**Announce at start:** "Using the Cinematic Ad skill. Starting at stage [N]."

The pipeline is tool-agnostic. It needs five kinds of tool, and you use whichever
the user has:

| Role | Examples | Used in |
|------|----------|---------|
| Planning LLM (holds the whole scene in context, writes the prompts) | ChatGPT, Claude, Gemini | Stages 1–5 |
| Image model with reference support | Seedream, Midjourney, Flux, Nano Banana, GPT Image | Stage 3 |
| Voice model | ElevenLabs voice design, any TTS with voice prompting | Stage 3 |
| 3D scene builder with virtual cameras | Any AI 3D room/scene builder, Blender, Unreal, a game-engine previs tool | Stage 4 |
| Video model with image + audio references and a cheap draft tier | Veo, Kling, Seedance, Runway, Sora, Wan | Stage 5 |

Ask the user which tools they have before Stage 3. Do not assume a vendor.
Model names change fast; keep the role, swap the product.

## Outputs

Keep everything in one project folder so later stages can reference earlier ones:

```
<ad-name>/
  scene-bible.md        # Stages 1–2: brief, scene, characters, shot list, props
  refs/characters/      # Stage 3: one character sheet per character
  refs/locations/       # Stage 3: location plates with props baked in
  refs/props/           # Stage 3: prop sheets for hand-held hero props
  voices/               # Stage 3: voice prompt + sample per character
  previs/               # Stage 4: one framing frame per shot, named shot-01.png ...
  takes/draft/          # Stage 5: draft-tier takes
  takes/final/          # Stage 5: upscaled approved takes
```

Start from [templates/scene-bible.md](templates/scene-bible.md). Every prompt you
need is in [references/prompt-templates.md](references/prompt-templates.md); fill
the `{placeholders}` from the scene bible, never from memory.

## Stage 0 — Ad brief (skip for a pure dialogue scene)

An ad is a scene with a job. Pin the job before writing the scene:

- Product or brand, and the one thing the viewer should remember
- Audience and platform; runtime (6 / 15 / 30 / 60 s) and aspect ratio (16:9, 9:16, 1:1, 4:5)
- How the product appears: hero prop, setting, or end card only
- Call to action and end card copy
- Brand constraints: colours, wardrobe, claims you may not make, mandatory legal lines
- Paid ad or one-off? For paid ads, plan a variant matrix (many hooks × a few
  bodies × a few CTAs) instead of one cut: see
  [references/ad-variant-matrix.md](references/ad-variant-matrix.md)

Runtime sets the shot budget. Rough guide: 15 s ≈ 4–6 shots, 30 s ≈ 8–12, 60 s ≈ 15–25.
Dialogue shots run 3–8 s each.

## Stage 1 — Scene and characters

1. **Core setting.** What happens, when, where. One paragraph. Include time of day,
   season, light source and mood, because the image and video models need them.
2. **Character profiles.** For each speaking character: name, age, gender,
   look (face, hair, build, wardrobe), personality, core beliefs, what they want in
   this scene, and what stands in their way. Conflict between two characters' wants
   is what makes dialogue watchable, even in a 15-second ad.
3. **Dialogue.** Write lines that serve the wants. Keep each line short enough for
   one shot. The product line, if any, must sound like something this character
   would say.

## Stage 2 — Shot list and props

1. **Shot by shot.** For each shot: number, duration, shot size (wide, medium,
   over-the-shoulder, close-up, insert), which character speaks, the line, the
   listener's reaction, and what each character's hands are doing.
   When dialogue hands off to a music-led montage, identify the last line, the
   action or sound that cues the music, and the first image that pays off the
   line. Plan the remaining montage around what the viewer should remember
   about the product.
2. **Recurring prop list.** Every object a character handles more than once, with
   its exact look and which hand holds it in which shot. Inconsistent props are the
   most visible continuity error in AI video.
3. **Load the planning LLM.** Paste the brief, scene, character profiles, shot list
   and prop list into one planning session (template P1). Every later prompt is
   generated inside that session so it keeps the full context.

## Stage 3 — Reference assets and voices

1. **Character sheets.** One image per character: a 3-panel collage with a
   half-body front portrait (about 50% of the frame) beside full-body front and
   full-body back views, neutral background, flat even light (template P2). Regenerate
   until the face is one you would cast; this face is reused in every shot.
2. **Location plates.** The empty set, from the main camera direction, with props,
   food and drinks already on the table (template P3). Baking props into the plate
   means the video model does not have to invent them per shot. Generate a reverse
   angle plate too if the shot list crosses to the other side.
3. **Prop sheets.** Only for hero props that are held, opened or handed over
   (the product, usually): front, side, back, in-hand scale (template P4).
4. **Voice prompts.** One per character, written from the profile: age, accent,
   pitch, texture, pace, cadence, emotional default, and a sample line in character
   (template P5). Generate a sample and check it against the face before moving on.

Gate: do not start Stage 4 until every character sheet, plate and voice is approved.
Changing a face after previs means redoing every shot.

## Stage 4 — 3D previs and camera blocking

1. **Proxy room.** Load the location plate into the 3D builder and let its agent
   build a rough room that matches it (template P6). Place a simple figure for each
   character in their blocking position, usually facing each other across the table.
2. **Lock the cameras.** Put one virtual camera per shot from the shot list.
   Draw the line of action between the two characters and keep every camera on one
   side of it (the 180-degree rule), so A always looks screen-right and B screen-left.
   Matching over-the-shoulder pairs use the same height and lens on both sides.
   Cross the line only on purpose, with a shot that shows the move.
3. **Export framing frames.** Capture one still from each camera and save it as
   `previs/shot-NN.png`. Give these to the planning LLM as the framing reference
   for each video prompt (template P7).

Checklist before Stage 5:
- [ ] Every shot in the list has a camera and an exported frame
- [ ] No unmotivated line crossing between consecutive shots
- [ ] Eyelines match across each shot/reverse-shot pair
- [ ] The product is legible in the frames where the brief needs it

## Stage 5 — Generate, refine, upscale

1. **Write the shot prompts.** In the planning session, generate one video prompt
   per shot from template P8, tagging the character sheet, location plate, previs
   frame and voice for that shot. Use the video tool's own reference syntax
   (for example `@image1`, `[ref: ...]`, or uploaded reference slots).
2. **Draft in batches of 3–4 shots.** Render at the cheapest draft tier the tool
   offers (for example 480p or a "fast"/"draft" mode). Review each batch for face
   drift, prop continuity, eyeline, lip sync and acting before writing the next
   batch. Fix the prompt, not just the seed, when the same error repeats.
3. **Remove robotic acting** (rewrite pass, template P9):
   - **Micro-pauses.** Break lines with periods or ellipses where a person would
     think: "I mean... it's fine. It's fine." The voice model reads punctuation as
     timing.
   - **Verbal emphasis.** Name the stressed word in the prompt:
     "stress on *never*". One emphasis per line at most.
   - **Secondary activity.** Give every speaker something to do with their hands
     or eyes while talking: buttering bread, stirring a coffee, glancing away and
     back, adjusting a sleeve. The task creates natural pauses and stops the
     frozen-torso, unbroken-eye-contact look.
   - **Listener reactions.** The person not speaking still moves: a nod, a
     half-smile, a look down at their plate.
4. **Upscale only approved takes.** Re-render or upscale to final resolution
   (for example 1080p or 4K) once a draft is locked. This is where most of the
   credit budget should go.
5. **Assemble.** Cut in shot order, check audio levels across shots, add music and
   the end card from the brief. Hand off to an editor or `wtf:videoedit` for the
   cut if the user wants it.
6. **Variants (paid ads).** If Stage 0 chose a variant matrix, render hooks,
   meats and CTAs as separate modules and export every combination with
   traceable names. Upscale shared meats and CTAs first and winning hooks after
   testing ([references/ad-variant-matrix.md](references/ad-variant-matrix.md)).

## Common failures

| Symptom | Likely cause | Fix |
|---------|--------------|-----|
| Face changes between shots | Character sheet not tagged, or two sheets disagree | Tag the sheet in every shot prompt; regenerate the sheet, not the shot |
| Prop teleports or switches hands | No prop list, or the prop is not in the plate | Bake it into the plate; state the hand in the shot prompt |
| Characters swap sides of the screen | Camera crossed the line of action | Re-place the camera in previs; regenerate with the new frame |
| Lines sound read, not spoken | No pauses, no task, constant eye contact | Run the P9 rewrite pass |
| Budget gone before the cut is finished | Final-tier renders of unapproved takes | Draft tier for everything until approved |
| Product looks wrong or off-brand | Product never had a prop sheet | Make P4 for the product, tag it in every product shot |

## Rules

- One planning session per ad. Generate all prompts inside it so context carries.
- Fill templates from the scene bible. If a field is missing, go back and add it to
  the bible rather than inventing it in a prompt.
- Do not publish an ad that uses a real person's likeness or voice, or another
  company's brand, without the user confirming they have the rights.
- Disclose AI-generated content where the platform or market requires it.
