#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Collect Egyptian Ministry of Education news with images (Bing News RSS)."""
import urllib.parse, urllib.request, subprocess, json, os, re, html, datetime, email.utils

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "news.json")
MAX_AGE_DAYS = 7
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36"

QUERIES = [
    "وزارة التربية والتعليم", "وزير التربية والتعليم", "امتحانات نصف العام",
    "الثانوية العامة", "البكالوريا", "مسابقة المعلمين", "تعليم القاهرة",
    "مصروفات المدارس الخاصة", "امتحان البرمجة أولى ثانوي", "تعليم الجيزة",
    "التعليم الفني", "الشهادة الإعدادية", "رياض الأطفال", "المدارس الدولية",
    "نتيجة الشهادة الثانوية", "جدول امتحانات", "تعليم الإسكندرية", "التربية الخاصة",
    "مدارس المتفوقين", "الأزهر التعليم", "التعليم الأساسي", "غياب الطلاب",
    "تطوير المناهج", "المعلمون المساعدون", "الأنشطة المدرسية", "إجازة نصف العام",
]

# Egyptian outlets we keep (matched against the RSS <News:Source> and the link domain)
EG_SOURCES = [
    "المصري اليوم", "اليوم السابع", "صدى البلد", "الوطن", "القاهرة 24", "مصراوي", "مبتدا",
    "بوابة الشروق", "الشروق", "بوابة الوفد", "الوفد", "الدستور", "أخبار اليوم", "اخبار اليوم",
    "تحيا مصر", "دار المعارف", "فيتو", "كشكول", "السبورة", "صوت الأمة", "بوابة الغد",
    "المصدر", "الأخبار المسائي", "الحق والضلال", "الهيئة الوطنية للإعلام", "الشروق نيوز",
]
EG_DOMAINS = [
    "youm7.com", "almasryalyoum.com", "elbalad.news", "elwatannews.com", "cairo24.com",
    "masrawy.com", "mobtada.com", "shorouknews.com", "alwafd.news", "dostor.org",
    "akhbarelyom.com", "tahiamasr.com", "darelmaref.com", "vetogate.com", "soutalomma.com",
    "egypttelegraph.com", "nafeza2world.com", "filgamaa.com", "youlyou.com", "mshireb.com",
    "elzmannews.com", "kashkool.net", "roayahnews.com", "enterpriseam.com",
]
TOPIC = ["تعليم", "مدرس", "طالب", "طلاب", "امتحان", "معلم", "التربية", "الثانوية",
         "البكالوريا", "ابتدائي", "إعدادي", "ابتدائى", "اعدادى", "مناهج", "الجامعة"]

# A ministry news site never carries crime, accident or court stories.
BLOCK_RE = re.compile(
    r"(?<![\w])(?:ال)?(?:"
    r"جريم|قتل|اعتداء|حادث|وفاة|وفيات|مصرع|ضبط|حبس|تحرش|جثة|جثث|انتحار|مشاجر|سرق|مشنق|أجساد|جنايات|محكمة"
    r")\w*")

# A real education keyword has to be in the title, not just any loose substring.
EDU = ["تعليم", "مدرسة", "مدارس", "مدرسه", "طالب", "طلاب", "امتحان", "امتحانات",
       "معلم", "معلمين", "وزارة التربية", "التربية والتعليم", "الثانوية", "البكالوريا",
       "ابتدائي", "ابتدائى", "إعدادي", "اعدادى", "مناهج", "جامعة", "الأزهر", "رياض أطفال"]

def plain(s):
    """Drop Arabic diacritics and tatweel so matching is not fooled by them."""
    return re.sub(r"[\u064B-\u0652\u0640\u0670]", "", s or "")

def fetch(q):
    url = ("https://www.bing.com/news/search?q=" + urllib.parse.quote(q)
           + "&format=RSS&setlang=ar&cc=EG&qft=sortbydate%3d%221%22")
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    try:
        with urllib.request.urlopen(req, timeout=20) as r:
            return r.read().decode("utf-8", "replace")
    except Exception:
        return ""

def real_link(bing):
    m = re.search(r"[?&]url=([^&]+)", html.unescape(bing))
    return urllib.parse.unquote(m.group(1)) if m else ""

def main():
    seen, rows = set(), []
    dropped_blocked = dropped_topic = dropped_foreign = dropped_stale = 0
    for q in QUERIES:
        xml = fetch(q)
        for it in re.findall(r"<item>(.*?)</item>", xml, re.S):
            t = re.search(r"<title>(.*?)</title>", it, re.S)
            if not t:
                continue
            title = html.unescape(t.group(1)).strip()
            src = re.search(r"<News:Source>(.*?)</News:Source>", it)
            source = html.unescape(src.group(1)).strip() if src else ""
            lm = re.search(r"<link>(.*?)</link>", it, re.S)
            if not lm:
                continue
            link = real_link(html.unescape(lm.group(1)))
            desc = re.search(r"<description>(.*?)</description>", it, re.S)
            desc = html.unescape(desc.group(1)).strip() if desc else ""
            pub = re.search(r"<pubDate>(.*?)</pubDate>", it)
            img = re.search(r"<News:Image>(.*?)</News:Image>", it)
            img = html.unescape(img.group(1)) if img else ""
            key = re.sub(r"\W+", "", title)[:60]
            if key in seen or not title:
                continue
            domain = urllib.parse.urlparse(link).netloc.lower()
            eg = (any(s in source for s in EG_SOURCES)
                  or any(d in domain for d in EG_DOMAINS))
            if not eg:
                dropped_foreign += 1
                continue
            clean_title = plain(title)
            if BLOCK_RE.search(clean_title):
                dropped_blocked += 1
                continue
            if not any(k in clean_title for k in EDU):
                dropped_topic += 1
                continue
            if pub:
                try:
                    pubdt = email.utils.parsedate_to_datetime(pub.group(1))
                except Exception:
                    pubdt = None
                if pubdt is not None:
                    if pubdt.tzinfo is None:
                        pubdt = pubdt.replace(tzinfo=datetime.timezone.utc)
                    if (datetime.datetime.now(datetime.timezone.utc) - pubdt) > datetime.timedelta(days=MAX_AGE_DAYS):
                        dropped_stale += 1
                        continue
            seen.add(key)
            rows.append({"title": title, "source": source or domain, "link": link,
                         "excerpt": desc, "pub": pub.group(1) if pub else "", "image": img})
    if len(rows) < 5:
        print("only %d items collected, keeping the current news.json" % len(rows))
        return
    tmp = OUT + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(rows, f, ensure_ascii=False, indent=1)
    os.replace(tmp, OUT)
    print("items:", len(rows), "with image:", sum(1 for r in rows if r["image"]),
          "| dropped: blocked=%d off-topic=%d foreign=%d stale=%d"
          % (dropped_blocked, dropped_topic, dropped_foreign, dropped_stale))

if __name__ == "__main__":
    main()
