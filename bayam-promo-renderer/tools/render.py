"""Bayam — New Year Sale promo renderer (v2).
Beat-locked edit + grade/colour plays (ffmpeg) + eased typography (Pillow) -> composite.

usage: python render.py <asset_root> <work_dir> <out.mp4> [--bpm 90] [--audio track.wav --audio-in 12.3]
       [--only-overlay] [--frames 0,40,90]   (still checks)
Fonts are configured in FONTS; swap paths when the brand fonts arrive.
"""
import os, sys, json, math, subprocess, argparse
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

ap = argparse.ArgumentParser()
ap.add_argument("root"); ap.add_argument("work"); ap.add_argument("out")
ap.add_argument("--bpm", type=float, default=90.0)
ap.add_argument("--audio"); ap.add_argument("--audio-in", type=float, default=0.0)
ap.add_argument("--frames", help="only export these timeline frames as stills")
ap.add_argument("--fmt", default="9x16", choices=["9x16", "16x9", "1x1"])
ap.add_argument("--skip-shots", action="store_true", help="reuse rendered shot files")
args = ap.parse_args()
ROOT, WORK = args.root, args.work
os.makedirs(WORK, exist_ok=True)

FPS = 24
FMT = args.fmt
W, H = {"9x16": (1080, 1920), "16x9": (1920, 1080), "1x1": (1080, 1080)}[FMT]
BEAT = FPS * 60.0 / args.bpm          # frames per beat (float)
def b(n): return int(round(n * BEAT))  # beats -> frames

GT = os.path.join(args.root, "_fonts/gt-america/")
ADOBE = os.path.expanduser("~/Library/Application Support/Adobe/CoreSync/plugins/livetype/.w/")
FONTS = {
    "display": (ADOBE + ".6823.otf", 0),     # Garamond Premier Pro Display Regular (Adobe Fonts)
    "display_it": (ADOBE + ".6824.otf", 0),  # Garamond Premier Pro Display Italic (Adobe Fonts)
    "sans": (GT + "GT-America-Standard-Medium-Trial-1.otf", 0),              # GT America Medium (trial)
    "sans_reg": (GT + "GT-America-Standard-Regular-Trial-1.otf", 0),         # GT America Regular (trial)
}
# the GT America trial has no % · — & '  -> those glyphs fall back to Helvetica Neue, same weight, same baseline
FALLBACK = {"sans": ("/System/Library/Fonts/HelveticaNeue.ttc", 10), "sans_reg": ("/System/Library/Fonts/HelveticaNeue.ttc", 0),
            "display": ("/System/Library/Fonts/Supplemental/Hoefler Text.ttc", 0),
            "display_it": ("/System/Library/Fonts/Supplemental/Hoefler Text.ttc", 2)}
def font(key, size):
    p, i = FONTS[key]; return ImageFont.truetype(p, size, index=i)
def fb_font(key, size):
    v = FALLBACK.get(key); return ImageFont.truetype(v[0], size, index=v[1]) if v else None
_glyph_ok = {}
def has_glyph(key, ch):
    k = (key, ch)
    if k not in _glyph_ok:
        if ch == " ": _glyph_ok[k] = True
        else:
            f = font(key, 60)
            def m(c):
                im = Image.new("L", (140, 140)); ImageDraw.Draw(im).text((20, 20), c, font=f, fill=255); return np.array(im)
            a = m(ch); _glyph_ok[k] = a.any() and not np.array_equal(a, m("\uE000"))
    return _glyph_ok[k]

GOLD = (232, 175, 84)       # Mid Gold
GOLD_L = (251, 240, 220)    # Light Gold
WHITE = (255, 255, 255)
ROSE_D = (107, 41, 54)      # Dark Rose
LOGO = "Bayam Photos & Videos  2/Bayam_Logo_Variations/PNG Logo/bayam-logo-white-rgb-1200x1200.png"

# ------------------------------------------------------------------ EDIT (beats)
S24 = "4- Sept 24/Final Videos 2/"
S25 = "6- Sep 25 /Videos  /"
SHOTS = [
    # name, src, in(s), beats, look, play, zoom(start,end), [crop_x for 16:9 4K sources]
    dict(n="hook_heart",   src=S25 + "Clip_07-no_logo.mov",  tin=3.45, beats=2,   look="studio", play="bloom",   zoom=(1.10, 1.00)),
    dict(n="woman_night",  src=S24 + "Reel_07_v02.mov",      tin=0.02, beats=2,   look="night",  play=None,      zoom=(1.00, 1.05), speed=0.88),
    dict(n="pendant_night",src=S24 + "Reel_07_v02.mov",      tin=1.30, beats=2,   look="night",  play=None,      zoom=(1.04, 1.00), speed=0.72),
    dict(n="chain_neck",   src=S25 + "Clip_03-no_logo.mov",  tin=2.48, beats=2,   look="studio", play=None,      zoom=(1.00, 1.06)),
    dict(n="bracelet_w",   src=S25 + "Clip_03-no_logo.mov",  tin=4.48, beats=2,   look="studio", play=None,      zoom=(1.06, 1.00)),
    dict(n="hoops_bokeh",  src=S24 + "Reel_07_v02.mov",      tin=2.35, beats=2,   look="night",  play=None,      zoom=(1.00, 1.05)),
    dict(n="man_chain",    src=S25 + "Clip_02-no_logo.mov",  tin=4.40, beats=2,   look="studio", play=None,      zoom=(1.05, 1.00)),
    dict(n="man_rooftop",  src=S24 + "Reel_10 (2).mov",      tin=0.30, beats=2,   look="night",  play="goldhold",zoom=(1.00, 1.04)),
    dict(n="rings",        src=S25 + "Clip_09-no_logo.mov",  tin=4.30, beats=1,   look="studio", play=None,      zoom=(1.00, 1.05)),
    dict(n="gift_box",     src=S24 + "Reel_04_v02_talk.mov", tin=3.70, beats=1,   look="box",    play=None,      zoom=(1.03, 1.00)),
    dict(n="count3",       src=S25 + "Clip_09-no_logo.mov",  tin=3.05, beats=1,   look="studio", play="rose",    zoom=(1.08, 1.04)),
    dict(n="count2",       src=S25 + "Clip_01-no_logo.mov",  tin=6.50, beats=1,   look="studio", play="rose_lt", zoom=(1.08, 1.04)),
    dict(n="count1",       src=S25 + "Clip_01-no_logo.mov",  tin=2.90, beats=2,   look="studio", play=None,      zoom=(1.08, 1.03)),
    dict(n="couple_night", src=S24 + "Reel_06_v02_BF.mov",   tin=11.30,beats=2,   look="night",  play=None,      zoom=(1.00, 1.04)),
    dict(n="couple_rose",  src=S25 + "Editorial.mov",        tin=0.15, beats=2,   look="studio", play=None,      zoom=(1.00, 1.04), fx=0.47),
    dict(n="end_face",     src=S24 + "Reel_07_v02.mov",      tin=5.90, beats=2,   look="night",  play=None,      zoom=(1.00, 1.04)),
    dict(n="end_city",     src=S24 + "Editorial_01_30sec_v03 (1).mov", tin=0.03, beats=6, look="night", play="end", zoom=(1.00, 1.05), fx=0.61, speed=0.69),
]
ED1 = S24 + "Editorial_01_30sec_v03 (1).mov"     # night rooftop editorial, 1920x1080
ED2 = S24 + "Editorial-02_30sec_FINAL (1).mov"
ED4K = S25 + "Editorial.mov"                      # bordo studio editorial, 3840x2160
OVR = {
    "16x9": {   # same assets as 9:16 - vertical clips become sharp 960px panels over a blurred ambient copy
        "hook_heart":    dict(mode="split", side="R"),
        "woman_night":   dict(mode="split", side="R", fy=0.10),
        "pendant_night": dict(mode="split", side="R", fy=0.35),
        "chain_neck":    dict(mode="split", side="L", fy=0.35),
        "bracelet_w":    dict(mode="split", side="R", fy=0.40),
        "hoops_bokeh":   dict(mode="split", side="L", fy=0.30),
        "man_chain":     dict(mode="split", side="R", fy=0.35),
        "man_rooftop":   dict(mode="split", side="L", fy=0.12),
        "rings":         dict(mode="split", side="R", fy=0.45),
        "gift_box":      dict(mode="split", side="C", fy=0.55),
        "count3":        dict(mode="tri", panels=[("count3", "live")]),
        "count2":        dict(mode="tri", panels=[("count3", "freeze"), ("count2", "live")]),
        "count1":        dict(mode="tri", panels=[("count3", "freeze"), ("count2", "freeze"), ("count1", "live")]),
        "couple_night":  dict(mode="split", side="C", fy=0.20),
        "couple_rose":   dict(fx=0.5),
        "end_face":      dict(mode="split", side="C", fy=0.25),
        "end_city":      dict(fx=0.5, play="end_nored"),
    },
    "1x1": {
        "hook_heart": dict(fy=0.22), "woman_night": dict(fy=0.12), "pendant_night": dict(fy=0.45),
        "chain_neck": dict(fy=0.40), "bracelet_w": dict(fy=0.45), "hoops_bokeh": dict(fy=0.38),
        "man_chain": dict(fy=0.40), "man_rooftop": dict(fy=0.10), "rings": dict(fy=0.50), "gift_box": dict(fy=0.55),
        "count3": dict(fy=0.50), "count2": dict(fy=0.45), "count1": dict(fy=0.50),
        "couple_night": dict(fy=0.20), "couple_rose": dict(fx=0.47), "end_face": dict(fy=0.25),
        "end_city": dict(fx=0.40, play="end_nored"),
    },
}
for s in SHOTS:
    s.update(OVR.get(FMT, {}).get(s["n"], {}))
SLOT = W // 3; PW = SLOT - 8                       # triptych panel slot / panel width (16:9)
cum = 0.0   # cumulative beats -> frames, rounded once so nothing drifts
for s in SHOTS:
    s["b0"] = cum; s["f0"] = b(cum); cum += s["beats"]; s["nf"] = b(cum) - s["f0"]
TOTAL = b(cum)
IDX = {s["n"]: s for s in SHOTS}

def resolve(rel):
    for top in ["Bayam Photos & Videos ", "Bayam Photos & Videos  2", "Bayam Photos & Videos  3",
                "Bayam Photos & Videos  4/Bayam Photos & Videos "]:
        f = os.path.join(ROOT, top, rel)
        if os.path.exists(f): return f
    raise FileNotFoundError(rel)

# ------------------------------------------------------------------ GRADE
LOOKS = {
    # cool shadows / warm highlights, deep blacks for the night city
    "night": "eq=contrast=1.07:saturation=0.90:gamma=0.98,"
             "colorbalance=rs=-0.04:gs=-0.01:bs=0.05:rm=0.01:bm=-0.02:rh=0.06:gh=0.03:bh=-0.05,"
             "curves=master='0/0.015 0.18/0.13 0.5/0.5 0.85/0.88 1/0.97'",
    # bordo studio: tame the red backdrop a touch, warm creamy highlights, gold forward
    "studio": "huesaturation=hue=0:saturation=-0.18:intensity=0:colors=r+m:strength=1.4,"
              "eq=contrast=1.06:saturation=0.95:gamma=0.98,"
              "colorbalance=rs=0.01:bs=0.02:rh=0.05:gh=0.025:bh=-0.04,"
              "curves=master='0/0.02 0.2/0.16 0.5/0.5 0.85/0.87 1/0.97'",
    # grey daylight box shot: pull it toward the night palette
    "box": "eq=contrast=1.10:saturation=0.85:gamma=0.93:brightness=-0.03,"
           "colorbalance=rs=-0.03:bs=0.04:rh=0.06:gh=0.03:bh=-0.05,"
           "curves=master='0/0.01 0.2/0.12 0.5/0.46 0.85/0.85 1/0.96'",
}
def play_filter(p, nf):
    dur = nf / FPS
    if p == "bloom":     # opens monochrome, gold blooms in with the "25%" reveal
        return "hue=s='min(1,max(0,(t-0.12)/0.42))'"
    if p == "goldhold":  # everything mono except the gold
        return "colorhold=color=0xC89B52:similarity=0.22:blend=0.18"
    if p == "rose":      # countdown 3: mono with a Dark Rose wash
        return "hue=s=0,colorize=hue=345:saturation=0.55:lightness=0:mix=0.55"
    if p == "rose_lt":   # countdown 2: half-way back to colour
        return "hue=s=0.45,colorize=hue=345:saturation=0.45:lightness=0:mix=0.30"
    if p == "black":     # dip to black, same encode path as every other shot
        return "drawbox=x=0:y=0:w=iw:h=ih:color=black:t=fill"
    if p == "end_nored": # same, and mute the red neon in the skyline
        return "huesaturation=saturation=-0.9:colors=r+m:strength=3," + "hue=s='max(0.35,1-t/1.2*0.65)'"
    if p == "end":       # end card: quietly desaturate under the logo
        return f"hue=s='max(0.35,1-t/1.2*0.65)'"
    return None

def vchain(s, nf, tw, th, freeze=False, dim=False):
    """Filter chain for one source -> tw x th, beat-length nf, with push-in, grade and colour play."""
    sp = s.get("speed", 1)
    if freeze:   # hold one frame (countdown panels that have already "locked in")
        ch = ["setpts=PTS-STARTPTS", f"fps={FPS}", "trim=end_frame=1", f"loop=loop={nf}:size=1:start=0",
              f"setpts=N/{FPS}/TB", f"trim=end_frame={nf}"]
    else:
        ch = [f"setpts=(PTS-STARTPTS)/{sp}", f"framerate=fps={FPS}" if sp != 1 else f"fps={FPS}",
              f"trim=start_frame=1:end_frame={nf + 1}", "setpts=PTS-STARTPTS"]   # 1-frame pre-roll, dropped
    A = tw / th
    ch.append(f"crop='min(iw,ih*{A:.6f})':'min(ih,iw/{A:.6f})':'(iw-ow)*{s.get('fx', 0.5)}':'(ih-oh)*{s.get('fy', 0.5)}'")
    z0, z1 = (1.0, 1.0) if freeze else s["zoom"]
    ch += [f"scale={tw * 2}:{th * 2}:flags=lanczos",
           f"zoompan=z='{z0}+({z1}-{z0})*on/{max(nf - 1, 1)}':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d=1:s={tw}x{th}:fps={FPS}"]
    if s.get("look"): ch.append(LOOKS[s["look"]])
    pf = play_filter(s.get("play"), nf)
    if pf: ch.append(pf)
    if dim: ch.append("hue=s=0.3,colorlevels=romax=0.52:gomax=0.52:bomax=0.52")
    return ch

def t_in(s): return max(0.0, s["tin"] - s.get("speed", 1) / FPS)   # start one frame early (pre-roll)

def render_shot(i, s):
    out = f"{WORK}/shot_{i:02d}.mov"
    nf = s["nf"]; mode = s.get("mode", "full")
    tail = ["-an", "-dn", "-map_metadata", "-1", "-write_tmcd", "0", "-frames:v", str(nf),
            "-c:v", "prores_ks", "-profile:v", "3", "-pix_fmt", "yuv422p10le", out]
    if mode == "tri":
        ins, fc, labels = [], [], []
        for j, (name, kind) in enumerate(s["panels"]):
            base = IDX[name]
            t = t_in(base) if kind == "live" else base["tin"] + (base["nf"] - 1) / FPS
            ins += ["-ss", f"{t:.3f}", "-i", resolve(base["src"])]
            ch = vchain(base, nf, PW, H, freeze=(kind != "live"), dim=(kind != "live"))
            fc.append(f"[{j}:v]" + ",".join(ch) + f",pad={SLOT}:{H}:{(SLOT - PW) // 2}:0:black,format=yuv422p10le[p{j}]")
            labels.append(f"[p{j}]")
        stack = "".join(labels) + (f"hstack=inputs={len(labels)}," if len(labels) > 1 else "")
        fc.append(stack + f"pad={W}:{H}:0:0:black,format=yuv422p10le[out]")
        subprocess.run(["ffmpeg", "-v", "error", "-y", *ins, "-filter_complex", ";".join(fc), "-map", "[out]", *tail], check=True)
        return out
    if mode == "split":   # sharp vertical panel over a blurred, darkened ambient copy of the same clip
        pw = W // 2; px = {"L": 0, "C": (W - pw) // 2, "R": W - pw}[s.get("side", "C")]
        sp = s.get("speed", 1)
        bg = [f"setpts=(PTS-STARTPTS)/{sp}", f"framerate=fps={FPS}" if sp != 1 else f"fps={FPS}",
              f"trim=start_frame=1:end_frame={nf + 1}", "setpts=PTS-STARTPTS",
              f"crop=iw:iw*9/16:0:(ih-oh)*{s.get('fy', 0.5)}", "scale=384:216", "gblur=sigma=9",
              f"scale={W}:{H}:flags=bicubic"]
        if s.get("look"): bg.append(LOOKS[s["look"]])
        pf = play_filter(s.get("play"), nf)
        if pf: bg.append(pf)
        bg.append("colorlevels=romax=0.34:gomax=0.34:bomax=0.34")
        fc = ("[0:v]" + ",".join(vchain(s, nf, pw, H)) + "[p];[1:v]" + ",".join(bg) + "[b];"
              f"[b][p]overlay={px}:0,format=yuv422p10le[out]")
        src = resolve(s["src"])
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{t_in(s):.3f}", "-i", src, "-ss", f"{t_in(s):.3f}", "-i", src,
                        "-filter_complex", fc, "-map", "[out]", *tail], check=True)
        return out
    else:
        ch = vchain(s, nf, W, H)
    ch.append("format=yuv422p10le")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{t_in(s):.3f}", "-i", resolve(s["src"]), "-map", "0:v:0",
                    "-vf", ",".join(ch), *tail], check=True)
    return out

# ------------------------------------------------------------------ TYPE ENGINE
def clamp(x, a=0.0, c=1.0): return max(a, min(c, x))
def ease_out_expo(x): x = clamp(x); return 1 if x >= 1 else 1 - 2 ** (-10 * x)
def ease_out_cubic(x): x = clamp(x); return 1 - (1 - x) ** 3
def ease_in_out(x): x = clamp(x); return 4 * x ** 3 if x < .5 else 1 - (-2 * x + 2) ** 3 / 2
def prog(f, start, length, ease=ease_out_expo): return ease((f - start) / max(length, 1))

_sprite_cache = {}
def text_sprite(text, fkey, size, color, track=0):
    """Tightly cropped RGBA sprite; returns (img, baseline_offset_from_top)."""
    key = (text, fkey, size, color, track)
    if key in _sprite_cache: return _sprite_cache[key]
    f = font(fkey, size); fb = fb_font(fkey, size)
    asc, desc = f.getmetrics()
    fonts = [f if (fb is None or has_glyph(fkey, ch)) else fb for ch in text]
    widths = [ff.getlength(ch) for ff, ch in zip(fonts, text)]
    total = int(sum(widths) + track * (len(text) - 1)) + size
    im = Image.new("RGBA", (total, asc + desc + size // 2), (0, 0, 0, 0))
    d = ImageDraw.Draw(im); x = size // 4; y0 = size // 4 + asc
    for ff, ch, w in zip(fonts, text, widths):
        d.text((x, y0), ch, font=ff, fill=color + (255,), anchor="ls"); x += w + track
    bbox = im.getbbox() or (0, 0, 1, 1)
    base = y0 - bbox[1]
    res = (im.crop(bbox), base)
    _sprite_cache[key] = res
    return res

def place(canvas, spr, x, y_base, anchor="l", alpha=1.0, dy=0, scale=1.0, blur=0.0, reveal=1.0, reveal_dir="up"):
    """Composite sprite: x = left (or centre if anchor='c'), y_base = baseline."""
    if alpha <= 0.002 or reveal <= 0.002: return
    img, base = spr
    if scale != 1.0:
        img = img.resize((max(1, int(img.width * scale)), max(1, int(img.height * scale))), Image.LANCZOS)
        base = base * scale
    if reveal < 1.0:  # mask wipe
        m = Image.new("L", img.size, 0); md = ImageDraw.Draw(m)
        if reveal_dir == "up":
            md.rectangle([0, int(img.height * (1 - reveal)), img.width, img.height], fill=255)
        else:
            md.rectangle([0, 0, int(img.width * reveal), img.height], fill=255)
        a = img.getchannel("A"); img = img.copy(); img.putalpha(Image.fromarray(np.minimum(np.array(a), np.array(m))))
    if blur > 0.3:
        pad = int(blur * 3)
        big = Image.new("RGBA", (img.width + 2 * pad, img.height + 2 * pad)); big.paste(img, (pad, pad))
        img = big.filter(ImageFilter.GaussianBlur(blur)); x_off, y_off = pad, pad
    else:
        x_off = y_off = 0
    if alpha < 1.0:
        a = np.array(img.getchannel("A"), dtype=np.float32) * alpha
        img = img.copy(); img.putalpha(Image.fromarray(a.astype(np.uint8)))
    px = x - img.width / 2 if anchor == "c" else x - x_off
    if anchor == "c": px = x - img.width / 2
    py = y_base - base - y_off + dy
    canvas.alpha_composite(img, (int(round(px)), int(round(py))))

def fullframe(canvas, color, alpha):
    if alpha <= 0.002: return
    canvas.alpha_composite(Image.new("RGBA", (W, H), color + (int(255 * clamp(alpha)),)))

def gradient_bottom(canvas, top_y, strength):
    if strength <= 0: return
    g = np.zeros((H, 1), np.float32)
    ys = np.arange(H)
    g[:, 0] = np.clip((ys - top_y) / (H - top_y), 0, 1) ** 1.4 * strength
    a = (np.repeat(g, W, 1) * 255).astype(np.uint8)
    im = Image.new("RGBA", (W, H), (0, 0, 0, 255)); im.putalpha(Image.fromarray(a))
    canvas.alpha_composite(im)

def pill(canvas, cx, cy, w, h, progress, text_alpha, label_spr, color=GOLD_L):
    if progress <= 0: return
    layer = Image.new("RGBA", (W, H)); d = ImageDraw.Draw(layer)
    d.rounded_rectangle([cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2], radius=h / 2, outline=color + (255,), width=2)
    m = Image.new("L", (W, H), 0); ImageDraw.Draw(m).rectangle([cx - w / 2 - 4, 0, cx - w / 2 - 4 + (w + 8) * progress, H], fill=255)
    layer.putalpha(Image.fromarray(np.minimum(np.array(layer.getchannel("A")), np.array(m))))
    canvas.alpha_composite(layer)
    place(canvas, label_spr, cx, cy + label_spr[0].height / 2 - 1, anchor="c", alpha=text_alpha)

_logo = None
def logo_sprite(width):
    global _logo
    if _logo is None:
        im = Image.open(os.path.join(ROOT, LOGO)).convert("RGBA"); _logo = im.crop(im.getbbox())
    r = width / _logo.width
    return _logo.resize((int(_logo.width * r), int(_logo.height * r)), Image.LANCZOS)

def gradient_left(canvas, right_x, strength):
    if strength <= 0: return
    xs = np.arange(W)
    g = np.clip((right_x - xs) / right_x, 0, 1) ** 1.25 * strength
    a = (np.repeat(g[None, :], H, 0) * 255).astype(np.uint8)
    im = Image.new("RGBA", (W, H), (0, 0, 0, 255)); im.putalpha(Image.fromarray(a))
    canvas.alpha_composite(im)

# --- layouts per format (9:16 keeps Reels-safe type between y 250 and 1500)
LAY = {
    "9x16": dict(hook=(W / 2, 700, 430, 840, 40), lx=92,
                 offer=dict(date=1035, sale=1150, rule=1188, off=1318, pill=1388, s_date=28, s_sale=100, s_off=112,
                            pill_w=430, pill_h=68, s_pill=28, grad=("b", 820, 0.78)),
                 badge=(1475, 26), cap=(330, 24), count=(1230, 760), tag=(1340, 92, 1000, 24),
                 end=dict(logo=(700, 560), l1=1010, l2=1130, pill=1210, l4=1302, l5=1400, s1=28, s2=104, s4=26, s5=26, pw=440, ph=70, sp=28)),
    "16x9": dict(hook=(480, 610, 360, 700, 34), lx=130,
                 offer=dict(date=470, sale=575, rule=610, off=730, pill=800, s_date=24, s_sale=88, s_off=96,
                            pill_w=400, pill_h=62, s_pill=26, grad=("l", 960, 0.45)),
                 badge=(1012, 22), cap=(112, 22), count=(780, 600), tag=(960, 80, 620, 22),
                 end=dict(logo=(330, 460), l1=500, l2=610, pill=680, l4=758, l5=845, s1=24, s2=92, s4=22, s5=22, pw=400, ph=62, sp=26)),
    "1x1": dict(hook=(W / 2, 400, 300, 480, 32), lx=80,
                offer=dict(date=600, sale=700, rule=732, off=840, pill=905, s_date=24, s_sale=84, s_off=96,
                           pill_w=400, pill_h=62, s_pill=26, grad=("b", 430, 0.82)),
                badge=(1040, 22), cap=(88, 22), count=(800, 620), tag=(965, 76, 600, 20),
                end=dict(logo=(285, 440), l1=455, l2=560, pill=632, l4=708, l5=790, s1=24, s2=90, s4=22, s5=22, pw=400, ph=62, sp=26)),
}
L = LAY[FMT]; LX = L["lx"]
CAPS = {"chain_neck": "THE LINK CHAIN", "bracelet_w": "LINK BRACELET", "hoops_bokeh": "DIAMOND HOOPS",
        "man_chain": "14K GOLD CHAIN", "rings": "SIGNET RINGS", "gift_box": "WRAPPED IN BAYAM"}

def draw_frame(f):
    c = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    # ---------------- HOOK
    s = IDX["hook_heart"]; e = s["f0"] + s["nf"]
    if f < e:
        hx, hy, hs, sy, ss = L["hook"]
        lf = f - s["f0"]
        r = prog(lf, 2, 12); sc = 1.0 + 0.07 * (1 - prog(lf, 2, 20, ease_out_cubic))
        out = prog(lf, s["nf"] - 5, 5, ease_in_out)
        place(c, text_sprite("25%", "display", hs, GOLD), hx, hy, "c", alpha=1 - out, scale=sc, reveal=r, blur=out * 10, dy=-out * 20)
        tr = 34 - 20 * prog(lf, 7, 14, ease_out_cubic)
        place(c, text_sprite("OFF JEWELRY", "sans", ss, GOLD_L, int(tr)), hx, sy, "c",
              alpha=prog(lf, 7, 8, ease_out_cubic) * (1 - out))
    # ---------------- OFFER LOCKUP
    s1, s2 = IDX["woman_night"], IDX["pendant_night"]
    a0, a1 = s1["f0"], s2["f0"] + s2["nf"]
    if a0 <= f < a1:
        o = L["offer"]
        lf = f - a0; out = prog(lf, (a1 - a0) - 6, 6, ease_in_out)
        gk, gpos, gst = o["grad"]
        gs = gst * prog(lf, 0, 6, ease_out_cubic) * (1 - out * 0.6)
        if gk == "b": gradient_bottom(c, gpos, gs)
        else: gradient_left(c, gpos, gs)
        def A(st, ln=9): return prog(lf, st, ln, ease_out_cubic) * (1 - out)
        place(c, text_sprite("DEC 27 — JAN 2", "sans", o["s_date"], GOLD, 9), LX, o["date"], alpha=A(1), dy=12 * (1 - A(1)) - out * 14)
        place(c, text_sprite("New Year Sale", "display_it", o["s_sale"], WHITE), LX - 4, o["sale"], alpha=1 - out,
              reveal=prog(lf, 3, 10), dy=-out * 14)
        rule_w = 150 * prog(lf, 8, 10, ease_in_out) * (1 - out)
        if rule_w > 1: ImageDraw.Draw(c).line([(LX, o["rule"]), (LX + rule_w, o["rule"])], fill=GOLD + (255,), width=2)
        place(c, text_sprite("25%", "display", o["s_off"], GOLD), LX - 2, o["off"], alpha=A(9), dy=16 * (1 - A(9)) - out * 14)
        g = text_sprite("25%", "display", o["s_off"], GOLD)[0].width
        place(c, text_sprite("Off Jewelry", "display", o["s_off"], WHITE), LX - 2 + g + int(o["s_off"] * 0.23), o["off"],
              alpha=A(11), dy=16 * (1 - A(11)) - out * 14)
        pill(c, LX + o["pill_w"] / 2, o["pill"], o["pill_w"], o["pill_h"], prog(lf, 14, 10, ease_in_out) * (1 - out), A(19, 6),
             text_sprite("CODE  NEWYEAR25", "sans", o["s_pill"], GOLD_L, 6))
    # ---------------- BADGE (product run)
    b0 = IDX["chain_neck"]["f0"]; b1 = IDX["count3"]["f0"]
    if b0 <= f < b1:
        by, bs = L["badge"]
        lf = f - b0; al = prog(lf, 0, 6, ease_out_cubic) * (1 - prog(lf, (b1 - b0) - 4, 4))
        place(c, text_sprite("25% OFF JEWELRY   ·   CODE NEWYEAR25", "sans", bs, GOLD_L, 6), W / 2, by, "c", alpha=al * 0.95)
    # micro product captions (GT America, tracked)
    cy, cs = L["cap"]
    for k, txt in CAPS.items():
        s = IDX[k]; txt = s.get("cap", txt)
        if s["f0"] <= f < s["f0"] + s["nf"]:
            lf = f - s["f0"]; al = prog(lf, 2, 7, ease_out_cubic) * (1 - prog(lf, s["nf"] - 3, 3))
            cx = LX + (W / 2 if s.get("mode") == "split" and s.get("side") == "L" else 0)
            place(c, text_sprite(txt, "sans_reg", cs, WHITE, 8), cx, cy, alpha=al * 0.85, dy=8 * (1 - al))
    # ---------------- COUNTDOWN (one number per kick)
    ny, ns = L["count"]
    for k, num, col in (("count3", "3", WHITE), ("count2", "2", WHITE), ("count1", "1", GOLD)):
        s = IDX[k]
        if s["f0"] <= f < s["f0"] + s["nf"]:
            lf = f - s["f0"]
            nx = SLOT / 2 + SLOT * (len(s["panels"]) - 1) if s.get("mode") == "tri" else W / 2
            fullframe(c, WHITE, 0.45 * (1 - prog(lf, 0, 4, ease_out_cubic)))
            place(c, text_sprite(num, "display", ns, col), nx, ny, "c",
                  alpha=prog(lf, 0, 3, ease_out_cubic), scale=1.0 + 0.22 * (1 - prog(lf, 0, 9)),
                  blur=14 * (1 - prog(lf, 0, 6)))
    # ---------------- DROP + TAGLINE
    s = IDX["couple_night"]; t1 = IDX["couple_rose"]["f0"] + IDX["couple_rose"]["nf"]
    if s["f0"] <= f < t1:
        ty, tsz, gtop, sp = L["tag"]
        lf = f - s["f0"]
        fullframe(c, (255, 244, 225), 0.92 * (1 - prog(lf, 0, 9, ease_out_cubic)))
        out = prog(lf, (t1 - s["f0"]) - 6, 6, ease_in_out)
        gradient_bottom(c, gtop, 0.55 * (1 - out))
        words = [("Start", WHITE), ("the", WHITE), ("year", WHITE), ("in", WHITE), ("gold.", GOLD)]
        fnt = "display_it"; ff = font(fnt, tsz)
        line = " ".join(w for w, _ in words)
        x0 = (W - ff.getlength(line)) / 2          # true advances + kerning-free word spaces of the face
        pre = ""
        for i, (w, col) in enumerate(words):
            al = prog(lf, 10 + i * 3, 10, ease_out_cubic) * (1 - out)
            x = x0 + ff.getlength(pre) + ff.getbbox(w)[0] - tsz // 4 + (tsz // 4)
            place(c, text_sprite(w, fnt, tsz, col), x, ty, alpha=al, dy=18 * (1 - al))
            pre += w + " "
    # ---------------- END CARD
    s = IDX["end_city"]
    if f >= s["f0"]:
        E = L["end"]
        lf = f - s["f0"]
        fullframe(c, (0, 0, 0), 0.45 * prog(lf, 0, 10, ease_out_cubic) + 0.55 * prog(lf, b(4.9), b(1.0), ease_in_out))
        lg = logo_sprite(E["logo"][1]); al = prog(lf, 4, 14, ease_out_cubic)
        sc = 1.04 - 0.04 * prog(lf, 4, 30, ease_out_cubic)
        im = lg.resize((int(lg.width * sc), int(lg.height * sc)), Image.LANCZOS)
        bl = 16 * (1 - prog(lf, 4, 12))
        if bl > 0.3:
            pad = 50; big = Image.new("RGBA", (im.width + 2 * pad, im.height + 2 * pad)); big.paste(im, (pad, pad)); im = big.filter(ImageFilter.GaussianBlur(bl))
        a = (np.array(im.getchannel("A"), np.float32) * al).astype(np.uint8); im.putalpha(Image.fromarray(a))
        c.alpha_composite(im, (int(W / 2 - im.width / 2), int(E["logo"][0] - im.height / 2)))
        def A(st): return prog(lf, st, 10, ease_out_cubic)
        place(c, text_sprite("NEW YEAR SALE", "sans", E["s1"], GOLD, 12), W / 2, E["l1"], "c", alpha=A(14), dy=10 * (1 - A(14)))
        place(c, text_sprite("25% Off Jewelry", "display", E["s2"], WHITE), W / 2, E["l2"], "c", alpha=A(17), dy=14 * (1 - A(17)))
        pill(c, W / 2, E["pill"], E["pw"], E["ph"], prog(lf, 20, 10, ease_in_out), A(24), text_sprite("CODE  NEWYEAR25", "sans", E["sp"], GOLD_L, 6))
        place(c, text_sprite("DEC 27 — JAN 2", "sans_reg", E["s4"], GOLD_L, 9), W / 2, E["l4"], "c", alpha=A(26))
        place(c, text_sprite("SHOP NOW  ·  BAYAMJEWELRY.COM", "sans", E["s5"], WHITE, 7), W / 2, E["l5"], "c", alpha=A(30))
    return c

# ------------------------------------------------------------------ RUN
if args.frames:
    os.makedirs(f"{WORK}/stills", exist_ok=True)
    for fr in [int(x) for x in args.frames.split(",")]:
        draw_frame(fr).save(f"{WORK}/stills/ov_{fr:04d}.png")
    print("stills done"); sys.exit()

print(f"BPM {args.bpm} beat={BEAT:.2f}f total={TOTAL}f ({TOTAL/FPS:.2f}s)")
print("cuts (s):", " ".join(f"{s['n']}@{s['f0']/FPS:.2f}" for s in SHOTS))
json.dump([{k: v for k, v in s.items()} for s in SHOTS], open(f"{WORK}/edl.json", "w"), indent=1)

if not args.skip_shots:
    from concurrent.futures import ThreadPoolExecutor
    with ThreadPoolExecutor(4) as ex:
        shots = list(ex.map(lambda p: render_shot(*p), enumerate(SHOTS)))
else:
    shots = [f"{WORK}/shot_{i:02d}.mov" for i in range(len(SHOTS))]

with open(f"{WORK}/concat.txt", "w") as fh:
    for p in shots: fh.write(f"file '{p}'\n")

# overlay: pipe RGBA frames -> ProRes 4444
ov = f"{WORK}/overlay.mov"
proc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgba", "-s", f"{W}x{H}", "-r", str(FPS),
                         "-i", "-", "-c:v", "prores_ks", "-profile:v", "4444", "-pix_fmt", "yuva444p10le", ov], stdin=subprocess.PIPE)
for fr in range(TOTAL):
    proc.stdin.write(draw_frame(fr).tobytes())
proc.stdin.close(); proc.wait()

# composite: base -> halation -> type -> grain + vignette
fc = ("[0:v]setpts=PTS-STARTPTS,format=gbrp[base];"
      "[base]split[a][h];"
      "[h]lutrgb=r='if(gt(val,196),val,0)':g='if(gt(val,196),val,0)':b='if(gt(val,196),val,0)',"
      "gblur=sigma=28,colorchannelmixer=rr=1.0:gg=0.78:bb=0.48[hl];"
      "[a][hl]blend=all_mode=screen:all_opacity=0.32,format=yuv444p10le[g];"
      "[1:v]format=yuva444p10le[ov];"
      "[g][ov]overlay=0:0:format=auto,"
      "vignette=angle=0.52:mode=forward,"
      "noise=c0s=4:c0f=t,format=yuv420p[out]")
cmd = ["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", f"{WORK}/concat.txt", "-i", ov]
if args.audio:
    cmd += ["-ss", f"{args.audio_in:.3f}", "-i", args.audio]
cmd += ["-filter_complex", fc, "-map", "[out]"]
if args.audio:
    cmd += ["-map", "2:a", "-af", f"afade=t=in:d=0.04,afade=t=out:st={TOTAL/FPS-1.4:.2f}:d=1.4", "-c:a", "aac", "-b:a", "320k", "-shortest"]
cmd += ["-frames:v", str(TOTAL), "-r", str(FPS), "-c:v", "libx264", "-preset", "slow", "-crf", "17",
        "-profile:v", "high", "-movflags", "+faststart", args.out]
subprocess.run(cmd, check=True)
print("done", args.out)
