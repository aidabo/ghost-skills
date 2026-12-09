# Removing a person and widening the photo

Needed when the photo has someone who is not part of the video and a straight crop would cut into a kept person (for example a sleeve cut off at the edge), or when a tall photo must fill a 16:9 frame without a blurred band.

The rule: the removed person's face and body never go to a model. Paint them out first.

## 1. Paint the area grey

```
python3 <skill-dir>/scripts/paint_mask.py remove --photo source.jpg \
  --poly "0,250 270,250 270,413 320,435 329,461 286,484 270,504 267,868 288,905 288,1315 0,1315" \
  --out-dir work/remove
```

- The polygon covers the person to remove from head to shoes, including any part above a kept person's shoulder.
- Put the border just outside the kept person (outside the sleeve, cuff and hand that are visible in the photo), so those stay original pixels.
- Output: `edit_base.jpg` (grey painted, the only image sent) and `edit_mask.png` (255 = take from the edit).

## 2. Edit with an instruction

```
python3 <skill-dir>/scripts/ds.py --env-file <env> edit --prompt prompts/still1_fill.txt \
  --base work/remove/edit_base.jpg --out work/remove/filled_raw.png
```

Prompt pattern: "The flat grey area on the left side of this photo is an empty region. Fill only the grey area with the background that belongs behind it, matching the photo: <list what is behind: wall, door, railing, sky, deck boards, floor>, with the same perspective and light. Complete the left edge of the man next to the grey area naturally (his shoulder and sleeve). Do not put any person or object in the grey area. Keep everything outside the grey area exactly unchanged: the same people, same faces, same framing, same image size, no zoom, no crop."

Model: `wan2.5-i2i-preview` (image2image/image-synthesis, async). On the Singapore endpoint with our key, `wanx2.1-imageedit`, `-plus`, `wanx-imageedit` and `image-out-painting` all returned 404 "Model not exist" (not billed).

## 3. Paste back only the grey area

```
python3 <skill-dir>/scripts/regcomp.py --base source.jpg --gen work/remove/filled_raw.png \
  --mask work/remove/edit_mask.png --out stills/1_photo-filled.png --crop-uncovered
```

The edit comes back at a different size and slightly shifted. `regcomp.py` registers it on the kept area (coarse-to-fine search of x/y scale and offset, comparing only where the edit covers), then takes only the masked area (grown 9 px, feathered 3 px) from it. Everything else stays the original pixels, so the faces are untouched. It prints the registration and where the edit covers; `--crop-uncovered` trims edges the edit does not reach (64 px on the left in the real run). A mean difference above about 5 means the registration is doubtful: look at the result.

Look at the result at full size. In the real run a thin strip of the removed man's trousers stayed under the kept man's hand; widening the polygon and pasting again fixed it without a new call.

## 4. Widen for 16:9 (optional)

```
python3 <skill-dir>/scripts/paint_mask.py widen --photo stills/1_photo-filled.png --width 1960 --out-dir work/wide
python3 <skill-dir>/scripts/ds.py --env-file <env> edit --prompt prompts/still1_wide.txt --base work/wide/edit_base.jpg --out work/wide/raw.png
python3 <skill-dir>/scripts/regcomp.py --base work/wide/edit_base.jpg --gen work/wide/raw.png --mask work/wide/edit_mask.png --out stills/1_photo-wide.png
```

Prompt: "The flat grey areas on the left and right sides are empty regions. Fill only the grey areas by continuing the scene ... Do not add any person." Then crop to 16:9 (keep the feet in) and use that as the landscape first frame; portrait uses a 9:16 crop of the repaired photo. Seams in repeated patterns (bench slats) can show a small step; check the frame.

## Cost (Dec 2026, estimates)

About 0.03-0.04 USD per edit. 404 responses are not billed.
