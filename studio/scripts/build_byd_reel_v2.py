"""Build the BYD Atto 2 reel v2. Run: .venv/bin/python -I scripts/build_byd_reel_v2.py [--preview]

v2: cuts come ONLY from measured silences (every spoken word kept), B-roll is anchored to raw-clip times,
so the picture follows what is being said. Same grade / sound / caption look as v1.
"""
import json, math, os, subprocess, sys, wave
import numpy as np

sys.path.insert(0, os.path.dirname(__file__))
import byd_atto2_edl_v2 as E

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
RAW = os.path.join(ROOT, "raw/rs-works-alto")
WORK = os.path.join(ROOT, "work/byd_v2")
FONTS = os.path.join(ROOT, "brand/fonts")
OUT = os.path.join(ROOT, "renders/asadautos_byd_atto2_reel_v2.mp4")
FPS = 30
W, H = 1080, 1920          # design size: captions/graphics are laid out on this grid
UHD = "--4k60" in sys.argv  # 2160x3840 @ 60 fps delivery
VW, VH = (2160, 3840) if UHD else (W, H)
OUT_FPS = 60 if UHD else FPS
VOICE_GAIN = 1.4           # client: voice +40%
if UHD:
    WORK = os.path.join(ROOT, "work/byd_v2_4k")
    OUT = OUT.replace(".mp4", "_4k60.mp4")
SR = 48000
PREVIEW = "--preview" in sys.argv
if PREVIEW:
    OUT = OUT.replace(".mp4", "_preview.mp4")
os.makedirs(WORK, exist_ok=True)
os.makedirs(os.path.dirname(OUT), exist_ok=True)
MAIN = E.MAIN
HOOK_HEADLINE = E.HOOK_HEADLINE
END_CARD = E.END_CARD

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


def q(t):
    return round(t * FPS) / FPS


# ---------- 1. kept regions (raw) and raw->output map ----------
sil = []
for ln in open(os.path.join(ROOT, E.SILENCES_FILE)):
    ln = ln.strip()
    if ln:
        a, b = ln.split()[0].split("-")
        sil.append((float(a), float(b)))


def minus_silences(a, b):
    out, cur = [], a
    for s0, s1 in sil:
        c0, c1 = s0 + E.KEEP_AIR, s1 - E.KEEP_AIR
        if c1 <= cur or c0 >= b or c1 - c0 < 0.12:
            continue
        if c0 > cur:
            out.append((cur, c0))
        cur = max(cur, c1)
    if b > cur:
        out.append((cur, b))
    return out


regions = [(q(E.HOOK[0]), q(E.HOOK[1]))]
for a, b in E.BODY:
    regions += [(q(x), q(y)) for x, y in minus_silences(a, b)]
regions = [r for r in regions if r[1] - r[0] >= 1 / FPS]
rmap = []  # (raw_a, raw_b, out_a)
t_out = 0.0
for a, b in regions:
    rmap.append((a, b, t_out))
    t_out += round((b - a) * FPS) / FPS
voice_end = t_out
hook_end = rmap[0][2] + (rmap[0][1] - rmap[0][0])


def to_out(t, body_only=True):
    """raw time -> output time (body regions only; times inside a removed pause snap to the next kept frame)."""
    rr = rmap[1:] if body_only else rmap
    for a, b, o in rr:
        if t < a:
            return o
        if t <= b:
            return o + (t - a)
    return voice_end


def raw_main_at(o):
    for a, b, oo in rmap:
        if oo - 1e-6 <= o < oo + (b - a) - 1e-6:
            return a + (o - oo)
    return rmap[-1][1]


# ---------- picture pieces in output time ----------
ov = []  # (out_from, out_to, src, src_in)
for fa, fb, src, sin in E.BROLL:
    o0, o1 = q(to_out(fa)), q(to_out(fb))
    if o1 > o0:
        ov.append((o0, o1, MAIN if src == "MAIN" else src, sin))
ov.sort()
zooms = [(q(to_out(a)), q(to_out(b)), z) for a, b, z in E.ZOOMS]
cuts = {0.0, q(voice_end)}
for a, b, o in rmap:
    cuts.add(q(o))
for o0, o1, *_ in ov:
    cuts |= {o0, o1}
for o0, o1, _ in zooms:
    cuts |= {o0, o1}
cuts = sorted(c for c in cuts if 0 <= c <= voice_end + 1e-6)
pieces = []
for c0, c1 in zip(cuts, cuts[1:]):
    nf = round((c1 - c0) * FPS)
    if nf <= 0:
        continue
    o = next((x for x in ov if x[0] - 1e-6 <= c0 < x[1] - 1e-6), None)
    if o:
        src, sin, z0, z1 = o[2], o[3] + (c0 - o[0]), 1.0, 1.0
    else:
        src, sin = MAIN, raw_main_at(c0)
        z0 = z1 = 1.0
        zz = next((z for z in zooms if z[0] - 1e-6 <= c0 < z[1] - 1e-6), None)
        if zz:
            span = zz[1] - zz[0]
            z0 = round(1 + zz[2] * (c0 - zz[0]) / span, 5)
            z1 = round(1 + zz[2] * (c1 - zz[0]) / span, 5)
    pieces.append(dict(src=src, src_in=round(sin, 4), frames=nf, z0=z0, z1=z1))
# never flash the main clip for a few frames between two cutaways: hold the previous B-roll instead
fixed = []
for p in pieces:
    if fixed and p["src"] == MAIN and p["frames"] < 9 and fixed[-1]["src"] != MAIN and p["z0"] == p["z1"] == 1.0:
        fixed[-1]["frames"] += p["frames"]
        continue
    fixed.append(p)
pieces = fixed
# merge consecutive main pieces that are contiguous in source and both unzoomed (fewer files)
merged = []
for p in pieces:
    m = merged[-1] if merged else None
    if (m and m["src"] == p["src"] and m["z0"] == m["z1"] == p["z0"] == p["z1"] == 1.0
            and abs(m["src_in"] + m["frames"] / FPS - p["src_in"]) < 0.5 / FPS):
        m["frames"] += p["frames"]
    else:
        merged.append(dict(p))
pieces = merged
end_frames = round(END_CARD["dur"] * FPS)
pieces.append(dict(src=END_CARD["source"], src_in=END_CARD["source_in"], frames=end_frames, z0=1, z1=1))
total = voice_end + end_frames / FPS

# B-roll length check
lens = {}
for ln in open(os.path.join(RAW, "broll_info.txt")):
    sp = ln.split()
    lens[sp[0]] = float(sp[1])
for p in pieces:
    if p["src"] != MAIN and p["src_in"] + p["frames"] / FPS > lens.get(p["src"], 1e9) - 0.05:
        raise SystemExit(f"B-roll too short: {p}")
broll_s = sum(o1 - o0 for o0, o1, *_ in ov)
print(f"regions={len(regions)} pieces={len(pieces)} voice={voice_end:.2f}s total={total:.2f}s  B-roll≈{broll_s:.1f}s "
      f"({100*broll_s/voice_end:.0f}% of voiced part)")
if "--plan" in sys.argv:
    for p in pieces:
        print(p)
    raise SystemExit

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
            geo = (f"zoompan=z='{zexpr}':x='iw/2-(iw/zoom/2)':y='ih*0.42-(ih/zoom*0.42)':d=1:s={VW}x{VH}:fps={FPS}")
        else:
            geo = f"scale={VW}:{VH}:flags=lanczos"
        vf = f"{TONEMAP},{GRADE},{geo},setsar=1,format=yuv420p"
        cmd = ["ffmpeg", "-y", "-loglevel", "error", "-ss", f"{p['src_in']:.4f}", "-i", os.path.join(RAW, p["src"]),
               "-an", "-vf", vf, "-frames:v", str(n), "-r", str(FPS),
               "-c:v", "libx264", "-preset", "veryfast" if PREVIEW else "medium", "-crf", "16", "-pix_fmt", "yuv420p", outp]
        run(cmd)
        open(keyf, "w").write(key)
        print(f"  piece {i+1}/{len(pieces)} {p['src']} @{p['src_in']:.2f} {n}f")
video_cat = os.path.join(WORK, "video_cat.mp4")
run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", concat_list, "-c", "copy", video_cat])

# ---------- 3. voice: same regions, 8 ms fades ----------
voice_raw = os.path.join(ROOT, "work/byd/main_48k.wav")
if not os.path.exists(voice_raw):
    run(["ffmpeg", "-y", "-loglevel", "error", "-i", os.path.join(RAW, MAIN), "-vn", "-ac", "1", "-ar", str(SR), voice_raw])
with wave.open(voice_raw) as wf:
    full = np.frombuffer(wf.readframes(wf.getnframes()), dtype=np.int16).astype(np.float32) / 32768
parts = []
fade = int(0.008 * SR)
ramp = np.linspace(0, 1, fade)
for a, b, o in rmap:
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


for at, kind in E.SFX:
    place(kind, to_out(at))
place("whoosh", voice_end - 0.15)  # into end card

with wave.open(voice_clean) as wf:
    vc = np.frombuffer(wf.readframes(wf.getnframes()), dtype=np.int16).astype(np.float32) / 32768
vc = np.pad(vc, (0, max(0, N - len(vc))))[:N]
# duck music under speech (simple envelope follower)
env = np.abs(vc)
k = int(0.15 * SR)
env = np.convolve(env, np.ones(k) / k, mode="same")
duck = 1 - 0.45 * np.clip(env / 0.05, 0, 1)
mix = vc * VOICE_GAIN + music * duck + sfx
from scipy.io import wavfile
mix_f = os.path.join(WORK, "mix_float.wav")
wavfile.write(mix_f, SR, mix.astype(np.float32))
mix_path = os.path.join(WORK, "mix.wav")
# brick-wall limiter at -1 dBFS so the louder voice never clips
run(["ffmpeg", "-y", "-loglevel", "error", "-i", mix_f, "-af", "alimiter=limit=0.891:attack=5:release=60:level=false",
     "-c:a", "pcm_s16le", mix_path])
# stems for outside enhancement, all on the reel's timeline (start at 0:00, same length as the video)
STEMS = os.path.join(ROOT, "renders/byd_v2_stems")
os.makedirs(STEMS, exist_ok=True)
wavfile.write(os.path.join(STEMS, "voice_raw_unprocessed.wav"), SR, np.pad(voice, (0, max(0, N - len(voice))))[:N].astype(np.float32))
wavfile.write(mix_f.replace("mix_float", "voice_float"), SR, (vc * VOICE_GAIN).astype(np.float32))
run(["ffmpeg", "-y", "-loglevel", "error", "-i", mix_f.replace("mix_float", "voice_float"), "-af",
     "alimiter=limit=0.891:attack=5:release=60:level=false", "-c:a", "pcm_s24le", os.path.join(STEMS, "voice_cleaned_plus40.wav")])
wavfile.write(os.path.join(STEMS, "music_and_sfx.wav"), SR, (music * duck + sfx).astype(np.float32))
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
lines = [f"Dialogue: 2,{ass_t(0)},{ass_t(hook_end)},Head,,0,0,0,,{{\\fad(120,200)}}{HOOK_HEADLINE}"]


def cap_y(t):
    for (a, b), y in E.CAP_Y_RANGES:
        if a <= t < b:
            return y
    return E.CAP_Y_DEFAULT


caps = []
for a, b, text in E.CAPTIONS:
    o0, o1 = to_out(a), to_out(b)
    if o1 - o0 < 0.15:
        continue
    caps.append([o0, o1, text, cap_y(a)])
for i in range(len(caps) - 1):  # no gaps/overlaps between consecutive chunks
    if 0 <= caps[i + 1][0] - caps[i][1] < 0.6:
        caps[i][1] = caps[i + 1][0]
    caps[i][1] = min(caps[i][1], caps[i + 1][0])
for o0, o1, text, y in caps:
    words = text.split()
    ww = [max(1, len(x.replace("*", ""))) for x in words]
    cs = int(round((o1 - o0) * 100)) - 2
    ks = [max(1, int(cs * x / sum(ww))) for x in ww]
    txt = []
    for x, kk in zip(words, ks):
        if x.startswith("*") and len(x) > 2 and x.rstrip(".,").endswith("*"):
            tail = x[len(x.rstrip(".,")):]
            txt.append(f"{{\\k{kk}\\1c{LIME}}}{x.rstrip('.,').strip('*')}{{\\1c&H00FFFFFF&}}{tail}")
        else:
            txt.append(f"{{\\k{kk}}}{x}")
    lines.append(f"Dialogue: 1,{ass_t(o0)},{ass_t(o1)},Cap,,0,0,0,,{{\\an5\\pos({W//2},{y})}}" + " ".join(txt))
for at, lab in E.CHIPS:
    st = to_out(at)
    lines.append(f"Dialogue: 3,{ass_t(st)},{ass_t(st + 2.6)},Chip,,0,0,0,,{{\\an5\\move({W//2},1390,{W//2},1366,0,220)\\fad(220,220)}}{lab}")
for at, lab, where in E.TAGS:
    st = to_out(at)
    if where == "top":
        lines.append(f"Dialogue: 3,{ass_t(st)},{ass_t(st + 3.2)},Tag,,0,0,0,,{{\\an7\\pos(70,250)\\fad(250,250)}}{lab}")
    else:
        lines.append(f"Dialogue: 3,{ass_t(st)},{ass_t(st + 2.6)},Tag,,0,0,0,,{{\\an5\\fs50\\move({W//2},1010,{W//2},990,0,220)\\fad(220,220)}}{lab}")
# end card text over the real showroom sign
e0 = voice_end + 0.25
lines.append(f"Dialogue: 2,{ass_t(e0)},{ass_t(total)},End1,,0,0,0,,{{\\an5\\pos({W//2},1150)\\fad(300,0)}}@asadautos.co.pk")
lines.append(f"Dialogue: 2,{ass_t(e0+0.15)},{ass_t(total)},End2,,0,0,0,,{{\\an5\\pos({W//2},1245)\\fad(300,0)}}asadautos.pk")
lines.append(f"Dialogue: 2,{ass_t(e0+0.3)},{ass_t(total)},End3,,0,0,0,,{{\\an5\\pos({W//2},1325)\\fad(300,0)}}Model Town  ·  Nawanshehr  ·  Multan")
ass_path = os.path.join(WORK, "graphics.ass")
open(ass_path, "w").write(header + "\n".join(lines) + "\n")

# ---------- 6. final render ----------
run(["ffmpeg", "-y", "-loglevel", "error", "-i", video_cat, "-i", mix_path,
     "-vf", (f"fps={OUT_FPS}," if OUT_FPS != FPS else "") + f"ass={ass_path}:fontsdir={FONTS}",
     "-map", "0:v", "-map", "1:a", "-c:v", "libx264", "-preset", "veryfast" if PREVIEW else ("medium" if UHD else "slow"), "-crf", "18",
     "-profile:v", "high", "-level", "5.2" if UHD else "4.2", "-pix_fmt", "yuv420p", "-r", str(OUT_FPS),
     "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709",
     "-c:a", "aac", "-b:a", "192k", "-ar", str(SR), "-movflags", "+faststart", "-shortest", OUT])

json.dump(dict(total=total, voice_end=voice_end, regions=rmap, pieces=pieces), open(os.path.join(WORK, "timeline.json"), "w"), indent=1)
print("DONE", OUT, f"{total:.2f}s")
