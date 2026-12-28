"""Assemble any episode from its production.json.

  python3 pipeline/build_episode.py <episode folder> [video] [audio] [final] [manifest]

The subject's rulebook (subjects/<subject>/rulebook.json) supplies what differs
between subjects: the end credit, the source tag, the caption font and the
colour of an on-screen reference. The subject is "subject" in production.json,
or else the folder name under library/.

The episode folder holds production.json plus the media made for it:
  voice/L01-<speaker>.mp3 ... and voice/timings.json (word timings per line)
  clips/<id>.mp4 or stills/<id>.png for each shot
  audio/*.mp3 for music and sound
It writes captions.json, build/timeline.json, and with `final` the two videos
and the poster under video/. With `manifest` it writes episode.json and
answers/answers.json. See docs/runbook.md for the production.json format.
"""
import subprocess, json, sys, os, re

EP = os.path.abspath(sys.argv[1]); STEPS = set(sys.argv[2:])
STUDIO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(EP)
os.makedirs('build', exist_ok=True); os.makedirs('video', exist_ok=True)
P = json.load(open('production.json'))

# ---------- subject ----------
def subject_of():
    if P.get('subject'): return P['subject']
    rel = os.path.relpath(EP, os.path.join(STUDIO, 'library')).split(os.sep)
    if rel[0] == '..': sys.exit('no "subject" in production.json and the episode is not under library/<subject>/')
    return rel[0]
SUBJECT = subject_of()
RULES = json.load(open(os.path.join(STUDIO, 'subjects', SUBJECT, 'rulebook.json')))
CREDIT_LINE, SOURCE_TAG, FONT = RULES['credit_line'], RULES['source_tag'], RULES.get('caption_font', 'Liberation Serif')
rgb = RULES.get('reference_on_screen', {}).get('colour', '#F5D07A').lstrip('#')
REF_COLOUR = '&H' + rgb[4:6] + rgb[2:4] + rgb[0:2] + '&'   # captions want blue-green-red
SHOW_REF = RULES.get('reference_on_screen', {}).get('shown', True)
if RULES.get('honest_line_required') and not P.get('honest_line'): sys.exit(f'{SUBJECT} needs an honest_line')
print('subject', SUBJECT)

def run(a):
    r = subprocess.run(a, capture_output=True, text=True, stdin=subprocess.DEVNULL)
    if r.returncode: print(r.stderr[-2500:]); sys.exit(1)
    return r
def dur(p): return float(run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', p]).stdout)
def lufs(p):
    r = subprocess.run(['ffmpeg', '-nostdin', '-i', p, '-af', 'ebur128=framelog=quiet', '-f', 'null', '-'], capture_output=True, text=True)
    return float(re.findall(r'I:\s+(-?[\d.]+) LUFS', r.stderr)[-1])

# ---------- timeline ----------
LINES = P['lines']; N = len(LINES)
SPK = {i + 1: l.get('speaker', P['storyteller']) for i, l in enumerate(LINES)}
F = {i: f'voice/L{i:02d}-{SPK[i]}.mp3' for i in range(1, N + 1)}
TIM = json.load(open('voice/timings.json'))
W = {i: TIM[os.path.basename(F[i])[:-4]]['words'] for i in F}
L = {i: dur(F[i]) for i in F}
LEAD, TAIL, GAP0 = P.get('lead', 1.3), P.get('tail', 2.6), P.get('gap', 0.45)
t = {}; x = LEAD
for i in range(1, N + 1):
    t[i] = x; x += L[i] + LINES[i - 1].get('gap', GAP0)
END = t[N] + L[N] + TAIL
DUR = END - 0.22
SHOTS = P['shots']; C = {}

def when(ref):
    """A moment on the timeline: ["start"], ["end"], ["line", n, offset],
    ["word", n, word index, offset], ["shot", id, offset], ["shotend", id, offset]."""
    k = ref[0]
    if k == 'start': return 0.0
    if k == 'end': return END
    if k == 'line': return t[ref[1]] + (ref[2] if len(ref) > 2 else 0.0)
    if k == 'word': return t[ref[1]] + W[ref[1]][ref[2]]['start'] + (ref[3] if len(ref) > 3 else -0.15)
    if k == 'shot': return C[ref[1]][0] + (ref[2] if len(ref) > 2 else 0.0)
    if k == 'shotend': return C[ref[1]][1] + (ref[2] if len(ref) > 2 else 0.0)
    raise ValueError(ref)

cuts = [0.0]
for s in SHOTS:
    e = when(s['end']); assert e > cuts[-1] + 0.5, ('shot too short', s)
    C[s['id']] = (cuts[-1], e); cuts.append(e)
assert abs(cuts[-1] - END) < 0.01, 'the last shot must end at ["end"]'
print('END', round(END, 2))
for s in SHOTS:
    a, b = C[s['id']]
    if 'still' in s: print(f"  {s['id']}: {a:6.2f} -> {b:6.2f}  out {b - a:5.2f}  still")
    else:
        src = dur(f"clips/{s.get('clip', s['id'])}.mp4") - 0.05
        print(f"  {s['id']}: {a:6.2f} -> {b:6.2f}  out {b - a:5.2f}  speed x{max(1, (b - a) / src):.2f}")

if 'video' in STEPS:
    FIT = 'scale=720:1280:force_original_aspect_ratio=increase,crop=720:1280'
    with open('build/list.txt', 'w') as f:
        for k, s in enumerate(SHOTS):
            out = C[s['id']][1] - C[s['id']][0]; o = f'build/s{k:02d}.mp4'
            if 'still' in s:
                # a slow push over a still costs no credits
                n = int(out * 24) + 2; z = s.get('zoom', 0.08)
                zexpr = f"1+{z}*on/{n}" if s.get('push', 'in') == 'in' else f"1+{z}-{z}*on/{n}"
                vf = f"scale=1440:2560:force_original_aspect_ratio=increase,crop=1440:2560,zoompan=z='{zexpr}':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d={n}:s=720x1280:fps=24,format=yuv420p"
                run(['ffmpeg', '-nostdin', '-y', '-i', f"stills/{s['still']}.png", '-vf', vf, '-t', f'{out:.3f}', '-an', '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '12', o])
            else:
                clip = f"clips/{s.get('clip', s['id'])}.mp4"; src = dur(clip) - 0.05; ss = s.get('from', 0.0); src -= ss
                if src < out - 0.01:
                    vf = FIT + f',setpts={(out + 0.15) / src:.5f}*PTS,minterpolate=fps=24:mi_mode=blend'; use = src
                else:
                    vf = FIT + ',fps=24'; use = out
                vf += ',tpad=stop_mode=clone:stop_duration=1,format=yuv420p'
                run(['ffmpeg', '-nostdin', '-y', '-ss', f'{ss:.3f}', '-t', f'{use:.3f}', '-i', clip, '-vf', vf, '-t', f'{out:.3f}', '-an',
                     '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '12', o])
            f.write(f"file 's{k:02d}.mp4'\n")
    run(['ffmpeg', '-nostdin', '-y', '-f', 'concat', '-safe', '0', '-i', 'build/list.txt', '-c', 'copy', 'build/all.mp4'])
    print('picture', round(dur('build/all.mp4'), 2))

# ---------- captions ----------
MAXC, MAXL = 46, 25
def chunks(text):
    out, cur = [], ''
    for w in text.split():
        cand = (cur + ' ' + w).strip()
        if len(cand) > MAXC and cur:
            out.append(cur); cur = w
        else:
            cur = cand
            e = w.rstrip('\u201d\u2019')
            if e and ((e[-1] in '.!?' and len(cur) > 22) or (e[-1] in ',:' and len(cur) >= 30)): out.append(cur); cur = ''
    if cur:
        if out and len(cur) < 10 and len(out[-1]) + len(cur) < MAXC + 8: out[-1] += ' ' + cur
        else: out.append(cur)
    return out
def wrap(c):
    if len(c) <= MAXL: return c
    ws = c.split(); best = None
    for i in range(1, len(ws)):
        a, b = ' '.join(ws[:i]), ' '.join(ws[i:])
        sc = abs(len(a) - len(b))
        if best is None or sc < best[0]: best = (sc, a, b)
    return best[1] + '\\N' + best[2]
def ts(s):
    h = int(s // 3600); m = int(s % 3600 // 60); return f'{h}:{m:02d}:{s % 60:05.2f}'
Q = lambda s: '\u201c' + s + '\u201d'

cues, ev, verses = [], [], []
for i in range(1, N + 1):
    parts = [(Q(p['text']) if p.get('ref') else p['text'], p.get('ref')) for p in LINES[i - 1]['parts']]
    verses += [{'ref': p['ref'], 'translation': SOURCE_TAG, 'quoted_text': p['text'], 'line': i} for p in LINES[i - 1]['parts'] if p.get('ref')]
    items = [(c, ref) for text, ref in parts for c in chunks(text)]
    nwords = sum(len(c.split()) for c, _ in items)
    assert nwords == len(W[i]), f'line {i}: the script has {nwords} words, the recording has {len(W[i])}'
    k = 0; starts = []
    for c, _ in items:
        starts.append(t[i] + W[i][k]['start']); k += len(c.split())
    for j, (c, ref) in enumerate(items):
        a = starts[j]; b = starts[j + 1] if j + 1 < len(items) else t[i] + L[i]
        cues.append({'start_ms': round(a * 1000), 'end_ms': round(b * 1000), 'line': i, 'speaker': SPK[i], 'text': c, 'verse_ref': ref})
        txt = wrap(c)
        if ref and SHOW_REF: txt = '{\\fs34\\c' + REF_COLOUR + '}' + ref + '{\\r}\\N' + txt
        ev.append(f'Dialogue: 0,{ts(a)},{ts(b)},Cap,,0,0,0,,{txt}')
TITLE = (0.3, 4.0); CREDIT = (t[N] + L[N] + 0.25, DUR)
SUB = f"Episode {P['number']} \u00b7 {P['title']}"
ev.append(f"Dialogue: 0,{ts(TITLE[0])},{ts(TITLE[1])},Title,,0,0,0,,{{\\fad(500,700)}}{P['series_title']}\\N{{\\fs34\\b0}}{SUB}")
ev.append(f"Dialogue: 0,{ts(CREDIT[0])},{ts(END)},Credit,,0,0,0,,{{\\fad(400,0)}}{P['honest_line']}\\N{CREDIT_LINE}")
tsize = 72 if len(P['series_title']) <= 20 else 60
open('build/cap.ass', 'w').write(f'''[Script Info]
ScriptType: v4.00+
PlayResX: 720
PlayResY: 1280
WrapStyle: 2

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Cap,{FONT},50,&H00FFFFFF,&H00FFFFFF,&H00241A12,&H96000000,-1,0,0,0,100,100,0,0,1,3,2,2,40,40,150,1
Style: Title,{FONT},{tsize},&H00FFFFFF,&H00FFFFFF,&H00241A12,&H96000000,-1,0,0,0,100,100,0,0,1,3,2,8,40,40,170,1
Style: Credit,{FONT},30,&H00FFFFFF,&H00FFFFFF,&H00241A12,&H96000000,0,0,0,0,100,100,0,0,1,2,1,2,40,40,160,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
''' + '\n'.join(ev) + '\n')
json.dump({'version': 1, 'locale': 'en', 'duration_ms': round(DUR * 1000),
           'note': 'Cue times are measured against the episode video. Each cue is one caption screen; split text into at most two lines when rendering.',
           'cues': cues}, open('captions.json', 'w'), indent=1, ensure_ascii=False)
json.dump({'t': t, 'L': L, 'cuts': cuts, 'END': END, 'duration': DUR}, open('build/timeline.json', 'w'), indent=1)

# ---------- audio ----------
if 'audio' in STEPS:
    inp, fc, vo, bg = [], [], [], []
    def add(path, loop=False):
        if loop: inp.extend(['-stream_loop', '-1'])
        inp.extend(['-i', path]); return sum(1 for a in inp if a == '-i') - 1
    FM = 'aformat=sample_rates=44100:channel_layouts=stereo'
    for i in range(1, N + 1):
        k = add(F[i]); g = -22.0 - lufs(F[i])
        fc.append(f'[{k}:a]{FM},volume={g:.1f}dB,adelay={int(t[i] * 1000)}:all=1[v{i}]'); vo.append(f'[v{i}]')
    fc.append(''.join(vo) + f'amix=inputs={N}:normalize=0,asplit=2[voice][key]')
    mus = []
    for j, m in enumerate(P.get('music', [])):
        a, b = when(m.get('from', ['start'])), when(m.get('to', ['end'])); b = min(b, a + dur(m['file'])); ln = b - a
        # "tail": use the end of the track, so its own ending lands where the cue ends
        ss = max(0.0, dur(m['file']) - ln) if m.get('align') == 'tail' else 0.0
        fi, fo = m.get('fade_in', 1.5), m.get('fade_out', 3.0)
        k = add(m['file'])
        fc.append(f"[{k}:a]{FM},atrim={ss:.2f}:{ss + ln:.2f},asetpts=PTS-STARTPTS,afade=t=in:d={fi},afade=t=out:st={ln - fo:.2f}:d={fo},volume={m.get('level', -42.0) - lufs(m['file']):.1f}dB,adelay={int(a * 1000)}:all=1[m{j}]")
        mus.append(f'[m{j}]')
    if mus:
        fc.append(''.join(mus) + f'amix=inputs={len(mus)}:normalize=0[mus0];[mus0][key]sidechaincompress=threshold=0.02:ratio=6:attack=60:release=700[mus]')
    else:
        fc.append('[key]anullsink;anullsrc=r=44100:cl=stereo,atrim=0:1[mus]')
    for j, y in enumerate(P.get('sound', [])):
        a = when(y['from']); k = add(y['file'], loop=not y.get('once'))
        ln = min(y.get('max', 6.0), dur(y['file'])) if y.get('once') else max(0.5, when(y['to']) - a)
        fd = min(y.get('fade', 0.6), ln / 3); fin = '' if y.get('once') else f'afade=t=in:d={fd:.2f},'
        fc.append(f"[{k}:a]{FM},atrim=0:{ln:.2f},{fin}afade=t=out:st={ln - fd:.2f}:d={fd:.2f},volume={y.get('level', -42.0) - lufs(y['file']):.1f}dB,adelay={int(a * 1000)}:all=1[s{j}]")
        bg.append(f'[s{j}]')
    fc.append('[voice][mus]' + ''.join(bg) + f'amix=inputs={2 + len(bg)}:normalize=0,volume=7.5dB,alimiter=limit=0.84:attack=5:release=80:level=disabled,atrim=0:{END:.2f}[out]')
    run(['ffmpeg', '-nostdin', '-y'] + inp + ['-filter_complex', ';'.join(fc), '-map', '[out]', '-c:a', 'pcm_s16le', 'build/mix.wav'])
    print('mix', round(dur('build/mix.wav'), 2), 'LUFS', lufs('build/mix.wav'))

if 'final' in STEPS:
    fade = f'fade=t=in:d=0.6,fade=t=out:st={END - 1.25:.2f}:d=1.0'
    common = ['-af', f'afade=t=out:st={END - 1.4:.2f}:d=1.2', '-t', f'{DUR:.2f}', '-c:v', 'libx264', '-preset', 'medium', '-pix_fmt', 'yuv420p',
              '-maxrate', '2500k', '-bufsize', '5000k', '-c:a', 'aac', '-b:a', '160k', '-movflags', '+faststart']
    for name, vf, crf in (('video/episode-app-clean.mp4', fade, '21'), ('video/episode-master-captioned.mp4', 'ass=build/cap.ass,' + fade, '19')):
        run(['ffmpeg', '-nostdin', '-y', '-i', 'build/all.mp4', '-i', 'build/mix.wav', '-vf', vf] + common + ['-crf', crf, name])
        print(name, round(dur(name), 2), os.path.getsize(name) // 1024, 'KB')
    run(['ffmpeg', '-nostdin', '-y', '-i', f"stills/{P['poster_still']}.png", '-vf', 'scale=720:1280:force_original_aspect_ratio=increase,crop=720:1280', '-q:v', '3', 'video/poster.jpg'])

if 'manifest' in STEPS:
    slugify = lambda s: re.sub(r'[^a-z0-9]+', '-', s.lower()).strip('-')
    scenes = [{'number': k + 1, 'slug': s.get('slug', f"shot-{s['id']}"), 'start_ms': round(C[s['id']][0] * 1000), 'end_ms': round(min(C[s['id']][1], DUR) * 1000),
               'clip': f"clips/{s.get('clip', s['id'])}.mp4" if 'still' not in s else '', 'still': f"stills/{s.get('still', s.get('scene_still', s.get('clip', s['id'])))}.png"} for k, s in enumerate(SHOTS)]
    answers = []
    for k, a in enumerate(P['answers']):
        sl = a.get('slug') or slugify(a['question']); f = f'answers/A{k + 1:02d}-{sl}.mp3'
        answers.append({'id': f'A{k + 1:02d}', 'slug': sl, 'question': a['question'], 'storyteller': P['storyteller'], 'audio': f,
                        'duration_ms': round(dur(f) * 1000), 'verse_refs': a['verse_refs'], 'transcript': a['text']})
    ep = {'version': 1, 'series': P['series'], 'slug': P['slug'], 'number': P['number'], 'title': P['title'], 'series_title': P['series_title'],
          'description': P['description'], 'honest_line': P['honest_line'], 'translation_credit': CREDIT_LINE, 'bible_ref': P['bible_ref'],
          'storyteller': P['storyteller'], 'locale': 'en', 'is_free': P['is_free'], 'duration_ms': round(DUR * 1000),
          'video': 'video/episode-app-clean.mp4', 'video_master_captioned': 'video/episode-master-captioned.mp4', 'poster': 'video/poster.jpg', 'captions': 'captions.json',
          'title_card': {'start_ms': 300, 'end_ms': 4000, 'title': P['series_title'], 'subtitle': SUB},
          'end_credit': {'start_ms': round(CREDIT[0] * 1000), 'end_ms': round(DUR * 1000)},
          'verses': verses, 'questions': [a['slug'] for a in answers], 'answers_file': 'answers/answers.json', 'scenes': scenes}
    json.dump(ep, open('episode.json', 'w'), indent=1, ensure_ascii=False)
    json.dump({'version': 1, 'answers': answers}, open('answers/answers.json', 'w'), indent=1, ensure_ascii=False)
    print('manifest', len(verses), 'quotations,', len(answers), 'answers,', len(scenes), 'scenes')
