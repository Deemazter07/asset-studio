# Quality levels and the review loop

Professional work is mostly revision. A first pass is a draft even when it looks fine, because
the maker sees what they meant to make. This loop forces a second look at what is really there.

## Pick a level

Use the level the user asks for. Otherwise infer it from the role and say which one you chose.

| Level | For | Stages | Review rounds | Ready when |
|---|---|---|---|---|
| **Draft** | placeholders, testing an idea | one pass | 1 quick look | it is correct and usable |
| **Standard** (default) | most finished assets | all stages | at least 1 after the final stage, up to 3 | every category is 4 or more |
| **Hero** | main characters, key props, anything seen up close or used for marketing | all stages, with a review at each | at least 2, up to 5 | every category is 4 or more, and the focal point is 5 |

Background assets shouldn't compete with hero assets. Extra detail there costs time and
performance and pulls attention away from what matters. If the effort looks out of proportion to
the role, say so.

## Before making anything: set the bar

Add these to `brief.md`. They are what you will judge against later, so be specific.

1. **The point:** what should someone notice first, feel or understand?
2. **Reference facts:** 5-10 true things about the real subject. How is it built, what holds it
   together, what are its real sizes, where does it wear, how does it move or sound? Work from
   the user's references first. Specific facts are where convincing detail comes from; invented
   "detail" reads as noise.
3. **Three sizes of interest:** one big read, a few medium features, and small accents near the
   focal point. Name the calm areas too.
4. **What would look amateur here?** List three likely mistakes. Check them first in every review.

## Work in stages

Fix problems at the stage that caused them: polish can't rescue a weak silhouette, melody or
pose. Move on only when the current stage holds up. Each stage should produce something you can
look at.

| Craft | Stages |
|---|---|
| 3D model | block-out → medium forms and construction → small details → materials → export |
| Animation | key poses → timing → arcs, overlap and settle → loop and export |
| Image, icon, UI | thumbnail composition → silhouette and value → colour and light → detail → export sizes |
| Pixel art | silhouette at native size → flat colours → light and shade → clean-up → animation |
| Sound effect | choose the layers → shape each one → mix → variations → finish |
| Music | chords and motif → full form → arrangement → performance and mix → finish |
| Video, GIF | shot list → rough cut (stills or low quality) → motion and light → sound and titles → encode |

Keep the earlier versions (`work/stage1`, `work/stage2`...) so you can compare and go back.

## Look properly

Open every image. Never score from the code, the prompt or what you intended.

1. **At its real size first:** how big it will be in the game, page or feed. Most detail must
   survive this, and the main read must be instant.
2. **Then at full size and close up:** edges, joins, seams, texture sharpness, artifacts.
3. **In greyscale or blurred:** does the focal point still stand out? If not, the problem is
   value or shape, not detail.
4. **Every angle or frame:** back, underside, first and last frames, and the fastest moment.
5. **Next to something:** the previous version, the reference, and the rest of the set. Put them
   side by side with `media_tool.py isheet`. Problems that hide on their own are obvious in a
   comparison.
6. **Measurements:** `stats.json`, `audio_tool.py qa`, `pixelcheck`, file sizes.

You can't hear audio. Use the measurements and `audio_tool.py picture`, judge only what they
show, and never describe how something sounds. The user is the judge of audio; say so.

## Score it

| Score | Meaning |
|---|---|
| 1 | broken or wrong |
| 2 | recognisable, with obvious problems |
| 3 | acceptable, but clearly generic or unfinished somewhere |
| 4 | professional: a specialist would ship it, with small notes |
| 5 | excellent: you looked for a visible flaw in this category and found none |

| Craft | Categories |
|---|---|
| 3D model | silhouette and proportion · construction (would it work in real life?) · size of details and calm areas · edges and shading · materials · technical (budget, scale, UVs, collision) |
| Animation | poses read clearly · timing and weight · arcs, overlap and settle · contacts and collisions · loop · technical |
| Image, icon, UI | instant read at real size · composition and focal point · light and value · colour · edges and finish · consistency with the set |
| Pixel art | silhouette · palette and ramps · clusters and lines · light · animation · technical (`pixelcheck`) |
| Sound effect (measured) | clear attack, body and tail · frequencies don't pile up · variations differ · no clicks, clean start and end · level and format |
| Music (measured and structural) | memorable motif · harmony and voice leading · form and contrast · arrangement range · loop · level and format |
| Video, GIF | first second and clarity · shots and framing · motion · light and colour consistency · edit and sound sync · technical |

Rules that keep the scores honest:

- **Give evidence.** Each score names the file and what is visible in it: "edges 3:
  `close_beauty.png` shows razor-sharp corners on the lock plate". If you can't point to
  anything, look again.
- **Start at 3.** Evidence moves it up or down. If everything scores 5 on the first round, you
  haven't looked hard enough.
- **Unverified means unscored.** Write "not checked", never a guess.
- **Judge the exported file,** because export can lose things the source still has.

## Improve it

1. Find the **two lowest-scoring problems** (or the ones most visible at real size).
2. Find the **cause**, then fix it at the stage where it started. Prefer changing proportions,
   value, timing or harmony to adding more detail on top.
3. Render or export again, compare with the previous version and rescore.
4. **Keep the better version.** A change can make things worse: if it did, go back.
5. Stop when the level's target is met. Also stop at its round limit, or when a round brings no
   clear improvement. Then report the remaining problems plainly; never raise a score so you can stop.

Regenerating with a paid model also counts against the cost limit in `SKILL.md`.

Try **removing** something before adding something. If an asset feels weak, the usual causes are
everything being the same size, the same contrast or the same speed.

## Keep a short log

In `qa/review.md`, add a block per round:

```
Round 2, standard, judged: export/godot/qa/front_beauty.png, close_beauty.png, stats.json
silhouette 4, lid arc and feet read clearly at 128 px (sizes.png)
materials 3, close_beauty.png: iron straps are one flat grey
edges 4 | construction 4 | details 4 | technical 5
Fix next: iron: more roughness variation; rivets: slightly larger
Result: better than round 1 (compare_r1_r2.png)
```

Tell the user the final scores, the evidence for the lowest one and any known weakness. These are
your own scores, so describe them as a self-review and not as proof of quality.
