# Production line: Bible stories

Copied from `production/README.md` in bible-shorts-app on 28 December 2026, with paths changed for the studio. It still describes the Bible subject only. Orders and the library index follow `docs/formats.md`. Until the Bible Shorts thread writes its order file, `orders/bible-shorts/story-list.md` stands as the order.

How an episode is made without Seun in the loop. A run (a scheduled session, or a person) follows this page from top to bottom for the next episode on the list.

## Standing instructions (Seun, 25 December 2026)

- The story list is `orders/bible-shorts/story-list.md`. Every row is approved. Take the next row that is not yet published.
- No approval is needed per script or per episode. No spending cap per episode; optimise credits as far as possible.
- Pace: 10 episodes a day.
- The rulebook in `subjects/bible-stories/rulebook.json` and the picture rules in `subjects/bible-stories/rules.md` are not optional.
- Jesus: never his face, never voiced. God is never pictured. Words of God, Jesus and angels are exact quotation only.
- An episode that fails a check below is not published. It is listed in `production/held.md` with the reason, and the run moves on.

## Steps for one episode

1. Script. Read the passage from the World English Bible in `subjects/bible-stories/source/`. Write `script.md` and `production.json` in `library/<subject>/<series>/episode-NN/`: 14 to 18 lines, about two minutes, every quotation an exact substring of the World English Bible, five questions with answers of 45 to 60 words. Episode 1 of a series also needs `series.json`.
2. Check the words before spending: run the Scripture check on the quotations (see "Checks").
3. Reference pictures for the recurring characters and the place, then one still per shot (Seedream 5.5, 9:16). State where every hand is. Paint two takes of risky stills.
4. Look at every still. Reject extra limbs, wrong finger counts, tears, text, a visible face of Jesus, and anything in the bottom fifth that matters.
5. Animate only the shots that need movement (Grok Imagine Video 1.5 Lite, 720p). A shot of an object, an empty place, or a wide view under 4 seconds is a still with a slow push, which costs nothing: give it `"still"` in `production.json`.
6. Look at four frames of every clip, and enlarge the hands. Retake a clip that fails; after two failures use the still.
7. Voices: one take per line on `eleven_v4`, then the five answers. Save each as `voice/LNN-<speaker>.mp3` and the word timings in `voice/timings.json`.
8. Transcribe every voice line back and compare it with the script. A line whose words differ is recorded again once; if it still differs the episode is held.
9. Music (two cues at most) and sound effects into `audio/`. Reuse files from `production/library/` when a fitting one exists.
10. Assemble: `python3 pipeline/build_episode.py <episode folder> video audio final manifest`. The mix must land between -16 and -14 LUFS.
11. Look at one captioned frame from every shot of the finished video.
12. Archive. `python3 pipeline/archive_episode.py <episode folder> <app> <order> <item>` packs two zips named with the episode's label, for example `bible-stories_007_stories-jesus-told_e06_the-workers-in-the-vineyard`. Then, in the Higgsfield project named under `stores` in `library/index.json`:
    - create a folder with the label,
    - upload both zips (`media_upload` with `source_type` `file_input`, PUT with `Content-Type: application/zip` and `If-None-Match: *`, `media_confirm` with type `file`),
    - upload the captioned master as a video so it can be watched there,
    - attach all three to the folder.
13. Add the printed entry to `library/index.json` with the two permanent URLs and the folder id. Set the order line: `python3 pipeline/orders.py set <order file> <item> ready` (or `held` with the reason).
14. Commit the JSON and Markdown (never media), and add a line to `production/log.md`: date, episode, Higgsfield and ElevenLabs credits used, anything unusual. Push, so the app's thread and Seun's computer can see the new entry.

The media in the cloud container is temporary. An episode is not finished until step 12 has succeeded and step 14 is pushed.

## After the studio

The studio stops at the library. Each app pulls its own episodes and uploads them into its own hosting with its own keys. The studio never holds an app's keys and never writes into an app's database.

- Second copy on Seun's computer: `npm run episodes:download` here brings every archived episode down, checks each against its checksum, and unpacks it into `library/`.

## production.json

```json
{
  "series": "the-good-samaritan", "series_title": "The Good Samaritan",
  "slug": "who-is-my-neighbor", "number": 1, "title": "Who Is My Neighbor?",
  "description": "...", "honest_line": "A dramatized retelling of Luke 10:29-37",
  "bible_ref": "Luke 10:29-37", "storyteller": "sean", "is_free": true, "poster_still": "14",
  "voices": { "sean": "<voice id>", "lawyer": "<voice id>" },
  "lines": [
    { "parts": [ { "text": "Walk with me." } ], "gap": 0.6 },
    { "speaker": "lawyer", "parts": [ { "text": "Who is my neighbor?", "ref": "Luke 10:29" } ] }
  ],
  "shots": [
    { "id": "01", "slug": "courtyard", "end": ["line", 2, -0.35] },
    { "id": "02", "still": "02", "push": "in", "end": ["word", 3, 15] },
    { "id": "03", "end": ["end"] }
  ],
  "music": [ { "file": "audio/musA.mp3", "from": ["start"], "to": ["line", 8, 1.5], "level": -42 } ],
  "sound": [ { "file": "audio/wind.mp3", "from": ["shot", "03"], "to": ["shotend", "16"] },
             { "file": "audio/coins.mp3", "from": ["word", 11, 9], "once": true } ],
  "answers": [ { "question": "...", "verse_refs": ["Luke 10:33"], "text": "..." } ]
}
```

- A part with a `ref` is Scripture: it is shown in quotation marks with its reference in gold, and it is checked against the Bible text. A part without one is our own narration.
- The spoken text of a line is its parts joined by spaces, without the quotation marks. The recording must have exactly the same number of words.
- A moment is `["start"]`, `["end"]`, `["line", n, offset]`, `["word", n, word index, offset]`, `["shot", id, offset]` or `["shotend", id, offset]`. A word cut falls 0.15 s before the word unless an offset is given.
- A shot uses `clips/<id>.mp4`, or `stills/<name>.png` when it has `"still"`. A clip shorter than its slot is slowed; keep that under about 1.5 times.
- The last shot must end at `["end"]`.

`library/bible-stories/the-good-samaritan/episode-01/production.json` is a complete worked example; the builder reproduces that episode exactly from it.

## Checks

- Scripture: `npm run check:bible -- <episode folder>`. The app runs its own check again when it uploads.
- Voices: step 8.
- Picture: steps 4, 6 and 11.
- Order: `python3 pipeline/orders.py check <order file>` before starting.
- Archive: the download command verifies every zip against the checksum recorded in step 13.

## What a run needs

- Higgsfield and ElevenLabs connected, with credits.
- Nothing from any app. No app keys, ever.
