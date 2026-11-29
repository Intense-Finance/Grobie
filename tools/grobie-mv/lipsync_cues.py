#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
# lipsync_cues.py - frame-accurate viseme timeline for Grobie from Rhubarb Lip Sync (MIT) cues + vocal-stem RMS.
# Output JSON: per-frame viseme (Rhubarb/Preston-Blair 9 shapes A-H,X), mouth aperture 0..1, RMS dBFS, lead_active.
import argparse, json, subprocess, numpy as np
AP = {"A": 0.04, "B": 0.28, "C": 0.55, "D": 0.95, "E": 0.6, "F": 0.32, "G": 0.18, "H": 0.45, "X": 0.0}
DESC = {"A": "closed lips (M, B, P)", "B": "slightly open, teeth (K, S, T, EE)", "C": "open (EH, AE)", "D": "wide open (AA)",
        "E": "slightly rounded (AO, ER)", "F": "puckered (UW, OW, W)", "G": "teeth on lip (F, V)", "H": "tongue up (L)", "X": "rest / silence"}
ap = argparse.ArgumentParser(description=__doc__)
ap.add_argument("--rhubarb", required=True); ap.add_argument("--audio", required=True); ap.add_argument("--grid", required=True)
ap.add_argument("--fps", type=int, default=24); ap.add_argument("--out", required=True); ap.add_argument("--duration", type=float)
a = ap.parse_args()
grid = json.load(open(a.grid)); D = a.duration or float(grid["duration_sec"]); F = int(round(D * a.fps))
raw = subprocess.run(["ffmpeg", "-v", "error", "-i", a.audio, "-ac", "1", "-ar", "48000", "-f", "f32le", "-"], capture_output=True, check=True).stdout
x = np.frombuffer(raw, np.float32); hop = 48000 // a.fps
rms = np.array([np.sqrt(np.mean(x[i * hop:(i + 1) * hop] ** 2) + 1e-12) for i in range(F)]); rdb = 20 * np.log10(rms)
thr = rdb.max() - 32; norm = np.clip((rdb - thr) / 26.0, 0, 1)
rh = json.load(open(a.rhubarb))["mouthCues"]
vis = ["X"] * F
for c in rh:
    for f in range(int(round(c["start"] * a.fps)), min(F, int(round(c["end"] * a.fps)))): vis[f] = c["value"]
lead = np.zeros(F, bool); who = [None] * F
for c in grid["vocal_cues"]:
    if c["kind"] == "gang" or c["audio_start"] is None: continue
    for f in range(int(c["audio_start"] * a.fps), min(F, int(np.ceil(c["audio_end"] * a.fps)) + 1)): lead[f] = True; who[f] = c["id"]
frames = []
for f in range(F):
    v = vis[f] if (lead[f] and rdb[f] > thr) else "X"
    aper = round(float(AP[v] * (0.55 + 0.45 * norm[f])), 3) if v != "X" else 0.0
    frames.append([f, round(f / a.fps, 4), v, aper, round(float(rdb[f]), 1), bool(lead[f]), who[f]])
# light smoothing of aperture (2-frame attack/decay) for natural motion, never across hard closures
ap_arr = np.array([fr[3] for fr in frames])
sm = ap_arr.copy()
for i in range(1, F): sm[i] = ap_arr[i] if ap_arr[i] > sm[i - 1] or frames[i][2] == "A" else 0.55 * ap_arr[i] + 0.45 * sm[i - 1]
for i in range(F): frames[i][3] = round(float(sm[i]), 3)
out = {"source_audio": a.audio, "generator": "Rhubarb Lip Sync 1.13.0 (MIT) --extendedShapes GHX + RMS gate (lead cues from beat grid)",
       "fps": a.fps, "frames_total": F, "duration_sec": D, "viseme_set": DESC, "aperture_by_viseme": AP,
       "columns": ["frame", "time_sec", "viseme", "aperture", "rms_dbfs", "lead_active", "cue_id"], "frames": frames,
       "rhubarb_cues": rh, "stats": {v: sum(1 for fr in frames if fr[2] == v) for v in AP}}
json.dump(out, open(a.out, "w"), separators=(",", ":"))
print("frames", F, "lead-active", int(lead.sum()), "visemes", out["stats"])
