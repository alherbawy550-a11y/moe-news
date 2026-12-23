#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Build the Arabic education news portal from news.json."""
import json, os, re, html, datetime
from email.utils import parsedate_to_datetime

HERE = os.path.dirname(os.path.abspath(__file__))
CAIRO = datetime.timezone(datetime.timedelta(hours=2))
AR_DAYS = ["الاثنين", "الثلاثاء", "الأربعاء", "الخميس", "الجمعة", "السبت", "الأحد"]
AR_MONTHS = ["يناير", "فبراير", "مارس", "أبريل", "مايو", "يونيو", "يوليو", "أغسطس",
             "سبتمبر", "أكتوبر", "نوفمبر", "ديسمبر"]

CATS = [
    ("امتحانات", "#c8102e", ["امتحان", "امتحانات", "نتيجة", "نتائج", "جدول", "لجان", "تصحيح", "الفرصة الثانية", "درجات"]),
    ("المعلمون والوظائف", "#0b6b4f", ["معلم", "معلمين", "المعلمين", "مسابقة", "تعيين", "وظائف", "تثبيت", "مساعد", "كادر", "الأزهر"]),
    ("البكالوريا والثانوية", "#7a4bd0", ["بكالوريا", "الثانوية", "ثانوي", "ثانوى", "الإعدادية", "اعدادية", "الشهادة"]),
    ("مدارس ومصروفات", "#c47c00", ["مدارس", "مدرسة", "مصروفات", "خاصة", "دولية", "رياض أطفال", "كتب", "أنشطة"]),
    ("قرارات وبيانات", "#0f4c81", ["قرار", "قرارات", "بيان", "تعليمات", "وزير", "الوزارة"]),
    ("أنشطة وفعاليات", "#a3316b", ["فعاليات", "احتفالية", "ملتقى", "تكريم", "معرض", "مسابقة أوائل", "يوم"]),
]

def fmt_ar(dt):
    return f"{AR_DAYS[dt.weekday()]} {dt.day} {AR_MONTHS[dt.month - 1]} {dt.year}"

def fmt_time_ar(dt):
    return dt.strftime("%I:%M %p").replace("AM", "ص").replace("PM", "م").lstrip("0")

def rel(dt):
    now = datetime.datetime.now(datetime.timezone.utc)
    mins = (now - dt).total_seconds() / 60
    if mins < 60:
        return f"قبل {max(1, int(mins))} دقيقة"
    if mins < 720:
        return f"قبل {int(mins // 60)} ساعة"
    loc = dt.astimezone(CAIRO)
    today = now.astimezone(CAIRO).date()
    if loc.date() == today:
        return "اليوم " + fmt_time_ar(loc)
    if (today - loc.date()).days == 1:
        return "أمس " + fmt_time_ar(loc)
    return loc.strftime("%d/%m/%Y")

def categorize(t):
    for name, _c, keys in CATS:
        if any(k in t for k in keys):
            return name
    return "أخبار الوزارة"

def img_url(u):
    if not u:
        return ""
    u = u.replace("http://", "https://")
    if "w=" not in u:
        u += "&w=640&h=360&c=14"
    return u

def esc(s):
    return html.escape(s or "", quote=True)

def main():
    path = os.path.join(HERE, "news.json")
    if not os.path.exists(path):
        print("no news.json, keeping the current index.html")
        return
    try:
        rows = json.load(open(path, encoding="utf-8"))
    except Exception as e:
        print("news.json unreadable (%s), keeping the current index.html" % e)
        return
    rows = [r for r in rows if isinstance(r, dict) and r.get("title")]
    if not rows:
        print("news.json has no usable items, keeping the current index.html")
        return
    items = []
    for r in rows:
        try:
            dt = parsedate_to_datetime(r["pub"])
        except Exception:
            dt = datetime.datetime.now(datetime.timezone.utc)
        items.append({
            "title": r["title"], "source": r["source"], "link": r["link"] or "#",
            "excerpt": re.sub(r"\s+", " ", r["excerpt"] or "")[:220],
            "image": img_url(r["image"]), "dt": dt, "cat": categorize(r["title"]),
        })
    items.sort(key=lambda x: x["dt"], reverse=True)
    withimg = [i for i in items if i["image"]]
    hero = withimg[0] if withimg else items[0]
    used = {hero["title"]}
    second = [i for i in withimg if i["title"] not in used][:2]
    used |= {i["title"] for i in second}
    most_read = items[:5]

    def card(i, big=False):
        img = (f'<a class="thumb" href="{esc(i["link"])}" target="_blank" rel="noopener">'
               f'<img src="{esc(i["image"])}" alt="" loading="lazy"></a>') if i["image"] else ""
        return f"""<article class="card{' big' if big else ''}">{img}
        <div class="body"><span class="cat">{esc(i['cat'])}</span>
        <h3><a href="{esc(i['link'])}" target="_blank" rel="noopener">{esc(i['title'])}</a></h3>
        <div class="meta"><span>{esc(i['source'])}</span><i>•</i><span>{esc(rel(i['dt']))}</span></div></div></article>"""

    hero_html = f"""<article class="hero">
      <a class="thumb" href="{esc(hero['link'])}" target="_blank" rel="noopener"><img src="{esc(hero['image'])}" alt=""></a>
      <div class="hero-body">
        <span class="cat">{esc(hero['cat'])}</span>
        <h2><a href="{esc(hero['link'])}" target="_blank" rel="noopener">{esc(hero['title'])}</a></h2>
        <p>{esc(hero['excerpt'])}</p>
        <div class="meta"><span>{esc(hero['source'])}</span><i>•</i><span>{esc(rel(hero['dt']))}</span></div>
      </div></article>"""

    second_html = "".join(card(i) for i in second)
    most_html = "".join(
        f'<li><span class="n">{n}</span><a href="{esc(i["link"])}" target="_blank" rel="noopener">{esc(i["title"])}</a></li>'
        for n, i in enumerate(most_read, 1))
    ticker_items = "".join(f'<span class="tk">{esc(i["title"])}</span><span class="dot">•</span>' for i in items[:3])

    blocks = ""
    for name, color, _k in CATS:
        sel = sorted([i for i in items if i["cat"] == name and i["title"] not in used], key=lambda x: (not x["image"], -x["dt"].timestamp()))[:4]
        if not sel:
            continue
        used |= {i["title"] for i in sel}
        cards = "".join(card(i) for i in sel)
        blocks += f"""
      <section class="block">
        <div class="block-head" style="--c:{color}"><h2>{esc(name)}</h2><a href="#" class="more">المزيد ←</a></div>
        <div class="grid4">{cards}</div>
      </section>"""

    rest = [i for i in items if i["title"] not in used][:8]
    rest_html = "".join(
        f'<li><a href="{esc(i["link"])}" target="_blank" rel="noopener">{esc(i["title"])}</a>'
        f'<span class="meta"><span>{esc(i["source"])}</span><i>•</i><span>{esc(rel(i["dt"]))}</span></span></li>'
        for i in rest)

    now = datetime.datetime.now(CAIRO)
    nav = "".join(f'<a href="#{esc(n)}">{esc(n)}</a>' for n, _c, _k in CATS)

    doc = f"""<!DOCTYPE html>
<html lang="ar" dir="rtl">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>أخبار التعليم | كل أخبار وزارة التربية والتعليم</title>
<meta name="description" content="موقع أخبار التعليم: تجميع تلقائي لآخر أخبار وزارة التربية والتعليم المصرية، الامتحانات، المعلمين، البكالوريا، المدارس والمصروفات.">
<meta property="og:title" content="أخبار التعليم">
<meta property="og:description" content="آخر أخبار وزارة التربية والتعليم في مكان واحد.">
<meta property="og:image" content="{esc(hero['image'])}">
<link rel="icon" href="data:image/svg+xml,<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 100 100'><rect width='100' height='100' rx='20' fill='%230b4f3a'/><text x='50' y='72' font-size='62' text-anchor='middle' fill='white' font-family='sans-serif'>ت</text></svg>">
<style>
:root{{--ink:#0d1117;--muted:#6b7280;--line:#e6e6e6;--bg:#fff;--soft:#f6f6f4;--brand:#0b4f3a;--brand2:#0f6b4f;--red:#c8102e;}}
*{{box-sizing:border-box}}
html{{scroll-behavior:smooth}}
body{{margin:0;background:var(--bg);color:var(--ink);font-family:"Noto Sans Arabic","Segoe UI",Tahoma,sans-serif;line-height:1.65}}
a{{color:inherit;text-decoration:none}}
img{{display:block;max-width:100%}}
.wrap{{max-width:1220px;margin:0 auto;padding:0 20px}}
.topbar{{background:#0d1117;color:#cfd6d2;font-size:12.5px}}
.topbar .wrap{{display:flex;justify-content:space-between;align-items:center;height:36px}}
.topbar b{{color:#fff;font-weight:600}}
.masthead{{border-bottom:3px solid var(--brand);padding:16px 0 14px}}
.masthead .wrap{{display:flex;align-items:center;justify-content:space-between;gap:20px}}
.brand{{display:flex;align-items:center;gap:14px}}
.logo{{width:58px;height:58px;border-radius:16px;background:linear-gradient(140deg,#0b4f3a,#12795a);color:#fff;display:grid;place-items:center;font-size:30px;font-weight:800}}
.wordmark{{font-size:30px;font-weight:800;letter-spacing:-.4px;line-height:1.1}}
.tagline{{font-size:13px;color:var(--muted);margin-top:3px}}
.search{{display:flex;align-items:center;gap:8px;border:1px solid var(--line);border-radius:999px;padding:9px 16px;min-width:260px;color:var(--muted);font-size:13.5px;background:var(--soft)}}
.mainnav{{background:var(--brand);position:sticky;top:0;z-index:20}}
.mainnav .wrap{{display:flex;gap:4px;overflow-x:auto}}
.mainnav a{{color:#e8f0ec;font-size:14px;font-weight:600;padding:13px 16px;white-space:nowrap;border-bottom:3px solid transparent}}
.mainnav a:hover{{background:rgba(255,255,255,.09);color:#fff}}
.ticker{{background:var(--soft);border-bottom:1px solid var(--line);overflow:hidden}}
.ticker .wrap{{display:flex;align-items:center;gap:14px;height:42px}}
.ticker .lbl{{background:var(--red);color:#fff;font-size:12.5px;font-weight:700;padding:4px 12px;border-radius:4px;flex:0 0 auto}}
.ticker .track{{display:flex;gap:12px;align-items:center;white-space:nowrap;overflow:hidden;font-size:13.5px;color:#374151}}
.ticker .dot{{color:#bbb}}

.layout{{display:grid;grid-template-columns:1fr 330px;gap:26px;padding:24px 0 10px}}
.hero{{border:1px solid var(--line);border-radius:14px;overflow:hidden;background:#fff}}
.hero .thumb img{{width:100%;height:400px;object-fit:cover}}
.hero-body{{padding:18px 20px 20px}}
.hero h2{{font-size:31px;line-height:1.42;margin:10px 0 8px;font-weight:800;letter-spacing:-.3px}}
.hero p{{margin:0 0 12px;color:#4b5563;font-size:14.5px}}
.cat{{display:inline-block;font-size:11.5px;font-weight:700;color:var(--brand2);background:#e8f2ee;padding:3px 10px;border-radius:4px}}
.meta{{display:flex;align-items:center;gap:7px;font-size:12.5px;color:var(--muted)}}
.meta i{{font-style:normal;opacity:.45}}
.two{{display:grid;grid-template-columns:1fr 1fr;gap:18px;margin-top:18px}}
.card{{border:1px solid var(--line);border-radius:12px;overflow:hidden;background:#fff;display:flex;flex-direction:column}}
.card .thumb img{{width:100%;height:178px;object-fit:cover}}
.card .body{{padding:13px 14px 14px;display:flex;flex-direction:column;gap:8px;flex:1}}
.card h3{{font-size:16px;line-height:1.55;margin:0;font-weight:700}}
.card h3 a:hover,.hero h2 a:hover{{color:var(--brand2)}}
.card .meta{{margin-top:auto}}
aside .box{{border:1px solid var(--line);border-radius:12px;padding:16px 18px;margin-bottom:18px}}
aside h2{{font-size:16px;margin:0 0 12px;font-weight:800;border-right:4px solid var(--red);padding-right:9px}}
.most{{list-style:none;margin:0;padding:0;counter-reset:m}}
.most li{{display:flex;gap:11px;padding:11px 0;border-bottom:1px dashed var(--line);font-size:14px;font-weight:600;line-height:1.5}}
.most li:last-child{{border:0}}
.most .n{{color:var(--red);font-weight:800;font-size:17px;line-height:1.2;flex:0 0 auto;min-width:18px}}
.about p{{margin:0;font-size:13px;color:#4b5563}}
.block{{padding:6px 0 4px}}
.block-head{{display:flex;align-items:center;justify-content:space-between;border-bottom:2px solid var(--line);padding-bottom:8px;margin:22px 0 16px;position:relative}}
.block-head:after{{content:"";position:absolute;right:0;bottom:-2px;width:110px;height:3px;background:var(--c);border-radius:2px}}
.block-head h2{{font-size:19px;margin:0;font-weight:800}}
.more{{font-size:12.5px;color:var(--brand2);font-weight:700}}
.grid4{{display:grid;grid-template-columns:repeat(4,1fr);gap:16px}}
.more-list{{list-style:none;margin:6px 0 0;padding:0}}
.more-list li{{padding:12px 0;border-bottom:1px solid var(--line);display:flex;justify-content:space-between;gap:16px;font-size:15px;font-weight:600}}
.more-list .meta{{flex:0 0 auto}}
footer{{background:#0d1117;color:#9aa5a0;margin-top:34px;padding:34px 0 26px;font-size:13px}}
footer .cols{{display:flex;justify-content:space-between;gap:24px;flex-wrap:wrap}}
footer h3{{color:#fff;font-size:15px;margin:0 0 8px}}
footer a:hover{{color:#fff}}
.copy{{border-top:1px solid #232a26;margin-top:22px;padding-top:16px;font-size:12px;color:#7d8781}}
@media(max-width:1000px){{.layout{{grid-template-columns:1fr}}.grid4{{grid-template-columns:1fr 1fr}}.hero h2{{font-size:25px}}.wordmark{{font-size:24px}}}}
@media(max-width:620px){{.two,.grid4{{grid-template-columns:1fr}}.search{{display:none}}.topbar .wrap{{font-size:11.5px}}}}
</style>
</head>
<body>
<div class="topbar"><div class="wrap"><div>{fmt_ar(now)}</div><div>آخر تحديث <b>{fmt_time_ar(now)}</b> · تحديث تلقائي كل 3 ساعات</div></div></div>
<header class="masthead"><div class="wrap">
  <div class="brand"><div class="logo">ت</div><div><div class="wordmark">أخبار التعليم</div><div class="tagline">كل أخبار وزارة التربية والتعليم في مكان واحد</div></div></div>
  <div class="search">🔍 ابحث في الأخبار</div>
</div></header>
<nav class="mainnav"><div class="wrap"><a href="#">الرئيسية</a>{nav}</div></nav>
<div class="ticker"><div class="wrap"><span class="lbl">عاجل</span><div class="track">{ticker_items}</div></div></div>
<main class="wrap">
  <div class="layout">
    <div>
      {hero_html}
      <div class="two">{second_html}</div>
    </div>
    <aside>
      <div class="box"><h2>الأكثر قراءة</h2><ol class="most">{most_html}</ol></div>
      <div class="box about"><h2>عن الموقع</h2><p>صفحة تجميع تلقائي لأخبار وزارة التربية والتعليم من الصحف والمواقع المصرية. تُحدَّث كل 3 ساعات دون تدخل.</p></div>
    </aside>
  </div>
  {blocks}
  <section class="block"><div class="block-head" style="--c:#374151"><h2>المزيد من الأخبار</h2></div>
    <ul class="more-list">{rest_html}</ul></section>
</main>
<footer><div class="wrap">
  <div class="cols">
    <div><h3>أخبار التعليم</h3><div>أخبار وزارة التربية والتعليم المصرية، مجمّعة تلقائياً.</div></div>
    <div><h3>الأقسام</h3><div>{' · '.join(n for n,_c,_k in CATS)}</div></div>
  </div>
  <div class="copy">جميع الأخبار ملك لأصحابها، والمصدر مذكور مع كل خبر. الصفحة تجميع آلي فقط.</div>
</div></footer>
</body></html>"""
    open(os.path.join(HERE, "index.html"), "w", encoding="utf-8").write(doc)
    print("built:", len(items), "items | hero:", hero["title"][:60])

if __name__ == "__main__":
    main()
