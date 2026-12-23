#!/usr/bin/env python3
"""Fetch the latest Ministry of Education news (Google News RSS, Egypt/Arabic)."""
import urllib.request, urllib.parse, os, sys

QUERIES = [
    '"وزارة التربية والتعليم"',
    '"وزير التربية والتعليم"',
    '"التعليم" امتحانات',
]
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "feed.xml")

def main():
    parts = []
    for q in QUERIES:
        url = ("https://news.google.com/rss/search?q=" + urllib.parse.quote(q)
               + "&hl=ar&gl=EG&ceid=EG:ar")
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=25) as r:
            parts.append(r.read().decode("utf-8", "replace"))
    merged = '<?xml version="1.0"?><rss version="2.0"><channel><title>moe</title>'
    for p in parts:
        if "<item>" in p:
            body = p.split("<item>", 1)[1]
            merged += "<item>" + body.split("</channel>", 1)[0]
    merged += "</channel></rss>"
    open(OUT, "w", encoding="utf-8").write(merged)
    print("saved", OUT)

if __name__ == "__main__":
    main()
