#!/usr/bin/env python3
"""Paste an edited image back onto the original, taking only the masked area from the edit.

Edit models return the picture slightly scaled and shifted, so the edit is first registered
(scale x/y and offset search) on the kept area (mask == 0), then only the masked area (grown a
little and feathered) is taken from it. Faces and bodies outside the mask stay original pixels.

  regcomp.py --base photo.jpg --gen filled_raw.png --mask work/edit_mask.png --out work/filled.png
  (for widen, --base is work/edit_base.jpg: its middle holds the original photo)

The script prints where the edit covers the base. If it does not reach an edge, crop that
edge off afterwards (--crop-uncovered does it) rather than leaving a seam.
"""
import argparse
import os

from PIL import Image, ImageChops, ImageFilter, ImageStat


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--base", required=True)
    p.add_argument("--gen", required=True)
    p.add_argument("--mask", required=True, help="255 = take from the edit")
    p.add_argument("--out", required=True)
    p.add_argument("--grow", type=int, default=9, help="grow the mask by this odd filter size (default 9)")
    p.add_argument("--feather", type=float, default=3, help="Gaussian blur of the mask edge (default 3)")
    p.add_argument("--crop-uncovered", action="store_true", help="crop edges the edit does not cover")
    a = p.parse_args()

    base = Image.open(a.base).convert("RGB")
    gen = Image.open(a.gen).convert("RGB")
    mask = Image.open(a.mask).convert("L")
    if mask.size != base.size:
        raise SystemExit(f"mask {mask.size} must match base {base.size}")

    keep = mask.point(lambda v: 0 if v else 255).filter(ImageFilter.MinFilter(41))
    base_l, gen_l = base.convert("L"), gen.convert("L")

    def level(k):
        """Downscaled, blurred base and kept-area mask; blur widens the basin for the grid."""
        size = (base.width // k, base.height // k)
        blur = ImageFilter.GaussianBlur(2 if k > 1 else 1)
        return size, blur, base_l.resize(size, Image.BILINEAR).filter(blur), keep.resize(size)

    def canvas(img, sx, sy, dx, dy, k, size):
        g = img.resize((int(round(base.width * sx / k)), int(round(base.height * sy / k))),
                       Image.LANCZOS if k == 1 else Image.BILINEAR)
        c = Image.new(img.mode, size, 0)
        c.paste(g, (int(round(dx / k)), int(round(dy / k))))
        return c

    # Coarse to fine: (downscale k, scale step, scale radius, shift step, shift radius).
    # Uniform scale on the coarsest level, x/y scale separately after that.
    plan = [(16, 0.01, 10, 16, 6), (8, 0.004, 3, 8, 3), (4, 0.002, 3, 4, 3), (2, 0.001, 2, 2, 2), (1, 0.0005, 2, 1, 2)]
    best = (None, 1.0, 1.0, 0, 0)
    for i, (k, ss, sr, ds, dr) in enumerate(plan):
        size, blur, small, keep_small = level(k)
        _, sx0, sy0, dx0, dy0 = best
        scales = [round(sx0 + j * ss, 4) for j in range(-sr, sr + 1)]
        pairs = [(v, v) for v in scales] if i == 0 else [
            (a_, b_) for a_ in scales for b_ in [round(sy0 + j * ss, 4) for j in range(-sr, sr + 1)]]
        best = (None,) + best[1:]
        for sx, sy in pairs:
            for dx in range(dx0 - dr * ds, dx0 + dr * ds + 1, ds):
                for dy in range(dy0 - dr * ds, dy0 + dr * ds + 1, ds):
                    c = canvas(gen_l, sx, sy, dx, dy, k, size).filter(blur)
                    # compare only where the edit covers the base (the empty border would dominate)
                    x0, y0 = max(0, round(dx / k)) + 3, max(0, round(dy / k)) + 3
                    x1 = min(size[0], round((dx + base.width * sx) / k)) - 3
                    y1 = min(size[1], round((dy + base.height * sy) / k)) - 3
                    region = Image.new("L", size, 0)
                    region.paste(keep_small.crop((x0, y0, x1, y1)), (x0, y0))
                    v = ImageStat.Stat(ImageChops.difference(small, c), region).mean[0]
                    if best[0] is None or v < best[0]:
                        best = (v, sx, sy, dx, dy)
    print("registered scale x/y %.4f %.4f shift %d %d, mean difference %.2f (lower is better; "
          "above ~5 look at the result)" % (best[1], best[2], best[3], best[4], best[0]))

    _, sx, sy, dx, dy = best
    placed = canvas(gen, sx, sy, dx, dy, 1, base.size)
    gw, gh = int(round(base.width * sx)), int(round(base.height * sy))
    cover = (max(0, dx), max(0, dy), min(base.width, dx + gw), min(base.height, dy + gh))
    print("edit covers x", cover[0], cover[2], "y", cover[1], cover[3], "of", base.size)

    alpha = mask.filter(ImageFilter.MaxFilter(a.grow)).filter(ImageFilter.GaussianBlur(a.feather))
    out = Image.composite(placed, base, alpha)
    if a.crop_uncovered:
        out = out.crop((cover[0] + 2 if cover[0] else 0, cover[1] + 2 if cover[1] else 0,
                        cover[2] - 2 if cover[2] < base.width else base.width,
                        cover[3] - 2 if cover[3] < base.height else base.height))
    os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
    out.save(a.out)
    print("saved", a.out, out.size)


if __name__ == "__main__":
    main()
