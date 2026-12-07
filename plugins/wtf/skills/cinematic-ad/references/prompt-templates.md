# Cinematic Ad prompt templates

Fill every `{placeholder}` from the scene bible. Delete lines that do not apply.
Adapt reference syntax (`@image1`, upload slots, `--cref`) to the tool in use.

| ID | Stage | Goes to | Produces |
|----|-------|---------|----------|
| P1 | 2 | Planning LLM | Loaded planning session |
| P2 | 3 | Image model | Character sheet |
| P3 | 3 | Image model | Location plate |
| P4 | 3 | Image model | Prop sheet |
| P5 | 3 | Voice model | Character voice |
| P6 | 4 | 3D builder agent | Proxy room with blocking |
| P7 | 4 | Planning LLM | Framing reference attached per shot |
| P8 | 5 | Video model (written by planning LLM) | One shot |
| P9 | 5 | Planning LLM | Acting rewrite of P8 prompts |

---

## P1 — Load the planning session

```text
You are the prompt writer for a cinematic AI {ad / dialogue scene}. Keep everything
below in mind for the rest of this conversation. Every prompt you write later must
stay consistent with it: same faces, same wardrobe, same props in the same hands,
same light, same screen direction.

BRIEF
Product/brand: {product}
One thing to remember: {key message}
Audience / platform: {audience} / {platform}
Runtime / aspect ratio: {runtime} / {aspect ratio}
Product role: {hero prop | setting | end card only}
CTA and end card: {cta} / {end card copy}
Constraints: {brand constraints}

SCENE
{what happens}. {time of day, season}. {location}. Light: {light source and mood}.

CHARACTERS
{Name A}: {age}, {gender}. Look: {face, hair, build, wardrobe}. Personality:
{personality}. Believes: {core beliefs}. Wants: {want}. Obstacle: {obstacle}.
{Name B}: ...

DIALOGUE
{numbered lines}

SHOT LIST
{paste the shot list table}

RECURRING PROPS
{paste the prop table}

Confirm you have it by listing any gaps or contradictions you see. Do not write
image or video prompts yet.
```

## P2 — Character sheet

```text
Character reference sheet, 3-panel horizontal collage on a plain light-grey
seamless background, flat even studio light, no shadows on the backdrop, sharp
focus, photorealistic.
Left panel (about 50% width): half-body front portrait, looking straight into
the lens, neutral expression.
Middle panel: full body, front view, standing straight, arms relaxed.
Right panel: full body, back view, same pose.
Same person in all three panels: {age}-year-old {gender}, {face description},
{hair}, {build}. Wearing {wardrobe, colours, materials}. {distinguishing details:
glasses, jewellery, tattoo, scar}.
No text, no labels, no props, no other people.
Aspect ratio 16:9.
```

Check: face, hair and wardrobe identical across panels; hands have five fingers;
no text artefacts.

## P3 — Location plate

```text
Empty film set, establishing view from {camera direction, e.g. "behind character
A's chair, facing the window"}, eye-level camera, {lens, e.g. 35mm}.
{location description}. {time of day}, light from {light source}, {mood}.
Already on the {table / counter / surface}: {every recurring prop, food and drink,
with exact look and position, e.g. "a half-full glass of orange juice on the left,
a white plate with two slices of toast and a butter dish in the centre"}.
{chairs / positions} where the characters will sit or stand, but no people.
Cinematic colour grade: {grade, e.g. warm, soft contrast}. Photorealistic,
{aspect ratio}.
```

For a reverse plate, repeat with the opposite camera direction and the same props
in mirrored positions as seen from that side.

## P4 — Prop sheet

```text
Product reference sheet for {prop / product name}, 4 views on a plain white
background, flat even light, photorealistic: front, side, back, and one view
held in an adult hand to show scale. {exact description: shape, size, colour,
material, label text and logo placement}. Label text must read exactly
"{label text}". No other objects.
```

## P5 — Voice prompt

```text
{Name}: {age}-year-old {gender} voice. {accent / region}. {pitch: low / mid / high}.
Texture: {e.g. slightly husky, warm, clipped}. Pace: {slow / measured / quick}.
Cadence: {e.g. trails off at the end of sentences, speeds up when defensive}.
Emotional default: {e.g. dry amusement covering impatience}. Sounds like someone
who {one-line personality cue}. Natural, conversational delivery, not announcer
or narrator style.
Sample line: "{a line from the script, with micro-pauses}"
```

Check the sample against the character sheet: would this face make this sound?

## P6 — 3D proxy room (builder agent)

```text
Use the attached image as the reference for a rough 3D room. Match the room's
proportions, the {table / counter} position, window and door placement, and main
light direction. Low detail is fine; scale and layout matter.
Place {n} human-scale proxy figures:
- {Name A}: {seated / standing} at {position}, facing {direction / Name B}.
- {Name B}: {seated / standing} at {position}, facing {Name A}.
Draw the line of action between {Name A} and {Name B}. Add cameras on the
{left / right} side of that line only:
- Cam 01 ({shot size}): {position, height, lens}
- Cam 02 ...
```

## P7 — Attach framing references

```text
Attached are previs frames exported from the 3D scene, one per shot, named
shot-01 to shot-{NN}. Treat each as the framing reference for its shot: camera
position, height, lens, shot size and where each character sits in the frame.
Do not change framing from these frames. Confirm which frame belongs to which
shot in the shot list, and flag any shot whose frame breaks the 180-degree rule
relative to the shot before it.
```

## P8 — Shot prompt (video model)

Ask the planning LLM: "Write the video prompt for shots {NN}–{NN} using the P8
format." It should return one block per shot:

```text
Shot {NN}, {duration} s, {shot size}, {aspect ratio}.
References: character {Name A} = {@ref}, character {Name B} = {@ref},
location = {@plate}, framing = {@previs shot-NN}, voice {Name A} = {@voice}.
Framing: match the framing reference exactly. Camera {static / slow push-in /
handheld drift}, {lens}.
Action: {Name A}, {secondary activity, e.g. buttering toast, eyes on the plate},
looks up at {Name B} on "{word}" and says: "{line with micro-pauses}"
(stress on "{emphasis word}").
{Name B} listens: {reaction, e.g. half-smile, glances at the window, then back}.
Props: {prop} in {Name A}'s {left / right} hand; {other props as in the plate}.
Light and grade: {from scene}. Lip sync to the dialogue. No subtitles, no text,
no music.
```

Render 3–4 shots per batch at the draft tier. Upscale only approved takes.

## P9 — Acting rewrite pass

```text
Rewrite the dialogue and action in these shot prompts so the acting reads as
natural, not robotic. For each speaking line:
1. Add micro-pauses with periods or ellipses where the character would think,
   hesitate or change direction. Keep the words the same unless a line cannot be
   said naturally.
2. Name one emphasis word per line at most, chosen from the character's want.
3. Give the speaker a secondary physical activity from the scene (props in the
   plate first), and mark the moment in the line where the activity creates a
   pause or eye contact breaks.
4. Give the listener a small reaction.
Do not change framing, references or props. Return the full revised prompts.
```

---

## Batch review sheet

Copy per draft batch.

| Shot | Face match | Prop continuity | Eyeline / screen side | Lip sync | Acting | Verdict |
|------|-----------|-----------------|-----------------------|----------|--------|---------|
| | ok / fix | ok / fix | ok / fix | ok / fix | ok / fix | approve / redo |
