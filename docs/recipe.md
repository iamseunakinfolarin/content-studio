# Recipe: one Bible episode, as it worked for The Lost Sheep

Written 28 December 2026 after episode 1 of Stories Jesus Told. Follow `docs/runbook.md` for the order of steps; this page is the exact calls, costs and traps.

## What one episode cost

| Part | Calls | Credits |
| --- | --- | --- |
| Stills, Higgsfield seedream_5_5, 2K, 9:16 | 24 (23 shots and 1 retake) | 36 (1.5 each) |
| Clips, Higgsfield grok_video_v15_lite, 720p | 10 clips, 54 seconds | 54 (1 per second) |
| Voice lines, ElevenLabs eleven_v4 | 16 lines | 645 (about half a credit per character) |
| Answers, ElevenLabs eleven_v4 | 5 | 705 |
| Sound effects | 4 files | 760 (should have been 190, see traps) |
| Transcribing lines back | 8 | 0 |
| Series music (made once, do not make again) | 2 cues, 130 seconds | 1,950 (15 per second) |

An episode that reuses the series music and passes `generations_count: 1` for sounds should cost about 90 Higgsfield and about 1,550 ElevenLabs credits.

## Before spending

1. Write `production.json` (copy episode-01's; lines are `{"parts":[{"text":..},{"text":..,"ref":"Luke 15:4"}],"gap":0.6,"speaker":"pharisee"}`) with `shots`, `music`, `sound` empty.
2. `npm run check:bible -- <folder>` must pass.
3. Read both balances: Higgsfield `balance`, ElevenLabs `account_get_usage` (used = character_count).

## Stills

`generate_image_batch`, each item: model `seedream_5_5`, aspect_ratio `9:16`, resolution `2k`, use_case `film_story`. Then `jobs_wait` on the job ids; each result has `result_url` on d8j0ntlcm91z4.cloudfront.net. Download with plain `curl -sf -o stills/NN.png <url>`. Keep shot id to job id in `work/still-jobs.json`; the clip call needs the job id.

Prompt shape that gave clean pictures:

> Hyperrealistic cinematic film still, vertical, first-century Galilee, [light], [lens]. [Staging: people seen from behind, hands hidden by the body or sleeves, or say where each hand is]. [Counts: "One man only, exactly two arms." "Every sheep has exactly four legs and one head, natural anatomy, no fused animals."] The lower fifth of the frame is plain [ground]. No text, no watermark.

Keep one fixed description for a repeating character and paste it into every prompt (here: "a shepherd in his thirties, short dark beard, cream undyed wool tunic, brown striped cloak over one shoulder, tan head cloth tied with a cord, leather sandals, long wooden staff").

Look at every still: make contact sheets with ffmpeg (`scale=360:-1`, `tile` or `hstack`; all inputs must be the same height) and Read them, then Read larger crops of any still with hands, faces or animals close up.

## Clips

`generate_video_batch` (at most 12 per call), each item: model `grok_video_v15_lite`, resolution `720p`, aspect_ratio `9:16`, `duration` in whole seconds, `medias: [{"role":"start_image","value":"<still job id>"}]`. Then `jobs_wait`. Download to `clips/<shot id>.mp4`. Output is 720x1264, 24 frames a second, and runs 0.04 s over the asked length.

Ask for the shot's slot rounded up to a whole second (work the slots out from the voice lengths first; the builder slows a short clip slightly, up to about x1.07 looked fine).

Clip prompt shape: one small natural movement, then "They stay seen from behind; nobody turns. Mouths closed, nobody speaks. Every sheep keeps four legs and one head; no sheep merge, appear or vanish. Camera locked off (or: very slow push in). Realistic motion, no morphing, no text."

Look at four frames of every clip (first, one third, two thirds, last) side by side, and larger frames of any with hands or animals near the camera.

## Voices

Create one flow first (`creative_create_flow`) and pass its `flow_id` to every call. `creative_generate_speech`: model `eleven_v4`, the voice id, the line's text exactly as in production.json, one take. Poll `creative_get_flow_run_status` with the flow id and at most four session ids per call (each result is about 6 KB). From each result take `media[].url` (the short elevenlabsusercontent.com link) and `media[].words` for the timings. `work/add_line.py` in episode-01 downloads a line and appends it to `voice/timings.json`. Record session ids and credits in `voice/sessions.json`.

Voice check: `creative_transcribe_audio`, model `eleven_scribe_v1`, same `flow_id`, `connect_from: ["<the speech node id>"]`. It costs 0 credits. Read `transcripts[].text` from the status call and compare with the script. Keep each line's node id when you generate it (the speech call returns `node_id`); episode 1 only kept eight of them.

## Music and sounds

Series music already exists: copy `production/library/stories-jesus-told/musA.mp3` (60 s, searching) and `musB.mp3` (70 s, warm) into the episode's `audio/`. Do not generate music again for this series.

Sounds: look in `production/library/sfx/` first (sheep-flock, lamb-cry, crowd-murmur, village-rejoicing, wind, night, footsteps). For a new one: `creative_generate_in_flow`, model `eleven_text_to_sound_v3`, `duration_seconds`, and **`generations_count: 1`**. Five credits per second per take.

## production.json timing

- Moments: `["start"]`, `["end"]`, `["line", n, offset]`, `["word", n, index, offset]`, `["shot", id, offset]`, `["shotend", id, offset]`. Lines count from 1; the word index counts from 0.
- A still shot needs `"still":"NN"`, and may take `"push":"in"|"out"` and `"zoom"` (0.05 to 0.08). The same still may be used twice under two shot ids.
- Every shot must be longer than half a second and the last must end at `["end"]`.
- Levels that landed the mix at -14.7 LUFS: music -42 and -40, ambience -40 to -45, a single spot sound -33 with `"once": true`.

## Build, check, archive

1. `python3 pipeline/build_episode.py <folder> video audio final manifest`. The mix line must read between -16 and -14 LUFS.
2. Cut one frame from each shot of `video/episode-master-captioned.mp4` at 60% of the shot (times in `build/timeline.json` under `cuts`) and look at all of them.
3. Write `script.md` BEFORE archiving; the layers zip packs it.
4. `python3 pipeline/archive_episode.py <folder> bible-shorts 2026-12-launch-90 <item> > <folder>/build/index-entry.json`. Run it once: every run gives new checksums.
5. Higgsfield store (ids are in `library/index.json` under stores): `create_folder` (project_id, name = the label; it is not idempotent, call it once). `media_upload` with `source_type: "file_input"`, `workspace_id` and `files: [{filename, content_type: "application/zip"}]` for the two zips; a second `media_upload` with only filename and `content_type: "video/mp4"` for the captioned master. PUT each with
   `curl -X PUT -H "Content-Type: application/zip" -H "If-None-Match: *" --data-binary @file '<upload_url>'` (video/mp4 for the master); each must answer 200. `media_confirm` with `type: "file"`, `source_type: "file_input"`, `workspace_id`, `media_ids` for the zips, and `type: "video"`, `media_id` for the master. `attach_project_assets` with sources `file_input`, `file_input`, `video_input`.
6. Put each zip's permanent `url` (returned by `media_upload`) and the folder id into `build/index-entry.json`. Download both zips back and compare `sha256sum` with the entry.
7. Copy the captioned master to `review/NNN_<slug>.mp4`.

## Traps met

- Sound effects make four takes unless `generations_count: 1` is passed. Episode 1 paid four times over.
- Asking for a "lamp" at night gave a modern glass lantern. Write "small clay oil lamp" or "no lamp, no lantern, moonlight only". One still was repainted, one was cropped (`crop=1344:2380:192:170`, scaled back to 1536x2720) to cut a lantern at the edge.
- A sheep walking close past a man with a staff passed through the staff. That clip was dropped and its still used. Keep animals moving away from, not across, anything thin.
- The music's settings read "Instrumental: Off" although the prompt said no vocals. Nobody has listened to it yet.
- Direct calls to api.elevenlabs.io with curl answer 401 in this environment; use the ElevenLabs tools.
- The transcription check needs the speech node id, not the session id.
- Archiving before `script.md` existed left it out of the layers zip; a second run changed both checksums and one zip had to be uploaded again.
- Never call a generation again to retry. Check the status first.

## Voice check: use the local listen-back, not the transcribe tool

Found on 30 December 2026: `creative_transcribe_audio` connected to a speech node returns the node's own text and timings. It does not listen, so it proves nothing. Use `python3 pipeline/listen_back.py <series>/episode-NN` instead (free, runs here). On 31 December it was run over all 15 episodes made so far: every voice line and answer matched except one answer in The Empty Tomb.

Limits of the listen-back: it cannot tell a word ending in s from the same word followed by a word starting with s ("disciple saw" and "disciples saw"), and in a pause it can report a word that is not there. Before re-recording, transcribe with `word_timestamps=True` and check that the doubtful word has a time of its own.
