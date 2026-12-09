# Pitfalls (from real runs, Dec 2026)

## Black head and tail

The first versions faded the picture from black (0.8 s) and to black (2.5 s). The user asked to remove both: an event video must open and close on a visible scene. `assemble.py` has no picture fade; only the audio fades. Verify with `check.py` (first/last YAVG well above 16). When you remake an old video, keep the faded one in `backup/` as `*-fadeblack-*.mp4`.

## Faces

| problem | cause | fix |
|---|---|---|
| Older, thinner face | "sixties, fine wrinkles, do not make younger" | Describe the face from the photo (round, plump cheeks, few lines); give an age range with "not younger, not older"; for a younger-looking person "a few years younger and fresher ... (not a young woman)" with wrinkles/aged skin in the negative |
| Hair turned curly | weak hair description, sea breeze | "straight, glossy, shoulder-length, NOT curly, NOT permed, NOT windswept" plus curly/wavy/windswept in the negative |
| End of a clip looks like someone else | the camera pushed into a big face close-up or orbited to a profile | "same distance, no close-up, no orbit, keeps facing the camera"; or cut the scene before the close-up (`dur=`) |
| A/B features mixed (glasses on the wrong man) | one description for both | One block per person by letter, "never mix or swap", negative `Man A wearing glasses, Man B without glasses, swapped faces` |
| A third person appears | the source still had them, or the model adds a crowd | Crop or paint them out before sending; "only these two, no third person"; `third person, extra people, crowd` in the negatives |
| Glasses frame darkens in the photo clip | i2v redraws | Accept or shorten the scene; mention it in the README |

Landscape and portrait made separately differ a little (face, background, pattern of clothes). Say so in the README.

## Formats

- A square still/clip cropped for both formats saves about half the video cost but needs a 2x upscale and looks soft on a PC. Separate 16:9 and 9:16 stills and clips upscale about 1.5x.
- A tall photo in the landscape video: either `fit=blurpad`, or widen the photo (`photo-repair.md`) for a full frame.
- Cropping a person at the frame edge cuts their sleeve; the user noticed. Repair instead (`photo-repair.md`), or drop the photo scene.

## API

- Endpoint: `https://dashscope-intl.aliyuncs.com/api/v1` (Singapore). Stills: `services/aigc/multimodal-generation/generation`. i2v and edits: async (`X-DashScope-Async: enable`), then poll `tasks/<id>`; i2v takes a few minutes.
- 429 (rate limit) happens on quick successive still calls; wait and retry. A 429 is not billed.
- Image-edit models other than `wan2.5-i2i-preview` returned 404 with our key.
- `ds.py` refuses to overwrite an existing output (`--force` to allow); move the old one to `backup/` or `_rejected/` first.

## Cost (estimates, Dec 2026)

| item | unit | example |
|---|---|---|
| wan2.7-i2v 720P | about 0.10 USD per second | 4 scenes x 2 formats, 5-7 s: 3-4.5 USD |
| qwen-image-2.0 | about 0.04 USD per image | 6 stills: 0.24 USD |
| wan2.5-i2i-preview | about 0.03-0.04 USD per edit | 3 edits: 0.1 USD |

Per video (two formats) about 4-5 USD including one remake. Write the estimate before starting and the actual count in the README. Stills first, clips only after the stills pass the face check.

## Privacy

- Keys: read in `ds.py` only. Do not `cat` env files, do not `set -x` around calls, do not write keys into prompts, READMEs or commits. Temporary files that might hold secrets: mode 0600, not under `/mnt/c`.
- People: only those who agreed go to a model; record the user's confirmation (photo and music) with the date in the README. Do not publish or upload the video anywhere yourself.
