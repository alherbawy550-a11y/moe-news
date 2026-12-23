#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Build a static Arabic news site for the Egyptian Ministry of Education."""
import xml.etree.ElementTree as ET
import html, re, os, datetime, unicodedata
from email.utils import parsedate_to_datetime

HERE = os.path.dirname(os.path.abspath(__file__))
FEED = os.path.join(HERE, "feed.xml")
OUT = HERE
CAIRO = datetime.timezone(datetime.timedelta(hours=2))

CATS = [
    ("امتحانات", ["امتحان", "امتحانات", "الفرصة الثانية", "نتيجة", "نتائج", "تصحيح", "لجان"]),
    ("المعلمون والوظائف", ["معلم", "معلمين", "المعلمين", "مسابقة", "تعيين", "وظائف", "تثبيت", "تدريبات", "مساعد", "المديريات", "كادر"]),
    ("البكالوريا والثانوية", ["بكالوريا", "الثانوية", "ثانوي", "أولى ثانوى", "الإعدادية"]),
    ("مدارس ومصروفات", ["مدارس", "مصروفات", "خاصة", "دولية", "رياض أطفال", "كتاب", "كتب"]),
    ("قرارات وبيانات", ["قرار", "قرارات", "بيان", "تعليمات", "وزير"]),
    ("أنشطة وفعاليات", ["فعاليات", "احتفالية", "ملتقى", "أنشطة", "تكريم", "معرض", "يوم"]),
]
SKIP_SOURCES = {"facebook"}
AR_DAYS = ["الاثنين","الثلاثاء","الأربعاء","الخميس","الجمعة","السبت","الأحد"]
AR_MONTHS = ["يناير","فبراير","مارس","أبريل","مايو","يونيو","يوليو","أغسطس","سبتمبر","أكتوبر","نوفمبر","ديسمبر"]

def fmt_ar(dt):
    return f"{AR_DAYS[dt.weekday()]} {dt.day} {AR_MONTHS[dt.month-1]} {dt.year}"

def fmt_time_ar(dt):
    h = dt.strftime("%I:%M %p").replace("AM", "ص").replace("PM", "م")
    return h.lstrip("0")

def clean_title(t, src):
    t = html.unescape(t or "").strip()
    for suffix in (f" - {src}", f" | {src}", f" -{src}"):
        if src and t.endswith(suffix):
            t = t[: -len(suffix)]
    t = re.sub(r"https?://\S+", "", t)
    t = re.sub(r"\s*\|\s*(صور|فيديو)\s*$", "", t)
    return re.sub(r"\s+", " ", t).strip(" -|")

def norm(t):
    t = unicodedata.normalize("NFKD", t)
    t = re.sub(r"[^\w\s]", " ", t)
    return [w for w in t.split() if len(w) > 2]

def similar(a, b):
    A, B = set(norm(a)), set(norm(b))
    if not A or not B:
        return False
    return len(A & B) / min(len(A), len(B)) > 0.62

def categorize(title):
    for name, keys in CATS:
        if any(k in title for k in keys):
            return name
    return "أخبار الوزارة"

def when(dt):
    now = datetime.datetime.now(datetime.timezone.utc)
    mins = (now - dt).total_seconds() / 60
    if mins < 60:
        return f"قبل {max(1, int(mins))} دقيقة"
    if mins < 60 * 12:
        return f"قبل {int(mins // 60)} ساعة"
    local = dt.astimezone(CAIRO)
    today = now.astimezone(CAIRO).date()
    if local.date() == today:
        return "اليوم " + fmt_time_ar(local)
    if (today - local.date()).days == 1:
        return "أمس"
    return local.strftime("%d/%m/%Y")

def main():
    if not os.path.exists(FEED):
        print("no feed.xml, keeping the current index.html")
        return 0
    try:
        root = ET.parse(FEED).getroot()
    except Exception as e:
        print("feed.xml unreadable (%s), keeping the current index.html" % e)
        return 0
    rows, seen = [], []
    for it in root.iter("item"):
        title_raw = it.findtext("title") or ""
        src_el = it.find("source")
        src = (src_el.text or "").strip() if src_el is not None else ""
        if src.startswith("http"):
            src = re.sub(r"^https?://(www\.)?", "", src).split("/")[0]
        if src.lower() in SKIP_SOURCES:
            continue
        title = clean_title(title_raw, src)
        if len(title) < 25:
            continue
        try:
            dt = parsedate_to_datetime(it.findtext("pubDate"))
        except Exception:
            continue
        if any(similar(title, s) for s in seen):
            continue
        seen.append(title)
        rows.append({
            "title": title, "source": src or "أخبار",
            "link": html.unescape(it.findtext("link") or "#"),
            "dt": dt, "cat": categorize(title),
        })
    if not rows:
        print("no usable items in feed.xml, keeping the current index.html")
        return 0
    rows.sort(key=lambda r: r["dt"], reverse=True)
    fresh = [r for r in rows if (datetime.datetime.now(datetime.timezone.utc) - r["dt"]).days < 3]
    pool = fresh or rows
    focused = [r for r in pool if ("التعليم" in r["title"] or "الوزارة" in r["title"] or "الوزير" in r["title"])
               and (datetime.datetime.now(datetime.timezone.utc) - r["dt"]).total_seconds() < 86400]
    lead = (focused or pool)[0]
    rest = [r for r in pool if r is not lead]
    cats = [c for c, _ in CATS]
    counts = {c: sum(1 for r in rows if r["cat"] == c) for c in cats}

    def esc(s):
        return html.escape(s, quote=True)

    cards = "\n".join(f"""
      <article class="card" data-cat="{esc(r['cat'])}">
        <span class="tag">{esc(r['cat'])}</span>
        <h3><a href="{esc(r['link'])}" target="_blank" rel="noopener">{esc(r['title'])}</a></h3>
        <div class="src"><span>{esc(r['source'])}</span><i>•</i><span>{esc(when(r['dt']))}</span></div>
      </article>""" for r in rest[:30])

    chips = "".join(
        f'<button class="chip{" on" if i == 0 else ""}" data-cat="{esc(c)}">{esc(c)}</button>'
        for i, c in enumerate(["الكل"] + cats))

    now_c = datetime.datetime.now(CAIRO)
    doc = f"""<!DOCTYPE html>
<html lang="ar" dir="rtl">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>أخبار التعليم — وزارة التربية والتعليم</title>
<style>
  :root {{ --ink:#10231c; --muted:#5d6f66; --line:#e3e2da; --bg:#f7f6f1; --card:#fff; --accent:#0f6b4f; --accent-soft:#e7f1ec; }}
  * {{ box-sizing:border-box; }}
  body {{ margin:0; background:var(--bg); color:var(--ink);
         font-family:"Noto Sans Arabic","Segoe UI",Tahoma,sans-serif; line-height:1.7; }}
  a {{ color:inherit; text-decoration:none; }}
  .wrap {{ max-width:1120px; margin:0 auto; padding:0 22px; }}
  header.top {{ background:linear-gradient(135deg,#0c3b2c,#12684c); color:#fff; padding:26px 0 22px; }}
  .bar {{ display:flex; align-items:center; justify-content:space-between; gap:16px; flex-wrap:wrap; }}
  .brand {{ display:flex; align-items:center; gap:14px; }}
  .logo {{ width:52px; height:52px; border-radius:14px; background:#fff; color:#0c3b2c;
           display:grid; place-items:center; font-weight:800; font-size:22px; }}
  h1 {{ font-size:26px; margin:0; font-weight:800; letter-spacing:-.2px; }}
  .tagline {{ margin:2px 0 0; font-size:13.5px; color:#cfe3d9; }}
  .meta {{ font-size:12.5px; color:#cfe3d9; text-align:left; }}
  .meta b {{ display:block; color:#fff; font-size:13.5px; font-weight:600; }}
  nav.chips {{ background:#fff; border-bottom:1px solid var(--line); position:sticky; top:0; z-index:5; }}
  .chips .wrap {{ display:flex; gap:8px; overflow-x:auto; padding:12px 22px; }}
  .chip {{ border:1px solid var(--line); background:#fff; color:var(--muted); border-radius:999px;
           padding:7px 15px; font-size:13.5px; font-family:inherit; cursor:pointer; white-space:nowrap; }}
  .chip.on {{ background:var(--accent); border-color:var(--accent); color:#fff; font-weight:600; }}
  main {{ padding:26px 0 40px; }}
  .lead {{ background:var(--card); border:1px solid var(--line); border-radius:18px; padding:26px 28px; }}
  .lead .tag {{ background:var(--accent-soft); color:var(--accent); }}
  .lead h2 {{ font-size:31px; line-height:1.45; margin:12px 0 10px; font-weight:800; }}
  .lead p {{ margin:0; color:var(--muted); font-size:14px; }}
  .tag {{ display:inline-block; font-size:12px; font-weight:700; padding:4px 11px; border-radius:999px;
          background:#f1f1ea; color:#5d6f66; }}
  h2.sect {{ font-size:17px; margin:34px 0 14px; font-weight:800; }}
  .grid {{ display:grid; grid-template-columns:repeat(3,1fr); gap:14px; }}
  .card {{ background:var(--card); border:1px solid var(--line); border-radius:14px; padding:18px 18px 15px;
           display:flex; flex-direction:column; gap:9px; }}
  .card h3 {{ font-size:16px; line-height:1.6; margin:0; font-weight:700; }}
  .card .src, .lead .src {{ display:flex; align-items:center; gap:7px; font-size:12.5px; color:var(--muted); margin-top:auto; }}
  .card .src i {{ font-style:normal; opacity:.5; }}
  footer {{ border-top:1px solid var(--line); padding:22px 0 34px; color:var(--muted); font-size:12.5px; }}
  @media (max-width:900px) {{ .grid {{ grid-template-columns:1fr 1fr; }} .lead h2 {{ font-size:25px; }} }}
  @media (max-width:620px) {{ .grid {{ grid-template-columns:1fr; }} h1 {{ font-size:22px; }} }}
</style>
</head>
<body>
<header class="top"><div class="wrap bar">
  <div class="brand">
    <div class="logo">ت</div>
    <div>
      <h1>أخبار التعليم</h1>
      <p class="tagline">كل أخبار وزارة التربية والتعليم في مكان واحد</p>
    </div>
  </div>
  <div class="meta"><b>{fmt_ar(now_c)}</b>آخر تحديث {fmt_time_ar(now_c)}</div>
</div></header>
<nav class="chips"><div class="wrap">{chips}</div></nav>
<main class="wrap">
  <section class="lead">
    <span class="tag">{esc(lead['cat'])}</span>
    <h2><a href="{esc(lead['link'])}" target="_blank" rel="noopener">{esc(lead['title'])}</a></h2>
    <div class="src"><span>{esc(lead['source'])}</span><i>•</i><span>{esc(when(lead['dt']))}</span></div>
  </section>
  <h2 class="sect">آخر الأخبار</h2>
  <section class="grid" id="grid">{cards}
  </section>
</main>
<footer><div class="wrap">أخبار التعليم — صفحة تجميع تلقائي لأخبار وزارة التربية والتعليم من الصحف والمواقع المصرية. تُحدَّث تلقائياً.</div></footer>
<script>
  const chips = document.querySelectorAll('.chip');
  const cards = document.querySelectorAll('.card');
  chips.forEach(c => c.onclick = () => {{
    chips.forEach(x => x.classList.remove('on'));
    c.classList.add('on');
    const cat = c.dataset.cat;
    cards.forEach(card => {{
      card.style.display = (cat === 'الكل' || card.dataset.cat === cat) ? '' : 'none';
    }});
  }});
</script>
</body></html>"""
    os.makedirs(OUT, exist_ok=True)
    open(os.path.join(OUT, "index.html"), "w", encoding="utf-8").write(doc)
    print(f"built {len(rows)} items -> site/index.html")

if __name__ == "__main__":
    main()
