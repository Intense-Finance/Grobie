#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
# qa_warp978_audio.py - objective QA for the WARP978 master (duration, LUFS/TP via ffmpeg, section RMS, silences, Whisper).
# Needs faster-whisper, numpy and soundfile. Set GROBIE_WHISPER_HOME to a folder that holds (or will receive) the small.en model.
import sys, os, json, re, subprocess, numpy as np, soundfile as sf
D = sys.argv[1] if len(sys.argv) > 1 else "./warp978-out"
wav = os.path.join(D, "warp978-master.wav"); grid = json.load(open(os.path.join(D, "beat-grid.json")))
rep = {}
pr = json.loads(subprocess.run(["ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", wav], capture_output=True, text=True).stdout)
s = pr["streams"][0]; rep["ffprobe"] = {k: s.get(k) for k in ("codec_name", "sample_rate", "channels", "bits_per_sample", "duration_ts", "duration")}
e = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", wav, "-af", "ebur128=peak=true", "-f", "null", "-"], capture_output=True, text=True).stderr
summ = e[e.rfind("Summary:"):]
g = lambda k: float(re.search(k + r":\s+(-?[\d.]+)", summ).group(1))
rep["ebur128"] = {"integrated_lufs": g("I"), "lra_lu": g("LRA"), "true_peak_dbtp": g("Peak")}
a = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", wav, "-af", "astats=measure_perchannel=none", "-f", "null", "-"], capture_output=True, text=True).stderr
rep["astats"] = {k: re.findall(k + r": (-?[\w.]+)", a)[-1] for k in ("Peak level dB", "RMS level dB", "Number of samples")}
x, sr = sf.read(wav, dtype="float32"); m = np.abs(x).max(1)
rep["samples"] = len(x); rep["duration_sec"] = len(x) / sr; rep["clipped_samples_at_0dBFS"] = int((m >= 0.99997).sum())
rep["sample_peak_dbfs"] = round(20 * np.log10(m.max()), 2)
def rms(a, b):
    seg = x[int(a * sr):int(b * sr)]; v = np.sqrt(np.mean(seg ** 2)) if len(seg) else 0; return round(20 * np.log10(v + 1e-12), 1)
def pk(a, b): return round(20 * np.log10(np.abs(x[int(a * sr):int(b * sr)]).max() + 1e-12), 1)
rep["section_rms_dbfs"] = {s["id"]: rms(s["start_sec"], s["end_sec"]) for s in grid["sections"]}
rep["silence_checks"] = {"bar32_beat4_63.50-64.00_rms": rms(63.505, 63.995), "bar32_beat4_peak": pk(63.505, 63.995),
                         "bar105_208.00-210.00_rms": rms(208.005, 209.995), "bar105_peak": pk(208.005, 209.995),
                         "last_10ms_peak": pk(223.99, 224.0)}
rep["hit_checks"] = {str(t): {"pre_0.5s_rms": rms(t - 0.5, t), "post_0.5s_rms": rms(t, t + 0.5), "post_peak": pk(t, t + 0.25)} for t in (8.0, 64.0, 176.0, 210.0)}
# Whisper intelligibility (vocal stem + full master spot checks)
from faster_whisper import WhisperModel
WHISPER_HOME = os.environ.get("GROBIE_WHISPER_HOME", os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "grobie-voice", "models", "hf"))
os.environ.setdefault("HF_HOME", WHISPER_HOME)
mdl = WhisperModel("small.en", device="cpu", compute_type="int8", download_root=os.path.join(WHISPER_HOME, "hub"))
vx, _ = sf.read(os.path.join(D, "stems-vocals.wav"), dtype="float32")
def wh(sig, a, b):
    seg = sig[int(a * sr):int(b * sr)].mean(1)
    seg = seg[:len(seg) // 3 * 3]; seg16 = seg.reshape(-1, 3).mean(1).astype(np.float32)
    segs, _ = mdl.transcribe(seg16, language="en", beam_size=5, vad_filter=False)
    return " ".join(s.text.strip() for s in segs)
checks = [("cold open", 0, 8), ("intro signature", 17.0, 23.9), ("verse1 l1-2", 23.6, 31.9), ("verse1 l3-4", 31.6, 39.9), ("verse1 l7-8", 47.6, 55.9),
          ("prechorus", 55.6, 63.5), ("chorus1 a", 63.6, 71.9), ("chorus1 b", 79.6, 87.9), ("verse2 a", 95.6, 103.9),
          ("bridge signature", 159.8, 168.0), ("bridge sung", 167.6, 175.9), ("chorus2 a", 127.6, 135.9), ("chorus2 b", 143.6, 151.9), ("final chorus a", 175.6, 183.9), ("final chorus b", 191.6, 199.9), ("final chorus end", 199.6, 207.95), ("gone", 209.6, 211.9), ("outro", 211.8, 224.0)]
rep["whisper_vocal_stem"] = {n: wh(vx, a, b) for n, a, b in checks}
rep["whisper_full_master"] = {n: wh(x, a, b) for n, a, b in checks }
json.dump(rep, open(os.path.join(D, "qa-report.json"), "w"), indent=1, default=float); print(json.dumps(rep, indent=1, default=float))
