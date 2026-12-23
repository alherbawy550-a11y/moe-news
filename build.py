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
CREDIT = "محمد رمضان الحرباوي"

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
    """Bing pads images with white bars when w/h/c are requested, so keep the raw thumbnail."""
    if not u:
        return ""
    u = u.replace("http://", "https://")
    for p in ("w", "h", "c"):
        u = re.sub(r"&" + p + r"=\d+", "", u)
    return u

def esc(s):
    return html.escape(s or "", quote=True)

def load_items():
    path = os.path.join(HERE, "news.json")
    try:
        rows = json.load(open(path, encoding="utf-8"))
    except Exception:
        return []
    items = []
    for r in rows:
        if not r.get("title") or not r.get("link"):
            continue
        try:
            dt = parsedate_to_datetime(r.get("pub", ""))
        except Exception:
            dt = datetime.datetime.now(datetime.timezone.utc)
        items.append({
            "title": r["title"], "source": r.get("source") or "أخبار",
            "link": r["link"], "excerpt": re.sub(r"\s+", " ", r.get("excerpt") or "")[:230],
            "image": img_url(r.get("image")), "dt": dt, "cat": categorize(r["title"]),
        })
    items.sort(key=lambda x: x["dt"], reverse=True)
    return items

APP_JS = r"""(function(){
  var navLinks = Array.prototype.slice.call(document.querySelectorAll('.mainnav a'));
  var blocks = Array.prototype.slice.call(document.querySelectorAll('.block'));
  var layout = document.querySelector('.layout');
  var q = document.getElementById('q');

  function setActive(el){ navLinks.forEach(function(a){a.classList.toggle('on', a===el);}); }

  function filterCat(cat){
    blocks.forEach(function(b){
      b.classList.toggle('hide', cat!=='__all' && b.dataset.cat!==cat);
      if(cat!=='__all' && b.dataset.cat===cat){ b.classList.add('open'); }
    });
    layout.classList.toggle('hide', cat!=='__all');
  }

  navLinks.forEach(function(a){
    a.addEventListener('click', function(e){
      e.preventDefault();
      setActive(a);
      q.value = '';
      filterCat(a.dataset.cat);
      if(a.dataset.cat!=='__all'){
        var t = document.querySelector('.block[data-cat="'+a.dataset.cat+'"]');
        if(t) t.scrollIntoView({behavior:'smooth', block:'start'});
      } else {
        window.scrollTo({top:0, behavior:'smooth'});
      }
    });
  });

  document.querySelectorAll('.more-btn').forEach(function(btn){
    btn.addEventListener('click', function(){
      var b = btn.closest('.block');
      b.classList.toggle('open');
      btn.textContent = b.classList.contains('open') ? 'أقل' : 'المزيد من أخبار القسم';
    });
  });

  q.addEventListener('input', function(){
    var v = q.value.trim();
    if(!v){
      setActive(navLinks[0]);
      filterCat('__all');
      document.querySelectorAll('.card,.hero,.more-list li').forEach(function(c){c.classList.remove('hide');});
      return;
    }
    layout.classList.add('hide');
    blocks.forEach(function(b){
      var any = false;
      b.querySelectorAll('.card, .more-list li').forEach(function(c){
        var hit = (c.dataset.title||'').indexOf(v) > -1;
        c.classList.toggle('hide', !hit);
        if(hit) any = true;
      });
      b.classList.remove('hide');
      if(!any) b.classList.add('hide');
    });
  });

  document.querySelectorAll('.share .copy').forEach(function(btn){
    btn.addEventListener('click', function(){
      var link = btn.dataset.link;
      var done = function(){ var o = btn.textContent; btn.textContent='تم النسخ'; setTimeout(function(){btn.textContent=o;},1500); };
      if(navigator.clipboard) navigator.clipboard.writeText(link).then(done, done); else done();
    });
  });

  function fromHash(){
    var h = decodeURIComponent(location.hash||'').replace('#','');
    var el = navLinks.filter(function(a){ return a.dataset.cat && ('cat-'+a.dataset.cat)===h; })[0];
    if(el){ setActive(el); filterCat(el.dataset.cat); }
  }
  window.addEventListener('hashchange', fromHash);
  fromHash();

  /* theme */
  var themeBtn = document.getElementById('themeBtn');
  function applyTheme(t){
    document.documentElement.setAttribute('data-theme', t);
    themeBtn.classList.toggle('on', t === 'dark');
    themeBtn.setAttribute('aria-label', t === 'dark' ? 'الوضع النهاري' : 'الوضع الليلي');
    themeBtn.setAttribute('title', t === 'dark' ? 'الوضع النهاري' : 'الوضع الليلي');
    try{ localStorage.setItem('moe-theme', t); }catch(e){}
  }
  themeBtn.addEventListener('click', function(){
    applyTheme(document.documentElement.getAttribute('data-theme') === 'dark' ? 'light' : 'dark');
  });
  try{ applyTheme(localStorage.getItem('moe-theme') || 'light'); }catch(e){ applyTheme('light'); }

  /* saved stories */
  var savedBox = document.getElementById('savedBox'), savedList = document.getElementById('savedList'),
      savedBtn = document.getElementById('savedBtn'), savedCount = document.getElementById('savedCount');
  function getSaved(){ try{ return JSON.parse(localStorage.getItem('moe-saved')||'[]'); }catch(e){ return []; } }
  function setSaved(v){ try{ localStorage.setItem('moe-saved', JSON.stringify(v)); }catch(e){} }
  function paintSaved(){
    var items = getSaved();
    savedCount.textContent = items.length;
    savedList.innerHTML = items.length ? '' : '<li>مفيش أخبار محفوظة لسه. دوس على النجمة في أي خبر.</li>';
    items.forEach(function(it){
      var li = document.createElement('li');
      li.innerHTML = '<a href="'+it.link+'" target="_blank" rel="noopener">'+it.title+'</a>' +
                     '<span class="meta"><span>'+it.source+'</span></span>';
      var rm = document.createElement('button');
      rm.className='rm'; rm.textContent='حذف';
      rm.addEventListener('click', function(){
        setSaved(getSaved().filter(function(x){return x.link!==it.link;}));
        paintSaved(); syncStars();
      });
      li.appendChild(rm);
      savedList.appendChild(li);
    });
  }
  function syncStars(){
    var links = getSaved().map(function(x){return x.link;});
    document.querySelectorAll('.save').forEach(function(b){
      var on = links.indexOf(b.dataset.link) > -1;
      b.classList.toggle('on', on);
      var p = b.querySelector('path');
      if(p){ p.setAttribute('fill', on ? 'currentColor' : 'none'); }
    });
  }
  document.querySelectorAll('.save').forEach(function(b){
    b.addEventListener('click', function(e){
      e.preventDefault(); e.stopPropagation();
      var items = getSaved().filter(function(x){return x.link!==b.dataset.link;});
      if(items.length === getSaved().length){
        items.push({link:b.dataset.link, title:b.dataset.title, source:b.dataset.source});
      }
      setSaved(items); paintSaved(); syncStars();
    });
  });
  savedBtn.addEventListener('click', function(){
    document.querySelectorAll('.block').forEach(function(b){ b.classList.add('hide'); });
    layout.classList.add('hide');
    savedBox.classList.remove('hide');
    paintSaved();
    savedBox.scrollIntoView({behavior:'smooth', block:'start'});
  });
  document.getElementById('closeSaved').addEventListener('click', function(){
    savedBox.classList.add('hide');
    setActive(navLinks[0]); filterCat('__all');
    window.scrollTo({top:0, behavior:'smooth'});
  });
  paintSaved(); syncStars();

  /* reading progress */
  var prog = document.getElementById('prog');
  window.addEventListener('scroll', function(){
    var h = document.documentElement.scrollHeight - window.innerHeight;
    prog.style.width = (h > 0 ? (window.scrollY / h) * 100 : 0) + '%';
  });

  var tt = document.getElementById('toTop');
  window.addEventListener('scroll', function(){ tt.classList.toggle('show', window.scrollY > 600); });
  tt.addEventListener('click', function(){ window.scrollTo({top:0,behavior:'smooth'}); });
})();"""

def main():
    CSS = open(os.path.join(HERE, "style.css"), encoding="utf-8").read()
    items = load_items()
    out = os.path.join(HERE, "index.html")
    if len(items) < 5:
        print("news.json missing or too small, keeping current index.html")
        return

    withimg = [i for i in items if i["image"]]
    hero = withimg[0] if withimg else items[0]
    used = {hero["title"]}
    second = [i for i in withimg if i["title"] not in used][:2]
    used |= {i["title"] for i in second}
    most_read = [i for i in items if i["title"] not in used][:5]
    used |= {i["title"] for i in most_read}

    def share(i):
        u = html.escape(i["link"], quote=True)
        t = html.escape(i["title"], quote=True)
        return (f'<div class="share">'
                f'<a href="https://api.whatsapp.com/send?text={t}%20{u}" target="_blank" rel="noopener" title="واتساب">واتساب</a>'
                f'<button class="copy" data-link="{u}" type="button">نسخ الرابط</button></div>')

    def card(i):
        img = (f'<a class="thumb" href="{esc(i["link"])}" target="_blank" rel="noopener">'
               f'<img src="{esc(i["image"])}" alt="{esc(i["title"])}" loading="lazy"></a>') if i["image"] else '<span class="thumb noimg"></span>'
        img += (f'<button class="save" type="button" data-link="{esc(i["link"])}" data-title="{esc(i["title"])}" '
                f'data-source="{esc(i["source"])}" aria-label="حفظ"><svg width="16" height="16" viewBox="0 0 24 24" '
                f'fill="none" stroke="currentColor" stroke-width="2"><path d="M6 3h12v18l-6-4.5L6 21z"/></svg></button>')
        return f"""<article class="card" data-cat="{esc(i['cat'])}" data-title="{esc(i['title'])}">
        {img}<div class="body"><span class="cat">{esc(i['cat'])}</span>
        <h3><a href="{esc(i['link'])}" target="_blank" rel="noopener">{esc(i['title'])}</a></h3>
        <div class="meta"><span>{esc(i['source'])}</span><i>•</i><span>{esc(rel(i['dt']))}</span></div>
        {share(i)}</div></article>"""

    hero_save = (f'<button class="save" type="button" data-link="{esc(hero["link"])}" data-title="{esc(hero["title"])}" '
                 f'data-source="{esc(hero["source"])}" aria-label="حفظ"><svg width="15" height="15" viewBox="0 0 24 24" '
                 f'fill="none" stroke="currentColor" stroke-width="2"><path d="M6 3.5h12a1 1 0 0 1 1 1V21l-7-4.2L5 21V4.5a1 1 0 0 1 1-1z"/></svg></button>')
    hero_html = f"""<article class="hero" data-title="{esc(hero['title'])}">
      <a class="thumb" href="{esc(hero['link'])}" target="_blank" rel="noopener"><img src="{esc(hero['image'])}" alt="{esc(hero['title'])}"></a>{hero_save}
      <div class="hero-body">
        <span class="cat big">{esc(hero['cat'])}</span>
        <h2><a href="{esc(hero['link'])}" target="_blank" rel="noopener">{esc(hero['title'])}</a></h2>
        <p>{esc(hero['excerpt'])}</p>
        <div class="meta"><span>{esc(hero['source'])}</span><i>•</i><span>{esc(rel(hero['dt']))}</span></div>
        {share(hero)}
      </div></article>"""

    second_html = "".join(card(i) for i in second)
    most_html = "".join(
        f'<li><span class="n">{n}</span><a href="{esc(i["link"])}" target="_blank" rel="noopener">{esc(i["title"])}</a></li>'
        for n, i in enumerate(most_read, 1))
    ticker_items = "".join(f'<span class="tk">{esc(i["title"])}</span><span class="dot">•</span>' for i in items[:3])

    blocks = ""
    for name, color, _k in CATS:
        sel = sorted([i for i in items if i["cat"] == name and i["title"] not in used],
                     key=lambda x: (not x["image"], -x["dt"].timestamp()))[:12]
        if not sel:
            continue
        used |= {i["title"] for i in sel}
        cards = "".join(card(i) for i in sel)
        more = '<button class="more-btn" type="button">المزيد من أخبار القسم</button>' if len(sel) > 4 else ""
        blocks += f"""
      <section class="block" data-cat="{esc(name)}">
        <div class="block-head" style="--c:{color}"><h2>{esc(name)}</h2><span class="count">{len(sel)} خبر</span></div>
        <div class="grid4">{cards}</div>
        {more}
      </section>"""

    rest = [i for i in items if i["title"] not in used][:20]
    rest_html = "".join(
        f'<li data-title="{esc(i["title"])}"><a href="{esc(i["link"])}" target="_blank" rel="noopener">{esc(i["title"])}</a>'
        f'<span class="meta"><span>{esc(i["source"])}</span><i>•</i><span>{esc(rel(i["dt"]))}</span></span></li>'
        for i in rest)

    now = datetime.datetime.now(CAIRO)
    nav = "".join(f'<a href="#cat-{esc(n)}" data-cat="{esc(n)}">{esc(n)}</a>' for n, _c, _k in CATS)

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
<meta name="theme-color" content="#d6202b">
<link rel="manifest" href="manifest.json">
<link rel="icon" href="data:image/svg+xml,<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 100 100'><rect width='100' height='100' rx='22' fill='%23d6202b'/><text x='50' y='73' font-size='60' text-anchor='middle' fill='white' font-family='sans-serif'>ت</text></svg>">
<style>
{CSS}
</style>
</head>
<body>
<div class="progress" id="prog"></div>
<div class="topbar"><div class="wrap"><div>{fmt_ar(now)}</div><div>آخر تحديث <b>{fmt_time_ar(now)}</b> · تحديث تلقائي كل 3 ساعات</div></div></div>
<header class="masthead"><div class="wrap">
  <div class="brand"><div class="logo">ت</div><div><div class="wordmark">أخبار التعليم</div><div class="tagline">كل أخبار وزارة التربية والتعليم في مكان واحد</div></div></div>
  <div class="tools">
    <button class="tool-btn icon" id="themeBtn" type="button" aria-label="الوضع الليلي" title="الوضع الليلي">
      <svg class="moon" width="17" height="17" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M21 12.8A9 9 0 1 1 11.2 3a7 7 0 0 0 9.8 9.8z"/></svg>
      <svg class="sun" width="17" height="17" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="4"/><path d="M12 2v2M12 20v2M2 12h2M20 12h2M4.9 4.9l1.4 1.4M17.7 17.7l1.4 1.4M19.1 4.9l-1.4 1.4M6.3 17.7l-1.4 1.4"/></svg>
    </button>
    <button class="tool-btn icon" id="savedBtn" type="button" aria-label="المحفوظات" title="المحفوظات">
      <svg width="17" height="17" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M6 3.5h12a1 1 0 0 1 1 1V21l-7-4.2L5 21V4.5a1 1 0 0 1 1-1z"/></svg>
      <span id="savedCount" class="badge">0</span>
    </button>
    <div class="searchwrap"><div class="search"><svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><circle cx="11" cy="11" r="7"/><path d="M20 20l-3.5-3.5"/></svg><input id="q" type="search" placeholder="ابحث في الأخبار" aria-label="ابحث"></div></div>
  </div>
</div></header>
<nav class="mainnav"><div class="wrap"><a href="#" data-cat="__all" class="on">الرئيسية</a>{nav}</div></nav>
<div class="ticker"><div class="wrap"><span class="lbl">عاجل</span><div class="track">{ticker_items}</div></div></div>
<main class="wrap">
  <div class="layout" id="top">
    <div>
      {hero_html}
      <div class="two">{second_html}</div>
    </div>
    <aside>
      <div class="box"><h2>الأكثر قراءة</h2><ol class="most">{most_html}</ol></div>
      <div class="box about"><h2>عن الموقع</h2><p>صفحة تجميع تلقائي لأخبار وزارة التربية والتعليم من الصحف والمواقع المصرية. تُحدَّث كل 3 ساعات دون تدخل.</p>
      <div class="credit">برعاية وتطوير: <b>{CREDIT}</b></div></div>
    </aside>
  </div>
  {blocks}
  <section class="block hide" id="savedBox" data-cat="__saved">
    <div class="block-head" style="--c:#ffd166"><h2>المحفوظات</h2><button class="tool-btn" id="closeSaved" type="button">رجوع</button></div>
    <ul class="more-list" id="savedList"></ul>
  </section>
  <section class="block" data-cat="__more"><div class="block-head" style="--c:#374151"><h2>المزيد من الأخبار</h2></div>
    <ul class="more-list">{rest_html}</ul></section>
</main>
<footer><div class="wrap">
  <div class="cols">
    <div><h3>أخبار التعليم</h3><div>أخبار وزارة التربية والتعليم المصرية، مجمّعة تلقائياً من الصحف والمواقع المصرية.</div></div>
    <div><h3>الأقسام</h3><div>{' · '.join(n for n,_c,_k in CATS)}</div></div>
  </div>
  <div class="copy"><span>جميع الأخبار ملك لأصحابها، والمصدر مذكور مع كل خبر. الصفحة تجميع آلي فقط.</span><span>برعاية وتطوير: <b style="color:#fff">{CREDIT}</b></span></div>
</div></footer>
<button class="toTop" id="toTop" aria-label="أعلى">↑</button>
<script src="app.js"></script>
</body></html>"""
    open(out, "w", encoding="utf-8").write(doc)
    open(os.path.join(HERE, "app.js"), "w", encoding="utf-8").write(APP_JS)

    manifest = {
        "name": "أخبار التعليم", "short_name": "أخبار التعليم",
        "start_url": "./", "display": "standalone",
        "background_color": "#ffffff", "theme_color": "#d6202b",
        "dir": "rtl", "lang": "ar",
        "icons": [{"src": "data:image/svg+xml,<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 100 100'><rect width='100' height='100' rx='22' fill='%23d6202b'/><text x='50' y='73' font-size='60' text-anchor='middle' fill='white'>ت</text></svg>", "sizes": "any", "type": "image/svg+xml"}],
    }
    json.dump(manifest, open(os.path.join(HERE, "manifest.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)

    def rfc(dt):
        return dt.strftime("%a, %d %b %Y %H:%M:%S +0000")
    rss = ['<?xml version="1.0" encoding="UTF-8"?>', '<rss version="2.0" xmlns:media="http://search.yahoo.com/mrss/"><channel>',
           '<title>أخبار التعليم</title>', '<link>https://alherbawy550-a11y.github.io/moe-news/</link>',
           '<description>آخر أخبار وزارة التربية والتعليم المصرية</description>', '<language>ar</language>']
    for i in items[:60]:
        rss.append('<item><title>%s</title><link>%s</link><description>%s</description><pubDate>%s</pubDate><source>%s</source>%s</item>'
                   % (esc(i["title"]), esc(i["link"]), esc(i["excerpt"]), rfc(i["dt"]), esc(i["source"]),
                      ('<media:content url="%s" medium="image"/>' % esc(i["image"])) if i["image"] else ""))
    rss.append("</channel></rss>")
    open(os.path.join(HERE, "feed.xml"), "w", encoding="utf-8").write("\n".join(rss))
    print("built:", len(items), "items | hero:", hero["title"][:55])

if __name__ == "__main__":
    main()
