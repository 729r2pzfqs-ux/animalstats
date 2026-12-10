#!/usr/bin/env python3
"""Tell IndexNow (Bing, Yandex, Seznam, Naver, Yep) which pages a deploy changed.

Run by the `indexnow` job in .github/workflows/deploy.yml after GitHub Pages has deployed.
The site is built in CI (output/ is not committed), so changes are found by comparing
sitemaps instead of a git diff: a URL is sent when it is new or its <lastmod> changed
since the sitemap that was live before this deploy.

    python3 .github/indexnow.py --host animalstats.org --key KEY --old old.xml --new output/sitemap.xml
    python3 .github/indexnow.py ... --all          # every URL in the new sitemap
    python3 .github/indexnow.py ... --dry-run      # print, send nothing

Google does not use IndexNow; the sitemap still covers Google.
"""
import argparse
import json
import os
import re
import sys
import time
import urllib.error
import urllib.request

ENDPOINT = "https://api.indexnow.org/indexnow"
BATCH = 10000  # protocol maximum per request


def log(msg):
    print(msg, flush=True)


def sitemap(path):
    """{url: lastmod} from a sitemap file; {} when the file is missing or empty."""
    if not path or not os.path.exists(path):
        return {}
    text = open(path, encoding="utf-8").read()
    out = {}
    for block in re.findall(r"<url>(.*?)</url>", text, re.S):
        loc = re.search(r"<loc>\s*([^<]+?)\s*</loc>", block)
        mod = re.search(r"<lastmod>\s*([^<]+?)\s*</lastmod>", block)
        if loc:
            out[loc.group(1)] = mod.group(1) if mod else ""
    return out


def key_is_live(site, key):
    req = urllib.request.Request(f"{site}/{key}.txt", headers={"User-Agent": "indexnow-ping (GitHub Actions)"})
    for _ in range(10):
        try:
            with urllib.request.urlopen(req, timeout=30) as r:
                if r.read().decode("utf-8", "replace").strip() == key:
                    return True
        except (urllib.error.URLError, TimeoutError):
            pass
        time.sleep(30)
    return False


def submit(host, key, urls):
    site = f"https://{host}"
    for i in range(0, len(urls), BATCH):
        chunk = urls[i:i + BATCH]
        body = json.dumps({"host": host, "key": key, "keyLocation": f"{site}/{key}.txt",
                           "urlList": chunk}).encode()
        req = urllib.request.Request(ENDPOINT, data=body, method="POST",
                                     headers={"Content-Type": "application/json; charset=utf-8"})
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                log(f"{len(chunk)} URLs -> HTTP {r.status}")
        except urllib.error.HTTPError as e:
            sys.exit(f"{len(chunk)} URLs -> HTTP {e.code}: {e.read().decode()[:300]}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--host", required=True)
    ap.add_argument("--key", required=True)
    ap.add_argument("--new", required=True, help="sitemap of the build that was just deployed")
    ap.add_argument("--old", help="sitemap that was live before the deploy")
    ap.add_argument("--all", action="store_true")
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()

    site = f"https://{a.host}"
    new, old = sitemap(a.new), sitemap(a.old)
    if not new:
        sys.exit(f"{a.new} has no URLs; not pinging.")
    if a.all or not old:
        urls = sorted(new)
        if not old and not a.all:
            log("No previous sitemap to compare with; submitting every URL.")
    else:
        urls = sorted(u for u, m in new.items() if old.get(u) != m)

    log(f"{len(urls)} URL(s) to submit for {a.host}.")
    for u in urls[:25]:
        log("  " + u)
    if len(urls) > 25:
        log(f"  ... and {len(urls) - 25} more")
    if not urls or a.dry_run:
        return
    if not key_is_live(site, a.key):
        sys.exit(f"{site}/{a.key}.txt is not serving the key; not pinging.")
    submit(a.host, a.key, urls)


if __name__ == "__main__":
    main()
