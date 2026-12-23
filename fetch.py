#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Fetch the latest Ministry of Education news.

Primary source: Google News RSS (Egypt / Arabic), retried with backoff because
datacenter IPs (GitHub Actions) are often rate-limited with HTTP 429.
Fallback source: Bing News RSS.
The job never fails on a network problem, and feed.xml is only replaced when
real items were collected, so a bad fetch can never blank the site.
"""
import os
import random
import re
import sys
import time
import urllib.parse
import urllib.request

QUERIES = [
    '"وزارة التربية والتعليم"',
    '"وزير التربية والتعليم"',
    '"التعليم" امتحانات',
]

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "feed.xml")

UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36")
HEADERS = {
    "User-Agent": UA,
    "Accept": "application/rss+xml,application/xml,text/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "ar,en;q=0.8",
}

WAITS = (4, 12, 30)


def get(url, attempts=3):
    """Return the body, or None. Retries transient errors with backoff."""
    last = None
    for i in range(attempts):
        try:
            req = urllib.request.Request(url, headers=HEADERS)
            with urllib.request.urlopen(req, timeout=25) as r:
                return r.read().decode("utf-8", "replace")
        except Exception as e:  # noqa: BLE001 - any network error is retried
            last = e
            code = getattr(e, "code", None)
            print("attempt %d failed for %s: %s %s"
                  % (i + 1, url.split("?")[0], type(e).__name__, code or ""),
                  file=sys.stderr)
            if code in (400, 401, 403, 404):
                break
            if i < attempts - 1:
                time.sleep(WAITS[min(i, len(WAITS) - 1)] + random.random() * 3)
    print("giving up on %s (%s)" % (url.split("?")[0], last), file=sys.stderr)
    return None


def split_items(xml):
    out = []
    for chunk in xml.split("<item>")[1:]:
        body = chunk.split("</item>", 1)[0]
        if "<title>" in body and "<link>" in body:
            out.append("<item>" + body + "</item>")
    return out


def google_items():
    items = []
    for q in QUERIES:
        url = ("https://news.google.com/rss/search?q=" + urllib.parse.quote(q)
               + "&hl=ar&gl=EG&ceid=EG:ar")
        xml = get(url)
        if xml:
            got = split_items(xml)
            print("google %s -> %d" % (q, len(got)), file=sys.stderr)
            items.extend(got)
        time.sleep(1.5 + random.random() * 2)
    return items


def bing_items():
    items = []
    for q in QUERIES:
        url = ("https://www.bing.com/news/search?q=" + urllib.parse.quote(q)
               + "&format=RSS&setlang=ar&cc=EG")
        xml = get(url, attempts=2)
        if not xml:
            continue
        got = split_items(xml)
        for raw in got:
            title = re.search(r"<title>(.*?)</title>", raw, re.S)
            if not title:
                continue
            t = title.group(1).strip()
            m = re.match(r"^(.*)\s+-\s+([^-]{2,40})$", t)
            if m:
                t, src = m.group(1).strip(), m.group(2).strip()
                raw = raw.replace(title.group(1), t, 1)
                if "<source>" not in raw:
                    raw = raw.replace("</item>",
                                      "<source>%s</source></item>" % src, 1)
            items.append(raw)
        print("bing %s -> %d" % (q, len(got)), file=sys.stderr)
        time.sleep(1 + random.random())
    return items


def main():
    items = google_items()
    source = "google"
    if len(items) < 8:
        extra = bing_items()
        if len(extra) > len(items):
            items, source = extra, "bing"
        else:
            items.extend(extra)
    # drop exact duplicate links
    seen, unique = set(), []
    for it in items:
        link = re.search(r"<link>(.*?)</link>", it, re.S)
        key = (link.group(1).strip() if link else it[:80])
        if key in seen:
            continue
        seen.add(key)
        unique.append(it)

    if len(unique) < 5:
        print("only %d items, keeping the current feed.xml untouched"
              % len(unique), file=sys.stderr)
        return 0

    merged = ('<?xml version="1.0" encoding="UTF-8"?><rss version="2.0">'
              "<channel><title>moe</title>" + "".join(unique) + "</channel></rss>")
    with open(OUT, "w", encoding="utf-8") as f:
        f.write(merged)
    print("saved %s with %d items (source: %s)" % (OUT, len(unique), source))
    return 0


if __name__ == "__main__":
    sys.exit(main())
