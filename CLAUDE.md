# Movie Recommender

Rate movies or TV shows → ranked recommendations. Builds on the DSCI-4093 capstone (its notebooks/R code now live in `capstone/`; data not included). Site: `docs/` on GitHub Pages (legacy branch build, main /docs). The deployed model is **EASE** and runs fully in the browser; there is no backend (the old FastAPI app and Render deploy were removed)..

## Layout
- `recsys/` - `data.py` (loads `data/<name>/*.parquet`), `models.py` (Popularity, BiasBaseline, FunkSVD, PMF, ImplicitALS, BPR, EASE), `metrics.py`.
- `scripts/download_data.py [ml-latest|ml-32m|ml-latest-small]` → `data/` (gitignored; MovieLens license forbids redistribution - never commit raw ratings).
- `scripts/evaluate.py` / `tune.py` → `results/`. Model params live in `evaluate.MODELS`.
- `scripts/fetch_posters.py` needs `TMDB_API_KEY`; caches `data/posters.json`. Movies without posters are dropped from export.
- `scripts/export_model.py ease` → `artifacts/{model.npz,movies.json}` (gitignored intermediate) (EASE pruned to top-200 neighbours/movie).
- `scripts/fetch_tv.py` needs `TMDB_API_KEY`; writes `docs/data/tv.json` (~3k most-voted TMDB shows + each one's TMDB recommendations as catalog indices). MovieLens has no TV, so TV doesn't use EASE.
- `scripts/export_static.py` → `docs/data/{movies.json,meta.json,ease/<shard>.bin}` (100 rows/shard; int32 header+indptr+indices, float32 data).

## Site
`docs/index.html`, `docs/recommender.js` (EASE, movies), `docs/tv.js` (TV: scores via TMDB recommendation links, same interface as `Rec`), `docs/app.js` (UI; Movies/TV toggle, ratings in localStorage under `ratings` / `tvRatings`; toggle hidden if `tv.json` is missing). Serve with `python -m http.server -d docs`.

## Automation
`.github/workflows/refresh.yml` - monthly: retrains only if GroupLens ml-latest Last-Modified differs from `docs/data/source_modified.txt` (or manual `force`); rebuilds the TV catalog every run. Needs repo secret `TMDB_API_KEY`. Commits `docs/data/last_updated.json` every run (keeps cron alive), requests a Pages build. Failure → `stale-data` issue.
