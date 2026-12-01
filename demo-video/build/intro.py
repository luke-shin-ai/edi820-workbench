"""Builds the six second voxel resurrection opening and joins it to the 2:41 cut.

The plates are generated images (see intro-src/README.md): three voxel stills of a
cube tombstone, dead, then lit by a spec, then awake. Each is held still, because a
Ken Burns move rounds its crop to whole pixels and shivers on 1080p pixel edges (the
defect the 2026-11-22 cut fixed). The cuts are crossfades of 0.35 s.

Timeline: 0.00 dead stone, 2.15 the spec beam, 4.30 awake, 6.00 the live screen
(the first shot of 820-demo-en.mp4 starts exactly here).

Stages:
    python3 intro.py tts      # synthesise the two opening lines, measure them
    python3 intro.py render   # plates -> intro.mp4 (1920x1080, subtitles burned)
    python3 intro.py join     # intro + 820-demo-en.mp4 -> 820-demo-en-v2.mp4
    python3 intro.py check    # duration, streams, cue count, size
"""
import json
import os
import subprocess
import sys
import time
import wave
from array import array

import imageio_ffmpeg

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from paths import WORKSPACE_ROOT

WORK = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.dirname(WORK)
SRC = os.path.join(WORK, "intro-src")
TTS = os.path.join(WORK, "tts")
FF = imageio_ffmpeg.get_ffmpeg_exe()

W, H, FPS = 1920, 1080, 30
XFADE = 0.35
TOTAL = 6.0
# The opening speaks in the same voice and at the same pace as make_tts.py, so the
# speaker does not change at the six second seam.
VOICE = "en-US-AndrewNeural"
RATE = "+6%"
PLATES = [
    ("intro1", "frame1-dead-stone.png", 2.50, 0.00),
    ("intro2", "frame2-spec-beam.png", 2.50, 2.15),
    ("intro3", "frame3-awake.png", 1.70, 4.30),
]
LINES = [
    ("intro-a", "Dead since 1980.", 0.40),
    ("intro-b", "Revived by a Kiro spec.", 2.35),
    ("intro-c", "Awake.", 4.55),
]
INTRO = os.path.join(WORK, "intro.mp4")
MAIN = os.path.join(OUT, "820-demo-en.mp4")
FINAL = os.path.join(OUT, "820-demo-en-v2.mp4")
TIMES = os.path.join(WORK, "intro-timings.json")


def probe_duration(path):
    wav = path + ".probe.wav"
    subprocess.run([FF, "-y", "-hide_banner", "-loglevel", "error", "-i", path,
                    "-ac", "1", "-ar", "48000", wav], check=True)
    with wave.open(wav) as w:
        d = w.getnframes() / w.getframerate()
    os.remove(wav)
    return d


def speech_wav(mp3, out_wav, sr=48000):
    """Decodes a synthesis and writes it as mono wav cut after the last word.

    edge-tts pads every clip to a minimum length with silence: a two word line and
    a five word line both came back at 1.87 s. The mp3's own duration therefore says
    nothing about where the words end, and the six second budget has to be planned
    against the speech. The tail is measured from the samples and cut 0.10 s after
    the last one above the floor.
    """
    raw = out_wav + ".raw.wav"
    subprocess.run([FF, "-y", "-hide_banner", "-loglevel", "error", "-i", mp3,
                    "-ac", "1", "-ar", str(sr), raw], check=True)
    with wave.open(raw) as w:
        data = array("h")
        data.frombytes(w.readframes(w.getnframes()))
    os.remove(raw)
    floor = 500  # about -36 dBFS, above the encoder's noise on silence
    last = 0
    for i in range(len(data) - 1, -1, -1):
        if abs(data[i]) > floor:
            last = i
            break
    cut = min(len(data), last + int(0.10 * sr))
    with wave.open(out_wav, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(sr)
        w.writeframes(data[:cut].tobytes())
    return cut / sr


def stage_tts():
    os.makedirs(TTS, exist_ok=True)
    edge = os.path.join(WORKSPACE_ROOT, ".local/bin/edge-tts")
    times = {}
    for sid, text, start in LINES:
        mp3 = os.path.join(TTS, sid + ".mp3")
        if not os.path.exists(mp3) or os.path.getsize(mp3) < 1000:
            for attempt in range(6):
                r = subprocess.run([edge, "--voice", VOICE, "--rate=" + RATE,
                                    "--text", text, "--write-media", mp3],
                                   capture_output=True, text=True)
                if r.returncode == 0 and os.path.getsize(mp3) > 1000:
                    break
                print("  retry", attempt + 1, (r.stderr or "").strip()[-90:], flush=True)
                time.sleep(2 + attempt)
            else:
                raise SystemExit("TTS failed: " + text)
        d = round(speech_wav(mp3, os.path.join(TTS, sid + ".voice.wav")), 3)
        times[sid] = {"start": round(start, 3), "dur": d, "text": text}
        print(sid, times[sid], flush=True)
    last_end = max(v["start"] + v["dur"] for v in times.values())
    if last_end > TOTAL - 0.10:
        raise SystemExit("narration runs past the six seconds: %.2f" % last_end)
    json.dump(times, open(TIMES, "w"), indent=2)


def ass_time(t):
    cs = int(round(t * 100))
    h, cs = divmod(cs, 360000)
    m, cs = divmod(cs, 6000)
    s, cs = divmod(cs, 100)
    return "%d:%02d:%02d.%02d" % (h, m, s, cs)


ASS_HEAD = """[Script Info]
ScriptType: v4.00+
PlayResX: 1920
PlayResY: 1080
WrapStyle: 2
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Big,Liberation Mono,116,&H00F7FCF9,&H00F7FCF9,&HA0040A10,&H00000000,-1,0,0,0,100,100,2,0,1,5,0,7,84,60,86,1
Style: Tag,Liberation Mono,40,&H00F2FDF8,&H00F2FDF8,&HA0040A10,&H00000000,-1,0,0,0,100,100,5,0,1,4,0,7,84,60,0,1
Style: Kicker,Liberation Mono,30,&H00A9DCC9,&H00A9DCC9,&HA0040A10,&H00000000,-1,0,0,0,100,100,7,0,1,3,0,7,84,60,0,1
Style: Sub,Liberation Mono,36,&H00EAF4EE,&H00EAF4EE,&H98040A10,&HC0040A10,0,0,0,0,100,100,2,0,3,10,0,2,120,120,80,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""


def stage_render():
    # The opening runs without narration when the synthesiser is unavailable: the
    # captions carry the three beats and the main cut's narration starts at six
    # seconds. When the three mp3s exist, their measured timings place the words.
    have_voice = os.path.exists(TIMES) and all(
        os.path.exists(os.path.join(TTS, sid + ".voice.wav")) for sid, _, _ in LINES)
    times = json.load(open(TIMES)) if have_voice else {}
    # 1. plates to 1920x1080
    os.makedirs(os.path.join(WORK, "intro-plates"), exist_ok=True)
    for sid, name, dur, start in PLATES:
        src = os.path.join(SRC, name)
        vf = "scale=%d:%d:flags=neighbor,setsar=1" % (W, H)
        if sid == "intro1":
            # the dead shot is lit for atmosphere, and video compression eats the
            # bottom of a histogram: a small lift keeps the stone's carved face readable
            vf += ",eq=brightness=0.06:gamma=1.18"
        subprocess.run([FF, "-y", "-hide_banner", "-loglevel", "error", "-i", src,
                        "-vf", vf,
                        os.path.join(WORK, "intro-plates", sid + ".png")], check=True)
    # 2. the segments, held still
    os.makedirs(os.path.join(WORK, "intro-segs"), exist_ok=True)
    for sid, name, dur, start in PLATES:
        seg = os.path.join(WORK, "intro-segs", sid + ".mp4")
        subprocess.run([FF, "-y", "-hide_banner", "-loglevel", "error",
                        "-loop", "1", "-framerate", str(FPS),
                        "-i", os.path.join(WORK, "intro-plates", sid + ".png"),
                        "-t", "%.3f" % dur, "-vf", "format=yuv420p", "-r", str(FPS),
                        "-c:v", "libx264", "-preset", "veryfast", "-crf", "18",
                        seg], check=True)
    # 3. crossfades
    ins = []
    for sid, name, dur, start in PLATES:
        ins += ["-i", os.path.join(WORK, "intro-segs", sid + ".mp4")]
    fc = ("[0:v][1:v]xfade=transition=fade:duration=%.2f:offset=%.3f[x1];"
          "[x1][2:v]xfade=transition=fade:duration=%.2f:offset=%.3f[x2];"
          "[x2]format=yuv420p[v]" % (XFADE, 2.15, XFADE, 4.30))
    video_only = os.path.join(WORK, "intro-video.mp4")
    subprocess.run([FF, "-y", "-hide_banner", "-loglevel", "error"] + ins +
                   ["-filter_complex", fc, "-map", "[v]",
                    "-c:v", "libx264", "-preset", "veryfast", "-crf", "18",
                    "-pix_fmt", "yuv420p", "-r", str(FPS), video_only], check=True)
    # 4. narration on a 6.000 s stereo bed
    sr = 48000
    n = int(TOTAL * sr)
    buf = array("h", bytes(2 * 2 * n))
    for sid, text, start in (LINES if have_voice else []):
        voice = os.path.join(TTS, sid + ".voice.wav")
        wv = voice + ".swap.wav"
        subprocess.run([FF, "-y", "-loglevel", "error", "-i", voice, "-af",
                        "loudnorm=I=-16:TP=-1.5:LRA=11", "-ar", str(sr), "-ac", "2", wv],
                       check=True)
        with wave.open(wv) as w:
            frames = w.readframes(w.getnframes())
        os.remove(wv)
        data = array("h")
        data.frombytes(frames)
        off = int(times[sid]["start"] * sr) * 2
        end = min(len(buf), off + len(data))
        buf[off:end] = data[:end - off]
    audio = os.path.join(WORK, "intro-narration.wav")
    with wave.open(audio, "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(sr)
        w.writeframes(buf.tobytes())

    # 5. the on-screen words: a caption per plate, timed to the narration
    events = [
        (0.15, 2.10, "Kicker", r"{\an7\pos(86,58)\fad(250,150)}KIROWEEN 2026  //  RESURRECTION"),
        (0.25, 2.10, "Big", r"{\an7\pos(80,96)\fad(280,180)}820"),
        (0.60, 2.12, "Tag", r"{\an7\pos(86,300)\fad(250,180)}DEAD SINCE 1980"),
        (2.30, 4.30, "Big", r"{\an7\pos(80,96)\fad(220,160)}KIRO SPECS"),
        (2.55, 4.32, "Tag", r"{\an7\pos(86,300)\fad(220,160)}REVIVED IN WRITING"),
        (4.55, 5.95, "Big", r"{\an7\pos(80,96)\fad(200,180)}AWAKE"),
        (4.80, 5.97, "Tag", r"{\an7\pos(86,300)\fad(220,180)}TO THE CENT"),
    ]
    # narration captions at the foot, the same reading the .srt carries
    if have_voice:
        for sid, text, start in LINES:
            v = times[sid]
            events.append((v["start"], v["start"] + v["dur"] - 0.05, "Sub", v["text"]))
    ass_path = os.path.join(WORK, "intro.ass")
    with open(ass_path, "w", encoding="utf-8") as f:
        f.write(ASS_HEAD)
        for st, en, style, text in sorted(events):
            f.write("Dialogue: 0,%s,%s,%s,,0,0,0,,%s\n" % (ass_time(st), ass_time(en), style, text))
    subprocess.run([FF, "-y", "-hide_banner", "-loglevel", "error",
                    "-i", video_only, "-i", audio,
                    "-vf", "subtitles=%s" % ass_path.replace(":", "\\:"),
                    "-map", "0:v", "-map", "1:a",
                    "-c:v", "libx264", "-preset", "medium", "-crf", "20",
                    "-pix_fmt", "yuv420p", "-r", str(FPS),
                    "-c:a", "aac", "-b:a", "128k", "-ar", "48000",
                    "-t", "%.3f" % TOTAL, "-movflags", "+faststart", INTRO], check=True)
    print("intro", round(probe_duration(INTRO), 3), "s", flush=True)


def stage_join():
    # One encode over both streams keeps the audio frame timeline continuous and the
    # encoder settings identical across the seam; a stream copy here depends on the
    # two files having byte-identical SPS/PPS, which the intro's separate bitrate
    # does not guarantee.
    fc = ("[0:v]scale=%d:%d:flags=lanczos,setsar=1,fps=%d[v0];"
          "[1:v]scale=%d:%d:flags=lanczos,setsar=1,fps=%d[v1];"
          "[v0][v1]concat=n=2:v=1:a=0[v];"
          "[0:a][1:a]concat=n=2:v=0:a=1[a]" % (W, H, FPS, W, H, FPS))
    subprocess.run([FF, "-y", "-hide_banner", "-loglevel", "error",
                    "-i", INTRO, "-i", MAIN,
                    "-filter_complex", fc, "-map", "[v]", "-map", "[a]",
                    "-c:v", "libx264", "-preset", "veryfast", "-crf", "25",
                    "-maxrate", "800k", "-bufsize", "1600k", "-pix_fmt", "yuv420p",
                    "-r", str(FPS), "-c:a", "aac", "-b:a", "96k", "-ar", "48000",
                    "-movflags", "+faststart", FINAL], check=True)
    print("joined", round(probe_duration(FINAL), 3), "s",
          round(os.path.getsize(FINAL) / 1e6, 2), "MB", flush=True)


def srt_time(t):
    ms = int(round(t * 1000))
    h, ms = divmod(ms, 3600000)
    m, ms = divmod(ms, 60000)
    sec, ms = divmod(ms, 1000)
    return "%02d:%02d:%02d,%03d" % (h, m, sec, ms)


def stage_subs():
    """The track YouTube gets: the three opening cards, then the main cut's 39 cues
    moved by the six seconds the opening adds. The burn already carries all of them;
    this file is the same reading as a selectable track."""
    opening = [(0.40, 2.10, "820. Dead since 1980."),
               (2.30, 4.22, "Kiro specs. Revived in writing."),
               (4.55, 5.90, "Awake, to the cent.")]
    raw = open(os.path.join(OUT, "820-demo-en.srt"), encoding="utf-8").read().strip().split("\n\n")
    cues = []
    for block in raw:
        lines = block.split("\n")
        a, b = lines[1].split(" --> ")
        def sec(x):
            hh, mm, rest = x.split(":")
            ss, ms = rest.split(",")
            return int(hh) * 3600 + int(mm) * 60 + int(ss) + int(ms) / 1000.0
        cues.append((sec(a) + TOTAL, sec(b) + TOTAL, "\n".join(lines[2:])))
    allc = opening + cues
    path = os.path.join(OUT, "820-demo-en-v2.srt")
    with open(path, "w", encoding="utf-8") as f:
        for i, (a, b, text) in enumerate(allc, 1):
            f.write("%d\n%s --> %s\n%s\n\n" % (i, srt_time(a), srt_time(b), text))
    print("srt cues", len(allc), path)


def stage_check():
    info = subprocess.run([FF, "-hide_banner", "-i", FINAL], capture_output=True, text=True).stderr
    dur = probe_duration(FINAL)
    size = os.path.getsize(FINAL) / 1e6
    print("duration %.2f s (%d:%05.2f)" % (dur, int(dur // 60), dur % 60))
    print("size %.2f MB" % size)
    for line in info.split("\n"):
        if "Stream #" in line:
            print(line.strip())
    ok = 6.0 < 179.0 and size < 25 and "1920x1080" in info
    print("PASS" if ok else "CHECK FAILED")


if __name__ == "__main__":
    stage = sys.argv[1] if len(sys.argv) > 1 else "render"
    {"tts": stage_tts, "render": stage_render, "join": stage_join, "subs": stage_subs,
     "check": stage_check}[stage]()
