# Content Studio

One studio that makes short videos to order for several apps. Apps place orders here and pull finished episodes from the library. The studio never pushes into an app and never holds an app's keys.

| Folder | What it holds |
|---|---|
| `subjects/` | One rulebook per subject: its source of truth, its check, its on-screen credit, what must never be shown or said. |
| `orders/` | What each app has asked for. |
| `library/` | The master copy of every episode, by subject, and the index of archived episodes. |
| `pipeline/` | The builder and the archiver. Not specific to any subject. |
| `apps.json` | Which app may take which subject. |
| `production/` | Credits used per episode, and episodes held by a failed check. |
| `docs/` | The handover brief and the runbook. |

Subjects: Bible stories (first, working), African history (next, held until a reviewer is named).

Status on 28 December 2026: the Bible pipeline is copied in from bible-shorts-app, which is unchanged. The order format and the library index are approved (`docs/formats.md`). No order file has been placed yet and nothing new has been produced here.
