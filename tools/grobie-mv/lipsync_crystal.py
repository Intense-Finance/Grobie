#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
# lipsync_crystal.py - crystal-safe mouth sync for Grobie's translucent glass face (CPU, no generative model, no weights).
# Moves the REAL pixels of the lower lip/jaw with a smooth sub-pixel geometric warp (cv2.remap, bicubic) driven by the
# viseme/aperture timeline from lipsync_cues.py, and lifts the warm inner-mouth glow additively. Nothing is repainted or
# inpainted, so the facets, refraction and circuit lines stay sharp (unlike Wav2Lip/SadTalker-style face regeneration).
"""
lipsync_crystal.py --clip close-up.mp4 --cues lipsync-cues-extended.json --song-start 188.0 \
                   --mouth 645,402,100,40 [--ref-time 7.0] [--audio song.wav] [--out out.mp4] [--max-open 0.55] [--duration SEC]
--mouth  cx,cy,w,h of the mouth (lip seam centre, lip width, lip height) on the frame at --ref-time.
The mouth is re-found on every frame by template matching around the reference, so slow head moves are followed.
"""
import argparse, json, math, subprocess, sys, numpy as np, cv2
ROUND = {"E": 0.9, "F": 0.78, "B": 1.04, "C": 1.06, "D": 1.0, "G": 1.02, "H": 1.0, "A": 1.0, "X": 1.0}
ap = argparse.ArgumentParser(description="Crystal-safe mouth sync", formatter_class=argparse.RawDescriptionHelpFormatter, epilog=__doc__)
ap.add_argument("--clip", required=True); ap.add_argument("--cues", required=True); ap.add_argument("--song-start", type=float, required=True)
ap.add_argument("--mouth", required=True); ap.add_argument("--ref-time", type=float, default=0.0); ap.add_argument("--audio")
ap.add_argument("--out", required=True); ap.add_argument("--max-open", type=float, default=0.55, help="max jaw drop as a fraction of lip width")
ap.add_argument("--glow", type=float, default=0.55); ap.add_argument("--duration", type=float); ap.add_argument("--debug", action="store_true", help="draw the tracked mouth box"); ap.add_argument("--crf", type=int, default=16)
a = ap.parse_args()
cx0, cy0, mw, mh = [float(v) for v in a.mouth.split(",")]
cues = json.load(open(a.cues)); fps_c = cues["fps"]; frames = cues["frames"]
cap = cv2.VideoCapture(a.clip); fps = cap.get(cv2.CAP_PROP_FPS) or 24.0; W = int(cap.get(3)); H = int(cap.get(4)); n = int(cap.get(7))
if a.duration: n = min(n, int(round(a.duration * fps)))
cap.set(cv2.CAP_PROP_POS_FRAMES, int(round(a.ref_time * fps))); ok, ref = cap.read(); cap.set(cv2.CAP_PROP_POS_FRAMES, 0)
if not ok: sys.exit("cannot read reference frame")
tw, th = int(mw * 2.2), int(mh * 3.2)
tx0, ty0 = int(cx0 - tw / 2), int(cy0 - th * 0.55)
tmpl = cv2.cvtColor(ref[ty0:ty0 + th, tx0:tx0 + tw], cv2.COLOR_BGR2GRAY)
mw0, mh0 = mw, mh; log = []
# ---- pre-pass: frame-by-frame multi-scale tracking outward from the reference frame (follows push-ins / pull-outs)
allf = []
while True:
    ok, f0 = cap.read()
    if not ok or len(allf) >= n: break
    allf.append(cv2.cvtColor(f0, cv2.COLOR_BGR2GRAY))
cap.set(cv2.CAP_PROP_POS_FRAMES, 0); n = len(allf)
def face_mask(shape, cx, cy, mw):
    m = np.zeros(shape, np.uint8)
    cv2.rectangle(m, (int(cx - 1.5 * mw), int(cy - 1.9 * mw)), (int(cx + 1.5 * mw), int(cy + 0.45 * mw)), 255, -1)
    # keep the lips themselves out of the feature set (they will be animated; the source mouth is closed anyway)
    cv2.ellipse(m, (int(cx), int(cy)), (int(mw * 0.6), int(mw * 0.25)), 0, 0, 360, 0, -1); return m
def propagate(order):
    """Similarity-transform tracking (KLT optical flow + RANSAC partial affine) from the reference frame; handles push-ins."""
    cx, cy, sc = cx0, cy0, 1.0; prev_g = allf[ri]
    pts = cv2.goodFeaturesToTrack(prev_g, 400, 0.01, 6, mask=face_mask(prev_g.shape, cx, cy, mw0))
    out = {}
    for j in order:
        g = allf[j]
        nxt, st, _ = cv2.calcOpticalFlowPyrLK(prev_g, g, pts, None, winSize=(21, 21), maxLevel=3)
        back, st2, _ = cv2.calcOpticalFlowPyrLK(g, prev_g, nxt, None, winSize=(21, 21), maxLevel=3)
        ok = (st.ravel() == 1) & (st2.ravel() == 1) & (np.linalg.norm((back - pts).reshape(-1, 2), axis=1) < 1.0)
        M, inl = cv2.estimateAffinePartial2D(pts[ok], nxt[ok], method=cv2.RANSAC, ransacReprojThreshold=2.0) if ok.sum() >= 8 else (None, None)
        if M is not None:
            cx, cy = M[0, 0] * cx + M[0, 1] * cy + M[0, 2], M[1, 0] * cx + M[1, 1] * cy + M[1, 2]; sc *= math.hypot(M[0, 0], M[1, 0])
        out[j] = ((cx, cy), sc, int(ok.sum()))
        prev_g = g; pts = nxt[ok].reshape(-1, 1, 2)
        if len(pts) < 120:  # re-seed features around the current mouth estimate
            pts = cv2.goodFeaturesToTrack(g, 400, 0.01, 6, mask=face_mask(g.shape, cx, cy, mw0 * sc))
    return out
ri = min(n - 1, int(round(a.ref_time * fps))); track = [None] * n; track[ri] = ((cx0, cy0), 1.0, 999)
for rng in (range(ri - 1, -1, -1), range(ri + 1, n)):
    for j, v in propagate(list(rng)).items(): track[j] = v
enc = subprocess.Popen(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}", "-r", str(fps), "-i", "-"] +
                       (["-ss", "%.4f" % a.song_start, "-t", "%.4f" % (n / fps), "-i", a.audio, "-map", "0:v", "-map", "1:a", "-c:a", "aac", "-b:a", "256k"] if a.audio else []) +
                       ["-c:v", "libx264", "-crf", str(a.crf), "-preset", "medium", "-profile:v", "high", "-pix_fmt", "yuv420p", "-movflags", "+faststart", a.out],
                       stdin=subprocess.PIPE)
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
for i in range(n):
    ok, fr = cap.read()
    if not ok: break
    (cx, cy), prev_s, _q = track[i]; mw, mh = mw0 * prev_s, mh0 * prev_s
    t_song = a.song_start + i / fps; k = min(len(frames) - 1, int(round(t_song * fps_c)))
    vis, aper = frames[k][2], frames[k][3]
    drop = aper * a.max_open * mw * 0.5          # lower-lip / jaw travel in px
    rs = ROUND.get(vis, 1.0)
    # weight field: strongest on the lower lip, fading to the chin and to the mouth corners (Gaussian), zero above the seam
    dx = (xx - cx) / (mw * 0.75); below = np.clip((yy - cy) / (mh * 0.5), 0, None)
    wgt = np.exp(-dx ** 2) * np.where(yy >= cy, np.exp(-np.clip(below - 1.0, 0, None) ** 2 / 6.0), 0).astype(np.float32)
    mapy = yy - drop * wgt * np.clip(below, 0, 1) ** 0.6
    mapx = xx - (xx - cx) * (rs - 1.0) * np.exp(-dx ** 2) * np.exp(-((yy - cy) / mh) ** 2)
    out = cv2.remap(fr, mapx.astype(np.float32), mapy.astype(np.float32), cv2.INTER_CUBIC, borderMode=cv2.BORDER_REFLECT)
    if drop > 0.5 and a.glow > 0:  # warm inner glow in the opened gap (additive, keeps the crystal texture visible)
        glow = np.zeros_like(out, np.float32); ax = (int(mw * 0.36 * rs), int(max(1, drop * 0.55)))
        cv2.ellipse(glow, (int(cx), int(cy + drop * 0.45)), ax, 0, 0, 360, (60, 150, 255), -1)
        glow = cv2.GaussianBlur(glow, (0, 0), max(1.5, drop * 0.25)) * a.glow * min(1.0, aper * 1.5)
        out = np.clip(out.astype(np.float32) + glow, 0, 255).astype(np.uint8)
    if a.debug: cv2.rectangle(out, (int(cx - mw / 2), int(cy - mh / 2)), (int(cx + mw / 2), int(cy + mh / 2)), (0, 0, 255), 1)
    enc.stdin.write(out.tobytes()); log.append((i, round(t_song, 3), vis, aper, round(cx, 1), round(cy, 1), round(prev_s, 3)))
enc.stdin.close(); enc.wait(); print("wrote", a.out, "frames", len(log)); [print("track", l) for l in log[::24]]
