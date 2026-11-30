#!/usr/bin/env python3
"""Finish and QA game/media audio with ffmpeg.

  audio_tool.py finish IN OUT_BASE --kind sfx|music|ambience [--mono] [--lufs -16]
                [--seamless | --loop [--xfade 0.5] [--bpm 120 [--beats 4]]] [--formats wav,ogg,mp3,m4a]
  audio_tool.py qa FILE
  audio_tool.py picture FILE OUT.png      waveform over spectrogram (0-16 kHz, low notes at the bottom)

finish: trims silence (sfx) and sets the level. sfx: peak -1 dBFS. music/ambience: one fixed
gain to reach --lufs, with a true-peak limiter at -1 dBTP, so the mix balance never shifts.
Writes a 48 kHz 24-bit WAV master plus the requested delivery formats.
  --seamless  IN already loops perfectly (e.g. from synth_kit): keep its exact length
  --loop      make a loop by crossfading the end into the start. This shortens the file, so
              pass --bpm for anything with a beat: exactly whole bars are removed and the loop
              stays in time (IN must be a whole number of bars long; --beats is beats per bar)
qa: prints JSON with duration, channels, sample rate, integrated LUFS, true peak, silence at
the start and end, and two loop checks: click ratio (about 1 or less is clean) and level jump
in dB (normal when the loop starts on a drum hit, suspicious for pads and ambience).
"""
import argparse, array, json, math, os, re, shutil, subprocess, sys, tempfile

def run(cmd):
    p = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if p.returncode != 0:
        sys.exit(f"ffmpeg failed: {' '.join(cmd)}\n{p.stderr[-2000:]}")
    return p.stderr

def probe(path):
    out = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "a:0", "-show_entries",
        "stream=channels,sample_rate:format=duration", "-of", "json", path],
        capture_output=True, text=True, check=True).stdout
    j = json.loads(out); s = j["streams"][0]
    return float(j["format"]["duration"]), int(s["channels"]), int(s["sample_rate"])

def loudness(path):
    err = run(["ffmpeg", "-hide_banner", "-nostats", "-i", path, "-af",
               "loudnorm=print_format=json", "-f", "null", "-"])
    return json.loads(err[err.rindex("{"):err.rindex("}") + 1])

def peak_db(path):
    err = run(["ffmpeg", "-hide_banner", "-nostats", "-i", path, "-af", "volumedetect", "-f", "null", "-"])
    m = re.search(r"max_volume: (-?[\d.]+) dB", err)
    if not m:
        sys.exit(f"{path} is silent")
    return float(m.group(1))

def silences(path, dur, thresh="-50dB", min_d=0.02):
    err = run(["ffmpeg", "-hide_banner", "-nostats", "-i", path, "-af",
               f"silencedetect=n={thresh}:d={min_d}", "-f", "null", "-"])
    starts = [float(x) for x in re.findall(r"silence_start: (-?[\d.]+)", err)]
    ends = [float(x) for x in re.findall(r"silence_end: ([\d.]+)", err)]
    lead = ends[0] if starts and starts[0] <= 0.001 and ends else 0.0
    trail = dur - starts[-1] if starts and (len(ends) < len(starts) or ends[-1] >= dur - 0.01) else 0.0
    return round(lead, 3), round(max(trail, 0.0), 3)

def samples(path, *seek):
    """Mono samples of a quarter second from the start of `path`, or from wherever `seek` says."""
    raw = subprocess.run(["ffmpeg", "-v", "error", *seek, "-i", path, "-t", "0.25", "-ac", "1", "-f", "f32le", "-"],
                         capture_output=True, check=True).stdout
    a = array.array("f"); a.frombytes(raw[:len(raw) // 4 * 4])
    return a

def seam(path):
    """(level jump in dB, click ratio) where the end of the file meets its start. The ratio
    compares the step across the seam with the largest step next to it: well over 1 is a click."""
    head, tail = samples(path), samples(path, "-sseof", "-0.25")
    if len(head) < 2 or len(tail) < 2:
        return 0.0, 0.0
    def rms(a):
        return 20 * math.log10(max((sum(x * x for x in a) / len(a)) ** 0.5, 1e-6))
    jump = abs(rms(head[:480]) - rms(tail[-480:]))
    step = max(abs(a[i + 1] - a[i]) for a in (head, tail) for i in range(len(a) - 1))
    return round(jump, 1), round(abs(head[0] - tail[-1]) / max(step, 1e-4), 2)

def crossfade_loop(src, dst, xfade, bar):
    d, _, _ = probe(src)
    x = min(xfade, d / 4)
    if bar:
        x = max(1, round(xfade / bar)) * bar  # whole bars, or the downbeat would drift on every repeat
        if x > d / 2:
            sys.exit(f"too short to loop: a {x:.2f} s crossfade needs more than {2 * x:.2f} s of audio")
    # new start = head fading in + tail fading out; the file then ends where the
    # old tail began, so playback wraps from the body's end into the tail's start.
    fc = (f"[0]afade=t=in:d={x}[h];[1]afade=t=out:d={x}[t];"
          f"[h][t]amix=inputs=2:normalize=0[m];[m][2]concat=n=2:v=0:a=1[o]")
    run(["ffmpeg", "-y", "-hide_banner", "-t", str(x), "-i", src,
         "-ss", str(d - x), "-i", src, "-ss", str(x), "-t", str(d - 2 * x), "-i", src,
         "-filter_complex", fc, "-map", "[o]", "-c:a", "pcm_s24le", dst])

def set_loudness(src, dst, lufs, loops):
    """One gain for the whole file plus a true-peak limiter. (loudnorm quietly switches to a
    dynamic mode that rides the volume whenever peaks get in the way.)"""
    gain, cut, again = lufs - float(loudness(src)["input_i"]), "", []
    if loops:  # filter three copies and keep the middle one, so the seam is processed like any other point
        n = round(probe(src)[0] * 48000)
        cut, again = f",atrim=start_sample={n}:end_sample={2 * n},asetpts=N/SR/TB", ["-stream_loop", "2"]
    for _ in range(3):  # limiting costs a little loudness, so measure and correct
        run(["ffmpeg", "-y", "-hide_banner", *again, "-i", src, "-af",
             f"volume={gain:.3f}dB,aresample=192000,alimiter=limit=0.87:attack=2:release=60:level=disabled:latency=1,"
             f"aresample=48000{cut}", "-c:a", "pcm_s24le", dst])
        miss = lufs - float(loudness(dst)["input_i"])
        if abs(miss) < 0.2:
            break
        gain += miss

def finish(a):
    _, ch, _ = probe(a.inp)
    os.makedirs(os.path.dirname(os.path.abspath(a.out_base)), exist_ok=True)
    tmp = tempfile.mkdtemp()
    stage, looped, norm = (os.path.join(tmp, n + ".wav") for n in ("stage", "looped", "norm"))
    filt = []
    if a.kind == "sfx" and not (a.loop or a.seamless):
        trim = "silenceremove=start_periods=1:start_threshold=-50dB:start_silence=0.005"
        # trim both ends, then 5 ms fades so the cut points don't click
        filt += [trim, "areverse", trim, "afade=t=in:d=0.005", "areverse", "afade=t=in:d=0.001"]
    if a.mono and ch >= 2:
        filt.append("pan=mono|c0=0.5*c0+0.5*c1")
    run(["ffmpeg", "-y", "-hide_banner", "-i", a.inp, *(["-af", ",".join(filt)] if filt else []),
         "-ar", "48000", "-c:a", "pcm_s24le", stage])
    if a.loop:
        crossfade_loop(stage, looped, a.xfade, a.bpm and a.beats * 60 / a.bpm)
        stage = looped
    if a.kind == "sfx":
        run(["ffmpeg", "-y", "-hide_banner", "-i", stage, "-af", f"volume={-1.0 - peak_db(stage):.2f}dB",
             "-c:a", "pcm_s24le", norm])
    else:
        set_loudness(stage, norm, a.lufs, a.loop or a.seamless)

    master = a.out_base + ".wav"
    shutil.move(norm, master)  # temp dir may be on another drive than the project
    codecs = {"ogg": ["-c:a", "libvorbis", "-q:a", "6"], "mp3": ["-c:a", "libmp3lame", "-q:a", "2"],
              "m4a": ["-c:a", "aac", "-b:a", "192k"], "opus": ["-c:a", "libopus", "-b:a", "128k"]}
    outs = [master]
    for f in [f for f in a.formats.split(",") if f and f != "wav"]:
        dst = f"{a.out_base}.{f}"
        run(["ffmpeg", "-y", "-hide_banner", "-i", master, *codecs[f], dst]); outs.append(dst)
    shutil.rmtree(tmp, ignore_errors=True)
    report = {"outputs": outs, "qa": qa_dict(master)}
    if (a.loop or a.seamless) and {"mp3", "m4a"} & set(a.formats.split(",")):
        report["warning"] = "MP3 and M4A add silence at the ends, so they gap when looped: loop the WAV or OGG"
    print(json.dumps(report, indent=2))

def qa_dict(path):
    dur, ch, sr = probe(path)
    m = loudness(path)
    lead, trail = silences(path, dur)
    jump, click = seam(path)
    return {"file": path, "duration_s": round(dur, 3), "channels": ch, "sample_rate": sr,
            "integrated_lufs": float(m["input_i"]), "true_peak_dbtp": float(m["input_tp"]),
            "leading_silence_s": lead, "trailing_silence_s": trail,
            "loop_seam_jump_db": jump, "loop_click_ratio": click,
            "note": "LUFS is unreliable for clips under ~3 s; judge short SFX by peak. "
                    "The two loop checks only matter for files meant to loop."}

def picture(a):
    run(["ffmpeg", "-y", "-hide_banner", "-i", a.file, "-filter_complex",
         "[0:a]asplit[a][b];[a]showwavespic=s=1200x220:colors=0x66ccff,format=rgb24[w];"
         "[b]showspectrumpic=s=1200x480:legend=0:mode=combined:color=magma:scale=log:stop=16000,format=rgb24[s];"
         "[w][s]vstack", "-frames:v", "1", a.out])
    print(a.out)

if __name__ == "__main__":
    ap = argparse.ArgumentParser(); sub = ap.add_subparsers(dest="cmd", required=True)
    f = sub.add_parser("finish"); f.add_argument("inp"); f.add_argument("out_base")
    f.add_argument("--kind", choices=["sfx", "music", "ambience"], required=True)
    f.add_argument("--mono", action="store_true"); f.add_argument("--lufs", type=float, default=-16.0)
    mode = f.add_mutually_exclusive_group()
    mode.add_argument("--loop", action="store_true"); mode.add_argument("--seamless", action="store_true")
    f.add_argument("--xfade", type=float, default=0.5); f.add_argument("--bpm", type=float)
    f.add_argument("--beats", type=int, default=4)
    f.add_argument("--formats", default="wav,ogg")
    q = sub.add_parser("qa"); q.add_argument("file")
    p = sub.add_parser("picture"); p.add_argument("file"); p.add_argument("out")
    a = ap.parse_args()
    if a.cmd == "qa":
        print(json.dumps(qa_dict(a.file), indent=2))
    else:
        {"finish": finish, "picture": picture}[a.cmd](a)
