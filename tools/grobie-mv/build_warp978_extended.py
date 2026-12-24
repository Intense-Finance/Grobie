#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
# build_warp978_extended.py - WARP978 Extended Director's Cut (4:12, 120 BPM, 126 bars, Verse 3 "Fun, Fun, Fun", zero silence).
# Derived from build_warp978_audio.py (the 3:44 release build, left untouched). Writes *-extended* files only.
# (c) INTENSE FINANCE, LLC / SLOPCORE TV. Code: MIT. Stack: FluidSynth (LGPL-2.1) + FluidR3_GM.sf2 (MIT),
# Kokoro-82M (Apache-2.0) via kokoro-onnx (MIT), Praat/parselmouth (GPL-3), Pedalboard (GPL-3), numpy/scipy (BSD),
# mido (MIT), pyloudnorm (MIT), ffmpeg (LGPL/GPL). No reference recordings, no sampled music, no non-commercial models.
# Run with the grobie-voice venv:  <voice>/venv/bin/python build_warp978_audio.py [--out-dir DIR] [--rebuild-vox]
import os, sys, json, math, argparse, subprocess, tempfile, gc, hashlib, copy
import numpy as np, soundfile as sf, mido, parselmouth, pyloudnorm
from parselmouth.praat import call
from scipy import signal
from pedalboard import (Pedalboard, HighpassFilter, LowpassFilter, PeakFilter, LowShelfFilter, HighShelfFilter,
                        Distortion, Compressor, Reverb, Limiter, Chorus, PitchShift, Gain)

ap = argparse.ArgumentParser(description="Build the WARP978 Extended Director's Cut audio + beat grid.")
ap.add_argument("--out-dir", default=os.environ.get("WARP978_OUT", "./warp978-out"))
ap.add_argument("--voice-dir", default=os.environ.get("GROBIE_VOICE_DIR", os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "grobie-voice")))
ap.add_argument("--sf2", default="/usr/share/sounds/sf2/FluidR3_GM.sf2")
ap.add_argument("--rebuild-vox", action="store_true", help="re-synthesise every vocal (otherwise cached)")
ap.add_argument("--lufs", type=float, default=-14.0)
ap.add_argument("--tp", type=float, default=-1.25)
A = ap.parse_args()
sys.path.insert(0, A.voice_dir)
import grobie_voice as gv

SR = 48000; BPM = 120; BEAT = 0.5; BAR = 2.0; NBARS = 126; DUR = 252.0; N = int(round(DUR * SR))
OUT = A.out_dir; WORK = os.path.join(OUT, "work-extended"); VOX = os.path.join(WORK, "vox"); MID = os.path.join(WORK, "midi")
for d in (OUT, WORK, VOX, MID): os.makedirs(d, exist_ok=True)
import shutil as _sh, glob as _gl  # seed the vocal cache with the unchanged 3:44 takes (copies; originals untouched)
for _f in _gl.glob(os.path.join(OUT, "work", "vox", "*")):
    if not os.path.exists(os.path.join(VOX, os.path.basename(_f))): _sh.copy2(_f, VOX)
RNG = np.random.default_rng(978); SHIP_WIN = (0.0, 0.0)
def bt(bar, beat=1.0): return (bar - 1) * BAR + (beat - 1) * BEAT
def hz(m): return 440.0 * 2 ** ((m - 69) / 12)
def db(x): return 10 ** (x / 20)

# ------------------------------------------------------------------ song map
SECTIONS = [("cold-open", "Cold Open", 1, 4), ("intro", "Intro", 5, 12), ("verse-1", "Verse 1", 13, 28),
            ("pre-chorus", "Pre-Chorus", 29, 32), ("chorus-1", "Chorus 1", 33, 48), ("verse-2", "Verse 2 (shadow flashback)", 49, 64),
            ("chorus-2", "Chorus 2", 65, 80), ("verse-3", "Verse 3 (Fun, Fun, Fun - pirate comedy jig)", 81, 94),
            ("bridge", "Bridge (half-time heartbeat)", 95, 102),
            ("final-chorus", "Final Chorus (key up +2)", 103, 120), ("outro", "Outro (spoken, warm pad to the end)", 121, 126)]
def section(bar):
    for k, _, a, b in SECTIONS:
        if a <= bar <= b: return k
PROG = [None] * (NBARS + 1); SHIFT = [0] * (NBARS + 1)
VCYC = ["Dm", "C", "Bb", "A"]
CHORUS = ["Dm", "F", "C", "Dm", "Dm", "F", "C", "Dm", "Bb", "F", "C", "Dm", "Bb", "C", "A", "A"]
for b in range(5, 13): PROG[b] = VCYC[(b - 5) % 4]
for b in range(13, 29): PROG[b] = VCYC[(b - 13) % 4]
for i, b in enumerate(range(29, 33)): PROG[b] = ["Bb", "C", "A", "A"][i]
for i, b in enumerate(range(33, 49)): PROG[b] = CHORUS[i]
for i, b in enumerate(range(49, 57)): PROG[b] = ["Dm", "Dm", "Bb", "A"][i % 4]
for b in range(57, 65): PROG[b] = VCYC[(b - 57) % 4]
for i, b in enumerate(range(65, 81)): PROG[b] = CHORUS[i]
V3 = ["Dm", "F", "C", "A", "Dm", "F", "C", "A", "Dm", "F", "C", "A", "Bb", "A"]
for i, b in enumerate(range(81, 95)): PROG[b] = V3[i]
for b in range(95, 99): PROG[b] = "Dm"
for i, b in enumerate(range(99, 103)): PROG[b] = ["Bb", "C", "B7", "B7"][i]
for i, b in enumerate(range(103, 119)): PROG[b] = CHORUS[i]; SHIFT[b] = 2
PROG[120] = "Dm"; SHIFT[120] = 2
for b in range(121, 127): PROG[b] = "Dm"; SHIFT[b] = 2
PC = {"C": 0, "C#": 1, "D": 2, "Eb": 3, "E": 4, "F": 5, "F#": 6, "G": 7, "Ab": 8, "A": 9, "Bb": 10, "B": 11}
NAMES = ["C", "C#", "D", "Eb", "E", "F", "F#", "G", "Ab", "A", "Bb", "B"]
def chord(bar):
    n = PROG[bar]
    if n is None: return None, None
    q = "m" if n.endswith("m") else ("7" if n.endswith("7") else "")
    r = (PC[n[:-1] if q else n] + SHIFT[bar]) % 12
    iv = [0, 3, 7] if q == "m" else ([0, 4, 7, 10] if q == "7" else [0, 4, 7])
    return r, [(r + i) % 12 for i in iv]
def chord_name(bar):
    r, _ = chord(bar)
    if r is None: return None
    n = PROG[bar]; return NAMES[r] + ("m" if n.endswith("m") else ("7" if n.endswith("7") else ""))
def voicing(pcs, lo, hi): return [m for m in range(lo, hi + 1) if m % 12 in pcs]
def root_in(r, lo): return lo + ((r - lo) % 12)

# ------------------------------------------------------------------ vocal cue list (lyrics from warp978-song-v2.md)
V_A = [50, 50, 52, 53, 52, 50, 48, 50, 48]; V_B = [53, 53, 50, 50, 46, 46, 45, 45, 45]
V_C = [57, 57, 55, 53, 52, 53, 52, 50, 48]; V_D = [53, 52, 50, 50, 46, 45, 49, 45]
HOOK = [50, 57, 57, 55, 57]; HOOK_POS = [0, 1, 2, 2.5, 3]
CH_LINES = [("WARP nine-seven-eight!", HOOK, HOOK_POS, 1.95), ("Hoist the gold and set the course,", [57, 55, 53, 52, 50, 52, 50], None, 3.5),
            ("WARP nine-seven-eight!", HOOK, HOOK_POS, 1.95), ("Every link checked at the source.", [57, 57, 55, 53, 52, 53, 52, 50], None, 3.5),
            ("We fly when the word comes down,", [53, 53, 55, 57, 58, 57, 53], None, 3.5), ("We fly with the yin-yang crowned,", [52, 52, 53, 55, 57, 55, 50], None, 3.5),
            ("WARP nine-seven-eight,", [58, 57, 57, 55, 55], HOOK_POS, 3.5), ("Checked, cleared, gone!", [57, 55, 57], [0, 2, 4], 3.5)]
CUES = []
def cue(id, t, kind, text, **k): CUES.append(dict(id=id, t=t, kind=kind, text=text, **k))
cue("co1", 0.0, "spoken", "All stations, hold.", lead=0.25)
cue("co2", 4.0, "spoken", "No jump without the word.")
cue("g_hold1", 16.0, "gang", "Hold!")
cue("sig_intro", 17.5, "spoken", "I am Groby. The anchor holds, and so do I.", maxlen=5.7, signature=True)
V1 = [("Stars stand still on the bridge tonight,", V_A), ("Crew in the glass and the panels white,", V_B),
      ("The Bard's got the story, the crew holds the floor,", V_C), ("And I've got an anchor and a hand on the door.", V_D),
      ("I could punch it now, I could light up the sky,", V_A), ("But I paid for that lesson, and I'll tell you why:", V_B),
      ("A jump with no word is a jump gone wrong,", V_C)]
for i, (tx, m) in enumerate(V1): cue("v1_%d" % (i + 1), 24.0 + 4 * i, "sung", tx, mel=m, key="Dm")
cue("v1_8", 52.0, "sung", "So we hold, we hold, we hold it long.", mel=[46, 46, 50, 46, 50, 46, 50, 49, 45], pos=[0, 0.5, 1, 2.5, 3, 4.5, 5, 5.5, 6], hold=3.6, key="Dm")
cue("g_hold2", 53.0, "gang", "Hold!"); cue("g_hold3", 54.0, "gang", "Hold!")
cue("pc_1", 56.0, "sung", "Then a green light blinks at the head of the room,", mel=[46, 48, 50, 50, 52, 53, 55, 52, 53, 55], key="Dm", harm=True)
cue("pc_2", 60.0, "sung", "One word from the chair and the engines bloom...", mel=[52, 53, 55, 57, 57, 57, 55, 57, 57, 57], key="Dm", harm=True, hold=3.3)
def chorus_cues(pref, t0, shift, key):
    for i, (tx, m, pos, hold) in enumerate(CH_LINES):
        cue("%s_%d" % (pref, i + 1), t0 + 4 * i, "sung", tx, mel=[x + shift for x in m], pos=pos, hold=hold, key=key, harm=True,
            maxspan=(1.5 if pos else 2.75))
chorus_cues("c1", 64.0, 0, "Dm"); cue("g_arr1", 66.0, "gang", "ARRR"); cue("g_rum1", 74.0, "gang", "Moar rum!")
V2 = [("Last time I jumped I was moving too fast,", V_A), ("Shipped out a picture from a page in the past,", V_B),
      ("The whole sky saw it, the wrong face shown,", V_A), ("So I carved it on the wall where the wrongs are known.", V_D),
      ("Now I open every link, I read every line,", V_C), ("I check every card till the face is mine,", V_B),
      ("Fast is a gift when the facts are true,", V_C), ("So I check, then I fly, and I fly for the crew.", V_D)]
for i, (tx, m) in enumerate(V2): cue("v2_%d" % (i + 1), 96.0 + 4 * i, "sung", tx, mel=m, key="Dm", harm=(i >= 4))
chorus_cues("c2", 128.0, 0, "Dm"); cue("g_arr2", 130.0, "gang", "ARRR"); cue("g_rum2", 138.0, "gang", "Moar rum!")
# v2 PACE FIX: Verse 3 was crammed (one 9-10 syllable half-line per 2 s bar, ~3.7 words/s vs ~2.2-2.4 in Verses 1-2).
# Now one full line per 4 s (two bars), same as Verses 1-2, sung at natural speed; 7 lines fit bars 81-94.
V3L = [
    ("v3_1", 160.0, "Fun, fun, fun on the open sea!", [57, 57, 57, 55, 53, 52, 53, 50], True, 2.9),
    ("v3_2", 164.0, "Three bots, one ship, running wild and free!", [53, 53, 57, 57, 55, 53, 55, 57, 53], False, 2.85),
    ("v3_3", 168.0, "Pour the gold cup high, let the whole deck roar!", [55, 55, 57, 57, 55, 52, 52, 55, 57, 52], False, 2.85),
    ("v3_4", 172.0, "Proprietor's gun-shy, hands off the red switch,", [50, 52, 53, 53, 55, 57, 57, 55, 53, 50], False, 3.5),
    ("v3_5", 176.0, "Check the checksum twice, never rush the pitch!", [53, 53, 55, 57, 57, 55, 53, 52, 50], False, 3.5),
    ("v3_6", 180.0, "Fun, fun, fun, yeah we hold the line!", [55, 55, 55, 57, 55, 52, 52], True, 2.85),
    ("v3_7", 184.0, "Fun, fun, fun till the word comes down!", [57, 57, 57, 55, 52, 49, 52, 45], True, 3.6)]
for (cid, t0, tx, m, hm, hd) in V3L:
    cue(cid, t0, "sung", tx, mel=m, key="Dm", harm=hm, maxspan=2.6, hold=hd, speed=1.0)
# v2 clarity fix: gang "MOAR RUM!" sung as "More rum!" (same sound), tighter stack, sharper R, less reverb, 3.2 kHz presence
RUMFX = dict(vnames=("bm_daniel",), semi_scale=0.0, dist=1, wet=0.03, room=0.15, presence=4.5, spread=0.003, gspeed=0.9, hpf=150, lpf=11000)
# one clean lead shouter (bm_daniel) in the 0.9 s gap between sung lines, so the R of "rum" is not smeared by a stack
for _id, _t in (("g_rum_v3a", 167.0), ("g_rum_v3b", 183.0)):
    cue(_id, _t, "gang", "Moar rum!", tts="More rum!", **RUMFX)
cue("g_arr_v3", 171.0, "gang", "ARRR")
cue("sig_br1", 188.2, "spoken", "I am Groby.", maxlen=2.1, signature=True)
cue("sig_br2", 190.8, "spoken", "The anchor holds,", maxlen=2.2, signature=True)
cue("sig_br3", 193.5, "spoken", "and so do I.", maxlen=2.1, signature=True)
cue("br_1", 196.0, "sung", "Chains hold steady when the storm comes through,", mel=[46, 46, 48, 50, 50, 48, 46, 48, 50], key="Dm")
cue("br_2", 200.0, "sung", "Rank on my collar, but the yes comes from you.", mel=[47, 47, 51, 54, 51, 47, 45, 51, 47], key=None)
for i, (tx, m, pos, hold) in enumerate(CH_LINES[:7]):
    cue("fc_%d" % (i + 1), 204.0 + 4 * i, "sung", tx, mel=[x + 2 for x in m], pos=pos, hold=hold, key="Em", harm=True, maxspan=(1.5 if pos else 2.75))
cue("fc_8", 232.0, "sung", "Checked, cleared...", mel=[59, 57], pos=[0, 2], hold=3.3, key="Em", harm=True)
cue("g_arr3", 206.0, "gang", "ARRR"); cue("g_rum3", 214.0, "gang", "Moar rum!")
cue("gone_lead", 238.0, "spoken", "Gone!", key="Em", lead=-0.07, maxlen=1.6, nochords=True)
cue("g_gone", 238.0, "gang", "Gone!")
cue("out1", 240.0, "spoken", "Jump complete. Course is true.", key="Em", maxlen=3.7)
cue("out2", 244.0, "spoken", "Report filed, Proprietor.", key="Em", maxlen=3.7)
cue("out3", 248.0, "spoken", "Awaiting your next word.", key="Em", maxlen=2.6)

# ------------------------------------------------------------------ vocal engines
P = json.load(open(os.path.join(A.voice_dir, "presets.json")))
def onset(x, sr, rel_db=-30):
    e = np.abs(x if x.ndim == 1 else x.max(axis=1 if x.shape[0] > 2 else 0))
    idx = np.where(e > e.max() * db(rel_db))[0]; return idx[0] / sr if len(idx) else 0.0
def lengthen(x, sr, factor):
    if abs(factor - 1) < 1e-3: return x
    s = parselmouth.Sound(x.astype(np.float64), sampling_frequency=sr)
    return call(s, "Lengthen (overlap-add)", 60, 400, factor).values[0].astype(np.float32)
def to48(x, sr):  # x (n,) or (n,2) -> (2,n) float32 at 48k
    x = np.asarray(x, np.float32)
    if x.ndim == 1: x = np.stack([x, x], 1)
    if sr == 24000: y = signal.resample_poly(x, 2, 1, axis=0)
    elif sr == 44100: y = signal.resample_poly(x, 160, 147, axis=0)
    else: y = x
    return y.T.astype(np.float32)

def spoken(c):
    p = copy.deepcopy(P["grobie-signature"])
    raw, sr = gv.kokoro(c["text"], p)
    fx = dict(p["fx"]);
    if c.get("key"): fx["autotune"] = c["key"]
    if c.get("nochords"): fx["chords"] = False
    y = gv.process(raw, sr, p, text=c["text"])
    with tempfile.TemporaryDirectory() as td:
        y2, sr2 = gv.apply_fx(y, sr, fx, out_wav=os.path.join(td, "o.wav"))
    st = to48(y2, sr2)
    ml = c.get("maxlen")
    on = onset(st[0], SR)
    idx = np.where(np.abs(st[0]) > np.abs(st[0]).max() * db(-45))[0]; end = idx[-1] / SR
    if ml and end - on > ml:
        f = ml / (end - on) * 0.98
        st = np.stack([lengthen(st[0], SR, f), lengthen(st[1], SR, f)])
    return st, []

def sung(c):
    p = copy.deepcopy(P["death-deep-dry"])
    if c.get("speed"): p["speed"] = c["speed"]
    raw, sr = gv.kokoro(c["text"], p)
    raw = np.concatenate([np.zeros(int(0.08 * sr), np.float32), raw, np.zeros(int(0.15 * sr), np.float32)])
    snd = parselmouth.Sound(raw.astype(np.float64), sampling_frequency=sr)
    inten = snd.to_intensity(minimum_pitch=100, time_step=0.005); iv = inten.values[0]; it = np.array(inten.xs())
    pitch = snd.to_pitch(time_step=0.005, pitch_floor=60, pitch_ceiling=300)
    pk, _ = signal.find_peaks(iv, prominence=2.5, distance=int(0.11 / 0.005))
    pk = [i for i in pk if iv[i] > iv.max() - 22 and not math.isnan(pitch.get_value_at_time(it[i]))]
    if len(pk) < 1: pk = [int(np.argmax(iv))]
    P_ = it[pk]; n = len(P_)
    act = np.where(iv > iv.max() - 30)[0]; e_src = it[act[-1]]; s_src = it[act[0]]
    mel = c["mel"]; notes = [mel[i] if len(mel) == n else mel[int(round(i * (len(mel) - 1) / max(1, n - 1)))] for i in range(n)]
    pos = c.get("pos")
    if pos and len(pos) == n: r = [x * BEAT for x in pos]
    else:
        S = max(1e-3, P_[-1] - P_[0]); D = min(S * 1.08, c.get("maxspan", 2.75)); k = D / S
        r = []; 
        for x in (P_ - P_[0]) * k:
            q = round(x / 0.125) * 0.125
            if r and q <= r[-1]: q = r[-1] + 0.125
            r.append(q)
    hold_end = c.get("hold", 3.5)
    fac = [min(3.0, max(0.35, (r[i + 1] - r[i]) / max(1e-3, P_[i + 1] - P_[i]))) for i in range(n - 1)]
    fh = min(3.0, max(0.7, (hold_end - r[-1]) / max(0.05, e_src - P_[-1])))
    man = call(snd, "To Manipulation", 0.005, 60, 300)
    dt = call("Create DurationTier", "dt", snd.xmin, snd.xmax)
    call(dt, "Add point", snd.xmin, 1.0); call(dt, "Add point", P_[0] - 0.002, 1.0)
    for i, f in enumerate(fac):
        call(dt, "Add point", P_[i] + 0.001, f); call(dt, "Add point", P_[i + 1] - 0.001, f)
    call(dt, "Add point", P_[-1] + 0.001, fh); call(dt, "Add point", e_src, fh); call(dt, "Add point", min(snd.xmax, e_src + 0.01), 1.0)
    call([man, dt], "Replace duration tier")
    # pitch: hold each syllable's note between intensity valleys, glide 25 ms, vibrato on held last note
    bnd = [snd.xmin] + [it[pk[i] + int(np.argmin(iv[pk[i]:pk[i + 1]]))] for i in range(n - 1)] + [snd.xmax]
    pt = call("Create PitchTier", "pt", snd.xmin, snd.xmax)
    for i in range(n):
        a = bnd[i] + (0.025 if i else 0); e = bnd[i + 1] - 0.025
        f0 = hz(notes[i])
        if e <= a: call(pt, "Add point", (bnd[i] + bnd[i + 1]) / 2, f0); continue
        call(pt, "Add point", a, f0)
        if i == n - 1:
            tt = P_[-1] + 0.12
            while tt < e:
                ot = (tt - P_[-1]) * fh; dep = min(1.0, ot / 0.6) * 0.35
                call(pt, "Add point", tt, f0 * 2 ** (dep * math.sin(2 * math.pi * 5.2 * ot) / 12)); tt += 0.012 / fh
        call(pt, "Add point", e, f0)
    call([man, pt], "Replace pitch tier")
    y = call(man, "Get resynthesis (overlap-add)").values[0].astype(np.float32)
    pre = P_[0] - snd.xmin
    act_r = [0.0]
    for i, f in enumerate(fac): act_r.append(act_r[-1] + (P_[i + 1] - P_[i]) * f)
    pp = copy.deepcopy(p); pp["praat"] = {"formant_ratio": 0.93, "pitch_median": 0, "pitch_range": 1.0, "duration": 1.0}
    st = gv.process(y, sr, pp)[:, 0]
    if c.get("harm") and c.get("key"):
        scale = gv.parse_key(c["key"]); s2 = parselmouth.Sound(st.astype(np.float64), sampling_frequency=sr)
        lead = gv.praat_tune(s2, scale, 0, 0, 1.0).values[0]; third = gv.praat_tune(s2, scale, 2, 0, 1.0).values[0]
        fifth = gv.praat_tune(s2, scale, 4, 0, 1.0).values[0]; sub = gv.praat_tune(s2, scale, 0, -1, 1.0).values[0]
        L = min(map(len, (lead, third, fifth, sub)))
        lead, third, fifth, sub = lead[:L], third[:L], fifth[:L], sub[:L]
        Lch = lead + 0.19 * third * 1.4 + 0.12 * fifth * 0.3 + 0.13 * sub
        Rch = lead + 0.19 * third * 0.3 + 0.12 * fifth * 1.4 + 0.13 * sub
        x = np.stack([Lch, Rch]).astype(np.float32)
    else:
        x = np.stack([st, st]).astype(np.float32)
    x = Pedalboard([Chorus(rate_hz=0.7, depth=0.18, centre_delay_ms=8, feedback=0.0, mix=(0.22 if c.get("harm") else 0.3))])(x, sr)
    x = to48(x.T, sr)
    # shift so the first sung nucleus is on the downbeat: report pre-roll
    ev = []
    for i in range(n):
        d = (act_r[i + 1] - act_r[i]) if i < n - 1 else max(0.2, (e_src - P_[-1]) * fh)
        ev.append((act_r[i], d, notes[i]))
    return x, ev, pre

def gang(c):
    voices = [("am_onyx", -1.0, -0.6), ("am_fenrir", 0.0, 0.5), ("am_michael", 0.5, -0.25), ("bm_george", -0.5, 0.7),
              ("am_adam", 1.0, -0.8), ("bm_lewis", -2.0, 0.2), ("am_eric", 0.3, 0.85), ("bm_daniel", -0.3, -0.45)]
    gv.kokoro("x", {"voice": "am_onyx"}); kk = gv._kok
    out = None; sr = 24000
    voices = [v for v in voices if v[0] in c["vnames"]] if c.get("vnames") else voices[:c.get("nvoices", 8)]
    for j, (v, semi, pan) in enumerate(voices):
        semi = semi * c.get("semi_scale", 1.0)
        if c["text"] == "ARRR": a, sr = kk.create("ˈɑːɹ!", voice=v, speed=0.9, is_phonemes=True)
        else: a, sr = kk.create(c.get("tts", c["text"]), voice=v, speed=c.get("gspeed", 1.08), lang="en-us")
        a = a.astype(np.float32)
        if c["text"] == "ARRR": a = lengthen(a, sr, 1.9)
        a = a / (np.abs(a).max() + 1e-9)
        a = a[int(max(0, onset(a, sr, -26) - 0.01) * sr):]
        a = Pedalboard([PitchShift(semi), HighpassFilter(c.get("hpf", 130)), Distortion(c.get("dist", 14)), LowpassFilter(c.get("lpf", 7200)), Compressor(-18, 4, 2, 80)]
                       + ([PeakFilter(3200, c["presence"], 0.8)] if c.get("presence") else []))(a, sr)
        d = int(RNG.uniform(0, c.get("spread", 0.03)) * sr); a = np.concatenate([np.zeros(d, np.float32), a])
        gl = math.cos((pan + 1) * math.pi / 4) * 1.414; gr = math.sin((pan + 1) * math.pi / 4) * 1.414
        st = np.stack([a * gl, a * gr])
        if out is None: out = st
        else:
            L = max(out.shape[1], st.shape[1]); out = np.pad(out, ((0, 0), (0, L - out.shape[1]))) + np.pad(st, ((0, 0), (0, L - st.shape[1])))
    out = np.pad(out, ((0, 0), (0, int(0.4 * sr))))
    out = Pedalboard([Reverb(room_size=c.get("room", 0.3), damping=0.6, wet_level=c.get("wet", 0.16), dry_level=0.9, width=1.0), Compressor(-16, 3, 3, 100)])(out, sr)
    return to48(out.T, sr), []

VOCAL_EVENTS = {}  # id -> dict(start,end,notes)
def build_vox():
    bus = np.zeros((2, N), np.float32); notes = []
    for c in CUES:
        f = os.path.join(VOX, c["id"] + ".wav"); fj = f[:-4] + ".json"
        if A.rebuild_vox or not os.path.exists(f):
            if c["kind"] == "spoken": x, ev = spoken(c); pre = None
            elif c["kind"] == "gang": x, ev = gang(c); pre = None
            else: x, ev, pre = sung(c)
            sf.write(f, x.T, SR, subtype="FLOAT"); json.dump({"ev": ev, "pre": pre}, open(fj, "w"))
            print("vox", c["id"], "%.2fs" % (x.shape[1] / SR), flush=True)
        x = sf.read(f, dtype="float32")[0].T; meta = json.load(open(fj))
        if c["kind"] == "sung": start = c["t"] - meta["pre"] + 0.02
        elif c["kind"] == "gang": start = c["t"] - onset(x[0], SR, -26) - 0.01
        else: start = c["t"] + c.get("lead", 0.05) - onset(x[0], SR, -30)
        g = {"sung": db(-1.0), "spoken": db(0.0), "gang": db(-3.5)}[c["kind"]]
        if c["kind"] == "spoken" and c["id"].startswith("sig"): g = db(0.5)
        if c["kind"] == "sung" and c["id"].startswith(("c1_", "c2_", "fc_")): g = db(3.0 + (2.0 if c["text"].startswith("WARP") else 0.0))
        if c["kind"] == "sung" and c["id"].startswith("v3_"): g = db(3.5)
        if c["id"] == "gone_lead": g = db(8.0)
        if c["id"] == "g_gone": g = db(-2.0)
        if c["id"].startswith(("g_rum_v3a", "g_rum_v3b")): g = db(2.5)
        if os.environ.get("WARP978_NORUM") and c["id"].startswith(("g_rum_v3a", "g_rum_v3b")): g = 0.0
        x = x / (np.sqrt(np.mean(x[:, np.abs(x[0]) > 1e-3] ** 2)) + 1e-9) * db(-18) * g
        s0 = int(round(start * SR)); s = max(0, s0); xs = x[:, s - s0:]; L = min(xs.shape[1], N - s)
        if c["id"] == "fc_8": L = min(L, int(235.95 * SR) - s)
        if c["id"].startswith("pc_2"): L = min(L, int(63.49 * SR) - s)
        seg = xs[:, :L].copy(); fo = min(L, int(0.03 * SR)); seg[:, L - fo:] *= np.linspace(1, 0, fo)
        bus[:, s:s + L] += seg
        e = np.where(np.abs(seg[0]) > np.abs(seg[0]).max() * db(-40))[0]
        VOCAL_EVENTS[c["id"]] = {"cue_time": c["t"], "audio_start": round(s / SR + (e[0] / SR if len(e) else 0), 3),
                                 "audio_end": round(s / SR + (e[-1] / SR if len(e) else 0), 3)}
        for (r, d, m) in meta["ev"]: notes.append((c["t"] + r, d, m, c["id"]))
    sh = [n for n in notes if n[3] == "v3_2"]   # v2 clarity fix: hard 'p' stop on "one ship" (syllable 4 of the line)
    plosive_p(bus, sh[3][0] + sh[3][1] * 0.35, sh[4][0] + 0.06)
    return bus, notes

def plosive_p(bus, a, b):
    """Find the lip closure after 'shi-' (quietest 15 ms in [a,b]), deepen it and add a bilabial burst + short aspiration."""
    global SHIP_WIN; SHIP_WIN = (a - 0.12, b + 0.08)
    i0, i1 = int(a * SR), int(b * SR); x = bus[:, i0:i1].mean(0); w = int(0.015 * SR)
    e = np.sqrt(np.convolve(x ** 2, np.ones(w) / w, "same")); k = int(np.argmin(e[w:-w])) + w
    c0, c1 = i0 + k - int(0.02 * SR), i0 + k + int(0.012 * SR)
    g = np.ones(c1 - c0, np.float32); r = int(0.006 * SR); g[r:-r] = db(-14); g[:r] = np.linspace(1, db(-14), r); g[-r:] = np.linspace(db(-14), 1, r)
    bus[:, c0:c1] *= g
    pk = np.abs(bus[:, i0 - int(0.15 * SR):i0]).max()
    t = np.arange(int(0.06 * SR)) / SR; nz = np.random.default_rng(97801).standard_normal(len(t)).astype(np.float32)
    burst = signal.sosfilt(signal.butter(2, [350, 2600], "band", fs=SR, output="sos"), nz) * np.exp(-t / 0.0045)
    asp = signal.sosfilt(signal.butter(2, [900, 3800], "band", fs=SR, output="sos"), nz[::-1].copy()) * np.exp(-t / 0.02) * 0.35
    bb = (burst + asp); bb = (bb / (np.abs(bb).max() + 1e-9) * pk * 0.8).astype(np.float32)
    bus[:, c1:c1 + len(bb)] += bb
    print("  plosive p at %.3f s" % (c1 / SR), flush=True)

# ------------------------------------------------------------------ MIDI arrangement (FluidSynth + FluidR3_GM)
PARTS = {}  # name -> dict(program, notes[(t,dur,midi,vel)], cc[(t,cc,val)])
def part(name, prog):
    PARTS.setdefault(name, {"program": prog, "notes": [], "cc": []}); return PARTS[name]
def N_(p, t, d, m, v): p["notes"].append((t, d, int(m), int(max(1, min(127, v)))))
M1 = [(0, 1, 50), (1, .5, 50), (1.5, .5, 52), (2, 1, 53), (3, 1, 50), (4, 1, 57), (5, .5, 55), (5.5, .5, 53), (6, 1, 52), (7, 1, 48)]
M2 = [(0, 1, 46), (1, .5, 46), (1.5, .5, 48), (2, 1, 50), (3, 1, 46), (4, 1.5, 45), (5.5, .5, 49), (6, 2, 45)]
def arrange(vox_notes):
    st = part("strings", 48); lb = part("lowbrass", 57); ce = part("cello", 42); br = part("brass", 61); hn = part("horn", 60)
    ch = part("choir", 52); ac = part("accordion", 21); gL = part("guitarL", 30); gR = part("guitarR", 29); pd = part("pad", 89)
    p2 = part("pad2", 94); tp = part("timp", 47); fd = part("fiddle", 110)
    prev_h = 62
    for bar in range(1, NBARS + 1):
        s = section(bar); t = bt(bar); r, pcs = chord(bar); sh = SHIFT[bar]
        if r is None: continue
        pw = root_in(r, 40); bass = root_in(r, 36)
        if s == "intro":
            for m in voicing(pcs, 50, 62): N_(st, t, 1.98, m, 66 + (bar - 5) * 3)
            N_(ce, t, 0.9, bass, 90); N_(ce, t + 1, 0.9, bass, 80)
            if bar in (5, 9): 
                for m in (pw, pw + 7, pw + 12): N_(gL, t, 1.9, m, 105); N_(gR, t + .01, 1.9, m, 100)
            if bar >= 9:
                for k in range(4): N_(ac, t + k * .5 + .25, .18, root_in(r, 57), 55)
                if bar not in (9,):
                    for k in range(4 if bar < 12 else 4):
                        for m in (pw, pw + 7): N_(gL, t + k * .5, .2, m, 80); N_(gR, t + k * .5 + .006, .2, m, 76)
            if bar == 5: [N_(br, t, 0.45, m, 110) for m in voicing(pcs, 55, 70)]
        if s in ("verse-1", "verse-2"):
            dark = s == "verse-2" and bar <= 56
            lo = 45 if dark else 50
            for m in voicing(pcs, lo, lo + 12): N_(st, t, 1.98, m, 50 if dark else (56 + (bar >= 21) * 8))
            N_(ce, t, .95, bass, 80); N_(ce, t + 1, .95, bass, 70)
            if dark:
                for m in voicing(pcs, 45, 57): N_(pd, t, 1.98, m, 62)
            else:
                for k in (1, 3): [N_(ac, t + k * .5, .2, m, 62) for m in voicing(pcs, 57, 67)]
                for k in range(8):
                    for m in (pw, pw + 7): N_(gL, t + k * .25, .14, m, 82 + 10 * (k % 2 == 0)); N_(gR, t + k * .25 + .007, .14, m, 78 + 10 * (k % 2 == 0))
            if s == "verse-1" and bar >= 21:
                mot = M1 if PROG[bar] in ("Dm",) and (bar - 21) % 2 == 0 else (M2 if (bar - 21) % 2 == 0 else None)
                if mot:
                    for (b0, d, m) in mot: N_(lb, t + b0 * .5, d * .5 * .95, m - 12, 72)
            if s == "verse-2" and bar >= 57:
                for m in voicing(pcs, 55, 70): N_(br, t, 1.98, m, 64 + (bar - 57) * 5)
                for m in voicing(pcs, 50, 65): N_(ch, t, 1.98, m, 50 + (bar - 57) * 4)
        if s == "verse-3":  # rowdy jig: accordion + fiddle up front, brass hits, chugging guitars
            for m in voicing(pcs, 50, 62): N_(st, t, 1.98, m, 62)
            N_(ce, t, .45, bass, 92); N_(ce, t + 1, .45, bass + 7, 84)
            for k in range(8): [N_(ac, t + k * .25, .16, m, 96 if k % 2 else 78) for m in voicing(pcs, 57, 69)]
            tones = voicing(pcs, 62, 76); arp = [0, 1, 2, 1, 2, 3, 2, 1, 0, 1, 2, 3, 4, 3, 2, 1]
            for k in range(8): N_(fd, t + k * .25, .2, tones[min(arp[2 * k], len(tones) - 1)], 70 + 14 * (k % 2 == 0))   # v2 pace: 8ths
            for (b0, d) in ((0, .3), (1.5, .2), (2, .3)): [N_(br, t + b0 * .5, d, m, 104) for m in voicing(pcs, 55, 70)]
            for k in range(8):
                for m in (pw, pw + 7, pw + 12): N_(gL, t + k * .25, .18, m, 86 + 10 * (k % 2 == 0)); N_(gR, t + k * .25 + .006, .18, m, 82 + 10 * (k % 2 == 0))
            if bar == 81: N_(tp, t, 1.2, root_in(r, 38), 115)
        if s == "pre-chorus":
            k0 = bar - 29; endt = 1.98 if bar < 32 else 1.48
            for m in voicing(pcs, 50, 69): N_(st, t, endt, m, 72 + k0 * 12)
            for m in voicing(pcs, 55, 70): N_(br, t, endt, m, 70 + k0 * 14)
            N_(ce, t, endt, bass, 90); [N_(lb, t, endt, m, 70 + k0 * 12) for m in (bass, bass + 12)]
            nh = 8 if bar < 32 else 6
            for k in range(nh):
                for m in (pw, pw + 7, pw + 12): N_(gL, t + k * .25, .2, m, 88 + k0 * 8); N_(gR, t + k * .25 + .006, .2, m, 84 + k0 * 8)
            if bar == 32:
                for k in range(12): N_(tp, t + k * .125, .12, 45, 60 + k * 5)
        if s in ("chorus-1", "chorus-2", "final-chorus") and bar <= 118:
            big = 1.0 if s == "chorus-1" else (1.08 if s == "chorus-2" else 1.15)
            for m in voicing(pcs, 50, 69): N_(st, t, 1.98, m, 88 * big)
            if s != "chorus-1": [N_(st, t, 1.98, m, 76 * big) for m in voicing(pcs, 70, 79)]
            [N_(lb, t + k, .9, m, 95 * big) for k in (0, 1) for m in (bass, bass + 12)]
            N_(ce, t, 1.98, bass, 90)
            if (bar - 33) % 2 == 0: [N_(br, t, 1.9, m, 98 * big) for m in voicing(pcs, 55, 70)]
            else:
                for (b0, d) in ((0, .4), (1.5, .22), (2, .4), (3.5, .22)): [N_(br, t + b0 * .5, d, m, 102 * big) for m in voicing(pcs, 55, 70)]
            for m in voicing(pcs, 50, 65): N_(ch, t, 1.98, m, 80 * big)
            if s != "chorus-1": [N_(ch, t, 1.98, m, 70 * big) for m in voicing(pcs, 66, 77)]
            for k in range(4): [N_(ac, t + k * .5 + .25, .18, m, 66) for m in voicing(pcs, 57, 67)]
            for k in range(8):
                acc = 12 if k in (0, 3, 4, 7) else 0
                for m in (pw, pw + 7, pw + 12): N_(gL, t + k * .25, .22, m, 90 + acc); N_(gR, t + k * .25 + .006, .22, m, 86 + acc)
            if s != "chorus-1":
                cands = voicing(pcs, 58, 72)
                for k in (0, 1):
                    prev_h = min(cands, key=lambda m: (abs(m - prev_h) == 0, abs(m - prev_h))); N_(hn, t + k, .95, prev_h, 88)
            if bar in (33, 65, 103): N_(tp, t, 1.5, root_in(r, 38), 120)
            if bar == 103:
                for k, m in enumerate([0, 7, 12, 7, 12, 15, 19, 24]): N_(br, t + k * .125, .12, root_in(r, 55) + m, 115)
        if s == "bridge":
            if bar <= 98:
                for m in (root_in(r, 38) - 12 + 12, root_in(r, 38) + 7): N_(pd, t, 1.98, m, 60)
                N_(st, t, 1.98, 38, 48); N_(ce, t, 1.98, 38, 55)
            else:
                k0 = bar - 99
                for m in voicing(pcs, 50, 69): N_(st, t, 1.98, m, 76 + k0 * 12)
                for m in voicing(pcs, 50, 65): N_(ch, t, 1.98, m, 72 + k0 * 12)
                for m in voicing(pcs, 55, 70): N_(br, t, 1.98, m, 66 + k0 * 14)
                N_(ce, t, 1.98, bass, 90); N_(lb, t, 1.98, bass, 80 + k0 * 10)
                for m in (pw, pw + 7, pw + 12): N_(gL, t, 1.95, m, 80 + k0 * 10); N_(gR, t + .01, 1.95, m, 78 + k0 * 10)
                if bar == 102:
                    for k in range(8): N_(tp, t + k * .25, .2, root_in(r, 38), 55 + k * 8)
        if bar == 120:
            for m in voicing(pcs, 50, 69): N_(st, t, 1.4, m, 120)
            for m in voicing(pcs, 55, 72): N_(br, t, 1.4, m, 124)
            for m in voicing(pcs, 50, 70): N_(ch, t, 1.4, m, 115)
            for m in (pw, pw + 7, pw + 12): N_(gL, t, 1.5, m, 120); N_(gR, t, 1.5, m, 118)
            N_(lb, t, 1.4, bass, 120); N_(tp, t, 1.6, root_in(r, 38), 127)
    for m in (38, 45, 50): N_(pd, 0.0, 8.2, m, 66)                       # cold open reactor drone
    for m in (40, 52, 55, 59, 62, 66): N_(p2, 240.0, 11.98, m, 76)
    for m in (28, 40, 47): N_(pd, 240.0, 11.98, m, 64)   # warm sub-pad under the end card        # outro Em9 starlight pad
    for t0 in (8.0, 64.0, 128.0, 204.0): N_(tp, t0, 1.6, 38 if t0 < 204 else 40, 122)
    for (t0, d, m, cid) in vox_notes:                                   # fiddle doubles the sung hook in choruses
        if cid.startswith(("c1_", "c2_", "fc_")): N_(fd, t0, max(.1, d * .95), m + 12, 84)
    cc = [(0, 7, 110)]
    for p in PARTS.values(): p["cc"] += cc
    for (t0, t1, v0, v1) in ((196.0, 204.0, 70, 127),): 
        for p in (st, ch, br):
            for k in range(33): p["cc"].append((t0 + (t1 - t0) * k / 32, 11, int(v0 + (v1 - v0) * k / 32)))
    p2["cc"] += [(240.0 + 11.8 * k / 40, 11, int(127 - 22 * (k / 40))) for k in range(41)]  # sustains warm to the end

def write_mid(name, p):
    mf = mido.MidiFile(ticks_per_beat=480); tr = mido.MidiTrack(); mf.tracks.append(tr)
    ev = [(0, 0, mido.MetaMessage("set_tempo", tempo=500000)), (0, 1, mido.Message("program_change", program=p["program"], channel=0))]
    T = lambda s: int(round(s * 960))
    for (t, c, v) in p["cc"]: ev.append((T(t), 2, mido.Message("control_change", control=c, value=int(v), channel=0)))
    for (t, d, m, v) in p["notes"]:
        ev.append((T(t), 4, mido.Message("note_on", note=m, velocity=v, channel=0)))
        ev.append((T(t + d), 3, mido.Message("note_off", note=m, velocity=0, channel=0)))
    ev.append((T(DUR + 1.0), 5, mido.MetaMessage("end_of_track")))
    ev.sort(key=lambda e: (e[0], e[1])); last = 0
    for (tk, _, msg) in ev:
        if msg.type == "end_of_track": continue
        msg.time = tk - last; last = tk; tr.append(msg)
    tr.append(mido.MetaMessage("end_of_track", time=T(DUR + 1.0) - last))
    f = os.path.join(MID, name + ".mid"); mf.save(f); return f

def render_parts():
    procs = []
    for name, p in PARTS.items():
        mf = write_mid(name, p); wf = os.path.join(MID, name + ".wav")
        procs.append(subprocess.Popen(["fluidsynth", "-ni", "-q", "-g", "0.45", "-r", str(SR), "-R", "0", "-C", "0", "-O", "float",
                                       "-T", "wav", "-F", wf, A.sf2, mf], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL))
        if len([x for x in procs if x.poll() is None]) >= 6: procs[0].wait()
    for x in procs: x.wait()

def load_stem(name):
    x, sr = sf.read(os.path.join(MID, name + ".wav"), dtype="float32", always_2d=True); x = x.T
    out = np.zeros((2, N), np.float32); L = min(N, x.shape[1]); out[:, :L] = x[:, :L]; return out

# ------------------------------------------------------------------ synthesised drums & SFX (numpy)
def tt(d): return np.arange(int(d * SR)) / SR
def noise(n): return RNG.standard_normal(n).astype(np.float32)
def bp(x, lo, hi, order=2): return signal.sosfilt(signal.butter(order, [lo, hi], "band", fs=SR, output="sos"), x).astype(np.float32)
def lp(x, f, order=2): return signal.sosfilt(signal.butter(order, f, "low", fs=SR, output="sos"), x).astype(np.float32)
def hp(x, f, order=2): return signal.sosfilt(signal.butter(order, f, "high", fs=SR, output="sos"), x).astype(np.float32)
def nrm(x): return (x / (np.abs(x).max() + 1e-9)).astype(np.float32)
def mk_kick():
    t = tt(0.7); f = 44 + 120 * np.exp(-t / 0.032); ph = 2 * np.pi * np.cumsum(f) / SR
    body = np.sin(ph) * np.exp(-t / 0.22); click = bp(noise(len(t)), 2000, 7000) * np.exp(-t / 0.005) * 0.8
    sub = np.sin(2 * np.pi * 47 * t) * np.exp(-t / 0.18) * 0.3 * (1 - np.exp(-t / 0.01))
    return nrm(np.tanh(1.8 * (body + click + sub)))
def mk_snare():
    t = tt(0.8); tone = (np.sin(2 * np.pi * 182 * t) + 0.6 * np.sin(2 * np.pi * 331 * t)) * np.exp(-t / 0.055)
    nz = bp(noise(len(t)), 900, 9000) * np.exp(-t / 0.17)
    anvil = sum(a * np.sin(2 * np.pi * 523 * k * t) for k, a in ((1, .5), (2.76, .35), (5.4, .25), (8.93, .15))) * np.exp(-t / 0.22) * 0.55
    clap = np.zeros(len(t), np.float32)
    for o in (0, .011, .023): i = int(o * SR); m = len(t) - i; clap[i:] += bp(noise(m), 900, 3000) * np.exp(-t[:m] / (0.009 if o < .02 else 0.11))
    return nrm(np.tanh(1.5 * (tone * 0.9 + nz * 1.0 + anvil + clap * 0.8)))
def mk_stomp():
    t = tt(0.5); thump = np.sin(2 * np.pi * (68 + 40 * np.exp(-t / .02)) * t) * np.exp(-t / 0.11)
    wood = lp(noise(len(t)), 900) * np.exp(-t / 0.045) * 1.3
    return nrm(np.tanh(2 * (thump + wood)))
def mk_hat(dec=0.03): t = tt(max(0.25, dec * 6)); return nrm(hp(noise(len(t)), 7000, 4) * np.exp(-t / dec))
def mk_chain():
    t = tt(0.45); x = np.zeros(len(t), np.float32); pos = 0.0
    for k in range(RNG.integers(5, 9)):
        i = int(pos * SR); m = len(t) - i
        if m <= 0: break
        fr = RNG.uniform(1800, 7500, 3); x[i:] += sum(np.sin(2 * np.pi * f * t[:m]) for f in fr) * np.exp(-t[:m] / 0.018) * RNG.uniform(.4, 1)
        pos += RNG.uniform(0.012, 0.04)
    return nrm(x + hp(noise(len(t)), 3000) * np.exp(-t / 0.06) * 0.2)
def mk_crash(d=3.0):
    t = tt(d); x = hp(noise(len(t)), 3500) * np.exp(-t / 1.1)
    x += sum(np.sin(2 * np.pi * f * t + RNG.uniform(0, 6)) for f in RNG.uniform(3000, 9000, 12)) * np.exp(-t / 0.9) * 0.05
    return nrm(x * (1 - np.exp(-t / 0.002)))
def mk_impact():
    t = tt(4.5); f = 28 + 70 * np.exp(-t / 0.18); boom = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t / 1.3)
    rum = lp(noise(len(t)), 300) * np.exp(-t / 0.6) * 2.0; crack = bp(noise(len(t)), 800, 8000) * np.exp(-t / 0.08) * 0.6
    return nrm(np.tanh(1.6 * (boom + rum + crack)))
def mk_riser(d):
    t = tt(d); u = t / d; x = hp(noise(len(t)), 400) * u ** 2.2
    hi = hp(noise(len(t)), 4000) * u ** 3
    sw = np.sin(2 * np.pi * np.cumsum(110 * 2 ** (3 * u)) / SR) * u ** 2 * 0.35
    sw2 = np.sin(2 * np.pi * np.cumsum(165 * 2 ** (3 * u)) / SR) * u ** 2 * 0.2
    return nrm(lp(x, 2500) * 0.6 + hi * 0.5 + sw + sw2)
def mk_ping():
    t = tt(1.8); x = (np.sin(2 * np.pi * 1760 * t) + .3 * np.sin(2 * np.pi * 3520 * t) + .15 * np.sin(2 * np.pi * 2637 * t)) * np.exp(-t / 0.3)
    y = x.copy()
    for k, g in ((1, .4), (2, .18), (3, .08)): i = int(.375 * k * SR); y[i:] += x[:len(x) - i] * g
    return nrm(y)
def mk_metal(f0=110, d=4.0):
    t = tt(d); return nrm(sum(a * np.sin(2 * np.pi * f0 * r * t + RNG.uniform(0, 6)) * np.exp(-t / (d * .3 / r ** .3))
                              for r, a in ((1, .6), (1.48, .5), (2.61, .4), (3.74, .3), (5.95, .2), (8.3, .12))) * (1 - np.exp(-t / .003)))
def mk_drag(d=2.0):
    t = tt(d); x = lp(noise(len(t)), 350) * (0.5 + 0.5 * np.sin(2 * np.pi * 7 * t)) * 0.5
    p = 0.0
    while p < d - 0.3:
        c = mk_chain() * RNG.uniform(.4, .9); i = int(p * SR); m = min(len(c), len(t) - i); x[i:i + m] += c[:m]; p += RNG.uniform(.06, .16)
    return nrm(x * np.minimum(1, t / .3) * np.minimum(1, (d - t) / .4))
def mk_storm(d):
    t = tt(d); b = np.cumsum(noise(len(t))); b = hp(b - b.mean(), 25); b = lp(b, 700) / (np.abs(b).max() + 1e-9)
    gust = 0.55 + 0.45 * np.sin(2 * np.pi * 0.13 * t + 1) * np.sin(2 * np.pi * 0.07 * t)
    return nrm(b * gust * np.minimum(1, t / 2.0) * np.minimum(1, (d - t) / 1.5))
def mk_hum(d):
    t = tt(d); am = 1 + 0.25 * np.sin(2 * np.pi * 0.25 * t)
    x = (np.sin(2 * np.pi * 36.71 * t) + .6 * np.sin(2 * np.pi * 73.42 * t + .3) + .25 * np.sin(2 * np.pi * 110.1 * t) + .12 * np.sin(2 * np.pi * 220.5 * t)) * am
    x += lp(noise(len(t)), 180) * 0.3
    return nrm(x * np.minimum(1, t / 0.04) * np.minimum(1, (d - t) / 0.4))  # fast fade-in: no silent first frames
def mk_turbine(d):
    """Warp turbine: rising sub-bass sweep + rising saw whine + swelling noise, peaking at the end (no gap before the hit)."""
    t = tt(d); u = t / d
    sub = np.sin(2 * np.pi * np.cumsum(32 * 2 ** (1.6 * u)) / SR) * (0.35 + 0.65 * u)
    ph = np.cumsum(110 * 2 ** (3.2 * u ** 1.4)) / SR; saw = (2 * (ph % 1) - 1) * u ** 1.8 * 0.45
    whine = np.sin(2 * np.pi * np.cumsum(880 * 2 ** (2 * u)) / SR) * u ** 2.5 * 0.18
    nz = hp(noise(len(t)), 1500) * u ** 2.6 * 0.5
    return nrm(np.tanh(1.4 * (sub + lp(saw, 4000) + whine + nz)) * np.minimum(1, t / 0.05))

def mk_spark(f):
    t = tt(2.5); return nrm((np.sin(2 * np.pi * f * t) + .25 * np.sin(2 * np.pi * 2 * f * t)) * np.exp(-t / 0.9) * (1 - np.exp(-t / .004)))

def add(bus, x, t, g_db=0.0, pan=0.0):
    i = int(round(t * SR)); x = np.asarray(x, np.float32)
    if x.ndim == 1:
        gl = math.cos((pan + 1) * math.pi / 4) * 1.414; gr = math.sin((pan + 1) * math.pi / 4) * 1.414; x = np.stack([x * gl, x * gr])
    if i < 0: x = x[:, -i:]; i = 0
    m = min(x.shape[1], N - i)
    if m > 0: bus[:, i:i + m] += x[:, :m] * db(g_db)

def build_drums():
    K, S, ST, H, OH, CR = mk_kick(), mk_snare(), mk_stomp(), mk_hat(0.03), mk_hat(0.16), mk_crash()
    CHs = [mk_chain() for _ in range(6)]; KS = lp(K, 260); HB = lp(K, 160)
    _t = tt(0.35); CL = np.zeros(len(_t), np.float32)
    for o, dcy in ((0, .007), (.009, .007), (.019, .09)): i = int(o * SR); CL[i:] += bp(noise(len(_t) - i), 1000, 3500) * np.exp(-_t[:len(_t) - i] / dcy)
    CL = nrm(CL)
    TOM = nrm(np.sin(2 * np.pi * np.cumsum(95 + 60 * np.exp(-tt(.6) / .05)) / SR) * np.exp(-tt(.6) / .25))
    d = np.zeros((2, N), np.float32); kicks = []
    def k(t, g=0.0, soft=False):
        add(d, KS if soft else K, t, g); kicks.append((t, db(g)))
    hu = lambda: RNG.uniform(-1.2, 0.6)
    for bar in range(5, 121):
        s = section(bar); t = bt(bar); B = lambda x: t + x * BEAT
        if s == "intro":
            k(B(0), 0); add(d, ST, B(0), -4); k(B(2), -1); add(d, ST, B(2), -5)
            add(d, S, B(1), -3 + hu(), .05); add(d, S, B(3), -2 + hu(), .05)
            if bar >= 9: k(B(1.5), -4)
            for x in (.5, 1.5, 2.5, 3.5): add(d, CHs[RNG.integers(6)], B(x), -15 + hu(), RNG.uniform(-.6, .6))
        elif s == "verse-1" or (s == "verse-2" and bar >= 57):
            k(B(0)); k(B(1.5), -3); k(B(2), -1); add(d, ST, B(0), -6); add(d, ST, B(2), -7)
            add(d, S, B(1), -3 + hu(), .05); add(d, S, B(3), -3 + hu(), .05)
            for x in range(8): add(d, H, B(x * .5), (-17 if x % 2 == 0 else -14) + hu(), .3)
            for x in (1.5, 3.5): add(d, CHs[RNG.integers(6)], B(x), -13 + hu(), RNG.uniform(-.7, .7))
            if bar == 57: add(d, CR, B(0), -6, -.3)
        elif s == "verse-2":
            for x in range(4): k(B(x), -5, soft=True)
            for x in range(16): add(d, H, B(x * .25), -27 + (x % 4 == 2) * 4 + hu(), .4)
            if bar in (52, 56): add(d, CHs[0], B(3.5), -16, -.5)
        elif s == "verse-3":  # festive stomp-clap jig
            k(B(0), 0); k(B(2), -1); k(B(2.5), -5); add(d, ST, B(0), -3); add(d, ST, B(2), -3)
            for x in (1, 3): add(d, S, B(x), -6 + hu(), .05); add(d, CL, B(x), -2 + hu(), -.2); add(d, CL, B(x) + .012, -4 + hu(), .25)
            for x in (1.5, 3.5): add(d, CL, B(x), -9 + hu(), RNG.uniform(-.6, .6))
            for x in range(8): add(d, H, B(x * .5), (-17 if x % 2 == 0 else -14) + hu(), .3)   # v2 pace: 8th hats like Verse 1
            if bar in (81, 89): add(d, CR, B(0), -6, -.3)
        elif s == "pre-chorus":
            for x in range(4 if bar < 32 else 3): k(B(x), -1)
            hits = {29: [1, 3], 30: [0, 1, 2, 3], 31: [x * .5 for x in range(8)], 32: [x * .25 for x in range(12)]}[bar]
            for j, x in enumerate(hits): add(d, S, B(x), -9 + (bar - 29) * 1.5 + (j / len(hits)) * 4 + hu(), .05)
            for x in range(8 if bar < 32 else 6): add(d, H, B(x * .5), -16 + hu(), .3)
        elif s in ("chorus-1", "chorus-2", "final-chorus") and bar <= 118:
            k(B(0), 0.5); k(B(1.5), -2); k(B(2), 0); k(B(3.5), -6)
            add(d, ST, B(0), -4); add(d, ST, B(2), -4)
            add(d, S, B(1), -1 + hu(), .05); add(d, S, B(3), -0.5 + hu(), .05)
            for x in range(16): add(d, H, B(x * .25), (-15 if x % 2 == 0 else -20) - (2.5 if s == "final-chorus" else 0) + hu(), .3)
            for x in (1, 3, 5, 7):   # v2 pace: final chorus uses the same off-beat chain hits as Choruses 1-2 (was every 16th)
                add(d, CHs[RNG.integers(6)], B(x * .5), -12 + hu(), RNG.uniform(-.8, .8))
            if (bar - 33) % 2 == 0 and bar not in (33, 65, 103): add(d, CR, B(0), -10, RNG.choice([-.5, .5]))  # tucked under the WARP consonant
            if s == "final-chorus": add(d, OH, B(3.5), -14, -.3)
        elif s == "bridge":
            for x in (0, 2): add(d, HB, B(x), -1); add(d, HB, B(x) + .2, -9); kicks.append((B(x), 0.6))
            if bar >= 99:
                add(d, TOM, B(3), -8 + (bar - 99) * 2, -.3); add(d, TOM, B(3.5), -8 + (bar - 99) * 2, .3)
            if bar >= 101:
                n = 4 if bar == 101 else 8   # v2 pace: build in quarters -> 8ths (was 8ths -> 16ths)
                for j in range(n): add(d, S, B(j * 4 / n), -16 + (j / n) * 8 + (bar - 101) * 4, .05)
        elif bar == 120:
            k(B(0), 2); add(d, ST, B(0), 0); add(d, S, B(0), 0); add(d, CR, B(0), -2, -.3); add(d, CR, B(0) + .01, -2, .3)
    for t0 in (8.0, 64.0, 128.0, 204.0): add(d, CR, t0, -3, -.35); add(d, CR, t0 + .012, -3, .35)
    return d, kicks

def build_sfx():
    x = np.zeros((2, N), np.float32)
    rev = lambda s, w=.35, room=.8: Pedalboard([Reverb(room_size=room, damping=.4, wet_level=w, dry_level=1 - w * .5, width=1)])(np.stack([s, s]), SR)
    IMP = mk_impact()
    for t0, g in ((8.0, -1), (64.0, 0), (128.0, -3), (160.0, -5), (188.0, -4), (204.0, 0), (238.0, -6.5)): add(x, rev(IMP, .25), t0, g)   # 238: impact ducked 3.5 dB under "GONE!"
    add(x, mk_hum(8.6), 0.0, -6)
    for t0, f in ((0.05, 92), (3.95, 87), (6.0, 123)): add(x, rev(mk_metal(f, 4.0), .45, .9), t0, -14)
    R = mk_riser(4.0); add(x, R, 60.0, -8); add(x, mk_riser(4.0), 124.0, -10); add(x, mk_riser(8.0), 196.0, -8); add(x, mk_riser(2.0), 6.0, -14)
    add(x, mk_riser(2.0), 158.0, -12)
    tw = mk_turbine(2.0); add(x, tw, 236.0, -5)   # bar 119: warp/sub-bass turbine riser straight into GONE!
    rc = mk_crash(2.0)[::-1].copy()
    for t0 in (112.0, 128.0, 160.0, 204.0): add(x, rc, t0 - 2.0, -9)
    add(x, rev(mk_ping(), .2), 56.0, -12, .2)
    add(x, mk_storm(16.0), 188.0, -15); add(x, rev(mk_drag(1.8), .25), 188.0, -16, -.3)
    kk = mk_kick(); lock = nrm(mk_metal(78, 3.0) + np.pad(kk, (0, int(3.0 * SR) - len(kk))) * .6)
    add(x, rev(lock, .3), 196.0, -9)
    # hyperjump flash boom at 3:30
    t = tt(2.0); fl = lp(noise(len(t)), 9000) * np.exp(-t / 0.35) + np.sin(2 * np.pi * np.cumsum(60 * 2 ** (-2 * t)) / SR) * np.exp(-t / 0.8)
    add(x, rev(nrm(fl), .3), 238.0, -11.5)
    # outro starlight shimmer (E minor pentatonic)
    p = 240.3; notes = [76, 79, 81, 83, 86, 88, 91]
    while p < 250.6:
        add(x, rev(mk_spark(hz(RNG.choice(notes))), .5, .9) * 1.0, p, -20 - (p - 240) * 0.4, RNG.uniform(-.7, .7)); p += RNG.uniform(.3, .7)
    return x

def build_bass():
    x = np.zeros(N, np.float32); env_dark = np.zeros(N, np.float32)
    PAT = [0, 0, 12, 0, 0, 0, 12, 0, 0, 0, 12, 0, 0, 12, 0, 12]
    for bar in range(5, 121):
        s = section(bar); r, pcs = chord(bar)
        if r is None or s in ("outro",): continue
        root = root_in(r, 33)
        if s == "bridge":
            for b0 in (0, 2):
                t = tt(0.9); f = hz(root - 12 + 12); y = np.sin(2 * np.pi * f * t) * np.exp(-t / 0.5) * (1 - np.exp(-t / .005))
                add1(x, y * 0.9, bt(bar, 1 + b0))
            if bar < 99: continue
        n16 = 16 if not (bar == 32) else 14
        if bar == 120: n16 = 6
        dark = s == "verse-2" and bar <= 56; chorus = s in ("chorus-1", "chorus-2", "final-chorus")
        cut_hi = 900 if dark else (2600 if chorus else 1800)
        if s == "pre-chorus": cut_hi = 1500 + (bar - 29) * 500
        if s == "intro" and bar < 9: n16 = 16
        for k in range(n16):
            m = root + PAT[k]; f = hz(m); d = 0.125; t = tt(d + 0.02)
            ph = np.cumsum(np.full(len(t), f / SR)); saw = 2 * (ph % 1) - 1
            ph2 = np.cumsum(np.full(len(t), f * 1.006 / SR)); saw2 = 2 * (ph2 % 1) - 1
            raw = (saw + saw2) * .5 + 0.32 * np.sin(2 * np.pi * hz(root) * t)
            bright = lp(raw, cut_hi); dull = lp(raw, 220)
            e = np.exp(-t / 0.045); y = bright * e + dull * (1 - e)
            amp = np.minimum(1, t / .003) * np.minimum(1, (d + .02 - t) / .02) * (1.0 if k % 4 == 0 else 0.82)
            add1(x, y * amp * (1.1 if chorus else 1.0), bt(bar) + k * 0.125)
    x = np.tanh(2.2 * x) / np.tanh(2.2)
    return hp(x, 32, 4)
def add1(bus, y, t):
    i = int(round(t * SR)); m = min(len(y), N - i)
    if m > 0: bus[i:i + m] += y[:m]

def active_rms(x):
    m = x if x.ndim == 1 else x.mean(0)
    e = np.abs(m); thr = e.max() * db(-45); sel = m[e > thr]
    return float(np.sqrt(np.mean(sel ** 2))) if len(sel) else 1e-9
def set_level(x, target_db): return x * (db(target_db) / active_rms(x))
def panst(x, pan, width=1.0):
    mid = (x[0] + x[1]) * .5; side = (x[0] - x[1]) * .5 * width
    gl = math.cos((pan + 1) * math.pi / 4) * 1.414; gr = math.sin((pan + 1) * math.pi / 4) * 1.414
    return np.stack([(mid + side) * gl, (mid - side) * gr]).astype(np.float32)
def env_follow(x, att=0.005, rel=0.15):
    e = np.abs(x if x.ndim == 1 else x.max(0)); e = signal.resample_poly(e, 1, 100) if False else e
    hop = 240; ee = np.array([e[i:i + hop].max() for i in range(0, len(e), hop)])
    out = np.zeros_like(ee); a_a = math.exp(-hop / SR / att); a_r = math.exp(-hop / SR / rel); v = 0
    for i, z in enumerate(ee): v = a_a * v + (1 - a_a) * z if z > v else a_r * v + (1 - a_r) * z; out[i] = v
    return np.interp(np.arange(len(e)), np.arange(len(out)) * hop, out).astype(np.float32)
def chorus_mask():
    t = np.arange(N) / SR; m = np.zeros(N, np.float32)
    for a, b in ((64.0, 96.0), (128.0, 160.0), (160.0, 188.0), (204.0, 236.0)):
        m = np.maximum(m, np.clip(np.minimum((t - a + 0.25) / 0.25, (b + 0.25 - t) / 0.25), 0, 1))
    return m.astype(np.float32)

def section_arc():
    """Song-level dynamics: verses sit back, choruses hit, final chorus biggest, outro gentle."""
    pts = [(0, 0), (8, 0), (23.9, 0), (24, -2.5), (55.9, -2.5), (56, -2.5), (63.5, 0), (64, 0.5), (96, 0.5), (96.01, -3.5), (110, -3.0),
           (112, -2.0), (127.9, -1.0), (128, 0.8), (160, 0.8), (160.01, -1.0), (188, -1.0), (188.01, -2.0), (196, -2.0), (203.9, 0.5), (204, 1.0), (240, 1.0), (240.01, -2.0), (252, -2.0)]
    t = np.arange(N) / SR; g = np.interp(t, [p[0] for p in pts], [p[1] for p in pts])
    return (10 ** (g / 20)).astype(np.float32)

CLARITY = [(None, None, -6.0), (166.94, 167.80, -3.5), (182.94, 183.80, -3.5), (237.76, 238.70, -5.0)]  # first = around "ship" (set in build_vox)
def clarity_ducks(r=0.02):
    """v2 clarity fix: short band-wide dips of the backing under 'ship', both 'MOAR RUM!' and 'GONE!'."""
    pts = [(0, 0)]
    for a, b, d in CLARITY:
        if a is None: a, b = SHIP_WIN
        pts += [(a - r, 0), (a, d), (b, d), (b + r, 0)]
    pts.append((DUR, 0)); t = np.arange(N) / SR
    return (10 ** (np.interp(t, [p[0] for p in pts], [p[1] for p in pts]) / 20)).astype(np.float32)

def ramp_mask(spans, fade=0.004):
    m = np.ones(N, np.float32); f = int(fade * SR)
    for a, b in spans:
        i, j = int(round(a * SR)), int(round(b * SR)); m[i:j] = 0
        m[max(0, i - f):i] = np.minimum(m[max(0, i - f):i], np.linspace(1, 0, i - max(0, i - f)))
        m[j:j + f] = np.minimum(m[j:j + f], np.linspace(0, 1, len(m[j:j + f])))
    return m

def main():
    print("== vocals", flush=True)
    vox, vnotes = build_vox(); gv._kok = None; gc.collect()
    print("== arrangement + FluidSynth", flush=True)
    arrange(vnotes); render_parts()
    CH = {"strings": ([HighpassFilter(90), Compressor(-22, 2, 20, 200)], -23, 0, 1.2),
          "cello": ([HighpassFilter(45), Compressor(-20, 2.5, 10, 150), Distortion(3)], -25, -.15, .8),
          "lowbrass": ([HighpassFilter(55), Distortion(5), Compressor(-20, 3, 10, 150)], -24, .1, .8),
          "brass": ([HighpassFilter(130), Distortion(6), PeakFilter(1400, 2.5, 1), Compressor(-20, 3, 10, 150)], -23.0, 0, 1.4),
          "horn": ([HighpassFilter(120), Compressor(-20, 2.5, 10, 150)], -26, .35, 1),
          "choir": ([HighpassFilter(160), Chorus(0.4, 0.3, 9, 0, 0.4), Compressor(-22, 2, 20, 200)], -25.5, 0, 1.6),
          "accordion": ([HighpassFilter(220), Compressor(-20, 3, 5, 100)], -27.5, .4, .7),
          "guitarL": ([HighpassFilter(85), Distortion(20), PeakFilter(500, -3, 1), LowpassFilter(5600), Compressor(-22, 4, 5, 80)], -23, -.85, .3),
          "guitarR": ([HighpassFilter(85), Distortion(22), PeakFilter(500, -3, 1), LowpassFilter(5400), Compressor(-22, 4, 5, 80)], -23, .8, .3),
          "pad": ([HighpassFilter(45), Chorus(0.25, 0.4, 12, 0, 0.5)], -24, 0, 1.6),
          "pad2": ([HighpassFilter(100), Chorus(0.25, 0.4, 12, 0, 0.5)], -21, 0, 1.6),
          "timp": ([HighpassFilter(40), Compressor(-18, 3, 2, 120)], -24, 0, 1),
          "fiddle": ([HighpassFilter(260), PeakFilter(3000, -2, 1), Compressor(-20, 3, 5, 100)], -30, -.35, 1)}
    cmask = chorus_mask(); ev_pre = np.minimum(1, (lambda e: e / (e.max() + 1e-9))(env_follow(vox, 0.008, 0.18)) * 4)
    tuck = (1 - (1 - db(-4.0)) * ev_pre * cmask).astype(np.float32)   # melody stems dip only while the lead sings in choruses
    music = np.zeros((2, N), np.float32); send = np.zeros((2, N), np.float32)
    for name, (fx, lvl, pan, width) in CH.items():
        if not PARTS[name]["notes"]: continue
        x = load_stem(name); x = Pedalboard(fx)(x, SR); x = set_level(panst(x, pan, width), lvl)
        if name in ("fiddle", "brass", "horn", "choir", "accordion"): x *= tuck
        music += x; send += x * (0.35 if name in ("choir", "fiddle", "pad", "pad2", "brass", "horn", "strings") else 0.08)
        del x; gc.collect()
    music += Pedalboard([Reverb(room_size=.62, damping=.45, wet_level=1, dry_level=0, width=1), HighpassFilter(200)])(send, SR) * 0.55
    del send; gc.collect()
    print("== drums / bass / sfx", flush=True)
    drums, kicks = build_drums(); drums = set_level(drums, -17.5)
    drums = Pedalboard([HighpassFilter(32), Compressor(-14, 3, 3, 80), Distortion(4), PeakFilter(4500, 2.0, 0.8)])(drums, SR) ; drums = set_level(drums, -17.5)
    bass = set_level(build_bass(), -21.0); music += np.stack([bass, bass]); del bass
    sfx = build_sfx()
    # Verse 2 shadow: darker filter 1:36->1:52 (opening by 1:52) + tape warble + glitch stutters
    a, b = int(96 * SR), int(112 * SR); seg = music[:, a:b].copy()
    dark = Pedalboard([LowpassFilter(1400)])(seg, SR); w = np.linspace(0, 1, b - a) ** 3
    seg = dark * (1 - w) + seg * w
    tl = np.arange(b - a) / SR; dl = (0.004 + 0.0025 * np.sin(2 * np.pi * 0.55 * tl) + 0.001 * np.sin(2 * np.pi * 3.1 * tl)) * SR
    idx = np.arange(b - a) - dl
    seg = np.stack([np.interp(idx, np.arange(b - a), seg[c]) for c in (0, 1)]).astype(np.float32)
    for gt in (103.5, 107.5, 109.75):
        i = int((gt - 96) * SR); sl = int(0.0625 * SR); blk = seg[:, i:i + sl].copy()
        for k in range(4): seg[:, i + k * sl:i + (k + 1) * sl] = blk * (1 - 0.15 * k)
    music[:, a:b] = seg; del seg, dark
    # sidechain: kick pump on music, vocal ducking on music+sfx
    kenv = np.zeros(N, np.float32); t = tt(0.25); dec = np.exp(-t / 0.11).astype(np.float32)
    for (t0, g) in kicks: add1(kenv, dec * min(1.0, g), t0)
    kenv = np.minimum(kenv, 1.0); music *= (1 - 0.32 * kenv)
    print("== balance + master", flush=True)
    inst_ch = music[:, int(64 * SR):int(96 * SR)] + drums[:, int(64 * SR):int(96 * SR)]
    vox_ch = vox[:, int(64 * SR):int(96 * SR)]
    vg = (active_rms(hp(inst_ch.mean(0), 200)) / active_rms(vox_ch)) * db(2.5); vox *= vg; del inst_ch, vox_ch
    vox = Pedalboard([HighpassFilter(85), PeakFilter(280, -3.5, 1.1), Compressor(-20, 2.5, 5, 120), PeakFilter(4000, 2.5, 0.7), HighShelfFilter(9000, -2)])(vox, SR)
    vrev = Pedalboard([Reverb(room_size=.35, damping=.6, wet_level=1, dry_level=0, width=1)])(vox, SR) * 0.06
    venv = env_follow(vox, 0.01, 0.25); venv = venv / (venv.max() + 1e-9)
    duck = (1 - 0.42 * np.minimum(1, venv * 4)).astype(np.float32)
    ev4 = np.minimum(1, venv * 4); lo = np.stack([lp(music[c], 220, 4) for c in (0, 1)]); hi = music - lo
    pres = np.stack([bp(hi[c], 800, 4500, 2) for c in (0, 1)])
    deep = 1 + 0.25 * cmask  # ~1.5-2 dB deeper band ducking during chorus vocals
    music = lo * (1 - 0.12 * ev4) + (hi - pres) * (1 - 0.35 * deep * ev4) + pres * (1 - np.minimum(0.75, 0.62 * deep) * ev4); del lo, hi, pres
    pocket = np.stack([bp(music[c], 2200, 3500, 2) for c in (0, 1)])   # dynamic -5 dB bell ~2.8 kHz under chorus vocals
    music -= pocket * ((1 - db(-5.0)) * ev4 * cmask); del pocket
    arc = section_arc() * clarity_ducks(); music *= arc; drums *= arc; sfx *= clarity_ducks(); sfx *= (1 - 0.2 * np.minimum(1, venv * 4))
    sf.write(os.path.join(OUT, "stems-vocals-extended.wav"), (vox + vrev).T, SR, subtype="PCM_24")
    inst = music + drums + sfx; del music, drums, sfx; gc.collect()
    sf.write(os.path.join(OUT, "stems-instrumental-extended.wav"), (inst / max(1, np.abs(inst).max() * 1.12)).T, SR, subtype="PCM_24")
    mix = inst + vox + vrev; del inst, vrev; gc.collect()
    mask = ramp_mask([])  # Director's Cut: zero silence anywhere
    # music & drums tail out after GONE!: fade the non-vocal content 211.0->212.0 except outro pad/shimmer
    mix = Pedalboard([HighpassFilter(30), LowShelfFilter(45, -2.0), PeakFilter(3200, 1.2, 0.7), HighShelfFilter(10000, 1.5), Compressor(-16, 2.0, 25, 220)])(mix, SR)
    fade = np.ones(N, np.float32); i0, i1 = int(251.8 * SR), N
    fade[i0:i1] = np.cos(np.linspace(0, np.pi / 2, i1 - i0)) ** 2; fade[-1] = 0
    mix *= mask * fade
    meter = pyloudnorm.Meter(SR); g = 1.0; ceil = A.tp - 0.6
    pre = Pedalboard([Compressor(-10, 1.8, 15, 250)])  # glue before the brickwall
    for it in range(8):
        y = tp_limit(pre(mix * g, SR), ceil) * mask * fade
        L = meter.integrated_loudness(y.T.astype(np.float64)); tp = 20 * math.log10(true_peak(y) + 1e-12)
        print("  pass %d gain %.2f dB ceil %.2f  LUFS %.2f  TP %.2f" % (it, 20 * math.log10(g), ceil, L, tp), flush=True)
        if abs(L - A.lufs) < 0.15 and tp <= A.tp - 0.05: break
        g *= db(A.lufs - L)
        if tp > A.tp - 0.05: ceil -= (tp - (A.tp - 0.15))
    y = np.clip(y, -db(A.tp), db(A.tp))
    wav = os.path.join(OUT, "warp978-extended-master.wav")
    sf.write(wav, y.T, SR, subtype="PCM_24")
    subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-i", wav, "-c:a", "libmp3lame", "-b:a", "320k", "-ar", "48000",
                    "-metadata", "title=WARP978 (Extended Director's Cut)", "-metadata", "artist=Grobie (A Grok AI bot)", "-metadata", "album=SLOPCORE TV",
                    os.path.join(OUT, "warp978-extended-master.mp3")], check=True)
    make_listen(wav)
    write_grid()
    print("done", wav)

def tp_limit(x, ceil_db, hop=32, look=6, rel=0.08):
    """Lookahead brickwall limiter (block gain computer, release smoothing)."""
    from scipy.ndimage import minimum_filter1d
    c = db(ceil_db); n = x.shape[1]; nb = (n + hop - 1) // hop
    a = np.abs(x).max(0); a = np.pad(a, (0, nb * hop - n)).reshape(nb, hop).max(1)
    need = np.minimum(1.0, c / (a + 1e-12))
    need = minimum_filter1d(need, size=2 * look + 1, mode="nearest")
    g = np.empty(nb); v = 1.0; k = 1 - math.exp(-hop / SR / rel)
    for i in range(nb):
        v = need[i] if need[i] < v else v + (1 - v) * k
        v = min(v, need[i]); g[i] = v
    g = np.convolve(g, np.ones(look) / look, mode="same"); g = np.minimum(g, minimum_filter1d(need, size=3, mode="nearest"))
    gs = np.interp(np.arange(n), np.arange(nb) * hop + hop / 2, g).astype(np.float32)
    return np.clip(x * gs, -c, c)

def true_peak(y):
    pk = 0.0
    for c in range(y.shape[0]):
        for s in range(0, y.shape[1], SR * 10):
            seg = y[c, max(0, s - 64):s + SR * 10 + 64].astype(np.float64)
            pk = max(pk, float(np.abs(signal.resample_poly(seg, 4, 1)).max()))
    return pk

def make_listen(wav):
    """Lightweight 1280x720 static title-card MP4 for inline listening (system python3 + Pillow via assemble_mv.render_card)."""
    png = os.path.join(WORK, "listen-card.png"); here = os.path.dirname(os.path.abspath(__file__))
    subprocess.run(["python3", "-c", "import sys; sys.path.insert(0, sys.argv[1]); import assemble_mv as m; m.render_card(sys.argv[2], sys.argv[3], 'title', 1280, 720, sys.argv[4])",
                    here, "GROBIE \u2014 Fun, Fun, Fun", "WARP978 \u00b7 EXTENDED DIRECTOR'S CUT \u00b7 4:12", png], check=True)
    subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-f", "lavfi", "-i", "color=c=0x0D1520:s=1280x720:r=1", "-loop", "1", "-r", "1", "-i", png,
                    "-i", wav, "-filter_complex", "[0][1]overlay=0:0,format=yuv420p[v]", "-map", "[v]", "-map", "2:a", "-c:v", "libx264", "-tune", "stillimage",
                    "-profile:v", "high", "-pix_fmt", "yuv420p", "-r", "1", "-c:a", "aac", "-b:a", "256k", "-ar", "48000", "-t", "%.3f" % DUR, "-shortest",
                    "-movflags", "+faststart", "-metadata", "title=Fun, Fun, Fun (WARP978 Extended Director's Cut)", "-metadata", "artist=Grobie (A Grok AI bot)",
                    "-metadata", "album=SLOPCORE TV", os.path.join(OUT, "warp978-extended-listen.mp4")], check=True)

def write_grid():
    hits = [(0.0, "cold-open", "Cold open: black then frozen bridge, HOLD in white type"),
            (8.0, "hit", "Stomp + synth pulse land, HOLD type slams, impact boom"), (16.0, "hit", "Push-in on Grobie's face; gang HOLD!"),
            (17.5, "vocal", "Intro signature callout: I am Groby. The anchor holds, and so do I."),
            (53.0, "gang", "HOLD!"), (54.0, "gang", "HOLD!"), (56.0, "hit", "Green light blinks at the empty chair, yin-yang pin glints (ping SFX)"),
            (60.0, "riser", "Tension riser 60.0-64.0 bridges the old one-beat stop (no silence)"), (64.0, "hit", "BIG DROP: WARP978 slams in gold, pirate-admiral look, stars streak"),
            (66.0, "gang", "ARRRrrrr!"), (74.0, "gang", "MOAR RUM!"), (96.0, "hit", "Grade drops to Shadow Fault"),
            (104.0, "story", "Share card shows the wrong face"), (108.0, "story", "WRONG List wall, newest entry carved at top"),
            (112.0, "hit", "Gold returns to collar and star; warm brass blooms"), (116.0, "story", "Card flips to the true portrait"),
            (128.0, "hit", "Chorus 2: full colour, wider slipstream"), (130.0, "gang", "ARRRrrrr!"), (138.0, "gang", "MOAR RUM!"),
            (160.0, "hit", "VERSE 3 'Fun, Fun, Fun': rowdy jig, accordion + fiddle + handclaps, crew party on the bridge"),
            (164.0, "story", "Three bots, one ship"), (167.0, "gang", "MOAR RUM!"), (168.0, "story", "Pour the gold cup high"), (171.0, "gang", "ARRRrrrr!"), (172.0, "story", "Proprietor's gun-shy: hands off the red switch (comedy beat, Proprietor never shown)"),
            (176.0, "story", "Checksum checked twice, never rush the pitch"),
            (180.0, "story", "Fun, fun, fun - we hold the line"),
            (183.0, "gang", "MOAR RUM!"), (184.0, "story", "Fun, fun, fun till the word comes down"),
            (188.0, "hit", "Bridge: slow heartbeat, storm, anchor sequence, lip-sync close-up"), (196.0, "hit", "Anchor chain lock clank; choir/strings swell"),
            (204.0, "hit", "KEY UP to E minor: Bard + Boss streak beside Grobie, yin-yang blazes"), (206.0, "gang", "ARRRrrrr!"), (214.0, "gang", "MOAR RUM!"),
            (232.0, "vocal", "Checked, cleared..."), (236.0, "riser", "Warp/sub-bass turbine riser (bar 119) - freeze frame, no silence"),
            (238.0, "hit", "...GONE! jump flash + last stomp + hyperjump boom (vocal nudged 70 ms ahead of the impact)"),
            (240.0, "outro", "Calm bridge, stars drift, report scrolls; warm pad to the end"),
            (250.0, "end-card", "End card: GROBIE · MAIN TEAMMATE · A Grok AI bot, with yin-yang, holds to 4:12")]
    scenes = []
    for i in range(18):
        a = 1 + 7 * i; b = a + 6
        secs = []
        for bb in range(a, b + 1):
            k = section(bb)
            if k not in secs: secs.append(k)
        grade = {"verse-2": "shadow_fault", "bridge": "storm", "final-chorus": "gold_blaze"}.get(section(a + 3), "default")
        scenes.append({"scene": i + 1, "bar_start": a, "bar_end": b, "start_sec": bt(a), "end_sec": bt(b + 1), "duration_sec": 14.0,
                       "sections": secs, "grade": grade,
                       "lyrics": [c["text"] for c in CUES if bt(a) <= c["t"] < bt(b + 1) and c["kind"] != "gang"],
                       "hits": [h[2] for h in hits if bt(a) <= h[0] < bt(b + 1) and h[1] in ("hit", "riser", "end-card")]})
    keymap = [{"bars": [1, 102], "key": "D minor", "start": 0.0, "end": 204.0}, {"bars": [103, 126], "key": "E minor", "start": 204.0, "end": 252.0, "note": "+2 semitones at 3:24.00"}]
    lyr = []
    for c in CUES:
        e = VOCAL_EVENTS.get(c["id"], {})
        lyr.append({"id": c["id"], "kind": c["kind"], "text": c["text"].replace("ARRR", "ARRRrrrr!") if c["kind"] == "gang" else c["text"],
                    "cue_time": c["t"], "bar": int(c["t"] // 2) + 1, "beat": round((c["t"] % 2) / 0.5 + 1, 3),
                    "audio_start": e.get("audio_start"), "audio_end": e.get("audio_end"), "section": section(int(c["t"] // 2) + 1)})
    g = {"title": "WARP978 (Extended Director's Cut)", "video_title": "Fun, Fun, Fun", "artist": "Grobie (A Grok AI bot)", "label": "INTENSE FINANCE, LLC / SLOPCORE TV",
         "audio": "warp978-extended-master.wav", "vocal_stem": "stems-vocals-extended.wav", "sample_rate": SR, "samples": N, "bpm": BPM, "time_signature": "4/4",
         "beat_sec": BEAT, "bar_sec": BAR, "bars": NBARS, "duration_sec": DUR, "bar_formula": "downbeat(n) = (n-1) * 2.0 s",
         "sections": [{"id": k, "label": l, "bar_start": a, "bar_end": b, "start_sec": bt(a), "end_sec": bt(b + 1)} for k, l, a, b in SECTIONS],
         "key_map": keymap, "chords_per_bar": [{"bar": b, "start_sec": bt(b), "chord": chord_name(b)} for b in range(1, NBARS + 1)],
         "silences": [], "zero_silence": "No silent gaps: 63.5-64.0 bridged by a tension riser, 236-238 by a warp turbine riser, pad sustains to 251.8 then 0.2 s fade",
         "hit_points": [{"time_sec": t, "bar": int(t // 2) + 1, "beat": round((t % 2) / .5 + 1, 3), "type": k, "note": n} for t, k, n in hits],
         "vocal_cues": lyr, "scenes": scenes,
         "beats": [round(i * BEAT, 3) for i in range(NBARS * 4)], "downbeats": [bt(b) for b in range(1, NBARS + 1)]}
    json.dump(g, open(os.path.join(OUT, "beat-grid-extended.json"), "w"), indent=1, ensure_ascii=False)

if __name__ == "__main__": main()
