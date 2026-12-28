# Rebuild check: The Good Samaritan 1 (28 December 2026)

The archived episode was downloaded (both zips matched their checksums) and rebuilt with the studio's builder. No credits were used.

Studio builder against the untouched builder from bible-shorts-app, same inputs, same machine:

| Output | Result |
|---|---|
| All 23 shot files and the joined picture | byte for byte the same |
| Sound mix | byte for byte the same |
| Captions (`captions.json` and the burned-in caption file) | byte for byte the same |
| `episode.json`, `answers/answers.json`, poster | byte for byte the same |
| The two final videos | differ in the last compression pass only |

Studio rebuild against the archived episode:

| Output | Result |
|---|---|
| `captions.json`, `answers/answers.json`, poster | byte for byte the same |
| `episode.json` | the same except the two video file names (the archive has `episode-01-app-clean.mp4`, the builder writes `episode-app-clean.mp4`) |
| Picture | same size, frame rate, 3,046 frames and length. Differs from the archive by exactly as much as two runs of the builder differ from each other (42.3 dB against 42.3 dB) |
| Sound | same loudness (-14.7 LUFS), 99.92% correlated, but not the same samples. The difference is 28 dB below the sound. The original hand-built script, run again today, does not reproduce the archived sound exactly either, so the archive was most likely made with a slightly different build of the video tool. Not verified by ear. |

Why the final videos differ between runs: the last compression pass uses several processor threads together with a bitrate ceiling, and that combination is not repeatable. With one thread it is: two runs gave the same file. The studio builder has not been changed to do this.
