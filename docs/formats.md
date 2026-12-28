# Formats: orders and the library index

Approved by Seun on 28 December 2026. Both are version 1.

## Orders

One writer per file, so two threads never edit the same file.

| File | Written by | Holds |
|---|---|---|
| `orders/<app>/<order>.json` | the app's thread | what to make |
| `orders/<app>/<order>.status.json` | the studio | where each episode stands |
| `orders/<app>/<order>.pulled.json` | the app's thread | what it has pulled |

```json
{
  "version": 1,
  "order": "2026-12-launch-90",
  "app": "bible-shorts",
  "subject": "bible-stories",
  "placed": "2026-12-28",
  "approved_by": "Seun",
  "format": "two-minute-story",
  "language": "en",
  "extra_rules": ["Sean is the storyteller for every series."],
  "standing_instructions": { "approval_per_episode": false, "pace_per_day": 10 },
  "episodes": [
    { "item": 7, "series": "stories-jesus-told", "episode": 6,
      "title": "The Workers in the Vineyard", "source": "Matthew 20:1-16",
      "app_fields": { "is_free": false } }
  ]
}
```

- `order`: lower-case words joined by hyphens. The file is `orders/<app>/<order>.json`.
- `item`: the app's own number for the episode, 0 to 999, unique in the order. It becomes the number in the episode's label.
- `source`: what the episode is drawn from. For Bible stories, the passage.
- `extra_rules`: sentences that add to the subject's rulebook. They may never loosen it. A program cannot judge that, so the studio reads them against the rulebook before starting.
- `standing_instructions`: free for the app to fill. The studio reads `approval_per_episode` and `pace_per_day`.
- `app_fields`: carried through untouched. The studio does not read it.
- `format`: only `two-minute-story` so far. `language`: only `en` so far.

`python3 pipeline/orders.py check <order file>` refuses an order that is malformed, comes from an app that is not in `apps.json`, or asks for a subject that is not on that app's line. On success it writes the status file.

### Status file (studio only)

```json
{ "version": 1, "order": "2026-12-launch-90", "app": "bible-shorts",
  "episodes": { "7": { "status": "held", "since": "2026-12-28", "reason": "voice line 4 differs from the script" } },
  "updated": "2026-12-28" }
```

A status is one of: `ordered`, `in production`, `held` (always with a reason), `ready`. Set with `python3 pipeline/orders.py set <order file> <item> <status> [reason]`. A subject whose rulebook says `hold_all_episodes` cannot be set to `ready`.

### Pulled file (app only)

```json
{ "version": 1, "order": "2026-12-launch-90", "app": "bible-shorts",
  "pulled": { "7": { "label": "bible-stories_007_stories-jesus-told_e06_the-workers-in-the-vineyard", "on": "2026-12-30" } } }
```

## Library index

`library/index.json`. One entry per finished episode per language. Written by the studio, read by each app's pull command.

```json
{
  "label": "bible-stories_007_stories-jesus-told_e06_the-workers-in-the-vineyard",
  "subject": "bible-stories", "series": "stories-jesus-told", "episode": 6,
  "title": "The Workers in the Vineyard", "language": "en",
  "status": "ready",
  "ordered_by": { "app": "bible-shorts", "order": "2026-12-launch-90", "item": 7 },
  "apps": ["bible-shorts"],
  "archived": "2026-12-30",
  "packages": [
    { "kind": "episode", "file": "<label>.zip", "bytes": 0, "sha256": "...", "files": 13, "root": "<label>",
      "where": { "store": "higgsfield", "url": "https://..." } },
    { "kind": "layers", "file": "<label>_layers.zip", "bytes": 0, "sha256": "...", "files": 87, "root": "<label>",
      "where": { "store": "higgsfield", "url": "https://..." } }
  ]
}
```

- `label`: subject, the order's item number, series, episode in series, title.
- `status`: `ready` or `held`. A pull never takes a held entry.
- `apps`: every app with the subject on its line in `apps.json`, filled in by the studio. A pull takes only entries that name its own app. This is a rule the pull command follows, not a lock.
- `packages`: an open list. `episode` is what an app needs: the two videos, the poster, the answers, `episode.json`, `captions.json`, `series.json`. `layers` holds the layers in separate folders (`stills`, `clips`, `voice`, `audio`, `answers`) with `production.json`, `script.md` and `captions.json`. A second language adds its own packages and leaves the pictures alone.
- `root`: every path inside the zip begins with this. The pull command takes what is under it and puts it where the app wants.
- `where`: names a store and how to reach the file there. `higgsfield` gives a plain address. A later store with per-app read access is a new `store` value; nothing else in an order or in the index changes.
- `sha256`: the pull command checks every file against it and unpacks nothing that does not match.

The pull command to copy is `scripts/episodes-download.mjs`. An app runs its own version with its own name: `--app bible-shorts`.
