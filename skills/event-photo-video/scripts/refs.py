#!/usr/bin/env python3
"""Make the reference images sent to the still model.

Only the people who agreed to appear are sent: --keep crops the photo to them, so anyone
outside the box never reaches a model. Faces are cut out, enlarged and placed side by side
left to right in the order given (label them A, B ... in the prompt in the same order).

  refs.py --photo photo.jpg --keep 334,0,1024,1366 --face 420,180,560,340 --face 700,200,830,360 --out-dir work/
  -> work/ref_people.jpg (the crop) and work/ref_faces.jpg (faces, 3x, left = A)

Boxes are x0,y0,x1,y1 in the original photo's pixels.
"""
import argparse
import os

from PIL import Image


def box(text):
    vals = [int(round(float(v))) for v in text.split(",")]
    if len(vals) != 4 or vals[2] <= vals[0] or vals[3] <= vals[1]:
        raise argparse.ArgumentTypeError("box must be x0,y0,x1,y1 with x1>x0 and y1>y0")
    return tuple(vals)


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--photo", required=True)
    p.add_argument("--keep", type=box, help="box around the people who agreed (required unless --all-people-agreed)")
    p.add_argument("--all-people-agreed", action="store_true",
                   help="send the whole photo: only when everyone in it agreed to appear")
    p.add_argument("--face", type=box, action="append", default=[], help="face box, repeat per person (A, B, ...)")
    p.add_argument("--scale", type=float, default=3.0, help="face enlargement (default 3)")
    p.add_argument("--out-dir", required=True)
    a = p.parse_args()

    if not a.keep and not a.all_people_agreed:
        p.error("--keep is required (only the people who agreed are sent); "
                "use --all-people-agreed only when everyone in the photo agreed")
    os.makedirs(a.out_dir, exist_ok=True)
    photo = Image.open(a.photo).convert("RGB")
    keep = a.keep or (0, 0, photo.width, photo.height)
    people = photo.crop(keep)
    people_path = os.path.join(a.out_dir, "ref_people.jpg")
    people.save(people_path, quality=95)
    print("people", people_path, people.size)

    if not a.face:
        return
    faces = []
    for f in a.face:
        inside = f[0] >= keep[0] and f[1] >= keep[1] and f[2] <= keep[2] and f[3] <= keep[3]
        if not inside:
            raise SystemExit(f"face box {f} is outside --keep {keep}: only kept people may be sent")
        face = photo.crop(f)
        faces.append(face.resize((round(face.width * a.scale), round(face.height * a.scale)), Image.LANCZOS))
    h = max(f.height for f in faces)
    sheet = Image.new("RGB", (sum(f.width for f in faces), h), (255, 255, 255))
    x = 0
    for f in faces:
        sheet.paste(f, (x, (h - f.height) // 2))
        x += f.width
    faces_path = os.path.join(a.out_dir, "ref_faces.jpg")
    sheet.save(faces_path, quality=95)
    print("faces", faces_path, sheet.size, "left to right = A, B, ...")


if __name__ == "__main__":
    main()
