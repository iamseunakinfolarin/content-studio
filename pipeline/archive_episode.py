"""Pack a finished episode for the library.

  python3 pipeline/archive_episode.py <episode folder> <app> <order> <item>

<app>, <order> and <item> say which order line this episode answers. For an
episode made before orders existed, give: - - <number>.

Writes two zips into <episode folder>/build/archive/, named with the episode's label:
  <label>.zip         what an app needs: videos, poster, answers, episode.json, captions.json, series.json
  <label>_layers.zip  the layers, each in its own folder: stills, clips, voice, audio, answers,
                      plus production.json, script.md and captions.json
Every path inside begins with the label, so each app decides where to unpack.
Prints one entry for library/index.json; fill in the two "url" values after uploading.
Format: docs/formats.md.
"""
import json, os, re, sys, hashlib, subprocess, datetime, shutil

if len(sys.argv) != 5: sys.exit(__doc__)
ep = os.path.abspath(sys.argv[1]); app, order, item = sys.argv[2], sys.argv[3], int(sys.argv[4])
STUDIO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
parts = os.path.relpath(ep, os.path.join(STUDIO, 'library')).split(os.sep)
if parts[0] == '..' or len(parts) != 3: sys.exit('the episode must be at library/<subject>/<series>/episode-NN')
subject = parts[0]
E = json.load(open(os.path.join(ep, 'episode.json')))
slug = lambda s: re.sub(r'[^a-z0-9]+', '-', s.lower()).strip('-')
label = f"{subject}_{item:03d}_{E['series']}_e{E['number']:02d}_{slug(E['title'])}"
apps = json.load(open(os.path.join(STUDIO, 'apps.json')))['apps']
may_take = sorted(a for a, v in apps.items() if subject in v['subjects'])
if app != '-' and app not in may_take: sys.exit(f'"{app}" may not take {subject}')
rules = json.load(open(os.path.join(STUDIO, 'subjects', subject, 'rulebook.json')))
out = os.path.join(ep, 'build', 'archive'); os.makedirs(out, exist_ok=True)

def members(dirs, files):
    got = []
    for d in dirs:
        for base, _, names in os.walk(os.path.join(ep, d)):
            got += [os.path.relpath(os.path.join(base, n), ep) for n in names if not n.startswith('.')]
    got += [f for f in files if os.path.exists(os.path.join(ep, f))]
    return sorted(got)

def pack(kind, name, dirs, files, extra=()):
    path = os.path.join(out, name)
    if os.path.exists(path): os.remove(path)
    stage = os.path.join(out, '.stage'); shutil.rmtree(stage, ignore_errors=True)
    top = os.path.join(stage, label); got = members(dirs, files)
    for m in got:
        os.makedirs(os.path.dirname(os.path.join(top, m)), exist_ok=True)
        os.link(os.path.join(ep, m), os.path.join(top, m))
    for src, dst in extra:
        if os.path.exists(src): shutil.copy(src, os.path.join(top, dst)); got.append(dst)
    # -0: the media is already compressed
    subprocess.run(['zip', '-q', '-0', '-X', path, '-@'], input='\n'.join(os.path.join(label, m) for m in sorted(got)), text=True, cwd=stage, check=True)
    shutil.rmtree(stage)
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for block in iter(lambda: f.read(1 << 20), b''): h.update(block)
    return {'kind': kind, 'file': name, 'bytes': os.path.getsize(path), 'sha256': h.hexdigest(), 'files': len(got), 'root': label,
            'where': {'store': 'higgsfield', 'url': ''}}

need = [E['video'], E['poster'], 'captions.json', E['answers_file']]
missing = [p for p in need if not os.path.exists(os.path.join(ep, p))]
if missing: sys.exit('missing: ' + ', '.join(missing))
episode = pack('episode', label + '.zip', ['video', 'answers'], ['episode.json', 'captions.json'], [(os.path.join(ep, '..', 'series.json'), 'series.json')])
layers = pack('layers', label + '_layers.zip', ['stills', 'clips', 'voice', 'audio', 'answers'], ['production.json', 'script.md', 'captions.json'])
print(json.dumps({'label': label, 'subject': subject, 'series': E['series'], 'episode': E['number'], 'title': E['title'], 'language': E.get('locale', 'en'),
                  'status': 'held' if rules.get('hold_all_episodes') else 'ready',
                  'ordered_by': None if app == '-' else {'app': app, 'order': order, 'item': item},
                  'apps': may_take, 'archived': datetime.date.today().isoformat(), 'higgsfield_folder': '', 'packages': [episode, layers]}, indent=1, ensure_ascii=False))
