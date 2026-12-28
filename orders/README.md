# Orders

An app's thread writes its order file here itself, under `orders/<app>/`. Seun does not carry orders across. The studio makes only what is ordered.

The format is in `docs/formats.md`. The app writes `<order>.json` and `<order>.pulled.json`; the studio writes only `<order>.status.json`. Check an order with `python3 pipeline/orders.py check orders/<app>/<order>.json`.

Until the Bible Shorts thread writes its order file, `orders/bible-shorts/story-list.md` (the 90 rows Seun approved on 25 December 2026, copied from bible-shorts-app) stands as the first order in effect.
