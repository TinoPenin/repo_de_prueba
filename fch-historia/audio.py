"""Sound for "Facultad de Ciencias Humanas · UNLPam" -> mix.wav (48 kHz stereo, exactly DUR seconds).
Run after events.json exists (build.sh does it):  $LIB/.venv/bin/python audio.py
Voice: one ElevenLabs take (vo/narracion.wav) cut into the clips of js/film.js (CLIPS) and placed at their film times.
Chalk: real recordings cut into grains (foley/lib), one grain chain per stroke. Score: a nylon guitar (physical model)
and a pizzicato bass, arpeggios in 6/8 that start when the Facultad is named; ducked about 17 dB under the voice."""
import sys, os, json
HERE = os.path.dirname(os.path.abspath(__file__)); LIB = os.environ.get('LIB') or os.path.expanduser('~/lemo-opuscar')
sys.path.insert(0, LIB)
import numpy as np, soundfile as sf, soxr
from core.audio import sampler as S, pluck as P
from core.audio.sfx import SR, add, noise, bp, hp, lp, t_, brown, thump

S.seed(11)
rng = np.random.default_rng(7)
EV = json.load(open(os.path.join(HERE, 'events.json')))
DUR = EV['dur']; ev = EV['ev']; N = int(round(DUR * SR))
evs = lambda k: [e for e in ev if e['type'] == k]
first = lambda k: evs(k)[0]
voice, fx, mus = (np.zeros((N, 2), np.float32) for _ in range(3))

def fade(x, a=.004, b=.03):
    n = len(x); a, b = min(int(a * SR), n // 2), min(int(b * SR), n // 2)
    x = x.copy(); x[:a] *= np.linspace(0, 1, a); x[n - b:] *= np.linspace(1, 0, b); return x

# ---------------------------------------------------------------- voice: the take, cut at its pauses
take, sr = sf.read(os.path.join(HERE, 'vo', 'narracion.wav'), dtype='float32')
if take.ndim > 1: take = take.mean(1)
take = hp(soxr.resample(take, sr, SR), 80).astype(np.float32)
take = take / (np.sqrt(np.mean(take[np.abs(take) > .01] ** 2)) + 1e-9) * .1
for e in evs('vo'):
    x = fade(take[int(e['a'] * SR):int(e['b'] * SR)], .01, .08)
    add(voice, x, e['t'], 1.0, 0)
vpres = np.abs(voice[:, 0]); k = int(.25 * SR)
vpres = np.convolve(vpres, np.ones(k) / k, 'same'); vpres = np.clip(vpres / (vpres.max() + 1e-9) * 3, 0, 1)

# ---------------------------------------------------------------- chalk
IDX = json.load(open(os.path.join(HERE, 'foley/lib/index.json')))
strokes = [g for g in IDX if g['kind'] == 'stroke']; taps = [g for g in IDX if g['kind'] == 'tap']
cache = {}
def grain(g):
    if g['file'] not in cache:
        x, sr = sf.read(os.path.join(HERE, 'foley/lib', g['file']), dtype='float32')
        if x.ndim > 1: x = x.mean(1)
        if sr != SR: x = soxr.resample(x, sr, SR)
        cache[g['file']] = x / (np.abs(x).max() + 1e-9)
    return cache[g['file']]
def chalk(d, v, orange=False):
    out = np.zeros(int((d + .06) * SR), np.float32); pos = 0
    while pos < len(out) - int(.03 * SR):
        g = grain(strokes[rng.integers(len(strokes))]); n = min(len(g), len(out) - pos)
        out[pos:pos + n] += fade(g[:n], .006, .02); pos += max(int(.6 * n), int(.04 * SR))
    env = np.ones(len(out)); a = int(.012 * SR); env[:a] = np.linspace(.3, 1, a); env[-int(.05 * SR):] *= np.linspace(1, 0, int(.05 * SR))
    out = out * env
    out = lp(out, 3800) if orange else hp(out, 500)
    return (out * v).astype(np.float32)
for e in evs('chalk'):
    if e['t'] < 0: continue
    d = max(.04, e['d']); size = min(1.0, e['len'] / 700)
    v = (.12 + .32 * size) * (1.25 if e['big'] else .8)
    add(fx, chalk(d, v, e['color'] == 'orange'), e['t'], 1.0, e['pan'])
    if d > .12 and rng.random() < .55:
        add(fx, fade(grain(taps[rng.integers(len(taps))]), .002, .03) * .35 * v, e['t'] - .005, 1.0, e['pan'])

# ---------------------------------------------------------------- room, panel, wipe, taps, thread, bell
room = lp(brown(DUR), 900) * .006; fx[:, 0] += room[:N]; fx[:, 1] += np.roll(room, 997)[:N]
for e in evs('slide'):
    d = e['d']; r = lp(brown(d + .3), 260) * .5; r *= np.sin(np.pi * np.clip(t_(d + .3) / (d + .3), 0, 1)) ** .7
    tick = np.zeros_like(r); per = int(.045 * SR)
    for i in range(0, len(tick) - 400, per): tick[i:i + 300] += np.exp(-np.arange(300) / 40) * .25 * (.5 + .5 * np.sin(np.pi * i / len(tick)))
    add(fx, ((r + lp(tick, 1200)) * .7).astype(np.float32), e['t'], 1.0, .2)
    add(fx, thump(.8, 62) * .7, e['t'] + d, 1.0, .35)
for e in evs('tick') + evs('tap'):
    add(fx, fade(grain(taps[rng.integers(len(taps))]), .002, .03) * (.45 if e.get('big') else .3), e['t'], 1.0, 0)
e = first('wipe'); d = e['d']
w = bp(noise(d + .1), 280, 2200) * .22; w *= np.sin(np.pi * np.clip(t_(d + .1) / (d + .1), 0, 1)) ** 1.2 * (1 + .35 * np.sin(2 * np.pi * 2.2 * t_(d + .1)))
add(fx, w.astype(np.float32), e['t'], 1.0, 0)
e = first('thread'); add(fx, chalk(e['d'], .34, True), e['t'], 1.0, 0)
e = first('bell'); d = 2.2
b = (np.sign(np.sin(2 * np.pi * 980 * t_(d))) * .3 + np.sin(2 * np.pi * 1960 * t_(d)) * .2) * (.6 + .4 * np.sin(2 * np.pi * 24 * t_(d)))
b = lp(bp(b, 600, 3000), 2000) * np.minimum(1, t_(d) / .05) * np.exp(-np.maximum(0, t_(d) - 1.7) / .15) * .05
add(fx, S.room(np.stack([b, b], 1).astype(np.float32), size=.7, mix=.6)[:, 0], e['t'], 1.0, .5)

# ---------------------------------------------------------------- score: nylon guitar arpeggios in 6/8, pizzicato bass
def gt(t, p, dur=2.5, v=.6, pan=0, g=1.0, **kw):
    if 0 <= t < DUR: add(mus, P.pluck('nylon_guitar', p, dur, v, **kw), t, g, pan)
def bs(t, p, dur=1.2, v=.7, g=1.0):
    if 0 <= t < DUR: add(mus, P.pluck('upright_bass_pizz', p, dur, v), t, g, 0)
CH = {'Am': ['A2', 'E3', 'A3', 'C4', 'E4', 'C4'], 'F': ['F2', 'C3', 'F3', 'A3', 'C4', 'A3'], 'C': ['C3', 'G3', 'C4', 'E4', 'G4', 'E4'],
      'G': ['G2', 'D3', 'G3', 'B3', 'D4', 'B3'], 'E': ['E2', 'B2', 'E3', 'G#3', 'B3', 'G#3'], 'Dm': ['D3', 'A3', 'D4', 'F4', 'A4', 'F4']}
BASS = {'Am': 'A1', 'F': 'F1', 'C': 'C2', 'G': 'G1', 'E': 'E1', 'Dm': 'D2'}
def bars(t0, t1, prog, bar=2.1, v=.42):
    """one 6/8 bar per chord: six arpeggio notes, the bass on beats 1 and 4"""
    t, i = t0, 0
    while t < t1 - .3:
        c = prog[i % len(prog)]
        for k, p in enumerate(CH[c]): gt(t + k * bar / 6, p, 1.8, v * (1.1 if k == 0 else .85), -.3 + .12 * k, .9)
        bs(t, BASS[c], 1.0, .6, .8); bs(t + bar / 2, BASS[c], .8, .45, .7)
        t += bar; i += 1
    return t
p0 = first('pluck')['t']                                     # "Ciencias Humanas" written: the first chord
gt(p0, 'A2', 4, .7, 0, 1.0); gt(p0 + .02, 'E4', 3.5, .45, .2, .7); gt(p0 + .04, 'A4', 3.5, .4, -.2, .6)
strike = first('strike')['t']; back = evs('slide')[1]['t']
t = bars(p0 + 2.1, strike - .2, ['Am', 'F', 'C', 'G'])
gt(strike, 'D2', 3, .7, 0, .9); bs(strike, 'D1', 2.0, .7, .9)      # the intervention: one low, dark note
t = bars(strike + 1.6, back, ['Dm', 'Am', 'C', 'G'], v=.4)       # with democracy the harmony opens again
th = first('thread')['t']
for k, p in enumerate(['A3', 'C4', 'E4', 'A4', 'C5']): gt(th + k * .28, p, 2.0, .45 + .04 * k, -.3 + .15 * k, .8)
t = bars(th + 1.7, first('bell')['t'] - 1.0, ['F', 'C', 'G', 'Am'], v=.38)
tb = first('bell')['t'] + .3                                     # the close: A minor rolled slowly, then A major left ringing
for k, p in enumerate(['A2', 'E3', 'A3', 'C#4', 'E4', 'A4']): gt(tb + k * .22, p, 4.0, .55, -.25 + .1 * k, .9)
bs(tb, 'A1', 3.0, .7, .9)

mus = S.room(mus, size=.45, mix=.22)
duck = (1 - .86 * vpres)[:, None]
mix = voice * 1.0 + fx * .9 + mus * .8 * duck
def lufs(x):
    from scipy.signal import lfilter
    b1, a1 = [1.53512485958697, -2.69169618940638, 1.19839281085285], [1, -1.69065929318241, .73248077421585]
    b2, a2 = [1, -2, 1], [1, -1.99004745483398, .99007225036621]
    y = lfilter(b2, a2, lfilter(b1, a1, x, axis=0), axis=0); blk = int(.4 * SR); hop = int(.1 * SR)
    ms = np.array([np.mean(np.sum(y[i:i + blk] ** 2, 1)) for i in range(0, len(y) - blk, hop)])
    l = -.691 + 10 * np.log10(ms + 1e-12); ms = ms[l > -70]; l0 = -.691 + 10 * np.log10(ms.mean()) - 10
    ms = ms[-.691 + 10 * np.log10(ms + 1e-12) > l0]; return -.691 + 10 * np.log10(ms.mean())
def limit2(x, ceil, look=.004):
    from scipy.ndimage import maximum_filter1d, uniform_filter1d
    n = int(look * SR); m = maximum_filter1d(np.abs(x).max(1), size=2 * n + 1)
    g = uniform_filter1d(np.minimum(1, ceil / np.maximum(m, 1e-9)), size=n); return x * g[:, None]
stems = {'voice': voice, 'chalk+fx': fx * .9, 'score': mus * .8 * duck}
raw = {k: lufs(v.astype(np.float64)) for k, v in stems.items()}
for _ in range(4):
    mix *= 10 ** ((-16 - lufs(mix)) / 20); mix = limit2(mix, .6)
over = soxr.resample(mix, SR, SR * 4); tp = 20 * np.log10(np.abs(over).max() + 1e-12)
if tp > -2.0: mix *= 10 ** ((-2.0 - tp) / 20)
mix = mix[:N].astype(np.float32)
if len(mix) < N: mix = np.pad(mix, ((0, N - len(mix)), (0, 0)))
sf.write(os.path.join(HERE, 'mix.wav'), mix, SR, subtype='PCM_24')
over = soxr.resample(mix, SR, SR * 4)
print(f'mix.wav  {DUR:.2f} s  {lufs(mix):.1f} LUFS  true peak {20 * np.log10(np.abs(over).max()):.1f} dBFS')
g0 = lufs(mix) - lufs((voice + fx * .9 + mus * .8 * duck).astype(np.float64))
print('stems (relative, LUFS):', {k: round(v + g0, 1) for k, v in raw.items()})
