"""Pack a finished episode for safe keeping.

  python3 production/archive_episode.py <episode folder> <number on the story list>

Writes two zips into <episode folder>/build/archive/, named with the episode's label:
  <label>.zip          what the app needs: videos, poster, answers
  <label>_sources.zip  what a later fix needs: stills, clips, voice lines, music
Paths inside are relative to the repository root, so unzipping there puts every
file back where the pipeline expects it. Prints one JSON entry for production/archive.json.
"""
import json, os, re, sys, hashlib, subprocess, datetime

ep = os.path.abspath(sys.argv[1]); num = int(sys.argv[2])
root = subprocess.run(['git', '-C', ep, 'rev-parse', '--show-toplevel'], capture_output=True, text=True, check=True).stdout.strip()
rel = os.path.relpath(ep, root)
E = json.load(open(os.path.join(ep, 'episode.json')))
slug = lambda s: re.sub(r'[^a-z0-9]+', '-', s.lower()).strip('-')
label = f"{num:03d}_{E['series']}_e{E['number']:02d}_{slug(E['title'])}"
out = os.path.join(ep, 'build', 'archive'); os.makedirs(out, exist_ok=True)

def files(*dirs):
    got = []
    for d in dirs:
        for base, _, names in os.walk(os.path.join(ep, d)):
            got += [os.path.relpath(os.path.join(base, n), root) for n in sorted(names) if not n.startswith('.')]
    return sorted(got)

def pack(name, members):
    path = os.path.join(out, name)
    if os.path.exists(path): os.remove(path)
    # -0: the media is already compressed
    subprocess.run(['zip', '-q', '-0', '-X', path, '-@'], input='\n'.join(members), text=True, cwd=root, check=True)
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for block in iter(lambda: f.read(1 << 20), b''): h.update(block)
    return {'file': name, 'bytes': os.path.getsize(path), 'sha256': h.hexdigest(), 'files': len(members), 'url': ''}

need = [os.path.join(rel, E['video']), os.path.join(rel, E['poster'])]
missing = [p for p in need if not os.path.exists(os.path.join(root, p))]
if missing: sys.exit('missing: ' + ', '.join(missing))
episode = pack(label + '.zip', files('video', 'answers'))
sources = pack(label + '_sources.zip', files('stills', 'clips', 'voice', 'audio'))
print(json.dumps({'label': label, 'number': num, 'series': E['series'], 'episode': E['number'], 'slug': E['slug'], 'title': E['title'],
                  'folder': rel, 'archived': datetime.date.today().isoformat(), 'higgsfield_folder': '', 'episode_zip': episode, 'sources_zip': sources}, indent=1))
