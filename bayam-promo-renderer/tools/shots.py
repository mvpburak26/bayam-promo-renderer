"""Shot inventory: scene-detect each source video, grab mid-frame per shot, label, tile per shoot.
usage: python shots.py <asset_root> <out_dir>
"""
import os, sys, re, json, glob, subprocess
from concurrent.futures import ThreadPoolExecutor
from PIL import Image, ImageDraw, ImageFont

root, out = sys.argv[1], sys.argv[2]
os.makedirs(f"{out}/thumbs", exist_ok=True)

vids = []
for p in glob.glob(os.path.join(root, "Bayam Photos & Videos*", "**", "*.mov"), recursive=True):
    b = os.path.basename(p)
    if b.startswith("._"):
        continue
    if "/Black Friday /" in p and "4- Sept 24" not in p:
        continue  # duplicate BF copies at top level
    if re.search(r"BF_(20|25|30)per", b):
        continue  # % variants of the same BF reels
    if "-logo.mov" in b and "-no_logo" not in b:
        continue  # Sep 25: logo twins of no_logo clips
    if "5- April 25" in p and "No Logo" not in p and not b.startswith("Bayam_Editorial"):
        continue  # Apr 25: prefer No-Logo reel versions
    if b == "Bayam_Editorial_v02C.mov":
        continue  # use the "no logo" editorial
    vids.append(p)

def shoot_of(p):
    m = re.search(r"/(\d) ?- ?([A-Za-z]+ \d\d)", p)
    return f"{m.group(1)}-{m.group(2).replace(' ', '')}" if m else "x"

def probe(p):
    r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                        "stream=width,height:format=duration", "-of", "json", p], capture_output=True, text=True)
    j = json.loads(r.stdout)
    return j["streams"][0]["width"], j["streams"][0]["height"], float(j["format"]["duration"])

def detect(p):
    w, h, dur = probe(p)
    r = subprocess.run(["ffmpeg", "-i", p, "-an", "-vf", "scale=320:-2,select='gt(scene,0.28)',showinfo",
                        "-f", "null", "-"], capture_output=True, text=True)
    cuts = [float(x) for x in re.findall(r"pts_time:([0-9.]+)", r.stderr)]
    bounds = [0.0] + [c for c in cuts if 0.3 < c < dur - 0.3] + [dur]
    shots = [(a, b) for a, b in zip(bounds, bounds[1:]) if b - a >= 0.4]
    return dict(file=p, w=w, h=h, dur=dur, shoot=shoot_of(p), shots=shots)

with ThreadPoolExecutor(6) as ex:
    infos = list(ex.map(detect, sorted(vids)))

catalog, jobs = [], []
counters = {}
for info in infos:
    sh = info["shoot"]
    for a, b in info["shots"]:
        counters[sh] = counters.get(sh, 0) + 1
        sid = f"{sh.split('-')[0]}.{counters[sh]:03d}"
        catalog.append(dict(id=sid, file=os.path.relpath(info["file"], root), start=round(a, 3), end=round(b, 3),
                            dur=round(b - a, 2), w=info["w"], h=info["h"], shoot=sh))
        jobs.append((sid, info["file"], (a + b) / 2))

def grab(job):
    sid, f, t = job
    dst = f"{out}/thumbs/{sid}.jpg"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{t:.3f}", "-i", f, "-frames:v", "1",
                    "-vf", "scale=360:360:force_original_aspect_ratio=decrease", dst])
    return dst

with ThreadPoolExecutor(8) as ex:
    list(ex.map(grab, jobs))

json.dump(catalog, open(f"{out}/catalog.json", "w"), indent=1)

# labelled sheets per shoot, 8 cols, max 48 per sheet
font = ImageFont.truetype("/System/Library/Fonts/Supplemental/Arial Bold.ttf", 22)
by = {}
for c in catalog:
    by.setdefault(c["shoot"], []).append(c)
for sh, items in by.items():
    for page in range(0, len(items), 48):
        chunk = items[page:page + 48]
        cols, cell = 8, 240
        rows = (len(chunk) + cols - 1) // cols
        sheet = Image.new("RGB", (cols * cell, rows * cell), (20, 20, 20))
        for i, c in enumerate(chunk):
            try:
                im = Image.open(f"{out}/thumbs/{c['id']}.jpg")
            except Exception:
                continue
            im.thumbnail((cell - 6, cell - 6))
            x, y = (i % cols) * cell, (i // cols) * cell
            sheet.paste(im, (x + (cell - im.width) // 2, y + (cell - im.height) // 2))
            d = ImageDraw.Draw(sheet)
            label = f"{c['id']} {c['dur']:.1f}s"
            d.rectangle([x + 2, y + 2, x + 12 + d.textlength(label, font=font), y + 30], fill=(0, 0, 0))
            d.text((x + 7, y + 4), label, fill=(255, 220, 0), font=font)
        sheet.save(f"{out}/sheet_{sh}_{page // 48 + 1}.jpg", quality=85)

print(len(vids), "videos", len(catalog), "shots")
for sh, items in sorted(by.items()):
    print(sh, len(items))
