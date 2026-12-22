#!/usr/bin/env python3
"""Build data/news.json from ESPN's sports RSS feeds.

ESPN's RSS terms (https://www.espn.com/espn/news/story?page=rssinfo) allow
showing a feed on a website if we display only what the feed provides,
don't modify headlines, summaries or URLs, link to the full article with
the feed's URL, credit ESPN, and don't put advertising into the feed
content. So titles, descriptions and links are stored exactly as published.

Runs on a schedule in GitHub Actions (.github/workflows/news-refresh.yml),
because the feeds send no CORS headers and browsers can't read them
directly. Stdlib only.
"""
import email.utils
import json
import os
import shutil
import subprocess
import sys
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timezone

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "data", "news.json")
PER_FEED = 12

# (sport key used by the site, display label, feed URL, ESPN API path or None)
# The API path is a fallback: since 2026-12 ESPN answers the RSS URLs with an
# empty HTTP 202 from GitHub's runners, while site.api.espn.com still works.
FEEDS = [
    ("football", "Football", "https://www.espn.com/espn/rss/soccer/news", "soccer/all"),
    ("cricket", "Cricket", "https://www.espn.com/espn/rss/cricket/news", "cricket/all"),
    ("nba", "NBA", "https://www.espn.com/espn/rss/nba/news", "basketball/nba"),
    ("nfl", "NFL", "https://www.espn.com/espn/rss/nfl/news", "football/nfl"),
    ("f1", "Formula 1", "https://www.espn.com/espn/rss/f1/news", "racing/f1"),
    ("ufc", "UFC", "https://www.espn.com/espn/rss/mma/news", "mma/all"),
    ("tennis", "Tennis", "https://www.espn.com/espn/rss/tennis/news", "tennis/all"),
    ("rugby", "Rugby", "https://www.espn.com/espn/rss/rugby/news", "rugby/all"),
    ("golf", "Golf", "https://www.espn.com/espn/rss/golf/news", "golf/all"),
    ("motorsport", "Motorsport", "https://www.espn.com/espn/rss/rpm/news", "racing/all"),
    ("boxing", "Boxing", "https://www.espn.com/espn/rss/boxing/news", None),
    ("hockey", "Hockey", "https://www.espn.com/espn/rss/nhl/news", "hockey/nhl"),
]
API = "https://site.api.espn.com/apis/site/v2/sports/{}/news?limit=" + str(PER_FEED)
SOURCE = "ESPN"


def text(el, tag):
    found = el.find(tag)
    return (found.text or "").strip() if found is not None and found.text else ""


def exact(s):
    # ESPN's terms forbid modifying feed content, so only surrounding
    # whitespace is trimmed; the text is otherwise stored as published.
    return (s or "").strip()


def iso(pub):
    try:
        return email.utils.parsedate_to_datetime(pub).astimezone(timezone.utc).isoformat()
    except (TypeError, ValueError):
        return None


USER_AGENT = "Mozilla/5.0 (compatible; kick-sports-news/1.0)"


def fetch(url):
    # ESPN's CDN firewall challenges Python's HTTP client from cloud runners
    # (HTTP 202 with an empty body) but serves curl normally, so prefer curl
    # when it's installed (it is on GitHub's runners) and fall back to urllib.
    if shutil.which("curl"):
        return subprocess.run(
            ["curl", "-sSfL", "--max-time", "30", "-A", USER_AGENT, url],
            check=True, capture_output=True,
        ).stdout
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.read()


def rss_entries(url):
    for it in ET.fromstring(fetch(url)).iter("item"):
        yield text(it, "title"), text(it, "description"), text(it, "link"), iso(text(it, "pubDate"))


def api_entries(url):
    for a in json.loads(fetch(url)).get("articles") or []:
        link = ((a.get("links") or {}).get("web") or {}).get("href", "")
        yield a.get("headline", ""), a.get("description", ""), link, a.get("published")


def load_previous():
    try:
        with open(OUT, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return {}


def main():
    previous = load_previous()
    prev_items = previous.get("items") or []
    items, seen, failed = [], set(), []
    for sport, label, url, api_path in FEEDS:
        sources = [(url, rss_entries)]
        if api_path:
            sources.append((API.format(api_path), api_entries))
        entries = None
        for src, reader in sources:
            try:
                entries = list(reader(src))
                if entries:
                    break
                print(f"skip {src}: no items", file=sys.stderr)
            except Exception as e:
                print(f"skip {src}: {e}", file=sys.stderr)
        if not entries:
            # Keep this sport's last good headlines instead of emptying its page.
            kept = [x for x in prev_items if x.get("sport") == sport]
            print(f"no fresh items for {sport}; keeping {len(kept)} previous items", file=sys.stderr)
            items.extend(kept)
            seen.update(x["link"] for x in kept)
            failed.append(sport)
            continue
        count = 0
        for title, summary, link, published in entries:
            link, title = exact(link), exact(title)
            if not link or not title or link in seen:
                continue
            seen.add(link)
            items.append({
                "title": title,
                "summary": exact(summary),
                "link": link,
                "published": published,
                "source": SOURCE,
                "sport": sport,
                "sportLabel": label,
            })
            count += 1
            if count >= PER_FEED:
                break

    if failed:
        print(f"::warning::No fresh headlines for: {', '.join(failed)}")
    if len(failed) == len(FEEDS):
        # Fail the run so a blocked source shows up red instead of a quiet "No changes".
        print("::error::Every feed failed; headlines were not refreshed")
        return 1

    if not items:
        print("No items fetched; leaving existing data untouched", file=sys.stderr)
        return 1

    items.sort(key=lambda x: x["published"] or "", reverse=True)

    # Skip the write when headlines are unchanged, so the job doesn't commit
    # (and redeploy) just because the timestamp moved.
    if prev_items == items:
        print("No changes")
        return 0

    data = {"fetchedAt": datetime.now(timezone.utc).isoformat(timespec="seconds"), "items": items}
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=1)
    print(f"Wrote {len(items)} headlines")
    return 0


if __name__ == "__main__":
    sys.exit(main())
