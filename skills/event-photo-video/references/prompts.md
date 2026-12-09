# Prompts for stills and clips

All prompts are files under `prompts/` (keep every version; prefix the old one with `_` when you rewrite it). Write them in English; the models follow English more closely.

## Stills (qwen-image-2.0)

Call: `ds.py image --prompt prompts/still2_h.txt --neg-file prompts/still_negative.txt --size 1664*928 --out stills/2_x_h.png work/ref_people.jpg work/ref_faces.jpg`

- Sizes: landscape `1664*928`, portrait `928*1664`. Make landscape and portrait separately (upscale about 1.5x in assembly). A single square `1328*1328` cropped both ways saves money but is soft on a PC screen after a 2x upscale.
- Image 1 = the cropped people, image 2 = the face sheet. Say so in the first sentence.
- `prompt_extend` is on; still write everything that matters, the extension can drift.

### Structure

1. What the images are: "Image 1 is a photo of two real Japanese men in black tuxedos; image 2 shows close-ups of their faces (left close-up = Man A, right close-up = Man B)."
2. Identity: "Keep both men's identities exactly as in the photos and never mix or swap their features."
3. One block per person, by letter, with what tells them apart: face shape, smile, glasses (who has them, which frame), hair (amount, colour, straight or curly, parting), build, clothes and shoes.
   - "Man A (left in image 1): a round, full face with a big warm smile, NO glasses, a mostly bald head with thin, wispy dark hair on top ... Man B (right in image 1): a slimmer, longer face, dark rectangular glasses, a receding hairline ..."
4. Age, stated as a range plus "not younger, not older" (see age below).
5. "Only these two men, no third person."
6. Scene: place, light, pose, props (champagne, railing). Avoid real ship names, logos and text; ask for "a plain white funnel (no emblem)" if a ship is in view.
7. Framing for the format: landscape "Wide 16:9 composition: ... framed from head to knees (or hips), faces in the upper third, scenery beside them"; portrait "Tall 9:16 vertical composition: centered, head to knees, face in the upper third, scenery above and around".
8. Finish: "Cinematic, photorealistic, natural skin texture. No text, no logos, no ship name, no other people in the foreground."

### Age

The model drifts with age words in both directions.

- "In her sixties, fine wrinkles, do not make younger" made her older and thinner than the photo.
- What worked for a woman whose photo looks younger than her age: "keep her identity exactly ... a few years younger and fresher than in the photo, a mature woman in her late fifties (not a young woman): a full, round face with soft plump cheeks, smooth but natural skin with only a few faint fine lines, a bright, healthy complexion, soft flattering light on her face."
- For two men where the photo was right: "Both are men in their sixties: keep their real age, natural skin, not younger, not older."
- Describe the face from the face sheet ("round face, plump cheeks, fair skin with few lines, as in image 2") rather than an age alone.

### Negatives

Name the exact mistakes you fear. Examples that worked:

- two people: `third person, extra people, crowd, woman, swapped faces, Man A wearing glasses, Man B without glasses, full head of thick hair, long hair, young man, teenager, very old, exaggerated wrinkles, different person, distorted face, extra fingers, deformed hands, extra glasses, text, logo, watermark, ship name`
- one woman, keep her fresh but adult: `wrinkles, deep wrinkles, aged skin, age spots, sagging skin, eye bags, older, young girl, teenager, different person, curly hair, wavy hair, permed hair, windswept hair, no glasses, dark thick glasses frames, text, logo, watermark, ship name, distorted face`

### Checking a still

Put the original face next to each still (one image: original on the left or top, then the stills) and look for: A and B swapped, glasses moved, hair turned curly, older or younger, a third person, wrong clothes. Reject and rewrite the prompt rather than hoping the clip fixes it; the clip inherits the face from the first frame.

## Clips (wan2.7-i2v)

Call: `ds.py i2v --prompt prompts/video2_toast_h.txt --neg-file prompts/video_negative.txt --frame stills/2_toast_h.png --duration 5 --out clips/2_toast_h.mp4`

- 720P, 5-7 s. Output is about 1286x716 (landscape) or 716x1286 (portrait) from 16:9 / 9:16 stills.
- Camera: "slow, gentle cinematic drift / push-in / pull-back (dolly out)". Always add "keeps the same framing, no zoom-in and no close-up, no orbit, faces the camera". Close-ups and orbits redraw the face and lose the likeness.
- People: "smile, blink naturally, breathe calmly; they do not speak and their mouths stay still".
- Identity: "Their faces, glasses (only the man on the right wears glasses), hair and clothes stay exactly the same, with the same fresh look as in the first frame."
- Ending scene: a pull-back works as a calm finale.
- Finish: "Smooth and stable, no cuts, no text."
- Negative (`video_negative.txt`): `talking, speaking, mouth moving, lip sync, text, subtitles, logo, watermark, ship name, face distortion, face morphing, identity change, swapped faces, third person, extra people, younger face, extra fingers, deformed hands, flicker, jitter, blurry face`

### Scene 1: the real photo

Use the photo itself as the first frame (cropped to the agreed people, or repaired: `photo-repair.md`). Prompt: very slow push-in that keeps everyone full-length, light slowly warming, slight breeze in hair, "only these people; no other person appears". The end of a 7 s clip may push into a large face close-up; cut the scene before that (`dur=5.3` in assembly).
