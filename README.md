# Pepsi navy - vertical short, rendered in GitHub Actions

Procedural 3D (Blender `bpy` + Cycles) film for your voice-over: bean-body stick-figure
characters re-skinned per role, outlined 3D sets, moving virtual camera, word-by-word captions.
Nothing to download or model by hand - everything is built from code in `src/`.

## Run it
1. Create a repo, upload everything in this zip, push.
2. **Actions -> Render film -> Run workflow.** Leave *preview* ticked the first time (about 40% size, a few minutes, same shots).
3. Open the run, download the **final-video** artifact (`final.mp4`).
4. Happy? Run again with *preview* unticked for the full 1080x1920 render.

Public repos get free minutes. Full quality is roughly 900 frames of CPU path-tracing split over
about 38 parallel jobs (20 at a time); a private repo may exceed its free minutes.

## Knobs
- `config.json`: fps, resolution, `samples` (72 default; 48 is faster, 128 cleaner), tail, fade.
- Workflow inputs: `chunk_size`, and `start_frame`/`end_frame` to render only a few frames.
- Local: `python src/render.py --list`, `--shot 5`, `--only 100,200 --scale 0.4 --samples 16`.
  Needs Python 3.13 and `pip install -r requirements.txt`.

## Layout
`assets/vo.mp3`, `assets/script.txt` - your audio and transcript.
`src/align.py` - word timings (Whisper in CI, energy fallback) -> `assets/timings.json`.
`src/shots.py` - the 11 shots (set, characters, camera keyed to spoken words).
`src/lib/` - rig, props, materials, outlines. `src/captions.py`, `assemble.sh` - final encode.

## Honest status
Written and tested here: audio alignment (fallback path), the character rig, outlines, props
and the first two shots (a few preview stills). Shots 3-11 (and Whisper alignment, the Actions
workflow and the final encode) were **not rendered or run** here, so expect some first-run bugs
(a prop in the wrong place, a camera framing off). Use preview mode plus `--shot N`, and fix in `src/shots.py`.
The look is stylised 3D toy-cartoon in the spirit of your references, not a pixel match.
The can uses a generic round emblem, not the Pepsi logo.
