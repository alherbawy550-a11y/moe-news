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

def fav(link):
    m = re.match(r"https?://([^/]+)", link or "")
    d = m.group(1) if m else ""
    return "https://www.google.com/s2/favicons?domain=%s&sz=64" % d if d else ""

def meta_html(i, light=False):
    f = fav(i["link"])
    ic = ('<img class="fav" src="%s" alt="" loading="lazy" onerror="this.style.display=\'none\'">' % esc(f)) if f else ""
    return ('<div class="meta%s">%s<span>%s</span><i>•</i><span>%s</span></div>'
            % (" light" if light else "", ic, esc(i["source"]), esc(rel(i["dt"]))))

def save_btn(i, size=15):
    return ('<button class="save" type="button" data-link="%s" data-title="%s" data-source="%s" aria-label="حفظ الخبر">'
            '<svg width="%d" height="%d" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" '
            'stroke-linecap="round" stroke-linejoin="round"><path d="M6 3.5h12a1 1 0 0 1 1 1V21l-7-4.2L5 21V4.5a1 1 0 0 1 1-1z"/></svg></button>'
            % (esc(i["link"]), esc(i["title"]), esc(i["source"]), size, size))

def share_html(i):
    u = esc(i["link"]); t = esc(i["title"])
    return ('<div class="share">'
            '<a href="https://api.whatsapp.com/send?text=%s%%20%s" target="_blank" rel="noopener">واتساب</a>'
            '<button class="copy" data-link="%s" type="button">نسخ الرابط</button></div>' % (t, u, u))

APP_JS = r"""(function(){
  document.documentElement.classList.add('js');
  var navLinks = Array.prototype.slice.call(document.querySelectorAll('.mainnav a'));
  var blocks = Array.prototype.slice.call(document.querySelectorAll('.block'));
  var layout = document.querySelector('.layout');
  var q = document.getElementById('q');
  var qclear = document.getElementById('qclear');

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
      setActive(a); q.value=''; if(qclear) qclear.hidden = true;
      filterCat(a.dataset.cat);
      try{
        if(a.dataset.cat!=='__all'){ history.replaceState(null,'','#cat-'+encodeURIComponent(a.dataset.cat)); }
        else { history.replaceState(null,'',location.pathname+location.search); }
      }catch(err){}
      if(a.dataset.cat!=='__all'){
        var t = document.querySelector('.block[data-cat="'+a.dataset.cat+'"]');
        if(t) t.scrollIntoView({behavior:'smooth', block:'start'});
      } else { window.scrollTo({top:0, behavior:'smooth'}); }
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
    if(qclear) qclear.hidden = !v;
    if(!v){
      setActive(navLinks[0]); filterCat('__all');
      document.querySelectorAll('.card,.slide,.more-list li').forEach(function(c){c.classList.remove('hide');});
      var nr0=document.getElementById('noRes'); if(nr0) nr0.classList.add('hide');
      return;
    }
    var topHits=0;
    document.querySelectorAll('.layout .slide, .layout .card, .layout .most li').forEach(function(c){
      var hit=(c.dataset.title||'').indexOf(v)>-1;
      c.classList.toggle('hide', !hit); if(hit) topHits++;
    });
    layout.classList.toggle('hide', topHits===0);
    var totalHits=topHits;
    blocks.forEach(function(b){
      var any=false;
      b.querySelectorAll('.card, .more-list li').forEach(function(c){
        var hit=(c.dataset.title||'').indexOf(v)>-1;
        c.classList.toggle('hide', !hit); if(hit) any=true;
      });
      b.classList.remove('hide'); if(!any) b.classList.add('hide');
      if(any) totalHits++;
    });
    var nr=document.getElementById('noRes'); if(nr) nr.classList.toggle('hide', totalHits>0);
  });
  if(qclear) qclear.addEventListener('click', function(){ q.value=''; q.dispatchEvent(new Event('input')); q.focus(); });

  document.querySelectorAll('.share .copy').forEach(function(btn){
    btn.addEventListener('click', function(){
      var link = btn.dataset.link;
      var done = function(){ var o=btn.textContent; btn.textContent='تم النسخ'; setTimeout(function(){btn.textContent=o;},1500); };
      if(navigator.clipboard) navigator.clipboard.writeText(link).then(done, done); else done();
    });
  });

  function fromHash(){
    var h = decodeURIComponent(location.hash||'').replace('#','');
    var el = navLinks.filter(function(a){ return a.dataset.cat && ('cat-'+a.dataset.cat)===h; })[0];
    if(el){ setActive(el); filterCat(el.dataset.cat); }
  }
  window.addEventListener('hashchange', fromHash); fromHash();

  /* hero slider */
  var slider = document.getElementById('slider');
  if(slider){
    var slides = Array.prototype.slice.call(slider.querySelectorAll('.slide'));
    var dots = Array.prototype.slice.call(slider.querySelectorAll('.dot-btn'));
    var cur = 0, timer = null;
    function go(n){
      cur = (n + slides.length) % slides.length;
      slides.forEach(function(s,i){ s.classList.toggle('on', i===cur); });
      dots.forEach(function(d,i){ d.classList.toggle('on', i===cur); });
    }
    function play(){ stop(); timer = setInterval(function(){ go(cur+1); }, 6500); }
    function stop(){ if(timer){ clearInterval(timer); timer=null; } }
    dots.forEach(function(d,i){ d.addEventListener('click', function(){ go(i); play(); }); });
    var pv = slider.querySelector('.snav.prev'), nx = slider.querySelector('.snav.next');
    if(pv) pv.addEventListener('click', function(){ go(cur-1); play(); });
    if(nx) nx.addEventListener('click', function(){ go(cur+1); play(); });
    slider.addEventListener('mouseenter', stop);
    slider.addEventListener('mouseleave', play);
    document.addEventListener('visibilitychange', function(){ document.hidden ? stop() : play(); });
    go(0); play();
  }

  /* breaking ticker rotation */
  var tks = Array.prototype.slice.call(document.querySelectorAll('.ticker .tk'));
  if(tks.length > 1){
    var ti = 0;
    tks.forEach(function(t,i){ t.classList.toggle('on', i===0); });
    setInterval(function(){
      ti = (ti+1) % tks.length;
      tks.forEach(function(t,i){ t.classList.toggle('on', i===ti); });
    }, 5000);
  }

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

  /* saved */
  var savedBox=document.getElementById('savedBox'), savedList=document.getElementById('savedList'),
      savedBtn=document.getElementById('savedBtn'), savedCount=document.getElementById('savedCount');
  function getSaved(){ try{ return JSON.parse(localStorage.getItem('moe-saved')||'[]'); }catch(e){ return []; } }
  function setSaved(v){ try{ localStorage.setItem('moe-saved', JSON.stringify(v)); }catch(e){} }
  function paintSaved(){
    var items = getSaved();
    savedCount.textContent = items.length;
    savedCount.style.display = items.length ? 'block' : 'none';
    savedList.innerHTML = items.length ? '' : '<li class="empty">مفيش أخبار محفوظة لسه. دوس على علامة الحفظ في أي خبر.</li>';
    items.forEach(function(it){
      var li=document.createElement('li');
      li.innerHTML='<a href="'+it.link+'" target="_blank" rel="noopener">'+it.title+'</a><span class="meta"><span>'+it.source+'</span></span>';
      var rm=document.createElement('button'); rm.className='rm'; rm.textContent='حذف';
      rm.addEventListener('click', function(){
        setSaved(getSaved().filter(function(x){return x.link!==it.link;})); paintSaved(); syncStars();
      });
      li.appendChild(rm); savedList.appendChild(li);
    });
  }
  function syncStars(){
    var links=getSaved().map(function(x){return x.link;});
    document.querySelectorAll('.save').forEach(function(b){
      var on=links.indexOf(b.dataset.link)>-1;
      b.classList.toggle('on', on);
      var p=b.querySelector('path'); if(p) p.setAttribute('fill', on?'currentColor':'none');
    });
  }
  document.querySelectorAll('.save').forEach(function(b){
    b.addEventListener('click', function(e){
      e.preventDefault(); e.stopPropagation();
      var items=getSaved().filter(function(x){return x.link!==b.dataset.link;});
      if(items.length===getSaved().length){ items.push({link:b.dataset.link,title:b.dataset.title,source:b.dataset.source}); }
      setSaved(items); paintSaved(); syncStars();
    });
  });
  savedBtn.addEventListener('click', function(){
    document.querySelectorAll('.block').forEach(function(b){b.classList.add('hide');});
    layout.classList.add('hide'); savedBox.classList.remove('hide'); paintSaved();
    savedBox.scrollIntoView({behavior:'smooth', block:'start'});
  });
  document.getElementById('closeSaved').addEventListener('click', function(){
    savedBox.classList.add('hide'); setActive(navLinks[0]); filterCat('__all');
    window.scrollTo({top:0, behavior:'smooth'});
  });
  paintSaved(); syncStars();

  /* reveal on scroll */
  if('IntersectionObserver' in window){
    var io = new IntersectionObserver(function(es){
      es.forEach(function(e){ if(e.isIntersecting){ e.target.classList.add('in'); io.unobserve(e.target); } });
    }, {rootMargin:'0px 0px -60px 0px', threshold:0.05});
    document.querySelectorAll('.rv').forEach(function(el){ io.observe(el); });
  } else {
    document.querySelectorAll('.rv').forEach(function(el){ el.classList.add('in'); });
  }

  /* reading progress + back to top */
  var prog=document.getElementById('prog'), tt=document.getElementById('toTop');
  window.addEventListener('scroll', function(){
    var h=document.documentElement.scrollHeight-window.innerHeight;
    prog.style.width=(h>0?(window.scrollY/h)*100:0)+'%';
    tt.classList.toggle('show', window.scrollY>700);
  }, {passive:true});
  tt.addEventListener('click', function(){ window.scrollTo({top:0,behavior:'smooth'}); });
})();"""


def main():
    CSS = open(os.path.join(HERE, "style.css"), encoding="utf-8").read()
    items = load_items()
    if len(items) < 5:
        print("news.json missing or too small, keeping current index.html")
        return

    withimg = [i for i in items if i["image"]]
    slides = withimg[:4] if len(withimg) >= 3 else withimg[:1]
    used = {i["title"] for i in slides}
    second = [i for i in withimg if i["title"] not in used][:2]
    used |= {i["title"] for i in second}
    most_read = [i for i in items if i["title"] not in used][:5]
    used |= {i["title"] for i in most_read}
    hero = slides[0] if slides else items[0]

    def card(i):
        if i["image"]:
            img = ('<a class="thumb" href="%s" target="_blank" rel="noopener"><img src="%s" alt="%s" loading="lazy"></a>'
                   % (esc(i["link"]), esc(i["image"]), esc(i["title"])))
        else:
            img = '<span class="thumb noimg"></span>'
        return ('<article class="card rv" data-cat="%s" data-title="%s">%s%s'
                '<div class="body"><span class="cat">%s</span>'
                '<h3><a href="%s" target="_blank" rel="noopener">%s</a></h3>%s%s</div></article>'
                % (esc(i["cat"]), esc(i["title"]), img, save_btn(i), esc(i["cat"]),
                   esc(i["link"]), esc(i["title"]), meta_html(i), share_html(i)))

    slide_html = ""
    for n, i in enumerate(slides):
        slide_html += ("""
      <article class="slide%s" data-title="%s">
        <a class="simg" href="%s" target="_blank" rel="noopener"><img src="%s" alt="%s"%s></a>
        <div class="sbody">
          <span class="cat big">%s</span>
          <h2><a href="%s" target="_blank" rel="noopener">%s</a></h2>
          <p>%s</p>
          %s
        </div>
        %s
      </article>""" % (" on" if n == 0 else "", esc(i["title"]), esc(i["link"]), esc(i["image"]), esc(i["title"]),
                        ' fetchpriority="high"' if n == 0 else ' loading="lazy"',
                        esc(i["cat"]), esc(i["link"]), esc(i["title"]), esc(i["excerpt"]),
                        meta_html(i, light=True), save_btn(i, 16)))

    dots_html = "".join('<button class="dot-btn%s" type="button" aria-label="خبر %d"></button>'
                        % (" on" if n == 0 else "", n + 1) for n in range(len(slides)))
    second_html = "".join(card(i) for i in second)
    most_html = "".join(
        '<li><span class="n">%d</span><a href="%s" target="_blank" rel="noopener">%s</a></li>'
        % (n, esc(i["link"]), esc(i["title"])) for n, i in enumerate(most_read, 1))
    ticker_items = "".join('<span class="tk%s">%s</span>' % (" on" if n == 0 else "", esc(i["title"]))
                           for n, i in enumerate(items[:3]))

    blocks = ""
    for name, color, _k in CATS:
        sel = sorted([i for i in items if i["cat"] == name and i["title"] not in used],
                     key=lambda x: (not x["image"], -x["dt"].timestamp()))[:12]
        if not sel:
            continue
        used |= {i["title"] for i in sel}
        cards = "".join(card(i) for i in sel)
        more = '<button class="more-btn" type="button">المزيد من أخبار القسم</button>' if len(sel) > 4 else ""
        blocks += ("""
      <section class="block" data-cat="%s">
        <div class="block-head" style="--c:%s"><h2>%s</h2><span class="count">%d خبر</span></div>
        <div class="grid4">%s</div>
        %s
      </section>""" % (esc(name), color, esc(name), len(sel), cards, more))

    rest = [i for i in items if i["title"] not in used][:20]
    rest_html = "".join(
        '<li data-title="%s"><a href="%s" target="_blank" rel="noopener">%s</a>%s</li>'
        % (esc(i["title"]), esc(i["link"]), esc(i["title"]), meta_html(i)) for i in rest)

    now = datetime.datetime.now(CAIRO)
    nav = "".join('<a href="#cat-%s" data-cat="%s">%s</a>' % (esc(n), esc(n), esc(n)) for n, _c, _k in CATS)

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
<link rel="icon" href="data:image/svg+xml,<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 100 100'><rect width='100' height='100' rx='24' fill='%23d6202b'/><text x='50' y='74' font-size='58' text-anchor='middle' fill='white' font-family='sans-serif'>ت</text></svg>">
<style>
{CSS}
</style>
</head>
<body>
<div class="progress" id="prog"></div>
<div class="topbar"><div class="wrap"><div>{fmt_ar(now)}</div><div>آخر تحديث <b>{fmt_time_ar(now)}</b> · تحديث تلقائي كل 3 ساعات</div></div></div>
<header class="masthead"><div class="wrap">
  <div class="brand"><div class="logo">ت</div><div><div class="wordmark">أخبار التعليم</div><div class="tagline">كل أخبار وزارة التربية والتعليم في مكان واحد</div></div></div>
  <div class="searchwrap"><div class="search">
    <svg class="sic" width="17" height="17" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round"><circle cx="10.8" cy="10.8" r="7.3"/><path d="M16.2 16.2 21 21"/></svg>
    <input id="q" type="search" placeholder="ابحث في الأخبار" aria-label="ابحث في الأخبار">
    <button class="clr" id="qclear" type="button" aria-label="مسح البحث" hidden>&times;</button>
  </div></div>
  <div class="tools">
    <button class="tool-btn icon" id="themeBtn" type="button" aria-label="الوضع الليلي" title="الوضع الليلي">
      <svg class="moon" width="17" height="17" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"><path d="M21 12.8A9 9 0 1 1 11.2 3a7 7 0 0 0 9.8 9.8z"/></svg>
      <svg class="sun" width="17" height="17" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="4"/><path d="M12 2.5v2M12 19.5v2M2.5 12h2M19.5 12h2M5.2 5.2l1.4 1.4M17.4 17.4l1.4 1.4M18.8 5.2l-1.4 1.4M6.6 17.4l-1.4 1.4"/></svg>
    </button>
    <button class="tool-btn icon" id="savedBtn" type="button" aria-label="المحفوظات" title="المحفوظات">
      <svg width="17" height="17" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"><path d="M6 3.5h12a1 1 0 0 1 1 1V21l-7-4.2L5 21V4.5a1 1 0 0 1 1-1z"/></svg>
      <span id="savedCount" class="badge">0</span>
    </button>
  </div>
</div></header>
<nav class="mainnav"><div class="wrap"><a href="#" data-cat="__all" class="on">الرئيسية</a>{nav}</div></nav>
<div class="ticker"><div class="wrap"><span class="lbl">عاجل</span><div class="track">{ticker_items}</div></div></div>
<main class="wrap">
  <div class="layout" id="top">
    <div>
      <div class="slider" id="slider">{slide_html}
        <div class="dots">{dots_html}</div>
        <button class="snav prev" type="button" aria-label="السابق">&#8250;</button>
        <button class="snav next" type="button" aria-label="التالي">&#8249;</button>
      </div>
      <div class="two">{second_html}</div>
    </div>
    <aside>
      <div class="box rv"><h2>الأكثر قراءة</h2><ol class="most">{most_html}</ol></div>
      <div class="box about rv"><h2>عن الموقع</h2><p>صفحة تجميع تلقائي لأخبار وزارة التربية والتعليم من الصحف والمواقع المصرية. تُحدَّث كل 3 ساعات دون تدخل.</p>
      <div class="credit">برعاية وتطوير: <b>{CREDIT}</b></div></div>
    </aside>
  </div>
  <div class="nores hide" id="noRes">مفيش نتائج للبحث ده</div>
  {blocks}
  <section class="block hide" id="savedBox" data-cat="__saved">
    <div class="block-head" style="--c:#d6202b"><h2>المحفوظات</h2><button class="tool-btn" id="closeSaved" type="button">رجوع</button></div>
    <ul class="more-list" id="savedList"></ul>
  </section>
  <section class="block" data-cat="__more"><div class="block-head" style="--c:#12141a"><h2>المزيد من الأخبار</h2></div>
    <ul class="more-list">{rest_html}</ul></section>
</main>
<footer><div class="wrap">
  <div class="cols">
    <div><h3>أخبار التعليم</h3><div>أخبار وزارة التربية والتعليم المصرية، مجمّعة تلقائياً من الصحف والمواقع المصرية.</div></div>
    <div><h3>الأقسام</h3><div>{' · '.join(n for n,_c,_k in CATS)}</div></div>
  </div>
  <div class="copy"><span>جميع الأخبار ملك لأصحابها، والمصدر مذكور مع كل خبر. الصفحة تجميع آلي فقط.</span><span>برعاية وتطوير: <b>{CREDIT}</b></span></div>
</div></footer>
<button class="toTop" id="toTop" aria-label="أعلى">&#8593;</button>
<script src="app.js"></script>
</body></html>"""
    open(os.path.join(HERE, "index.html"), "w", encoding="utf-8").write(doc)
    open(os.path.join(HERE, "app.js"), "w", encoding="utf-8").write(APP_JS)

    manifest = {
        "name": "أخبار التعليم", "short_name": "أخبار التعليم",
        "start_url": "./", "display": "standalone",
        "background_color": "#ffffff", "theme_color": "#d6202b",
        "dir": "rtl", "lang": "ar",
        "icons": [{"src": "data:image/svg+xml,<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 100 100'><rect width='100' height='100' rx='24' fill='%23d6202b'/><text x='50' y='74' font-size='58' text-anchor='middle' fill='white'>ت</text></svg>", "sizes": "any", "type": "image/svg+xml"}],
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
