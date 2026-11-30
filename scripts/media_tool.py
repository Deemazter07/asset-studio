#!/usr/bin/env python3
"""Video/GIF/image finishing and QA previews (ffmpeg + Pillow).

  media_tool.py gif IN OUT.gif [--fps 20] [--width 480] [--max-kb 4000]
  media_tool.py webvideo IN OUT_BASE [--mute] [--crf 23]      -> OUT_BASE.mp4 (+ .webm)
  media_tool.py vsheet IN OUT.png [--cols 4] [--rows 3]        frame contact sheet of a video
  media_tool.py isheet OUT.png IMG [IMG ...] [--cols 4]        labelled grid of images
  media_tool.py tilecheck TEX OUT.png                           2x2 tiling preview (seams)
  media_tool.py sizes IMG OUT.png [--px 256,128,64,32]          readability at small sizes
  media_tool.py spritesheet OUT.png FRAME [FRAME ...] [--cols N] engine sprite sheet + OUT.json
  media_tool.py pixelcheck IMG                                  pixel-art checks (JSON)
"""
import argparse, json, math, os, re, subprocess, sys
from PIL import Image, ImageChops, ImageDraw

def ff(*args):
    p = subprocess.run(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", *args], capture_output=True, text=True)
    if p.returncode: sys.exit(p.stderr[-2000:])

def duration(path):
    return float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of",
        "default=nw=1:nk=1", path], capture_output=True, text=True, check=True).stdout.strip())

def gif(a):
    # GIF stores each frame's time in whole hundredths of a second, so only these rates play at
    # the right speed: 50, 33.3, 25, 20, 16.7, 12.5 and 10 fps. Use the nearest one not above --fps.
    delays = [d for d in (2, 3, 4, 5, 6, 8, 10) if 100 / d <= a.fps + 0.5] or [10]
    width, step = a.width, 0
    while True:
        delay = delays[min(step // 2, len(delays) - 1)]  # shrink twice for every drop in frame rate
        vf = (f"fps=100/{delay},scale={width}:-2:flags=lanczos,split[s0][s1];"
              f"[s0]palettegen=stats_mode=diff[p];[s1][p]paletteuse=dither=bayer:bayer_scale=4:diff_mode=rectangle")
        ff("-i", a.inp, "-filter_complex", vf, "-loop", "0", a.out)
        kb = os.path.getsize(a.out) / 1024
        if kb <= a.max_kb or width <= 160:
            break
        width, step = int(width * 0.85) // 2 * 2, step + 1
    print(json.dumps({"out": a.out, "kb": round(kb), "width": width, "fps": round(100 / delay, 1),
                      "under_limit": kb <= a.max_kb}))

def webvideo(a):
    audio = ["-an"] if a.mute else ["-c:a", "aac", "-b:a", "160k"]
    ff("-i", a.inp, "-c:v", "libx264", "-preset", "slow", "-crf", str(a.crf), "-pix_fmt", "yuv420p",
       "-movflags", "+faststart", *audio, a.out_base + ".mp4")
    audio = ["-an"] if a.mute else ["-c:a", "libopus", "-b:a", "128k"]
    ff("-i", a.inp, "-c:v", "libvpx-vp9", "-crf", str(a.crf + 8), "-b:v", "0", "-row-mt", "1",
       "-deadline", "good", "-cpu-used", "2", *audio, a.out_base + ".webm")
    print(json.dumps({f: round(os.path.getsize(a.out_base + f) / 1024) for f in (".mp4", ".webm")}))

def vsheet(a):
    n = a.cols * a.rows
    ff("-i", a.inp, "-vf", f"fps={n}/{duration(a.inp):.3f},scale=320:-2,tile={a.cols}x{a.rows}:padding=4",
       "-frames:v", "1", a.out)
    print(a.out)

def isheet(a):
    ims = [Image.open(p).convert("RGBA") for p in a.imgs]
    cell = 320
    rows = (len(ims) + a.cols - 1) // a.cols
    sheet = Image.new("RGBA", (a.cols * cell, rows * (cell + 20)), (40, 40, 40, 255))
    d = ImageDraw.Draw(sheet)
    for i, (im, p) in enumerate(zip(ims, a.imgs)):
        im.thumbnail((cell, cell))
        x, y = (i % a.cols) * cell, (i // a.cols) * (cell + 20)
        sheet.alpha_composite(im, (x + (cell - im.width) // 2, y + (cell - im.height) // 2))
        d.text((x + 4, y + cell + 4), os.path.basename(p)[:44], fill=(230, 230, 230, 255))
    sheet.save(a.out); print(a.out)

def tilecheck(a):
    t = Image.open(a.tex).convert("RGB")
    t.thumbnail((512, 512))
    out = Image.new("RGB", (t.width * 2, t.height * 2))
    for dx in (0, 1):
        for dy in (0, 1):
            out.paste(t, (dx * t.width, dy * t.height))
    out.save(a.out); print(a.out)

def sizes(a):
    src = Image.open(a.img).convert("RGBA")
    pxs = [int(p) for p in a.px.split(",")]
    sheet = Image.new("RGBA", (sum(pxs) + 10 * (len(pxs) + 1), max(pxs) + 20), (128, 128, 128, 255))
    x = 10
    for p in pxs:
        sheet.alpha_composite(src.resize((p, p), Image.LANCZOS), (x, 10)); x += p + 10
    sheet.save(a.out); print(a.out)

def spritesheet(a):
    """Uniform grid (Godot hframes/vframes, Unity 'Grid by Cell Count') plus a TexturePacker
    JSON-hash frame map (Phaser, PixiJS). Frames sort naturally: frame_2 before frame_10."""
    # ponytail: no padding/extrusion; add it if linear-filtered frames bleed into neighbours
    paths = sorted(a.frames, key=lambda p: [int(t) if t.isdigit() else t for t in re.split(r"(\d+)", p)])
    ims = [Image.open(p).convert("RGBA") for p in paths]
    w, h = max(i.width for i in ims), max(i.height for i in ims)
    cols = a.cols or math.ceil(math.sqrt(len(ims)))
    rows = -(-len(ims) // cols)
    sheet = Image.new("RGBA", (cols * w, rows * h), (0, 0, 0, 0))
    frames = {}
    for n, (im, p) in enumerate(zip(ims, paths)):
        x, y = n % cols * w, n // cols * h
        sheet.paste(im, (x + (w - im.width) // 2, y + (h - im.height) // 2))
        frames[os.path.basename(p)] = {"frame": {"x": x, "y": y, "w": w, "h": h}, "rotated": False,
                                       "trimmed": False, "sourceSize": {"w": w, "h": h}}
    sheet.save(a.out)
    meta = {"image": os.path.basename(a.out), "size": {"w": sheet.width, "h": sheet.height},
            "format": "RGBA8888", "scale": "1", "cols": cols, "rows": rows}
    with open(os.path.splitext(a.out)[0] + ".json", "w") as f:
        json.dump({"frames": frames, "meta": meta}, f, indent=1)
    print(json.dumps({"out": a.out, "frames": len(ims), "cols": cols, "rows": rows, "cell": [w, h]}))

def pixelcheck(a):
    """Native size, how many colours, and the two usual giveaways of fake pixel art:
    half-transparent edges and stray pixels that touch no pixel of their own colour."""
    im = Image.open(a.img).convert("RGBA")
    scale = 1
    for k in range(min(im.size), 1, -1):  # the largest whole-number upscale this image could be
        if im.width % k == 0 and im.height % k == 0:
            small = im.resize((im.width // k, im.height // k), Image.NEAREST)
            if ImageChops.difference(small.resize(im.size, Image.NEAREST), im).getbbox(alpha_only=False) is None:
                im, scale = small, k
                break
    px, (w, h) = im.load(), im.size
    solid = [(x, y) for y in range(h) for x in range(w) if px[x, y][3]]
    stray = sum(not any(px[i, j] == px[x, y] for i in range(max(x - 1, 0), min(x + 2, w))
                        for j in range(max(y - 1, 0), min(y + 2, h)) if (i, j) != (x, y)) for x, y in solid)
    print(json.dumps({"size": [w, h], "scale": scale, "colours": len({px[p] for p in solid}),
                      "semi_transparent_pixels": sum(px[p][3] < 255 for p in solid), "stray_pixels": stray}))

if __name__ == "__main__":
    ap = argparse.ArgumentParser(); s = ap.add_subparsers(dest="cmd", required=True)
    g = s.add_parser("gif"); g.add_argument("inp"); g.add_argument("out")
    g.add_argument("--fps", type=float, default=20); g.add_argument("--width", type=int, default=480)
    g.add_argument("--max-kb", type=int, default=4000)
    w = s.add_parser("webvideo"); w.add_argument("inp"); w.add_argument("out_base")
    w.add_argument("--mute", action="store_true"); w.add_argument("--crf", type=int, default=23)
    v = s.add_parser("vsheet"); v.add_argument("inp"); v.add_argument("out")
    v.add_argument("--cols", type=int, default=4); v.add_argument("--rows", type=int, default=3)
    i = s.add_parser("isheet"); i.add_argument("out"); i.add_argument("imgs", nargs="+")
    i.add_argument("--cols", type=int, default=4)
    t = s.add_parser("tilecheck"); t.add_argument("tex"); t.add_argument("out")
    z = s.add_parser("sizes"); z.add_argument("img"); z.add_argument("out")
    z.add_argument("--px", default="256,128,64,32")
    p = s.add_parser("spritesheet"); p.add_argument("out"); p.add_argument("frames", nargs="+")
    p.add_argument("--cols", type=int)
    c = s.add_parser("pixelcheck"); c.add_argument("img")
    a = ap.parse_args()
    {"gif": gif, "webvideo": webvideo, "vsheet": vsheet, "isheet": isheet,
     "tilecheck": tilecheck, "sizes": sizes, "spritesheet": spritesheet,
     "pixelcheck": pixelcheck}[a.cmd](a)
