# Brief for producing one Bible episode

For whoever produces a single item of a Bible Shorts order. Read `docs/recipe.md` first and follow it exactly: it holds the tool calls, costs and pitfalls. Rules: `docs/runbook.md`, `subjects/bible-stories/rules.md`, the rulebook, and the order's `extra_rules`.

## Script (costs nothing; do it first)

- Folder: `library/bible-stories/<series>/episode-NN/`, NN is the episode number in the series. Copy the shape of `stories-jesus-told/episode-05/production.json` and `episode-01/script.md`. If the series has no `series.json`, write one shaped like `stories-jesus-told/series.json`.
- 14 to 18 lines (19 at most for a long passage), 230 to 350 words, about two minutes. Line 1 begins "Walk with me." The last line is "What are you wondering? Ask me."
- Sean (voice `NOpBlnGInO9m6vDvFkFC`) narrates. The words of God, of Jesus and of angels are read by Sean only, as exact quotation with the verse reference, and never by another voice. No new words are written for them.
- The name of God is said as the text prints it: "the LORD". Never "Yahweh".
- Every quotation is an exact piece of the World English Bible text in `subjects/bible-stories/source/` (print the passage with the check's own loader before writing). Long passages are condensed: our narration between quotations is plain and short and adds no events. Facts in narration and answers must be ones you are sure of; hedge or leave out the rest.
- Human characters may have their own voice for their exact quoted words. Reuse these ids: Callum `9bd87D8XPvhzGcDSAcCv`, J Lewis `32TIPOUydgftsnHwZZxA`, Adam `oNpMVE2MqQskWrhQebUe`, TIM `ugIEyVF4FK9teC09rv0D`, and the woman's voice recorded in `stories-jesus-told/episode-02/production.json`. Three character voices at most.
- Five questions a viewer would ask, each answered in 45 to 60 words, with `verse_refs`.
- `honest_line`: "A dramatized retelling of <passage>". `is_free`, `series_title` and `storyteller` come from the order line's `app_fields`.
- Run `npm run check:bible -- <folder>` before spending anything. It must pass.

## Pictures

- One still per shot; a shot may be reused. Animate only shots where a person, animal, water, fire or weather visibly moves (8 to 12 clips); the rest are stills with a slow push.
- Jesus only from behind, far off, or as hands; never his face. God is never pictured (light, fire, cloud and sky may be). Angels as light or far figures, no faces. Speaking characters are staged from behind, far off, or as a voice over another shot. No tears on screen. Violence only from a distance or by its aftermath. Nothing modern. No text in the picture. Bottom fifth of the frame plain.
- State where every hand is and count fingers; count legs on animals. Two takes only for the riskiest stills. Look at every still and four frames of every clip (downscale before reading). After two failures of a clip, use the still. Do not resubmit a clip the filter refused.

## Sound

- Series theme: if `production/library/<series>/` has music, reuse it and generate none. If not, and you were told you are the one to make it, make ONE instrumental cue of 75 seconds (about 1,125 credits), no vocals, in the same family as `stories-jesus-told` but its own mood, and save it as `production/library/<series>/musA.mp3`. Bring it back from its start or its last section where the episode runs longer; leave no long stretch without music. Never transcribe music (about 500 credits a file).
- Effects: reuse `production/library/sfx/`; at most 3 new, one take each; save generic ones there under new names.
- Voices: one take per line and per answer. Do NOT use the transcribe tool as a check (it returns the script, it does not listen). Check with `HF_HUB_DISABLE_XET=1 python3 pipeline/listen_back.py <series>/episode-NN` (free; `pip install faster-whisper` first if missing). Spelling-only differences (99 for ninety-nine) are not faults. For any other difference read the limits at the end of `docs/recipe.md` and check with word timings before deciding; record a line again once only if a word truly differs, and if it still differs the episode is held. Write the result to `voice/voice-check.json`.

## Finish

- Build, check loudness (-16 to -14 LUFS), look at one captioned frame from every shot.
- Write `script.md`, then archive: `python3 pipeline/archive_episode.py <folder> <app> <order> <item>`. Upload both zips and the captioned master to a new Higgsfield folder named with the label. Download both zips back once and confirm checksums. Save the entry, with both links and the folder id, to `<folder>/build/index-entry.json`. Copy the captioned master to `review/<item, three digits>_<slug>.mp4`.
- Scratch files go in `<folder>/work/` (not kept in git).
- Budget per episode: about 92 Higgsfield and 1,550 ElevenLabs credits, plus the theme if you make one. Stop and report if it heads past 150 Higgsfield or 2,400 ElevenLabs (3,500 with a theme).
- An agent given one item does not commit, push, or edit `library/index.json`, `orders/`, `pipeline/` or `docs/`, and does not touch another episode's folder. It never resubmits a generation that is still running.

## Report

Pass or held and why; length; clips and stills; credits used by your own calls; what was checked by looking; what could not be verified; label and Higgsfield folder id; deviations.
