# Bayam — New Year Sale promo renderer

A Python + FFmpeg pipeline that renders a 20-second jewelry promo for **Bayam Jewelry** (New Year Sale, 2026) entirely from code: a beat-locked edit, colour grading, eased kinetic typography and an end card, exported as MP4 in 9:16, 16:9 and 1:1.

Demo output (9:16, compressed): [`demo/bayam_newyear_9x16.mp4`](demo/bayam_newyear_9x16.mp4)

## What it renders

- **Edit:** 17 shots cut from the brand's footage. Every cut length is set in beats, not seconds, so the edit locks to the music.
- **Grade:** three FFmpeg looks (`night`, `studio`, `box`) built from `eq`, `colorbalance` and `curves`, plus per-shot "colour plays", e.g. a shot that opens monochrome and blooms into gold.
- **Camera:** a slow push-in or pull-out on every shot (`zoom=(start, end)`), plus optional speed ramps.
- **Kinetic type:** a small type engine in Pillow with easing curves (`ease_out_expo`, `ease_out_cubic`, `ease_in_out`), mask reveals, tracking animation, blur-out, a 3-2-1 countdown, an animated promo-code pill and a logo end card.
- **Finish:** highlight halation, vignette and film grain, composited in FFmpeg.

## What drives the output

| Parameter | Effect |
|---|---|
| `SHOTS` list in `render.py` | source clip, in-point, length in beats, look, colour play, zoom, crop and speed for each shot |
| `--bpm` | tempo: one beat = `FPS * 60 / bpm` frames, and every cut and type animation is timed from it |
| `--fmt 9x16 / 16x9 / 1x1` | output size; each format has its own type layout (9:16 keeps text inside the Reels safe area) |
| `--audio` / `--audio-in` | music track and its start offset |
| `FONTS`, colour constants | brand typefaces and the gold / rose palette |

`beats.py`, `grid.py` and `beatmap.py` analyse the music track (onset envelope, tempo and phase search, per-bar energy) to find the BPM and the first beat. `shots.py` scene-detects all source footage and builds a labelled shot inventory to choose from.

## How it exports to video

1. Each shot is cut, graded and zoomed by FFmpeg into a ProRes 422 HQ clip.
2. The type layer is drawn frame by frame in Pillow and piped as raw RGBA frames into FFmpeg, which writes a ProRes 4444 file with alpha.
3. A final FFmpeg pass concatenates the shots, adds halation, overlays the type, applies vignette and grain, mixes the music with fades, and encodes **H.264 MP4** (`-crf 17`, `+faststart`).

```bash
pip install -r requirements.txt   # plus ffmpeg on PATH
python tools/beats.py music.wav                     # find tempo
python tools/render.py <asset_root> work out_9x16.mp4 --bpm 90 --fmt 9x16 --audio music.wav --audio-in 12.3
python tools/render.py <asset_root> work out_16x9.mp4 --fmt 16x9 --skip-shots ...   # reuse rendered shots
python tools/render.py <asset_root> work x.mp4 --frames 0,40,90                     # still checks only
```

## Notes

- The brand footage, logo and licensed fonts are not included in this repository.
- Built by Burak Yapıcı with AI coding assistance. I directed the edit, type design, grade and timing, and iterated on the code until the output was final.
