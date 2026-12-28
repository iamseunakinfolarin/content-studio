# Content Studio: handover brief

Written 26 December 2026 from the Bible Shorts thread, for a new thread that will build the Content Studio in its own repository. Read all of it before proposing anything.

## 1. What Seun wants

One studio produces short videos for several apps.

- The studio owns the production pipeline, the checks and a master library.
- The library is organised by subject: Bible stories, African history, physics, and others later.
- Each app has its own separate hosting (its own database and file storage). Publishing to an app means uploading a copy of the right subjects into that app's hosting.
- Sharing is decided per subject. Apps do not share content by default. Example Seun gave: Sahara owns Sankofa, its history app. African history can go to Sankofa and to another app. Physics does not go to Sankofa.
- Seun's words: "having the library then uploading it into one app. Its hosting is different from others. Apps don't share the same content."

Known apps so far:

| App | Owner | Subject | Status |
|---|---|---|---|
| Bible Shorts | Seun | Bible stories | Built, not yet in the stores. Repository `iamseunakinfolarin/bible-shorts-app`. |
| Sankofa | Sahara | African history | Not known whether it exists or what it is hosted on. Ask. |
| Others | not named | physics was the example | Not defined. |

## 1a. How apps and the studio work together (added 28 December 2026)

Seun's words: "the content studio is where I will help you create the content which you will pull for the bible shorts app and also other apps will pull their content there. Meaning you will give it instruction on what to create for you."

So the studio is a supplier and each app is a customer:

- Each app has its own thread and repository. That thread knows its app: the audience, the rules, what is already published, what is needed next.
- The app's thread places an order with the studio: what to make, for which subject, to which rules. The studio does not decide for itself what an app needs.
- The studio produces the order, checks it, and puts the finished episodes in its library.
- The app's thread then pulls its episodes from the library and uploads them into its own hosting. The studio never holds an app's secret keys and never writes into an app's database.
- Seun works in the studio thread on the content itself, and approves there.

This changes one line of section 2: delivery is a pull by the app, not a push by the studio. The "who gets what" list is what the pull is checked against, so an app can only pull subjects it is entitled to.

What this needs, none of it built yet:

1. An order format. A file an app's thread writes and the studio reads: the app, the subject, the episodes wanted (for Bible Shorts, rows of `docs/plans/story-list.md`), the rulebook to apply, the format, any standing instructions, and who approved it.
2. A place for orders in the studio repository, for example `orders/<app>/`, with a status on each (ordered, in production, held, ready, pulled).
3. A library index the apps read, like `production/archive.json` today but covering every subject, with each episode's label, checksum, where to fetch it and which apps may take it.
4. A pull command in each app, like `npm run episodes:download` in Bible Shorts today, pointed at the studio's index.

The first order is already written in effect: the 90 approved rows of `docs/plans/story-list.md`, with the standing instructions in that file.

## 2. The design agreed in discussion

Not built yet. Seun agreed with the shape; details are open.

1. The studio lives in its own repository, separate from any app. Bible Shorts becomes one destination among several.
2. Three lists drive everything:
   - Subjects: each with its own rulebook (see section 6).
   - Apps: each with its own hosting details. Secrets stay out of the repository.
   - Who gets what: which subject is delivered to which app. Publishing reads this list, so a subject cannot reach an app that is not on its line.
3. The master copy of every episode lives in the studio's library. Apps receive copies.
4. Episodes are made in layers, and the layers differ in cost and in how far they can be reused:

| Layer | Made with | Cost | Reuse |
|---|---|---|---|
| Pictures (stills, clips) | Higgsfield | the expensive part | across apps, languages and narrators |
| Narration | ElevenLabs | per line | per narrator and per language |
| Captions | generated from word timings | free | per language |
| Music and sound | ElevenLabs | small | across everything; a shared library would cut cost |
| Spoken answers to questions | ElevenLabs | per answer | per narrator and per language |

   So a second language or a second narrator costs only the voice. Keep the layers separate in the library.

Considered and rejected: one shared database for all apps. One outage would hit every app, users would exist across apps, and store subscriptions and privacy rules are per app.

## 3. What already exists

All of it is in `iamseunakinfolarin/bible-shorts-app` (private). Add that repository to the new session with read access and read these files; do not rewrite them from this description.

| File | What it does |
|---|---|
| `production/README.md` | The runbook: 14 steps from script to archived episode, the `production.json` format, the checks. |
| `production/build_episode.py` | Assembles any episode from one `production.json`: timeline from voice durations, cuts at word timings, slows short clips, slow push over stills, captions, sound mix, final renders, manifests. Proven by reproducing a hand-built episode exactly. |
| `production/archive_episode.py` | Packs a finished episode into two labelled zips: what the app needs, and the working files. |
| `production/archive.json` | Index of archived episodes with URLs and checksums. |
| `scripts/episodes-download.mjs` | `npm run episodes:download`: fetches, verifies and unpacks archived episodes on a local computer. |
| `production/production-rules.md` | Picture, sound and caption rules, and the anatomy checklist. |
| `production/log.md`, `production/held.md` | Credits used per episode; episodes held back by a failed check. |
| `docs/plans/story-list.md` | 90 approved Bible episodes grouped into series, with staging decisions. |
| `content/series/the-good-samaritan/episode-01/production.json` | A complete worked example. |
| `scripts/content-ingest.ts`, `scripts/content-publish.ts`, `scripts/lib/schemas.ts` | The upload into Bible Shorts' hosting (Supabase and Cloudflare R2). The model for a per-app publisher. |
| `scripts/lib/scripture-check.ts` | The Bible quotation check. The model for a per-subject check. |

Two episodes exist: The Lost Son 1 and The Good Samaritan 1. Both are live in the Bible Shorts database.

Labels: `007_stories-jesus-told_e06_the-workers-in-the-vineyard` is number on the list, series, episode in series, title. A studio label should add the subject in front.

## 4. Tools, and what works from a cloud session

| Need | Tool | Notes |
|---|---|---|
| Stills | Higgsfield connector, `seedream_5_5`, 9:16 | 1 credit each. |
| Clips | Higgsfield connector, `grok_video_v15_lite`, 720p, 9:16, start image | `generate_video_batch`, at most 12 per call, then `jobs_wait`. |
| Voices | ElevenLabs connector, `creative_generate_speech`, model `eleven_v4`, one take | Returns word timings, which drive cuts and captions. |
| Music, sound effects | ElevenLabs connector, `creative_generate_in_flow` (`eleven_music_v2_5`, `eleven_text_to_sound_v3`) | Music is about 15 credits a second. The parameter is `duration_seconds`. |
| File storage | Higgsfield `media_upload` with `source_type` `file_input`, PUT, `media_confirm`, `attach_project_assets` | A 288 MB zip uploaded and came back intact. |

Things that cost time to discover:

- The ElevenLabs API cannot be called directly from the container (401). Use the connector.
- ElevenLabs status results are large. Hand the downloading to a subagent, at most four generations per call.
- The cloud environment only reaches hosts on its allowed list. The Bible Shorts environment allows `d8j0ntlcm91z4.cloudfront.net` (Higgsfield results), `d2ol7oe51mr4n9.cloudfront.net` (Higgsfield stored files), `upload.higgsfield.ai`, `api.elevenlabs.io`, `elevenlabsusercontent.com`. The studio's environment needs the same.
- In the container, Node's own `fetch` needs `NODE_USE_ENV_PROXY=1`. On a normal computer it does not.
- A cloud session cannot write to Seun's Mac. The Mac's folders show in the Remote Control list but are not offered to cloud sessions, with the app fully updated. Cause unknown. So the cloud produces and archives, and the Mac pulls. Any upload that needs an app's secret keys happens on the Mac, where the keys are.
- The container is temporary. An episode is not safe until it is archived and the index is pushed.
- Higgsfield publishes no storage limit and no promise for uploaded files. Generated stills and clips stay in the account's library. Treat stored zips as a holding place and download them promptly.

## 5. What an episode costs

Measured on The Good Samaritan 1 (2 minutes 7 seconds, 23 shots, 17 voice lines, 5 answers):

- Higgsfield: about 180 credits (30 stills, about 150 for clips). An earlier quote of 129 for clips was too low. With still shots panned instead of animated, about 120 looks reachable; not yet proven.
- ElevenLabs: about 4,000 credits.
- Finished size: about 80 MB for what the app needs, about 350 MB with working files.
- Time: most of a working session by hand. Ten a day unattended is Seun's target and is untested.

Accounts on 26 December 2026: Higgsfield 32.6 credits (Plus plan). ElevenLabs Starter, 90,000 credits a month, about 22 episodes. Seun is considering a one-month Higgsfield plan of 20,000 credits and wants several apps to share it. ElevenLabs is the larger constraint.

## 6. What is specific to the Bible and must become a per-subject setting

In the current pipeline these are fixed:

- The quotation check against the World English Bible.
- The verse reference shown in gold above a quotation.
- The end credit "Scripture: World English Bible" and the "honest line".
- Rules such as: no words added to God, Jesus or angels; Jesus never shown by face; one storyteller per series.

Each subject needs a rulebook that states its source of truth, its check, its on-screen credit, and what must never be shown or said.

- Bible: the check is exact. A quotation matches the text or it does not.
- African history: there is no single text to check against. Dates, names and events need cited sources per episode, and historians disagree on some. A wrong claim damages a history app's trust. My advice to Seun was that this needs a human reviewer who knows the subject, and should not run fully unattended. He has not answered that yet.
- Physics: accuracy can be checked more firmly, but pictures must not show something physically wrong.

Things that are not subject-specific and carry over as they are: the builder, captions, sound mix, archive, download, the anatomy checks on pictures, the voice check (transcribe each line back and compare with the script; planned, not yet built).

## 7. What cannot be verified by the studio itself

- It cannot listen. Wrong or missing words can be caught by transcription; a flat reading or a mispronounced name cannot.
- Picture checks are done by looking at frames. They catch hands, extra people and tears, not subtle errors of fact.
- Nothing produced so far has been watched by real viewers.

## 8. How Seun works

- Plain language, no jargon. No em dashes in replies.
- Quote the credit cost and get a yes before generating. Never resubmit a generation that is still running; it charges again.
- Check results instead of assuming, and say plainly what was not verified.
- No pull request unless he asks. He usually answers "merge it" when asked.
- Secrets are never pasted into chat or committed. Anything shipped inside an app is public.
- He gave standing instructions for Bible Shorts production on 25 December 2026: all 90 stories approved, no spending cap per episode but optimise, 10 a day, produce now and upload later, one labelled copy on Higgsfield and one on his computer.

## 9. Open questions to ask Seun first

1. Does Sankofa exist yet, and what is it hosted on?
2. Who reviews history content for accuracy before it is published?
3. Which subjects and apps come first after Bible stories?
4. Format per subject: the same two-minute story with a narrator and five answered questions, or something different?
5. Where should the master library live for the long term: his computer, a storage bucket the studio owns, or both?
6. Languages: English only at first, or others?
7. Does the studio move the Bible pipeline out of `bible-shorts-app`, or copy it and leave Bible Shorts working as it is until the studio is proven? I would copy first.

## 10. Suggested first steps

1. Ask the questions in section 9.
2. Create the studio repository and its cloud environment with the allowed hosts from section 4.
3. Copy the pipeline files from section 3 and make the Bible-specific parts settings of a subject, with Bible stories as the first rulebook. Prove it by rebuilding The Good Samaritan identically.
4. Add the three lists and a publisher for one app.
5. Write the rulebook for the second subject and make one trial episode before any volume.

Bible Shorts itself (the app, its launch, and the first batch of Bible episodes with the pipeline as it stands) stays in the Bible Shorts thread.
