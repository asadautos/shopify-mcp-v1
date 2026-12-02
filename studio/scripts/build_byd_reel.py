"""Build the BYD Atto 2 reel from the EDL. Run: .venv/bin/python scripts/build_byd_reel.py [--preview]

Steps: per-piece HDR->SDR grade + zoom (1080x1920) -> concat -> voice chain -> music + SFX -> captions/graphics -> MP4.
"""
import json, math, os, subprocess, sys
import numpy as np

sys.path.insert(0, os.path.dirname(__file__))
from byd_atto2_edl import SEGMENTS, END_CARD, MAIN, HOOK_HEADLINE

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
RAW = os.path.join(ROOT, "raw/rs-works-alto")
WORK = os.path.join(ROOT, "work/byd")
FONTS = os.path.join(ROOT, "brand/fonts")
OUT = os.path.join(ROOT, "renders/asadautos_byd_atto2_reel_v1.mp4")
FPS = 30
W, H = 1080, 1920
SR = 48000
PREVIEW = "--preview" in sys.argv
os.makedirs(WORK, exist_ok=True)
os.makedirs(os.path.dirname(OUT), exist_ok=True)

TONEMAP = ("zscale=tin=arib-std-b67:pin=bt2020:min=bt2020nc:t=linear:npl=203,format=gbrpf32le,"
           "zscale=p=bt709,tonemap=tonemap=mobius:param=0.35:desat=0,zscale=t=bt709:m=bt709:r=tv,format=yuv420p")
GRADE = ("eq=saturation=0.85:contrast=1.04:gamma=1.02,"
         "colorbalance=rs=-0.02:bs=0.02:rm=-0.06:gm=0.01:bm=0.04:rh=-0.04:bh=0.03,"
         "curves=all='0/0.02 0.5/0.5 0.9/0.89 1/0.96'")


def run(cmd):
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        print(r.stderr[-3000:])
        raise SystemExit("FAILED: " + " ".join(cmd[:6]))
    return r


def q(t):  # quantise to frame grid
    return round(t * FPS) / FPS


# ---------- 1. build piece list (video pieces + output timeline) ----------
pieces = []   # dict(src, src_in, frames, zoom_from, zoom_to)
timeline = []  # per segment: out_start, out_end
t_out = 0.0
for si, s in enumerate(SEGMENTS):
    a, b = q(s["a"]), q(s["b"])
    seg_frames = round((b - a) * FPS)
    s["_a"], s["_b"], s["_out"] = a, b, t_out
    overrides = sorted(s.get("video", []))
    cuts = [a]
    for (fa, fb, src, sin) in overrides:
        cuts += [q(fa), q(fb)]
    cuts.append(b)
    cuts = sorted(set(c for c in cuts if a <= c <= b))
    zoom = s.get("zoom", 0)
    done = 0
    for c0, c1 in zip(cuts, cuts[1:]):
        nf = round((c1 - c0) * FPS)
        if nf <= 0:
            continue
        ov = next((o for o in overrides if q(o[0]) <= c0 < q(o[1]) - 1e-6), None)
        if ov:
            src = MAIN if ov[2] == "MAIN" else ov[2]
            sin = ov[3] + (c0 - q(ov[0]))
        else:
            src, sin = MAIN, c0
        z0 = 1 + zoom * done / seg_frames
        z1 = 1 + zoom * (done + nf) / seg_frames
        # zoom only on main-clip pieces (B-roll stays still-framed)
        if src != MAIN or ov:
            z0 = z1 = 1.0
        pieces.append(dict(src=src, src_in=sin, frames=nf, z0=z0, z1=z1, seg=si))
        done += nf
    t_out += seg_frames / FPS
    s["_out_end"] = t_out
voice_end = t_out
end_frames = round(END_CARD["dur"] * FPS)
pieces.append(dict(src=END_CARD["source"], src_in=END_CARD["source_in"], frames=end_frames, z0=1, z1=1, seg=-1))
total = voice_end + end_frames / FPS
print(f"segments={len(SEGMENTS)} pieces={len(pieces)} voice={voice_end:.2f}s total={total:.2f}s")

# ---------- 2. render video pieces ----------
concat_list = os.path.join(WORK, "pieces.txt")
with open(concat_list, "w") as cl:
    for i, p in enumerate(pieces):
        outp = os.path.join(WORK, f"p{i:03d}.mp4")
        cl.write(f"file '{outp}'\n")
        key = json.dumps(p, sort_keys=True) + TONEMAP + GRADE + str(PREVIEW)
        keyf = outp + ".key"
        if os.path.exists(outp) and os.path.exists(keyf) and open(keyf).read() == key:
            continue
        n = p["frames"]
        if p["z0"] != 1 or p["z1"] != 1:
            # smooth push-in on the 4K source, centred slightly above middle (keeps face in frame)
            zexpr = f"{p['z0']}+({p['z1']}-{p['z0']})*on/{max(n-1,1)}"
            geo = (f"zoompan=z='{zexpr}':x='iw/2-(iw/zoom/2)':y='ih*0.42-(ih/zoom*0.42)':d=1:s={W}x{H}:fps={FPS}")
        else:
            geo = f"scale={W}:{H}:flags=lanczos"
        vf = f"{TONEMAP},{GRADE},{geo},setsar=1,format=yuv420p"
        cmd = ["ffmpeg", "-y", "-loglevel", "error", "-ss", f"{p['src_in']:.4f}", "-i", os.path.join(RAW, p["src"]),
               "-an", "-vf", vf, "-frames:v", str(n), "-r", str(FPS),
               "-c:v", "libx264", "-preset", "veryfast" if PREVIEW else "medium", "-crf", "16", "-pix_fmt", "yuv420p", outp]
        run(cmd)
        open(keyf, "w").write(key)
        print(f"  piece {i+1}/{len(pieces)} {p['src']} @{p['src_in']:.2f} {n}f")
video_cat = os.path.join(WORK, "video_cat.mp4")
run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", concat_list, "-c", "copy", video_cat])

# ---------- 3. voice: cut segments with 8 ms fades, then clean + level ----------
voice_raw = os.path.join(WORK, "main_48k.wav")
if not os.path.exists(voice_raw):
    run(["ffmpeg", "-y", "-loglevel", "error", "-i", os.path.join(RAW, MAIN), "-vn", "-ac", "1", "-ar", str(SR), voice_raw])
import wave
with wave.open(voice_raw) as wf:
    full = np.frombuffer(wf.readframes(wf.getnframes()), dtype=np.int16).astype(np.float32) / 32768
parts = []
fade = int(0.008 * SR)
ramp = np.linspace(0, 1, fade)
for s in SEGMENTS:
    a, b = s["_a"], s["_b"]
    n = round((b - a) * FPS) * SR // FPS
    x = full[int(round(a * SR)): int(round(a * SR)) + n].copy()
    x[:fade] *= ramp
    x[-fade:] *= ramp[::-1]
    parts.append(x)
voice = np.concatenate(parts)
voice = np.concatenate([voice, np.zeros(end_frames * SR // FPS, np.float32)])


def write_wav(path, x, ch=1):
    x = np.clip(x, -1, 1)
    with wave.open(path, "w") as wf:
        wf.setnchannels(ch); wf.setsampwidth(2); wf.setframerate(SR)
        wf.writeframes((x * 32767).astype(np.int16).tobytes())


voice_cut = os.path.join(WORK, "voice_cut.wav")
write_wav(voice_cut, voice)
voice_clean = os.path.join(WORK, "voice_clean.wav")
run(["ffmpeg", "-y", "-loglevel", "error", "-i", voice_cut, "-af",
     "highpass=f=85,afftdn=nf=-28:tn=1,equalizer=f=3000:t=q:w=1.2:g=2.5,equalizer=f=250:t=q:w=1:g=-2,"
     "acompressor=threshold=-22dB:ratio=3:attack=8:release=120:makeup=4,"
     "loudnorm=I=-14:TP=-1.5:LRA=7", "-ar", str(SR), voice_clean])

# ---------- 4. original music bed + SFX (synthesised here, royalty-free) ----------
rng = np.random.default_rng(7)
N = int(total * SR)
t = np.arange(N) / SR
bpm = 92.0
beat = 60 / bpm


def note(f):
    return 440 * 2 ** ((f - 69) / 12)


chords = [[60, 64, 67, 71], [57, 60, 64, 67], [53, 57, 60, 64], [55, 59, 62, 65]]  # Cmaj7 Am7 Fmaj7 G7
bar = 4 * beat
pad = np.zeros(N, np.float32)
bass = np.zeros(N, np.float32)
for k in range(int(total / bar) + 2):
    c = chords[k % 4]
    s0 = int(k * bar * SR); s1 = min(N, int((k + 1) * bar * SR) + int(0.3 * SR))
    if s0 >= N:
        break
    tt = np.arange(s1 - s0) / SR
    env = np.minimum(1, tt / 0.6) * np.minimum(1, np.maximum(0, (bar + 0.3 - tt)) / 0.5)
    for m in c:
        f = note(m)
        pad[s0:s1] += (np.sin(2 * np.pi * f * tt) * 0.6 + np.sin(2 * np.pi * f * 2.001 * tt) * 0.15) * env * 0.12
    fb = note(c[0] - 24)
    for bt in range(4):
        b0 = int(bt * beat * SR)
        if b0 >= len(tt):
            break
        bt_t = tt[b0:] - tt[b0]
        benv = np.exp(-bt_t * 3.0)
        seg = np.sin(2 * np.pi * fb * bt_t) * benv * 0.35
        bass[s0 + b0: s0 + b0 + len(seg)] += seg[: N - (s0 + b0)]
kick = np.zeros(N, np.float32)
hat = np.zeros(N, np.float32)
kl = int(0.25 * SR); kt = np.arange(kl) / SR
kick_s = np.sin(2 * np.pi * (45 + 60 * np.exp(-kt * 30)) * kt) * np.exp(-kt * 12) * 0.5
hl = int(0.05 * SR)
for i in range(int(total / beat) + 1):
    p0 = int(i * beat * SR)
    if p0 + kl < N and i % 2 == 0:
        kick[p0:p0 + kl] += kick_s
    h0 = int((i + 0.5) * beat * SR)
    if h0 + hl < N:
        hn = rng.standard_normal(hl) * np.exp(-np.arange(hl) / SR * 90) * 0.06
        hat[h0:h0 + hl] += np.diff(np.concatenate([[0], hn]))
music = pad + bass + kick + hat
# simple low-pass for warmth
from scipy.signal import butter, sosfiltfilt
music = sosfiltfilt(butter(2, 2800, btype="low", fs=SR, output="sos"), music.astype(np.float64)).astype(np.float32)
music /= (np.max(np.abs(music)) + 1e-9)
# level: bed under voice, lift on end card, fade in/out
gain = np.full(N, 0.14, np.float32)
e0 = int(voice_end * SR)
gain[e0:] = np.linspace(0.14, 0.45, N - e0)
gain[:int(0.8 * SR)] *= np.linspace(0, 1, int(0.8 * SR))
gain[-int(1.2 * SR):] *= np.linspace(1, 0, int(1.2 * SR))
music *= gain

sfx = np.zeros(N, np.float32)


def place(kind, at):
    i0 = int(at * SR)
    if kind == "whoosh":
        L = int(0.45 * SR); tt = np.arange(L) / SR
        nz = rng.standard_normal(L)
        from scipy.signal import butter, sosfilt
        out = np.zeros(L)
        for j in range(0, L, 512):  # sweeping band-pass
            fc = 600 + 3500 * math.sin(math.pi * j / L)
            sos = butter(2, [fc * 0.7, min(fc * 1.4, 20000)], btype="band", fs=SR, output="sos")
            out[j:j + 512] = sosfilt(sos, nz[j:j + 512])
        env = np.sin(np.pi * tt / tt[-1]) ** 2
        s_ = out * env * 0.10
    elif kind == "tick":
        L = int(0.06 * SR); tt = np.arange(L) / SR
        s_ = np.sin(2 * np.pi * 2200 * tt) * np.exp(-tt * 120) * 0.10
    else:  # pop
        L = int(0.12 * SR); tt = np.arange(L) / SR
        s_ = np.sin(2 * np.pi * (500 + 900 * np.exp(-tt * 40)) * tt) * np.exp(-tt * 35) * 0.12
    j1 = min(N, i0 + len(s_))
    sfx[i0:j1] += s_[: j1 - i0]


for s in SEGMENTS:
    for kind, d in s.get("sfx", []):
        place(kind, s["_out"] + d)
place("whoosh", voice_end - 0.15)  # into end card

with wave.open(voice_clean) as wf:
    vc = np.frombuffer(wf.readframes(wf.getnframes()), dtype=np.int16).astype(np.float32) / 32768
vc = np.pad(vc, (0, max(0, N - len(vc))))[:N]
# duck music under speech (simple envelope follower)
env = np.abs(vc)
k = int(0.15 * SR)
env = np.convolve(env, np.ones(k) / k, mode="same")
duck = 1 - 0.45 * np.clip(env / 0.05, 0, 1)
mix = vc + music * duck + sfx
mix_path = os.path.join(WORK, "mix.wav")
write_wav(mix_path, mix)
music_only = os.path.join(WORK, "music_bed.wav")
write_wav(music_only, music / 0.14 * 0.5)

# ---------- 5. captions + graphics (ASS) ----------
def ass_t(x):
    x = max(0, x)
    h = int(x // 3600); m = int(x % 3600 // 60); s_ = x % 60
    return f"{h}:{m:02d}:{s_:05.2f}"


LIME = "&H0030D5C6"  # #C6D530 in ASS BGR
header = f"""[Script Info]
ScriptType: v4.00+
PlayResX: {W}
PlayResY: {H}
WrapStyle: 2
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Cap,AA Mont ExtraBold,66,&H00FFFFFF,&H50B4B4B4,&H00101010,&H78000000,0,0,0,0,100,100,0,0,1,3.2,1.5,5,60,60,0,1
Style: Head,AA Mont Black,84,&H00FFFFFF,&H00FFFFFF,&H00101010,&H64000000,0,0,0,0,100,100,0,0,1,4,2,8,70,70,235,1
Style: Chip,AA Mont ExtraBold,46,&H00111111,&H00111111,{LIME},&H00000000,0,0,0,0,100,100,2,0,3,16,0,5,0,0,0,1
Style: Tag,AA Mont Bold,42,{LIME},{LIME},&H00101010,&H64000000,0,0,0,0,100,100,1,0,1,2.5,1,5,0,0,0,1
Style: End1,AA Mont Black,70,&H00FFFFFF,&H00FFFFFF,&H00101010,&H64000000,0,0,0,0,100,100,0,0,1,4,2,5,0,0,0,1
Style: End2,AA Mont ExtraBold,56,{LIME},{LIME},&H00101010,&H64000000,0,0,0,0,100,100,0,0,1,3.5,1.5,5,0,0,0,1
Style: End3,AA Mont Bold,40,&H00FFFFFF,&H00FFFFFF,&H00101010,&H64000000,0,0,0,0,100,100,1,0,1,3,1,5,0,0,0,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
CAP_Y = 905   # just under the chin (face sits in the top ~40% of frame in this footage)
lines = []
for s in SEGMENTS:
    if s.get("hook"):
        lines.append(f"Dialogue: 2,{ass_t(s['_out'])},{ass_t(s['_out_end'])},Head,,0,0,0,,{{\\fad(120,200)}}{HOOK_HEADLINE}")
        continue
    o0, o1 = s["_out"], s["_out_end"]
    chunks = [c.strip() for c in s["text"].split("/") if c.strip()]
    weights = [max(1, len(c.replace("*", ""))) for c in chunks]
    tot = sum(weights)
    cur = o0
    for c, wgt in zip(chunks, weights):
        d = (o1 - o0) * wgt / tot
        words = c.split()
        ww = [max(1, len(x.replace("*", ""))) for x in words]
        cs = int(round(d * 100)) - 2
        ks = [max(1, int(cs * x / sum(ww))) for x in ww]
        txt = []
        for x, kk in zip(words, ks):
            if x.startswith("*") and x.endswith("*") and len(x) > 2:
                txt.append(f"{{\\k{kk}\\1c{LIME}}}{x.strip('*')}{{\\1c&H00FFFFFF&}}")
            else:
                txt.append(f"{{\\k{kk}}}{x}")
        lines.append(f"Dialogue: 1,{ass_t(cur)},{ass_t(cur + d)},Cap,,0,0,0,,{{\\an5\\pos({W//2},{s.get('cap_y', CAP_Y)})}}" + " ".join(txt))
        cur += d
    if s.get("chip"):
        lab, dl = s["chip"]
        st = o0 + dl
        en = min(st + 2.6, o1 + 1.2)
        # rises straight up 24 px while fading in (no diagonal moves)
        lines.append(f"Dialogue: 3,{ass_t(st)},{ass_t(en)},Chip,,0,0,0,,{{\\an5\\move({W//2},1390,{W//2},1366,0,220)\\fad(220,220)}}{lab}")
    if s.get("tag"):
        lab, dl = s["tag"]
        st = o0 + dl
        en = min(o1 + 0.3, st + 3.4)
        if lab.startswith("Model"):
            lines.append(f"Dialogue: 3,{ass_t(st)},{ass_t(en)},Tag,,0,0,0,,{{\\an7\\pos(70,250)\\fad(250,250)}}{lab}")
        else:
            lines.append(f"Dialogue: 3,{ass_t(st)},{ass_t(en)},Tag,,0,0,0,,{{\\an5\\fs50\\move({W//2},1010,{W//2},990,0,220)\\fad(220,220)}}{lab}")
# end card text over the real showroom sign
e0 = voice_end + 0.25
lines.append(f"Dialogue: 2,{ass_t(e0)},{ass_t(total)},End1,,0,0,0,,{{\\an5\\pos({W//2},1150)\\fad(300,0)}}@asadautos.co.pk")
lines.append(f"Dialogue: 2,{ass_t(e0+0.15)},{ass_t(total)},End2,,0,0,0,,{{\\an5\\pos({W//2},1245)\\fad(300,0)}}asadautos.pk")
lines.append(f"Dialogue: 2,{ass_t(e0+0.3)},{ass_t(total)},End3,,0,0,0,,{{\\an5\\pos({W//2},1325)\\fad(300,0)}}Model Town  ·  Nawanshehr  ·  Multan")
ass_path = os.path.join(WORK, "graphics.ass")
open(ass_path, "w").write(header + "\n".join(lines) + "\n")

# ---------- 6. final render ----------
run(["ffmpeg", "-y", "-loglevel", "error", "-i", video_cat, "-i", mix_path,
     "-vf", f"ass={ass_path}:fontsdir={FONTS}",
     "-map", "0:v", "-map", "1:a", "-c:v", "libx264", "-preset", "veryfast" if PREVIEW else "slow", "-crf", "18",
     "-profile:v", "high", "-level", "4.2", "-pix_fmt", "yuv420p", "-r", str(FPS),
     "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709",
     "-c:a", "aac", "-b:a", "192k", "-ar", str(SR), "-movflags", "+faststart", "-shortest", OUT])

# timeline report for checks
rep = [dict(i=i, out=round(s["_out"], 2), out_end=round(s["_out_end"], 2), raw=[s["_a"], s["_b"]],
            text=(s["text"] or "HOOK").replace("/", "|")) for i, s in enumerate(SEGMENTS)]
json.dump(dict(total=total, voice_end=voice_end, segments=rep), open(os.path.join(WORK, "timeline.json"), "w"), indent=1)
print("DONE", OUT, f"{total:.2f}s")
