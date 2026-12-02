# Movie & TV Recommender

Rate movies or TV shows → ranked recommendations. Builds on the DSCI-4093 capstone (its notebooks/R code now live in `capstone/`; data not included). Site: `docs/` on GitHub Pages (legacy branch build, main /docs). The deployed model is **EASE** and runs fully in the browser; there is no backend (the old FastAPI app and Render deploy were removed)..

## Layout
- `recsys/` - `data.py` (loads `data/<name>/*.parquet`), `models.py` (Popularity, BiasBaseline, FunkSVD, PMF, ImplicitALS, BPR, EASE), `metrics.py`.
- `scripts/download_data.py [ml-latest|ml-32m|ml-latest-small]` → `data/` (gitignored; MovieLens license forbids redistribution - never commit raw ratings).
- `scripts/evaluate.py` / `tune.py` → `results/`. Model params live in `evaluate.MODELS`.
- `scripts/fetch_posters.py` needs `TMDB_API_KEY`; caches `data/posters.json`. Movies without posters are dropped from export.
- `scripts/export_model.py ease` → `artifacts/{model.npz,movies.json}` (gitignored intermediate) (EASE pruned to top-200 neighbours/movie).
- `scripts/fetch_tv.py` needs `TMDB_API_KEY`; writes `docs/data/tv.json` (~3k most-voted TMDB shows + each one's TMDB recommendations as catalog indices). MovieLens has no TV, so TV doesn't use EASE. Also writes `data/tv_meta.json` (keywords/people/overview, unpublished).
- `scripts/build_bridge.py` needs `TMDB_API_KEY` (caches `data/movie_meta.json`); TF-IDF over TMDB metadata → `docs/data/bridge.bin` (top-20 movie↔TV content neighbours, uint16 idx + uint8 sim; header has catalog checksums). Must be rebuilt whenever movies.json or tv.json changes.
- `scripts/export_static.py` → `docs/data/{movies.json,meta.json,ease/<shard>.bin}` (100 rows/shard; int32 header+indptr+indices, float32 data).

## Site
`docs/index.html`, `docs/recommender.js` (EASE, movies), `docs/tv.js` (TV: scores via TMDB recommendation links), `docs/hybrid.js` (blends EASE + TV links + bridge into one ranking; each source max-scaled, mixed by liked-weight share, bridge ×0.6 and × popularity-percentile^4 (POP_GAMMA, same value in build_bridge.py neighbour selection); movie-only ratings ⇒ exactly the EASE ranking; All view is interleaved by `Hybrid.mix` so TV share stays at the liked-weight share clamped to 30–70%), `docs/app.js` (UI; All/Movies/TV switch, default All, filters browsing + recs only; ratings in localStorage under `ratings` / `tvRatings`, both always used; switch hidden if `tv.json` missing). Bump the `?v=` on script/style tags when changing them. Serve with `python -m http.server -d docs`.

## Automation
`.github/workflows/refresh.yml` - monthly: retrains only if GroupLens ml-latest Last-Modified differs from `docs/data/source_modified.txt` (or manual `force`); rebuilds the TV catalog and bridge every run. Needs repo secret `TMDB_API_KEY`. Commits `docs/data/last_updated.json` every run (keeps cron alive), requests a Pages build. Failure → `stale-data` issue.
