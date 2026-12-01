"""Build the TV catalog for the site from TMDB (no MovieLens data involved).

MovieLens has no TV ratings, so TV recommendations use TMDB's per-show "recommendations"
lists instead of a trained model. This pulls the most-voted shows, then each show's
recommendation list, and keeps only links that point inside the catalog.

    TMDB_API_KEY=... python scripts/fetch_tv.py [n_shows] [min_votes]

Writes docs/data/tv.json: a list of shows, most-voted first, where `recs` holds catalog
indices in TMDB's order (best first).
"""
import json
import os
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import requests

OUT = Path(__file__).resolve().parents[1] / "docs" / "data" / "tv.json"
API = "https://api.themoviedb.org/3"
REC_PAGES = 2  # 20 recommendations per page
# talk shows, news, reality and soaps dominate raw vote counts but make poor recommendations
SKIP_GENRES = {10767, 10763, 10764, 10766}


def main(n_shows="3000", min_votes="200"):
    key = os.environ["TMDB_API_KEY"]
    session = requests.Session()

    def get(path, **params):
        for attempt in range(5):
            resp = session.get(f"{API}{path}", params={"api_key": key, **params}, timeout=30)
            if resp.status_code == 429 or resp.status_code >= 500:
                time.sleep(2 ** attempt)
                continue
            resp.raise_for_status()
            return resp.json()
        resp.raise_for_status()

    genres = {g["id"]: g["name"] for g in get("/genre/tv/list")["genres"]}

    shows, seen, page = [], set(), 1
    while len(shows) < int(n_shows) and page <= 500:  # TMDB caps discover at 500 pages
        data = get("/discover/tv", sort_by="vote_count.desc", page=page,
                   **{"vote_count.gte": min_votes, "include_adult": "false"})
        for s in data["results"]:
            if s["id"] in seen or not s.get("poster_path") or SKIP_GENRES & set(s["genre_ids"]):
                continue
            seen.add(s["id"])
            shows.append(s)
        if page >= data["total_pages"]:
            break
        page += 1
    shows = shows[:int(n_shows)]
    print(f"{len(shows):,} shows from {page} discover pages")

    def details(show):
        d = get(f"/tv/{show['id']}", append_to_response="external_ids,recommendations")
        recs = [r["id"] for r in d["recommendations"]["results"]]
        for p in range(2, min(REC_PAGES, d["recommendations"]["total_pages"]) + 1):
            recs += [r["id"] for r in get(f"/tv/{show['id']}/recommendations", page=p)["results"]]
        return d, recs

    with ThreadPoolExecutor(16) as pool:
        fetched = list(pool.map(details, shows))

    index = {s["id"]: i for i, s in enumerate(shows)}
    out = []
    for show, (d, recs) in zip(shows, fetched):
        first = show.get("first_air_date") or ""
        out.append({
            "id": show["id"],
            "title": show["name"],
            "year": int(first[:4]) if first[:4].isdigit() else None,
            "genres": [genres[g] for g in show["genre_ids"] if g in genres],
            "tmdb": show["id"],
            "imdb": (d.get("external_ids") or {}).get("imdb_id") or None,
            "poster": show["poster_path"],
            "n": show["vote_count"],
            "avg": round(show["vote_average"] / 2, 2),  # TMDB rates out of 10
            "recs": [index[r] for r in dict.fromkeys(recs) if r in index and r != show["id"]],
        })
    OUT.write_text(json.dumps(out, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    linked = sum(bool(s["recs"]) for s in out)
    print(f"Wrote {len(out):,} shows to {OUT} ({linked:,} with in-catalog recommendations)")


if __name__ == "__main__":
    main(*sys.argv[1:])
