# Content Studio: rules for Claude

The studio makes short videos to order for several apps. Full background: `docs/handover.md`.

## Rules that never bend

- The studio is a supplier. It makes what an app's order asks for, checks it, and puts it in the library. It does not decide what an app needs.
- The studio never holds an app's secret keys and never writes into an app's database or storage. Apps pull from the library and upload with their own keys.
- An app may pull only the subjects on its line in `apps.json`.
- One rulebook per subject, in `subjects/<subject>/rulebook.json`, owned by the studio. An order may add stricter rules. It may never loosen the subject's.
- An episode that fails its subject's check is held, listed in `production/held.md` with the reason, and not released to any app.
- African history is held until a reviewer is named in its rulebook.
- Pictures, voice, captions, music and answers are kept as separate layers, so a new language or narrator costs only the voice.
- Media is never committed. Only JSON and Markdown go into git.
- All studio work happens in this repository. `bible-shorts-app` is read for reference and left working as it is.

## Working with Seun

- Plain language, no jargon, no em dashes.
- Quote the credit cost and get a yes before any generation. Never resubmit a generation that is still running; it charges again.
- Check results instead of assuming, and say plainly what was not verified.
- No pull request unless he asks.
- Secrets are never pasted into chat or committed.
- Seun approves orders and finished episodes for Bible Shorts.

## Where things are

- `pipeline/build_episode.py`: assembles an episode from its `production.json`. Reads the subject's rulebook for the end credit, source tag, caption font and reference colour.
- `pipeline/archive_episode.py`: packs a finished episode into two zips and prints its index entry.
- `pipeline/orders.py`: checks an order and keeps its status file.
- `docs/formats.md`: the order format and the library index format, approved 28 December 2026.
- `subjects/bible-stories/`: rulebook, picture and sound rules, the World English Bible source, and the quotation check.
- `library/<subject>/<series>/episode-NN/`: the master copy of each episode (text in git, media from the archive).
- `library/index.json`: the index apps pull from. Master storage is the Higgsfield archive until the studio has its own bucket; Seun's computer is the second copy.
- `orders/<app>/`: orders, written by each app's thread. The studio writes only the `.status.json` files there.
- `apps.json`: who gets what.
- `production/log.md`, `production/held.md`: credits used; held episodes.
- `docs/runbook.md`: the steps for one Bible episode.

## Commands

- `npm run check:bible -- <episode folder>`: every quotation must match the World English Bible. Costs nothing.
- `python3 pipeline/build_episode.py <episode folder> video audio final manifest`: assemble. Costs nothing. Needs ffmpeg and the Liberation Serif font.
- `python3 pipeline/orders.py check orders/<app>/<order>.json`: refuse a bad order, or start its status file.
- `npm run episodes:download`: fetch archived episodes into `library/`, checked against their checksums. In a cloud session, prefix with `NODE_USE_ENV_PROXY=1`.

## Cloud sessions

Use the `content-studio` environment. It allows the Higgsfield result and storage hosts, the Higgsfield upload host and the two ElevenLabs hosts. The container is temporary: an episode is not safe until it is archived and the index is pushed.
