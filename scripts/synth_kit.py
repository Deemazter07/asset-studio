"""Sound-effect and music synthesis for build scripts (numpy only).

  import sys; sys.path.insert(0, r"<skill folder>/scripts"); import synth_kit as sk

  # sound effects: layer an attack, a body and a tail; make takes that really differ
  for i, x in enumerate(sk.takes(lambda rng: sk.footstep("wood", rng=rng), 5, seed=1)):
      sk.save(f"source/step_wood_{i+1:02d}.wav", x)
  hit = sk.layer((sk.impact("metal", 0.4), 1.0), (sk.noise(0.2, "pink") * sk.decay(0.2, 0.03), 0.4, 0.01))
  sk.save("source/clang.wav", sk.reverb(hit, seconds=1.2, mix=0.2))

  # music: exact bar length, and everything still ringing at the end wraps round to the start
  song = sk.Song(bpm=96, bars=8, seed=3)
  chords = sk.voice_lead(["Am7", "Fmaj7", "C", "G"] * 2)
  song.play("keys", [(bar * 4, 4, c, 0.6) for bar, c in enumerate(chords)], gain=0.5, reverb=0.3)
  song.drums({"kick": "x.......x.x.....", "snare": "....x.......x..o", "hat": "x.x.x.x.x.x.x.xo"}, gain=0.8)
  sk.save("source/theme.wav", song.render())     # then: audio_tool.py finish ... --kind music --seamless

Signals are float arrays at 48 kHz: shape (n,) for mono, (n, 2) for stereo. Instruments:
pluck, keys, bell, pad, strings, bass, lead, chip. Drums: kick, snare, hat, openhat, clap, tom.
"""
import os, re, wave, zlib
import numpy as np

SR = 48000
TAU = 2 * np.pi

# ---------------------------------------------------------------- building blocks

def seconds(dur):
    return np.arange(max(int(dur * SR), 1)) / SR

def decay(dur, tau):
    """Exponential fall: tau is the time to drop to 37%. Physical sounds fade like this."""
    return np.exp(-seconds(dur) / tau)

def adsr(dur, attack=0.01, dec=0.1, sustain=0.7, release=0.1):
    """Envelope for a held note of `dur` seconds; the release rings on after it."""
    t = seconds(dur + release)
    held = np.minimum(t, dur)
    level = np.where(held < attack, held / max(attack, 1e-4),
                     sustain + (1 - sustain) * np.exp(-(held - attack) / max(dec / 3, 1e-4)))
    return level * np.where(t > dur, np.exp(-(t - dur) / max(release / 5, 1e-4)), 1.0)

def osc(freq, dur, shape="sine", duty=0.5, phase=0.0):
    """sine, triangle, saw or pulse. freq is one value or an array (one per sample) for slides.
    Saw and pulse are anti-aliased (polyBLEP), so high notes don't turn harsh."""
    n = len(seconds(dur))
    f = np.broadcast_to(np.asarray(freq, float), (n,))
    dt = f / SR
    p = (np.cumsum(dt) - dt + phase) % 1.0
    def blep(q):
        a, b = q < dt, q > 1 - dt
        u, v = q / dt, (q - 1) / dt
        return np.where(a, u + u - u * u - 1, 0) + np.where(b, v * v + v + v + 1, 0)
    if shape == "sine":
        return np.sin(TAU * p)
    if shape == "triangle":
        return 1 - 4 * np.abs(p - 0.5)
    if shape == "saw":
        return 2 * p - 1 - blep(p)
    if shape == "pulse":
        return np.where(p < duty, 1.0, -1.0) + blep(p) - blep((p - duty) % 1.0)
    raise ValueError(f"unknown shape {shape!r}")

def noise(dur, color="white", rng=None):
    """white (hiss), pink (wind, rain, debris) or brown (rumble), peak about 1."""
    rng = rng or np.random.default_rng()
    n = len(seconds(dur))
    spec = np.fft.rfft(rng.standard_normal(n))
    f = np.maximum(np.fft.rfftfreq(n, 1 / SR), 20)
    x = np.fft.irfft(spec * f ** {"white": 0.0, "pink": -0.5, "brown": -1.0}[color], n)
    return x / max(np.abs(x).max(), 1e-9)

def band(x, lo=None, hi=None, slope=4):
    """Keep lo..hi Hz (leave either out for a plain low-pass or high-pass)."""
    n = len(x)
    f = np.maximum(np.fft.rfftfreq(2 * n, 1 / SR), 1e-3)
    g = np.ones_like(f)
    if lo:
        g /= np.sqrt(1 + (lo / f) ** (2 * slope))
    if hi:
        g /= np.sqrt(1 + (f / hi) ** (2 * slope))
    return np.fft.irfft((np.fft.rfft(x, 2 * n, axis=0).T * g).T, 2 * n, axis=0)[:n]

def sweep(x, centre, width=1.0):
    """Moving band-pass. centre: array of Hz stretched over the sound; width in octaves."""
    size, hop = 2048, 512
    win = np.hanning(size + 1)[:-1]
    padded = np.pad(x, (size, size))
    out = np.zeros_like(padded)
    f = np.maximum(np.fft.rfftfreq(size, 1 / SR), 1.0)
    for s in range(0, len(padded) - size + 1, hop):
        at = np.clip((s - size / 2) / max(len(x) - 1, 1), 0, 1) * (len(centre) - 1)
        c = np.interp(at, np.arange(len(centre)), centre)
        g = np.exp(-0.5 * (np.log2(f / c) / (width / 2)) ** 2)
        out[s:s + size] += np.fft.irfft(np.fft.rfft(padded[s:s + size] * win) * g, size) * win
    return out[size:size + len(x)] / 1.5

def drive(x, amount=2.0):
    """Soft saturation: thicker and louder without hard clipping."""
    return np.tanh(x * amount) / np.tanh(amount)

def shift(x, semitones):
    """Play faster/higher (positive) or slower/lower (negative), like changing tape speed."""
    pos = np.arange(0, len(x) - 1, 2 ** (semitones / 12))
    return np.interp(pos, np.arange(len(x)), x)

def stereo(x, pan=0.0):
    """Mono to stereo at constant power. pan: -1 left, 0 centre, 1 right."""
    if x.ndim == 2:
        return x
    a = (pan + 1) * np.pi / 4
    return np.stack([x * np.cos(a), x * np.sin(a)], axis=1) * np.sqrt(2)

def _ease_out(x):
    """Fade the last few milliseconds: a layer cut off before it reaches silence clicks."""
    n = min(len(x) // 4, int(0.008 * SR))
    if n:
        x = np.array(x, float)
        x[-n:] = (x[-n:].T * np.linspace(1, 0, n)).T
    return x

def layer(*parts):
    """Mix (signal, gain[, start seconds[, pan]]) layers. Mono unless a layer is stereo or panned."""
    parts = [(p + (1.0, 0.0, 0.0)[len(p) - 1:]) for p in parts]
    wide = any(x.ndim == 2 or pan for x, _, _, pan in parts)
    n = max(int(start * SR) + len(x) for x, _, start, _ in parts)
    out = np.zeros((n, 2) if wide else n)
    for x, gain, start, pan in parts:
        s = int(start * SR)
        out[s:s + len(x)] += _ease_out(stereo(x, pan) if wide else x) * gain
    return out

def _room(secs, damp, seed):
    """Stereo reverb tail: early reflections, then dense noise whose highs fade first."""
    rng, n = np.random.default_rng(seed), int(secs * SR)
    t = np.arange(n) / SR
    tail = np.zeros((n, 2))
    for lo, hi, life in ((None, 500, 1.1), (500, 2500, 1.0), (2500, None, 1.0 - 0.75 * damp)):
        tail += band(rng.standard_normal((n, 2)), lo, hi) * np.exp(-6.9 * t / (secs * life))[:, None]
    tail *= np.minimum(t / 0.012, 1)[:, None]
    for _ in range(10):
        tail[int(rng.uniform(0.004, 0.045) * SR) % n, rng.integers(2)] += rng.uniform(3, 9) * rng.choice((-1, 1))
    return tail / np.sqrt((tail ** 2).sum(0)).max()

def _convolve(x, ir):
    n = len(x) + len(ir) - 1
    size = 1 << (n - 1).bit_length()
    return np.fft.irfft(np.fft.rfft(x, size, axis=0) * np.fft.rfft(ir, size, axis=0), size, axis=0)[:n]

def reverb(x, seconds=0.8, mix=0.2, damp=0.6, seed=0):
    """Add a room (stereo result). Match it to the place: 0.3 s small room, 0.8 s hall,
    2-4 s cave or cathedral. damp: 0 is bright stone, 1 is soft and dark."""
    dry = stereo(x)
    wet = _convolve(dry, _room(seconds, damp, seed))
    wet[:len(dry)] += dry * (1 - mix) / max(mix, 1e-6)
    return wet * mix

def takes(make, count, seed=0):
    """`count` versions of a sound. make(rng) must use rng for its variation, or they'd be identical."""
    return [make(np.random.default_rng([seed, i])) for i in range(count)]

def save(path, x, peak_db=-1.0):
    """48 kHz 24-bit WAV, scaled to the given peak (None keeps the level as it is)."""
    x = np.asarray(x, float)
    top = np.abs(x).max()
    if not np.isfinite(top) or top < 1e-6:
        raise ValueError(f"{path}: the sound is silent or broken")
    if peak_db is not None:
        x = x / top * 10 ** (peak_db / 20)
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    data = np.round(np.clip(x, -1, 1) * 8388607).astype("<i4").reshape(-1, 1).view(np.uint8).reshape(-1, 4)[:, :3]
    with wave.open(path, "wb") as w:
        w.setnchannels(x.shape[1] if x.ndim == 2 else 1); w.setsampwidth(3); w.setframerate(SR)
        w.writeframes(data.tobytes())

# ---------------------------------------------------------------- sound effects

# struck objects ring at fixed, uneven multiples of one pitch; how fast those fade says "wood" or
# "metal". (pitch in Hz at 1 m, frequency ratios, ring time in s, how much faster highs die, noisiness)
MATERIALS = {
    "wood":    (190, (1, 2.57, 4.12, 6.05, 8.31, 10.9), 0.11, 0.55, 0.55),
    "metal":   (430, (1, 1.51, 2.32, 2.93, 3.61, 4.87, 6.31, 8.2), 0.95, 0.25, 0.25),
    "glass":   (1500, (1, 1.58, 2.44, 3.39, 4.62, 6.1), 0.35, 0.35, 0.30),
    "stone":   (260, (1, 1.93, 3.12, 4.71, 6.63, 9.4), 0.045, 0.45, 0.90),
    "plastic": (400, (1, 2.08, 3.31, 4.93, 7.2), 0.050, 0.50, 0.45),
    "ceramic": (900, (1, 1.71, 2.65, 3.92, 5.4), 0.16, 0.40, 0.40),
}

def impact(material="wood", size=0.5, hardness=0.6, rng=None):
    """Something struck. size: metres across (smaller is higher and shorter). hardness: 0 a soft
    mallet, 1 a steel tip. Layers: contact click, ringing body, low thump for big objects."""
    rng = rng or np.random.default_rng()
    pitch, ratios, ring, fade, grit = MATERIALS[material]
    base = pitch / max(size, 0.02) ** 0.7 * rng.uniform(0.96, 1.04)
    ring = ring * max(size, 0.05) ** 0.35 * rng.uniform(0.85, 1.15)
    where = rng.uniform(0.15, 0.45)  # hitting a different spot excites different modes
    dur = ring * 6 + 0.05
    t, body = seconds(dur), 0.0
    for i, ratio in enumerate(ratios):
        f = base * ratio * rng.uniform(0.99, 1.01)
        if f < 18000:
            amp = abs(np.sin(np.pi * (i + 1) * where)) * np.exp(-f / (1200 + 14000 * hardness)) * rng.uniform(0.8, 1.2)
            body = body + amp * np.sin(TAU * f * t + rng.uniform(0, TAU)) * np.exp(-t * ratio ** fade / ring)
    body = body / max(np.abs(body).max(), 1e-9) * np.minimum(t / 0.0006, 1)
    top = 2500 + 11000 * hardness
    click = band(noise(0.03, rng=rng), 300, top) * decay(0.03, 0.0025 + 0.004 * (1 - hardness))
    crunch = band(noise(0.15, "pink", rng), base * 0.8, top * 0.7) * decay(0.15, 0.012 + ring * 0.12)
    thump = osc(45 + 70 * decay(0.25, 0.03), 0.25) * decay(0.25, 0.05) * np.minimum(seconds(0.25) / 0.002, 1)
    return layer((body, 0.9), (click, 0.35 + 0.5 * hardness), (crunch, grit), (thump, min(size, 1.2) * 0.7))

# (struck material, its gain, grit band in Hz, grit gain, loose grains)
SURFACES = {
    "wood":   ("wood", 1.0, (500, 4000), 0.10, 4),
    "stone":  ("stone", 1.0, (900, 7000), 0.22, 14),
    "metal":  ("metal", 0.55, (1500, 8000), 0.10, 4),
    "gravel": ("stone", 0.45, (900, 9000), 0.40, 90),
    "grass":  ("wood", 0.12, (1200, 7000), 0.55, 45),
    "snow":   ("wood", 0.08, (350, 3500), 0.80, 130),
}

def footstep(surface="stone", weight=1.0, rng=None):
    """Heel, then a softer toe a moment later, plus grit being pressed and scuffed."""
    rng = rng or np.random.default_rng()
    mat, gain, (lo, hi), grit, grains = SURFACES[surface]
    gap = rng.uniform(0.055, 0.095)
    def strike(level, size):
        x = band(impact(mat, size, 0.25, rng), None, 5500)
        thud = osc(60 + 55 * decay(0.16, 0.02), 0.16) * decay(0.16, 0.03)
        return layer((x, level * gain), (thud, level * weight * (0.15 + 0.4 * gain)))  # loose ground thuds less
    n = 0.22
    press = band(noise(n, "pink", rng), lo, hi) * np.interp(seconds(n), (0, 0.015, gap, gap + 0.02, n), (0, 1, .35, .8, 0))
    parts = [(strike(1.0, 0.42 * weight), 1.0), (strike(0.5, 0.3 * weight), 1.0, gap), (press, grit)]
    for _ in range(grains):
        g = 0.004 + rng.random() * 0.012
        parts.append((band(noise(g, rng=rng), lo, hi) * decay(g, g / 4), grit * rng.uniform(0.1, 0.7),
                      abs(rng.normal(gap * 0.7, 0.05))))
    return layer(*parts)

def whoosh(dur=0.45, low=350, high=3200, pan=0.0, rng=None):
    """Fast movement: a band of noise that rises and falls with speed. pan: how far it travels."""
    rng = rng or np.random.default_rng()
    u = np.linspace(0, 1, 64)
    top = rng.uniform(0.45, 0.6)  # when it passes
    shape = np.exp(-0.5 * ((u - top) / 0.2) ** 2)
    x = sweep(noise(dur, "pink", rng), low + (high - low) * shape * rng.uniform(0.85, 1.15), 1.6)
    t = seconds(dur) / dur
    x = x * np.interp(t, u, shape ** 1.3) * np.sin(np.pi * t) ** 0.3
    if not pan:
        return x
    a = (np.clip((t - top) * 2 * pan, -1, 1) + 1) * np.pi / 4
    return np.stack([x * np.cos(a), x * np.sin(a)], axis=1)

def click(pitch=1400, rng=None):
    """UI press: a tiny tick and a short falling tone. Lower the pitch for 'back' or 'off'."""
    rng = rng or np.random.default_rng()
    d = 0.09
    tone = osc(pitch * (0.8 + 0.2 * decay(d, 0.012)), d) * decay(d, 0.016) * np.minimum(seconds(d) / 0.0008, 1)
    tick = band(noise(0.008, rng=rng), 2500, 9000) * decay(0.008, 0.0015)
    return layer((tone, 0.8), (tick, 0.5))

def chime(notes=("E6", "B6"), step=0.07, ring=0.45, rng=None):
    """Pickup or success: quick rising bell notes with a little sparkle. Falling notes read as failure."""
    rng = rng or np.random.default_rng()
    parts = [(INSTRUMENTS["bell"](hz(n), ring, 0.8, rng), 0.8, i * step) for i, n in enumerate(notes)]
    d = ring * 0.8
    parts.append((band(noise(d, rng=rng), 7000, 14000) * decay(d, 0.07), 0.07, step * (len(notes) - 1)))
    return layer(*parts)

def explosion(size=1.0, rng=None):
    """Crack, falling sub, rolling body that darkens, then debris."""
    rng = rng or np.random.default_rng()
    dur = 1.6 + 1.2 * size
    u = np.linspace(0, 1, 64)
    crack = band(noise(0.09, rng=rng), 900, 14000) * decay(0.09, 0.014)
    sub = osc(28 + 75 * decay(dur, 0.16), dur) * decay(dur, 0.32 * size + 0.08) * np.minimum(seconds(dur) / 0.004, 1)
    body = sweep(noise(dur, "brown", rng) + 0.5 * noise(dur, "pink", rng), 2600 * np.exp(-5 * u) + 130, 2.6)
    body = body / max(np.abs(body).max(), 1e-9) * decay(dur, 0.42 * size + 0.1)
    parts = [(crack, 0.9), (sub, 1.0), (body, 1.2)]
    for _ in range(int(16 * size)):
        bit = impact(str(rng.choice(["stone", "wood"])), rng.uniform(0.04, 0.15), 0.5, rng)
        at = 0.25 + rng.exponential(0.45)
        parts.append((bit, 0.13 * np.exp(-at), at, rng.uniform(-0.7, 0.7)))
    return drive(layer(*parts), 1.6)

# ---------------------------------------------------------------- music

STEPS = {"C": 0, "D": 2, "E": 4, "F": 5, "G": 7, "A": 9, "B": 11}
CHORDS = {"": (0, 4, 7), "m": (0, 3, 7), "7": (0, 4, 7, 10), "maj7": (0, 4, 7, 11), "m7": (0, 3, 7, 10),
          "sus2": (0, 2, 7), "sus4": (0, 5, 7), "dim": (0, 3, 6), "aug": (0, 4, 8), "add9": (0, 4, 7, 14),
          "m9": (0, 3, 7, 10, 14), "maj9": (0, 4, 7, 11, 14), "m7b5": (0, 3, 6, 10), "6": (0, 4, 7, 9)}

def midi(note):
    """'C#4' -> 61 (middle C is C4 = 60). MIDI numbers pass straight through."""
    if not isinstance(note, str):
        return note
    m = re.fullmatch(r"([A-G])([#b]?)(-?\d)", note)
    if not m:
        raise ValueError(f"bad note {note!r}: write it like 'C#4' or 'Bb3'")
    return STEPS[m[1]] + {"#": 1, "b": -1, "": 0}[m[2]] + 12 * (int(m[3]) + 1)

def hz(note):
    return 440.0 * 2 ** ((midi(note) - 69) / 12)

def chord(name, octave=4):
    """'Am7', 'F#maj7', 'Bbsus4' ... -> MIDI numbers, root first."""
    m = re.fullmatch(r"([A-G][#b]?)(.*)", name)
    if not m or m[2] not in CHORDS:
        raise ValueError(f"unknown chord {name!r}; qualities: {sorted(CHORDS)}")
    root = midi(m[1] + str(octave))
    return [root + i for i in CHORDS[m[2]]]

def voice_lead(names, octave=4):
    """Chords rearranged so each voice moves as little as possible. Jumping block chords are the
    clearest sign of an amateur progression."""
    out = []
    for name in names:
        notes, options = sorted(chord(name, octave)), []
        for _ in range(len(notes) * 2 + 1):
            options += [[n + s for n in notes] for s in (-12, 0)]
            notes = notes[1:] + [notes[0] + 12]
        centre = 12 * (octave + 1) + 5
        goal = out[-1] if out else [centre]
        def cost(v):
            return (sum(min(abs(a - b) for b in goal) for a in v) + sum(min(abs(a - b) for a in v) for b in goal)
                    + 0.35 * abs(np.mean(v) - centre))  # don't wander off over a long progression
        out.append(min(options, key=cost))
    return out

def _pluck(f, dur, vel, rng):
    """Karplus-Strong string: a burst of noise in a loop that loses its highs each pass."""
    n, period = int((dur + 0.6) * SR), max(int(SR / f), 2)
    buf = band(rng.uniform(-1, 1, period * 4), None, 1500 + 7500 * vel)[period:2 * period]
    out, loss = np.empty(n + period), 0.5 * 0.5 ** (1 / (f * (0.35 + 110 / f)))
    for s in range(0, n + period, period):
        out[s:s + period] = buf[:len(out[s:s + period])]
        buf = loss * (buf + np.roll(buf, 1))
    x = out[:n]
    # the buffer length is a whole number of samples, so fine-tune the pitch by resampling
    x = np.interp(np.arange(n) * (f * (period + 0.5) / SR), np.arange(n), x, right=0.0)
    return x * adsr(dur, 0.001, 1.0, 1.0, 0.6)[:n]

def _keys(f, dur, vel, rng):
    env = adsr(dur, 0.003, 1.6, 0.25, 0.25)
    d = len(env) / SR
    mod = osc(f, d) * (0.4 + 1.1 * vel) * decay(d, 0.5) + osc(f * 14, d) * 0.12 * vel * decay(d, 0.05)
    return np.sin(TAU * f * seconds(d) + mod) * env

def _bell(f, dur, vel, rng):
    d = dur + 0.8
    mod = osc(f * 3.5, d) * (1.2 + 1.5 * vel) * decay(d, 0.18)
    return (np.sin(TAU * f * seconds(d) + mod) + 0.25 * osc(f * 2.01, d)) * decay(d, 0.15 + 0.5 * dur) * 0.8

def _ensemble(f, dur, env, bright, voices, spread, rng):
    d = len(env) / SR
    drift = 1 + 0.0025 * osc(rng.uniform(4.6, 5.4), d, phase=rng.random()) * np.minimum(seconds(d) / 0.6, 1)
    x = sum(osc(f * drift * 2 ** (c / 1200), d, "saw", phase=rng.random()) for c in np.linspace(-spread, spread, voices))
    return band(x / voices, f * 0.6, bright) * env * 1.4

def _pad(f, dur, vel, rng):
    return _ensemble(f, dur, adsr(dur, min(0.5, dur * 0.4), 1, 0.9, 0.9), 900 + 1500 * vel, 5, 14, rng)

def _strings(f, dur, vel, rng):
    return _ensemble(f, dur, adsr(dur, min(0.14, dur * 0.4), 0.4, 0.85, 0.3), 2200 + 3500 * vel, 4, 8, rng)

def _bass(f, dur, vel, rng):
    env = adsr(dur, 0.004, 0.25, 0.7, 0.06)
    d = len(env) / SR
    bright = osc(f, d, "saw")
    x = band(bright, None, 350 + 300 * vel) + band(bright, 350, 2200) * 0.5 * decay(d, 0.09)
    return drive(x * 0.7 + osc(f, d) * 0.7, 1.4) * env

def _lead(f, dur, vel, rng):
    env = adsr(dur, 0.012, 0.2, 0.8, 0.12)
    d = len(env) / SR
    vib = 1 + 0.005 * osc(5.3, d) * np.clip((seconds(d) - 0.22) / 0.3, 0, 1)
    x = osc(f * vib, d, "pulse", 0.38) * 0.5 + osc(f * vib * 1.003, d, "saw") * 0.5
    return band(x, None, 2200 + 3800 * vel) * env * 0.8

def _chip(f, dur, vel, rng):
    env = adsr(dur * 0.92, 0.002, 0.12, 0.6, 0.02)
    return osc(f, len(env) / SR, "pulse", 0.25) * env * 0.6

INSTRUMENTS = dict(pluck=_pluck, keys=_keys, bell=_bell, pad=_pad, strings=_strings, bass=_bass,
                   lead=_lead, chip=_chip)

def drum(kind, vel, rng):
    v = rng.uniform(0.97, 1.03)
    if kind == "kick":
        x = osc((46 + 120 * decay(0.4, 0.022)) * v, 0.4) * decay(0.4, 0.13)
        return drive(layer((x, 1.0), (band(noise(0.012, rng=rng), 1500, 7000) * decay(0.012, 0.003), 0.3)), 1.5)
    if kind == "snare":
        tone = (osc(185 * v, 0.2) + 0.6 * osc(331 * v, 0.2)) * decay(0.2, 0.045)
        return layer((tone, 0.5), (band(noise(0.28, rng=rng), 1200, 11000) * decay(0.28, 0.065), 0.8))
    if kind in ("hat", "openhat"):
        d, tau = (0.09, 0.018) if kind == "hat" else (0.5, 0.14)
        ring = sum(osc(h * v, d, "pulse") for h in (3170, 4210, 5430, 6790)) / 4
        return band(ring * 0.5 + noise(d, rng=rng), 6500 + 900 * vel) * decay(d, tau) * 0.7
    if kind == "clap":
        burst = band(noise(0.25, rng=rng), 900, 6500)
        return layer(*[(burst[:int(0.012 * SR)] * decay(0.012, 0.004), 0.7, i * 0.011) for i in range(3)],
                     (burst * decay(0.25, 0.06), 0.8, 0.033))
    if kind == "tom":
        return osc((95 + 60 * decay(0.4, 0.05)) * v, 0.4) * decay(0.4, 0.14)
    raise ValueError(f"unknown drum {kind!r}")

class Song:
    """A piece exactly `bars` long. Add parts with play() and drums(), then render()."""

    def __init__(self, bpm=100, bars=8, beats=4, swing=0.0, humanize=0.5, room=1.4, seed=0):
        """swing: 0 straight to about 0.3 heavy (delays off-beat 16ths). humanize: 0 robotic,
        0.5 natural, 1 loose. room: reverb length in seconds, shared by every part."""
        self.beat, self.beats, self.bars = 60 / bpm, beats, bars
        self.n = round(bars * beats * self.beat * SR)
        self.swing, self.humanize, self.room, self.seed = swing, humanize, room, seed
        self.parts = {}

    def _add(self, name, beat, make, gain, pan, vel, send, rng):
        if not 0 <= beat < self.bars * self.beats:
            raise ValueError(f"{name}: beat {beat} is outside the song (0 to {self.bars * self.beats})")
        dry = self.parts.setdefault(name, [np.zeros((self.n, 2)), send])[0]
        if round(beat * 4) % 2 and abs(beat * 4 - round(beat * 4)) < 1e-6:
            beat += self.swing / 4
        at = beat * self.beat + rng.normal(0, 0.005) * self.humanize
        vel = float(np.clip(vel * (1 + rng.normal(0, 0.08) * self.humanize), 0.05, 1))
        x = _ease_out(stereo(make(vel), pan)) * gain * vel ** 1.4
        # anything past the end wraps to the start, so the loop is seamless at full length
        np.add.at(dry, (np.arange(len(x)) + int(round(at * SR))) % self.n, x)

    def play(self, instrument, notes, gain=0.6, pan=0.0, reverb=0.2, name=None):
        """notes: [(start beat, length in beats, 'C4' / MIDI number / list of them, velocity 0-1), ...]"""
        voice, name = INSTRUMENTS[instrument], name or instrument
        rng = np.random.default_rng([self.seed, zlib.crc32(name.encode())])
        for start, length, pitch, vel in notes:
            group = pitch if isinstance(pitch, (list, tuple)) else [pitch]
            for p in group:
                self._add(name, start, lambda v, p=p: voice(hz(p), length * self.beat, v, rng),
                          gain / len(group) ** 0.5, pan, vel, reverb, rng)
        return self

    def drums(self, pattern, gain=0.8, bars=None, reverb=0.08, name="drums"):
        """pattern: {'kick': 'x...x...', ...}, one string per bar of any even grid. X accent,
        x normal, o ghost, anything else rests. bars: which bars to fill (default all)."""
        level = {"X": 1.0, "x": 0.8, "o": 0.32}
        pans = {"hat": 0.25, "openhat": 0.25, "tom": -0.3, "clap": 0.1}
        rng = np.random.default_rng([self.seed, zlib.crc32(name.encode())])
        for bar in range(self.bars) if bars is None else bars:
            for kind, steps in pattern.items():
                for i, c in enumerate(steps):
                    if c in level:
                        self._add(name, (bar + i / len(steps)) * self.beats, lambda v, k=kind: drum(k, v, rng),
                                  gain, pans.get(kind, 0.0), level[c], reverb, rng)
        return self

    def _wet(self, name):
        dry, send = self.parts[name]
        if not send:
            return dry
        # circular convolution: the reverb tail wraps too
        ir = _room(self.room, 0.6, self.seed)
        folded = np.zeros((self.n, 2))
        np.add.at(folded, np.arange(len(ir)) % self.n, ir)
        spec = np.fft.rfft(dry, axis=0) * np.fft.rfft(folded, axis=0)
        return dry + np.fft.irfft(spec, self.n, axis=0) * send * 1.5

    def stems(self):
        """{part name: stereo audio}, all the same length: for music that changes with gameplay."""
        return {name: self._wet(name) for name in self.parts}

    def render(self):
        """The full mix: rumble removed and gently saturated. Exact length, loops seamlessly."""
        if not self.parts:
            raise ValueError("the song is empty: add parts with play() or drums()")
        mix = sum(self.stems().values())
        f = np.fft.rfftfreq(self.n, 1 / SR)
        cut = 1 / np.sqrt(1 + (28 / np.maximum(f, 1e-3)) ** 8)
        mix = np.fft.irfft(np.fft.rfft(mix, axis=0) * cut[:, None], self.n, axis=0)
        return drive(mix / max(np.abs(mix).max(), 1e-9), 1.3)
