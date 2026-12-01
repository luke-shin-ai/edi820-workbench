# 「820」 demo video: assets and rebuild notes

## What is in this folder

| file | what it is |
|---|---|
| `820-demo-en.mp4` | the cut: **2:46.96** (166.96 s), 1920×1080, 30 fps, H.264 (~229 kb/s) + AAC 87 kb/s, **6.8 MB**, English narration, burned-in subtitles, no music. The first six seconds are the voxel resurrection opening; the 2:40.97 cut it was built on is in the git history |
| `820-demo-en.srt` | 42 subtitle cues, the three opening cards then the same words and timings as the burn |
| `820-thumb.png` | the 1280×720 custom thumbnail on YouTube |
| `build/README.md` | this file: what is real, how it was made, how to rebuild |
| `build/config.py` | the shot list: plate, narration, subtitle cues, accent colour, framing (zoom and focus) |
| `build/plates.py` | builds every 2560×1440 still from real inputs (see below) |
| `build/build.py` | `seg` / `assemble` / `check` stages (segment render, crossfade, audio mix, subtitle burn, ffprobe) |
| `build/intro.py` | the six second opening: `tts` / `render` / `join` / `subs` / `check` stages (three voxel plates, crossfades, burned captions, three spoken lines in the body's voice at `+6%`, the join to the 2:40.97 cut, the shifted subtitle track) |
| `build/intro-src/` | the three generated 1672×941 voxel stills the opening is cut from, with `README.md` recording the prompt and the check that they are original |
| `build/capture_guide.py` | Playwright capture of `docs/demo` at devicePixelRatio 2: the hero, the opened finding, the register after a waiver, the guide bar and the clean run |
| `build/capture_hd.py`, `capture_states.py` | earlier Playwright captures of the local screen (still used for older plates) |
| `build/dump-copybook.mjs` | calls the real copybook compiler and prints field offsets, layouts included (used by the copybook plate) |
| `build/outputs/*.txt` | captured stdout of the commands shown in the video (`verify`, `vitest`, `git ls-files .kiro`), the hook log (`hook-fire.txt`) and a live MCP client run (`mcp-call.txt`). They are captures from the machine that rendered the video, so the occasional absolute path in them is what the terminal printed, not a setting of the repository; punctuation was normalised to ASCII (dashes, arrows, ellipses) so the public repository carries none of the typography this project avoids, with the words and numbers unchanged |
| `shots-static/` | the l4 capture sidecar (`static-l4.json`) the register plate quotes |
| `build/capture-guide-report.json` | what the page said at capture time (money sentence, guide line, buttons, bytes lit, waiver counts, chain) |
| `build/copybook-fields.json` | the compiler output the plate draws its byte ranges from |
| `screenshots/` | the raw captures the plates are cropped from |

## Running the build again

Every script derives its paths from `build/paths.py` (repository root, node/bin directory, local
library sysroot), so a clone needs no editing. Set `EDI820_ROOT`, `EDI820_NODE_BIN` or
`EDI820_SYSROOT` to point somewhere else.

## What the video shows, and where each frame comes from

| # | shot | source |
|---|---|---|
| 0 | the resurrection opening (0:00 to 0:06) | `build/intro-src/frame1-dead-stone.png`, `frame2-spec-beam.png`, `frame3-awake.png`: generated voxel stills, held still, joined with 0.35 s crossfades; captions drawn in `intro.ass` |
| 1 | the question and the screen (0:06) | `demo-video/screenshots/guide-hero@2x.png`: `docs/demo` in Chromium at 1920×1080, devicePixelRatio 2, scenario S3 |
| 2 | the money sentence and the guide bar | the same capture, framed tighter |
| 3 | the amount is shown, not described | `guide-finding@2x.png`: after the guide's `Open the total finding` tap; bytes 24 to 36 of payment record 10 lit in column three |
| 4 | a person waives the finding, the verdict stays FAIL | `guide-bar-waived@2x.png` and `guide-l4-waived@2x.png`, with badge, counts and chain read from `shots-static/static-l4.json` |
| 5 | the spec as a document | `.kiro/specs/edi820-importer/requirements.md` R8.1 to R8.4 and `tasks.md` T7.1, read at build time |
| 6 | steering as a document | `.kiro/steering/tech.md` rules 3 to 7, with the money rule lit; the five files and their inclusion mode parsed from their own front matter |
| 7 | the hooks | `grep -E "PostFileSave|PostTaskExec" out/hook-log.txt | tail -6` and the stop hook's verify run, captured in `build/outputs/hook-fire.txt` |
| 8 | the bank copybook, with byte ranges and its two layouts | `samples/copybooks/820-redefines.cpy`; ranges and layouts printed by `dump-copybook.mjs` |
| 9 | the BAI2 delta with its parts | `docs/images/demo-s6.png`: credits 1,205,550.00 minus debits 25.00 |
| 10 | `820 verify` | real stdout, `build/outputs/verify.txt` |
| 11 | `npx vitest run` | real stdout, `build/outputs/tests.txt` (334 tests, 25 files; the plate highlights the summary line it reads) |
| 12 | end card | drawn, with the repository and Pages URLs |

Terminal shots are rendered from captured stdout rather than screen-recorded, and the plate keeps
the file path in the chip so a viewer can match the text to a file. Nothing on screen is a mockup
and no number was typed in by hand: the money sentence, the guide line, the button labels, the
lit bytes, the waiver counts and the chain all come from the capture report, and the document
plates read the repository files at build time.

## How it was built

```bash
cd demo-video/build
LD_LIBRARY_PATH=$EDI820_SYSROOT/usr/lib/x86_64-linux-gnu python3 capture_guide.py   # 2x captures of docs/demo
python3 dump-copybook.mjs > copybook-fields.json   # byte ranges from the real compiler
python3 plates.py                 # the plates, 1920x1080 design, drawn at 2x and resampled to 2560x1440
python3 make_tts.py               # edge-tts en-US-AndrewNeural at +6%, one mp3 per shot (retries on an empty response)
python3 build.py seg              # one fixed-frame segment per shot
python3 build.py assemble         # xfade, narration on a sample-accurate timeline, subtitle burn
python3 build.py check            # duration, size, streams, cue count
python3 intro.py tts              # the three opening lines, trimmed to the speech
python3 intro.py render           # plates, crossfades, captions, six seconds exactly
python3 intro.py join             # intro + 820-demo-en.mp4 -> 820-demo-en-v2.mp4
python3 intro.py subs             # the 42 cue track, the main cut's 39 moved by 6 s
python3 intro.py check            # 1920x1080, under 180 s, under 25 MB
```

(`LD_LIBRARY_PATH` is only needed in this build sandbox, where Chromium's ATK libraries were fetched
into a local sysroot with `fetch_libs.py`.)

Rebuild time is a few minutes; `build.py seg` stops itself before a 300 second tool timeout and
resumes on the next call. A shot whose narration changed must have its `tts/<id>.mp3` deleted first,
because `make_tts.py` keeps existing audio; a shot whose plate changed must have its `segs/<id>.mp4`
deleted, because `build.py seg` keeps existing segments.

## Verified

- duration 166.96 s (2:46.96), under the 180 s rule
- 1920×1080, 30 fps, yuv420p, H.264 + AAC, `+faststart`
- 6.8 MB, under YouTube's 25 MB upload limit
- 42 subtitle cues; every cue is inside its shot's narration window (built from the same timeline), and the three opening cues are the cards burned at 0:00 to 0:06
- no em dash, en dash, minus sign, middle dot, arrow, emoji or stock phrase in the narration or the cues (checked against `config.py`, `intro.py` and the rendered `.srt`)
- nothing moves inside a shot: the plate is cropped to the shot's framing and scaled once
- 0 page errors across the browser capture
- the numbers on screen match the files and the captured stdout: 1,284,550.00 declared, 1,284,450.00 summed, -100.00 delta, 4 findings, bytes 24 to 36 of payment record 10, 33 requirements, 334 tests in 25 files, 31 properties, fingerprint `7af64454...` on the FAIL case and `c459b81b...` on the verify shot
- published on YouTube on 2026-12-02 (https://youtu.be/1_-7Auug7-s) as public, with the custom thumbnail and the English SRT track; the first 2026-12-02 upload, which had a silent opening (https://youtu.be/qqspAG5b7rI), is private; the 2026-11-27 cut (https://youtu.be/65xfo3u-DaU) is unlisted, and the 2026-11-22 cut before it as well
- the opening carries speech in 0.40 to 1.95 s, 2.35 to 3.98 s and 4.55 to 5.26 s (ffmpeg volumedetect on 0 to 1.9, 2.3 to 4.0 and 4.5 to 5.3 s: mean -20.3, -22.5 and -21.0 dB), and 5.4 to 6.0 s is silence so the body's first line starts clean
- the opening's three stills are generated images, not photographs or third-party assets; `intro-src/README.md` records what was asked for and what was checked

## Not verified

- Watching it end to end with a human ear. The narration is synthesised and the timing is generated
  from the measured end of each line's speech, not from listening; the opening's audio was checked
  by level (it is present in all three windows), not by hearing the words.
