"""Orders: check one, and keep its status.

  python3 pipeline/orders.py check orders/<app>/<order>.json
  python3 pipeline/orders.py set   orders/<app>/<order>.json <item> <status> [reason]
  python3 pipeline/orders.py show  orders/<app>/<order>.json

One writer per file. The app's thread writes <order>.json and <order>.pulled.json.
The studio writes only <order>.status.json. Format: docs/formats.md.
`check` refuses an order that is malformed, comes from an app that is not in
apps.json, or asks for a subject that is not on that app's line. Whether an
extra rule loosens the subject's rulebook cannot be checked by a program: read
the extra rules against the rulebook before starting.
"""
import json, os, re, sys, datetime

STUDIO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
STATUSES = ['ordered', 'in production', 'held', 'ready']
FORMATS = ['two-minute-story']
LANGUAGES = ['en']
SLUG = re.compile(r'^[a-z0-9]+(-[a-z0-9]+)*$')

def load(p): return json.load(open(p, encoding='utf-8'))

def problems(path):
    out = []
    try: o = load(path)
    except Exception as e: return None, [f'cannot read the file: {e}']
    apps = load(os.path.join(STUDIO, 'apps.json'))['apps']
    need = lambda k, t: isinstance(o.get(k), t) or out.append(f'"{k}" is missing or the wrong kind')
    for k, t in (('order', str), ('app', str), ('subject', str), ('placed', str), ('approved_by', str), ('format', str), ('language', str), ('episodes', list)):
        need(k, t)
    if out: return o, out
    if o.get('version') != 1: out.append('"version" must be 1')
    rel = os.path.relpath(os.path.abspath(path), STUDIO).split(os.sep)
    if rel != ['orders', o['app'], o['order'] + '.json']: out.append(f'the file must be orders/{o["app"]}/{o["order"]}.json')
    if not SLUG.match(o['order']): out.append('"order" must be lower-case words joined by hyphens')
    if o['app'] not in apps: out.append(f'app "{o["app"]}" is not in apps.json')
    elif o['subject'] not in apps[o['app']]['subjects']: out.append(f'"{o["subject"]}" is not on the line of "{o["app"]}" in apps.json')
    if not os.path.exists(os.path.join(STUDIO, 'subjects', o['subject'], 'rulebook.json')): out.append(f'no rulebook for subject "{o["subject"]}"')
    if not o['approved_by'].strip(): out.append('"approved_by" is empty')
    if o['format'] not in FORMATS: out.append(f'"format" must be one of {FORMATS}')
    if o['language'] not in LANGUAGES: out.append(f'"language" must be one of {LANGUAGES}')
    try: datetime.date.fromisoformat(o['placed'])
    except ValueError: out.append('"placed" must be a date like 2026-12-28')
    if not all(isinstance(r, str) and r.strip() for r in o.get('extra_rules', [])): out.append('"extra_rules" must be a list of sentences')
    if not isinstance(o.get('standing_instructions', {}), dict): out.append('"standing_instructions" must be an object')
    if not o['episodes']: out.append('no episodes')
    seen, places = set(), set()
    for n, e in enumerate(o['episodes'], 1):
        tag = f'episode {n}'
        if not isinstance(e, dict): out.append(f'{tag}: not an object'); continue
        if not isinstance(e.get('item'), int) or isinstance(e.get('item'), bool) or e['item'] < 0 or e['item'] > 999: out.append(f'{tag}: "item" must be a whole number from 0 to 999')
        elif e['item'] in seen: out.append(f'{tag}: item {e["item"]} appears twice')
        else: seen.add(e['item'])
        if not isinstance(e.get('series'), str) or not SLUG.match(e['series']): out.append(f'{tag}: "series" must be lower-case words joined by hyphens')
        if not isinstance(e.get('episode'), int) or e.get('episode', 0) < 1: out.append(f'{tag}: "episode" must be a whole number from 1')
        if (e.get('series'), e.get('episode')) in places: out.append(f'{tag}: {e.get("series")} episode {e.get("episode")} appears twice')
        places.add((e.get('series'), e.get('episode')))
        for k in ('title', 'source'):
            if not isinstance(e.get(k), str) or not e[k].strip(): out.append(f'{tag}: "{k}" is missing')
        if not isinstance(e.get('app_fields', {}), dict): out.append(f'{tag}: "app_fields" must be an object')
    return o, out

def status_path(path): return path[:-5] + '.status.json'

def status_of(path, o):
    sp = status_path(path)
    s = load(sp) if os.path.exists(sp) else {'version': 1, 'order': o['order'], 'app': o['app'], 'note': 'Written by the studio only.', 'episodes': {}}
    for e in o['episodes']:
        s['episodes'].setdefault(str(e['item']), {'status': 'ordered'})
    return s

def save(path, s):
    s['updated'] = datetime.date.today().isoformat()
    json.dump(s, open(status_path(path), 'w', encoding='utf-8'), indent=1, ensure_ascii=False); open(status_path(path), 'a').write('\n')

def main():
    if len(sys.argv) < 3 or sys.argv[1] not in ('check', 'set', 'show'): sys.exit(__doc__)
    cmd, path = sys.argv[1], sys.argv[2]
    o, bad = problems(path)
    if bad: sys.exit('Order refused:\n  ' + '\n  '.join(bad))
    rules = load(os.path.join(STUDIO, 'subjects', o['subject'], 'rulebook.json'))
    s = status_of(path, o)
    if cmd == 'set':
        if len(sys.argv) < 5: sys.exit(__doc__)
        item, st, reason = sys.argv[3], sys.argv[4], ' '.join(sys.argv[5:])
        if item not in s['episodes']: sys.exit(f'item {item} is not in this order')
        if st not in STATUSES: sys.exit(f'status must be one of {STATUSES}')
        if st == 'held' and not reason: sys.exit('a held episode needs a reason')
        if st == 'ready' and rules.get('hold_all_episodes'): sys.exit(f'{o["subject"]} is held: {rules.get("hold_reason", "")}')
        s['episodes'][item] = {'status': st, 'since': datetime.date.today().isoformat(), **({'reason': reason} if reason else {})}
    if cmd in ('check', 'set'): save(path, s)
    count = {}
    for v in s['episodes'].values(): count[v['status']] = count.get(v['status'], 0) + 1
    print(f'{o["app"]} / {o["order"]}: {len(o["episodes"])} episodes of {o["subject"]}, approved by {o["approved_by"]}. ' + ', '.join(f'{n} {k}' for k, n in count.items()))
    if o.get('extra_rules'): print('Extra rules to read against the rulebook before starting:\n  ' + '\n  '.join(o['extra_rules']))
    if rules.get('hold_all_episodes'): print(f'Note: every {o["subject"]} episode is held. {rules.get("hold_reason", "")}')

main()
