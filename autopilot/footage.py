"""Free stock footage from Pexels (primary) and Pixabay (backup)."""
import os
import re
import time
from pathlib import Path

import requests

PEXELS_KEY = os.environ.get("PEXELS_API_KEY", "")
PIXABAY_KEY = os.environ.get("PIXABAY_API_KEY", "")


def _pexels(query: str, portrait: bool) -> list[dict]:
    if not PEXELS_KEY:
        return []
    r = requests.get(
        "https://api.pexels.com/videos/search",
        headers={"Authorization": PEXELS_KEY},
        params={"query": query, "per_page": 15, "orientation": "portrait" if portrait else "landscape"},
        timeout=30,
    )
    r.raise_for_status()
    out = []
    for v in r.json().get("videos", []):
        files = [f for f in v["video_files"] if f.get("file_type") == "video/mp4" and f.get("width")]
        if not files:
            continue
        # Smallest file that is still at least HD on its short side.
        hd = [f for f in files if min(f["width"], f["height"]) >= 1080]
        if not hd:
            continue
        best = min(hd, key=lambda f: f["width"] * f["height"])
        slug = (v.get("url") or "").rstrip("/").rsplit("/", 1)[-1]          # e.g. "people-walking-on-street-855564"
        words = " ".join([slug.replace("-", " ")] + [t if isinstance(t, str) else t.get("title", "") for t in v.get("tags") or []])
        out.append({"id": f"pexels-{v['id']}", "url": best["link"], "duration": v.get("duration", 0), "words": words})
    return out


def _pixabay(query: str, portrait: bool) -> list[dict]:
    """Sharp clips only: 4K for Shorts (cropped to vertical) or portrait clips; 1080p+ for long videos."""
    if not PIXABAY_KEY:
        return []
    r = requests.get(
        "https://pixabay.com/api/videos/",
        params={"key": PIXABAY_KEY, "q": query, "per_page": 30, "safesearch": "true",
                "video_type": "film", "min_width": 0 if portrait else 1920},
        timeout=30,
    )
    r.raise_for_status()
    out = []
    for v in r.json().get("hits", []):
        sizes = [f for f in v["videos"].values() if f.get("url") and f.get("width")]
        if portrait:
            ok = [f for f in sizes if f["height"] >= 1920 and (f["height"] > f["width"] or f["width"] >= 3840)]
        else:
            ok = [f for f in sizes if f["width"] >= 1920]
        if not ok:
            continue
        # Smallest file that is still sharp enough; skip giant downloads.
        best = min(ok, key=lambda f: f.get("size") or f["width"] * f["height"])
        if (best.get("size") or 0) > 150_000_000:
            continue
        out.append({"id": f"pixabay-{v['id']}", "url": best["url"], "duration": v.get("duration", 0),
                    "words": v.get("tags", "")})
    return out


_STOP = {"a", "an", "the", "of", "on", "in", "at", "and", "with", "to", "for", "close", "up", "closeup", "shot",
         "view", "video", "footage", "stock", "busy", "old", "new", "big", "small"}


def _stem(w: str) -> str:
    w = w.lower()
    for end in ("ing", "es", "s"):
        if len(w) > 4 and w.endswith(end):
            return w[: -len(end)]
    return w


def relevance(query: str, words: str) -> float:
    """Share of the query's content words found in a clip's title/tags (0..1). Stock search ranks by its own
    idea of relevance; "restaurant kitchen busy" once returned a crowd walking (andy, 2026-12-19)."""
    want = {_stem(w) for w in re.findall(r"[a-z]+", query.lower()) if w not in _STOP}
    have = {_stem(w) for w in re.findall(r"[a-z]+", (words or "").lower())}
    return len(want & have) / len(want) if want else 1.0


def find_clips(query: str, portrait: bool, used: set[str], n: int, strict: bool = False) -> list[dict]:
    """Up to n unused clips for a query whose title/tags match it: first clips matching at least half the
    query's words (full query, then its first two words), then any partial match, and only then whatever
    the search ranked first (so a shot is never left without footage)."""
    seen, pool = set(), []
    for q in dict.fromkeys((query, " ".join(query.split()[:2]))):   # single words match too loosely
        for clip in _pexels(q, portrait) + _pixabay(q, portrait):
            if clip["id"] not in used and clip["id"] not in seen and clip["duration"] >= 3:
                seen.add(clip["id"])
                pool.append(clip)
        if sum(relevance(query, c.get("words", "")) >= 0.5 for c in pool) >= n:
            break                                                    # enough good matches: save API calls
    # head noun: last word before any "on/in/with..." ("fast food WORKER", "BURGER on tray"); a pizza
    # tagged "fast food" or a teapot on a tray isn't it
    lead = re.split(r"\b(?:on|in|at|with|of|for|under|over|from|by)\b", query.lower())[0]
    content = [_stem(w) for w in re.findall(r"[a-z]+", lead) if w not in _STOP]
    head = content[-1] if content else ""

    def has_head(clip: dict) -> bool:
        return not head or head in {_stem(w) for w in re.findall(r"[a-z]+", clip.get("words", "").lower())}

    picks = []
    # every word first ("fast food worker" -> a bee tagged "food, worker" only scores 2/3)
    tiers = ((1.0, True), (0.5, True), (0.5, False), (0.01, False), (-1.0, False))
    for floor, need_head in (tiers[:1] if strict else tiers):     # strict: only real matches
        for clip in pool:
            if len(picks) == n:
                break
            if clip["id"] in used or relevance(query, clip.get("words", "")) < floor or (need_head and not has_head(clip)):
                continue
            if floor < 0:
                print(f"clip for {query!r}: no title match, using search's first pick {clip['id']}")
            picks.append(clip)
            used.add(clip["id"])
    return picks


def download(clip: dict, dest: Path) -> Path | None:
    """Download with backoff on rate limits (Pixabay's CDN answers 429 when pushed); None if it never works."""
    for attempt in range(6):
        try:
            with requests.get(clip["url"], stream=True, timeout=120) as r:
                if r.status_code == 429 or r.status_code >= 500:
                    wait = float(r.headers.get("Retry-After") or 0) or 5 * 2 ** attempt
                    time.sleep(min(wait, 120))
                    continue
                r.raise_for_status()
                with open(dest, "wb") as f:
                    for chunk in r.iter_content(1 << 20):
                        f.write(chunk)
            return dest
        except requests.RequestException:
            time.sleep(5 * 2 ** attempt)
    return None


# --- High-resolution photos from Wikimedia Commons (free licences, credited in the description) ---

COMMONS_API = "https://commons.wikimedia.org/w/api.php"
UA = {"User-Agent": "youtube-autopilot/1.0 (https://github.com/andygohproperty-cmd/youtube-autopilot)"}
FREE = ("cc0", "public domain", "pd", "cc by", "cc-by")      # no NC / ND licences


def _plain(html: str) -> str:
    import re
    return re.sub(r"<[^>]+>", "", html or "").strip()


def commons_image(query: str, dest: Path, used: set[str], min_width: int = 1600) -> tuple[Path, str] | None:
    """`query` is a search ("federal reserve building") or an exact "File:..." title.
    Returns (image, credit line) for the first unused, freely licensed, large photo."""
    params = {"action": "query", "format": "json", "prop": "imageinfo",
              "iiprop": "url|size|extmetadata|mime", "iiurlwidth": 2560}
    if query.startswith("File:"):
        params["titles"] = query
    else:
        params.update({"generator": "search", "gsrsearch": f"{query} filetype:bitmap",
                       "gsrnamespace": 6, "gsrlimit": 12})
    pages = None
    for attempt in range(3):   # Commons rate-limits bursts (429/503): back off and retry
        try:
            r = requests.get(COMMONS_API, params=params, headers=UA, timeout=30)
            r.raise_for_status()
            pages = sorted(r.json().get("query", {}).get("pages", {}).values(), key=lambda p: p.get("index", 0))
            break
        except (requests.RequestException, ValueError) as e:
            print(f"commons search {query!r} failed (try {attempt + 1}): {str(e)[:160]}")
            time.sleep(5 * (attempt + 1))
    if pages is None:
        return None
    if not pages:
        print(f"commons search {query!r}: no results; response: {r.text[:300]!r}")
        if not query.startswith("File:") and params.get("gsrsearch", "").endswith(" filetype:bitmap"):
            try:   # retry the plain search (no CirrusSearch keyword)
                params["gsrsearch"] = query
                r = requests.get(COMMONS_API, params=params, headers=UA, timeout=30)
                pages = sorted(r.json().get("query", {}).get("pages", {}).values(), key=lambda p: p.get("index", 0))
                print(f"commons plain search {query!r}: {len(pages)} results")
            except (requests.RequestException, ValueError) as e:
                print(f"commons plain search {query!r} failed: {str(e)[:160]}")
    for p in pages:
        info = (p.get("imageinfo") or [{}])[0]
        meta = info.get("extmetadata", {})
        lic = _plain(meta.get("LicenseShortName", {}).get("value", "")).lower()
        if (p["title"] in used or info.get("width", 0) < min_width or info.get("mime") not in ("image/jpeg", "image/png")
                or not lic.startswith(FREE) or "nc" in lic.split("-") or "nd" in lic.split("-")):
            continue
        try:
            img = requests.get(info.get("thumburl") or info["url"], headers=UA, timeout=60)
            img.raise_for_status()
        except requests.RequestException as e:
            print(f"commons download {p['title']!r} failed: {str(e)[:160]}")
            continue
        dest.write_bytes(img.content)
        used.add(p["title"])
        artist = _plain(meta.get("Artist", {}).get("value", "")) or "unknown"
        lic_name = _plain(meta.get("LicenseShortName", {}).get("value", ""))
        credit = f"{artist[:60]}, {lic_name}, commons.wikimedia.org/?curid={p.get('pageid', '')}"
        return dest, credit
    return None
