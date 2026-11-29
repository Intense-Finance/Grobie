#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
# qa_warp978_extended.py - objective QA for the WARP978 Extended Director's Cut (4:12); adds zero-silence silencedetect proof (duration, LUFS/TP via ffmpeg, section RMS, silences, Whisper).
# Needs faster-whisper, numpy and soundfile. Set GROBIE_WHISPER_HOME to a folder that holds (or will receive) the small.en model.
import sys, os, json, re, subprocess, numpy as np, soundfile as sf
D = sys.argv[1] if len(sys.argv) > 1 else "./warp978-out"
wav = os.path.join(D, "warp978-extended-master.wav"); grid = json.load(open(os.path.join(D, "beat-grid-extended.json")))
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
sd = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", wav, "-af", "silencedetect=noise=-45dB:d=0.25", "-f", "null", "-"], capture_output=True, text=True).stderr
rep["silencedetect_-45dB_0.25s"] = {"silence_start": re.findall(r"silence_start: (-?[\d.]+)", sd), "silence_end": re.findall(r"silence_end: (-?[\d.]+)", sd)}
rep["zero_silence_pass"] = not rep["silencedetect_-45dB_0.25s"]["silence_start"]
rep["gap_fill_rms_dbfs"] = {"0.00-0.50": rms(0, 0.5), "63.50-64.00": rms(63.5, 64.0), "236.00-238.00": rms(236.0, 238.0), "251.00-251.80": rms(251.0, 251.8), "251.80-252.00": rms(251.8, 252.0)}
rep["hit_checks"] = {str(t): {"pre_0.5s_rms": rms(t - 0.5, t), "post_0.5s_rms": rms(t, t + 0.5), "post_peak": pk(t, t + 0.25)} for t in (8.0, 64.0, 160.0, 204.0, 238.0)}
# Whisper intelligibility (vocal stem + full master spot checks)
from faster_whisper import WhisperModel
WHISPER_HOME = os.environ.get("GROBIE_WHISPER_HOME", os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "grobie-voice", "models", "hf"))
os.environ.setdefault("HF_HOME", WHISPER_HOME)
mdl = WhisperModel("small.en", device="cpu", compute_type="int8", download_root=os.path.join(WHISPER_HOME, "hub"))
vx, _ = sf.read(os.path.join(D, "stems-vocals-extended.wav"), dtype="float32")
def wh(sig, a, b):
    seg = sig[int(a * sr):int(b * sr)].mean(1)
    seg = seg[:len(seg) // 3 * 3]; seg16 = seg.reshape(-1, 3).mean(1).astype(np.float32)
    segs, _ = mdl.transcribe(seg16, language="en", beam_size=5, vad_filter=False, no_speech_threshold=None, condition_on_previous_text=False)
    return " ".join(s.text.strip() for s in segs)
checks = [("cold open", 0, 8), ("intro signature", 17.0, 23.9), ("verse1 l1-2", 23.6, 31.9), ("chorus1 a", 63.6, 71.9), ("chorus2 b", 143.6, 151.9),
          ("verse3 160-164", 159.7, 164.0), ("verse3 164-168", 163.7, 168.0), ("verse3 168-172", 167.7, 172.0), ("verse3 172-176", 171.7, 176.0),
          ("verse3 176-180", 175.7, 180.0), ("verse3 180-184", 179.7, 184.0), ("verse3 184-188", 183.7, 188.0),
          ("bridge signature", 187.8, 196.0), ("bridge sung", 195.6, 203.9), ("final chorus a", 203.6, 211.9), ("final chorus end", 227.6, 235.95),
          ("gone", 237.6, 239.9), ("outro", 239.8, 252.0)]
rep["whisper_vocal_stem"] = {n: wh(vx, a, b) for n, a, b in checks}
rep["whisper_full_master"] = {n: wh(x, a, b) for n, a, b in checks }
json.dump(rep, open(os.path.join(D, "qa-report-extended.json"), "w"), indent=1, default=float); print(json.dumps(rep, indent=1, default=float))
