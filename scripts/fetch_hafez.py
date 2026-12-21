#!/usr/bin/env python3
"""Download the published Hafez corpus from ganjoor-data and bundle it for offline use."""
import concurrent.futures
import json
import time
import urllib.request
from pathlib import Path

BASE = "https://cdn.jsdelivr.net/gh/ganjoor/ganjoor-data@main/"
OUT = Path("app/src/main/assets/hafez.json")
HEADERS = {"User-Agent": "YALDA-Android-App/1.0 (poetry data build)"}

def get_json(path):
    url = BASE + path
    last = None
    for attempt in range(4):
        try:
            req = urllib.request.Request(url, headers=HEADERS)
            with urllib.request.urlopen(req, timeout=45) as response:
                return json.loads(response.read().decode("utf-8"))
        except Exception as exc:
            last = exc
            time.sleep(1.5 * (attempt + 1))
    raise RuntimeError(f"Could not download {url}: {last}")

def poem_path(full_url):
    parts = full_url.strip("/").split("/")
    if len(parts) < 2 or parts[0] != "hafez":
        raise ValueError(f"Unexpected Hafez URL: {full_url}")
    return "poets/" + "/".join(parts) + ".json"

def category_path(full_url):
    parts = full_url.strip("/").split("/")
    if not parts or parts[0] != "hafez":
        raise ValueError(f"Unexpected category URL: {full_url}")
    return "poets/" + "/".join(parts) + "/_cat.json"

def collect_categories(cat, seen, poem_refs):
    cat_url = cat["FullUrl"]
    if cat_url in seen:
        return
    seen.add(cat_url)
    data = get_json(category_path(cat_url))
    for poem in data.get("Poems", []):
        poem_refs[poem["FullUrl"]] = poem.get("Title", "")
    for child in data.get("ChildCats", []):
        collect_categories(child, seen, poem_refs)

def clean_poem(data, fallback_title):
    verses = sorted(data.get("Verses", []), key=lambda v: v.get("VOrder", 0))
    lines = [v.get("Text", "").strip() for v in verses if v.get("Text", "").strip()]
    if not lines:
        for section in data.get("Sections", []):
            plain = section.get("PlainText", "").strip()
            if plain:
                lines.extend(x.strip() for x in plain.splitlines() if x.strip())
    title = data.get("Title") or fallback_title or "بدون عنوان"
    return {
        "id": data.get("Id"),
        "title": title,
        "fullTitle": data.get("FullTitle", title),
        "url": "https://ganjoor.net" + data.get("FullUrl", ""),
        "text": "\n".join(lines),
        "summary": data.get("PoemSummary") or "",
        "meter": (data.get("Metre") or {}).get("Rhythm", ""),
        "couplets": data.get("Sections", [{}])[0].get("CoupletsCount", 0) if data.get("Sections") else 0
    }

def main():
    root = get_json("poets/hafez/_cat.json")
    refs = {p["FullUrl"]: p.get("Title", "") for p in root.get("Poems", [])}
    seen = set()
    for child in root.get("ChildCats", []):
        collect_categories(child, seen, refs)

    print(f"Found {len(refs)} published Hafez poem records across {len(seen)} collections.")
    results = []
    failures = []
    def fetch(item):
        url, title = item
        return clean_poem(get_json(poem_path(url)), title)
    with concurrent.futures.ThreadPoolExecutor(max_workers=8) as pool:
        futures = {pool.submit(fetch, item): item for item in refs.items()}
        for future in concurrent.futures.as_completed(futures):
            item = futures[future]
            try:
                results.append(future.result())
            except Exception as exc:
                failures.append((item[0], str(exc)))
    results.sort(key=lambda p: (p["id"] is None, p["id"] or 0))
    if failures:
        print(f"ERROR: {len(failures)} poems could not be fetched.")
        for url, error in failures[:20]:
            print(url, error)
        raise SystemExit(1)
    if not results or any(not p["text"] for p in results):
        raise SystemExit("Corpus validation failed: empty result or poem text.")
    payload = {
        "source": "ganjoor/ganjoor-data",
        "sourceUrl": "https://github.com/ganjoor/ganjoor-data",
        "generatedFrom": "Published Hafez poet tree; includes all published categories, including attributed works",
        "count": len(results),
        "poems": results
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(payload, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print(f"Wrote {len(results)} Hafez poems to {OUT} ({OUT.stat().st_size} bytes).")

if __name__ == "__main__":
    main()
