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
    themeBtn.textContent = t === 'dark' ? 'الوضع النهاري' : 'الوضع الليلي';
    themeBtn.classList.toggle('on', t === 'dark');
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
      b.style.background = on ? '#ffd166' : '';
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

    hero_html = f"""<article class="hero" data-title="{esc(hero['title'])}">
      <a class="thumb" href="{esc(hero['link'])}" target="_blank" rel="noopener"><img src="{esc(hero['image'])}" alt="{esc(hero['title'])}"></a>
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
    ticker_items = "".join(f'<span class="tk">{esc(i["title"])}</span><span class="dot">•</span>' for i in items[:4])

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
<meta name="theme-color" content="#0b4f3a">
<link rel="manifest" href="manifest.json">
<link rel="icon" href="data:image/svg+xml,<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 100 100'><rect width='100' height='100' rx='22' fill='%230b4f3a'/><text x='50' y='73' font-size='60' text-anchor='middle' fill='white' font-family='sans-serif'>ت</text></svg>">
<style>
:root{{--ink:#0d1117;--muted:#6b7280;--line:#e7e7e3;--bg:#fff;--soft:#f7f7f4;--brand:#0b4f3a;--brand2:#0f6b4f;--red:#c8102e}}
*{{box-sizing:border-box}}
html{{scroll-behavior:smooth}}
body{{margin:0;background:var(--bg);color:var(--ink);font-family:"Noto Sans Arabic","Segoe UI",Tahoma,sans-serif;line-height:1.65}}
a{{color:inherit;text-decoration:none}}
img{{display:block;max-width:100%}}
button{{font-family:inherit}}
.wrap{{max-width:1240px;margin:0 auto;padding:0 20px}}
.topbar{{background:#0d1117;color:#cfd6d2;font-size:12.5px}}
.topbar .wrap{{display:flex;justify-content:space-between;align-items:center;height:38px;gap:14px}}
.topbar b{{color:#fff;font-weight:600}}
.masthead{{border-bottom:3px solid var(--brand);padding:18px 0 16px}}
.masthead .wrap{{display:flex;align-items:center;justify-content:space-between;gap:20px;flex-wrap:wrap}}
.brand{{display:flex;align-items:center;gap:14px}}
.logo{{width:60px;height:60px;border-radius:18px;background:linear-gradient(140deg,#0b4f3a,#12795a);color:#fff;display:grid;place-items:center;font-size:31px;font-weight:800;box-shadow:0 6px 16px rgba(11,79,58,.25)}}
.wordmark{{font-size:31px;font-weight:800;letter-spacing:-.5px;line-height:1.1}}
.tagline{{font-size:13px;color:var(--muted);margin-top:3px}}
.searchwrap{{position:relative}}
.search{{display:flex;align-items:center;gap:8px;border:1px solid var(--line);border-radius:999px;padding:10px 18px;min-width:290px;background:var(--soft);transition:.2s}}
.search:focus-within{{border-color:var(--brand2);background:#fff;box-shadow:0 0 0 4px rgba(15,107,79,.08)}}
.search input{{border:0;background:transparent;outline:0;font:inherit;font-size:14px;width:100%;color:var(--ink)}}
.mainnav{{background:var(--brand);position:sticky;top:0;z-index:30;box-shadow:0 2px 10px rgba(0,0,0,.08)}}
.mainnav .wrap{{display:flex;gap:2px;overflow-x:auto;scrollbar-width:none}}
.mainnav .wrap::-webkit-scrollbar{{display:none}}
.mainnav a{{color:#e8f0ec;font-size:14px;font-weight:600;padding:14px 17px;white-space:nowrap;border-bottom:3px solid transparent;transition:.15s}}
.mainnav a:hover{{background:rgba(255,255,255,.1);color:#fff}}
.mainnav a.on{{background:rgba(255,255,255,.14);color:#fff;border-bottom-color:#ffd166}}
.ticker{{background:var(--soft);border-bottom:1px solid var(--line);overflow:hidden}}
.ticker .wrap{{display:flex;align-items:center;gap:14px;height:44px}}
.ticker .lbl{{background:var(--red);color:#fff;font-size:12.5px;font-weight:700;padding:5px 13px;border-radius:5px;flex:0 0 auto;animation:pulse 2.4s ease-in-out infinite}}
@keyframes pulse{{0%,100%{{opacity:1}}50%{{opacity:.72}}}}
.ticker .track{{display:flex;gap:14px;align-items:center;white-space:nowrap;overflow:hidden;font-size:13.5px;color:#374151}}
.ticker .dot{{color:#bbb}}
.layout{{display:grid;grid-template-columns:1fr 340px;gap:28px;padding:26px 0 8px}}
.hero{{position:relative;border:1px solid var(--line);border-radius:16px;overflow:hidden;background:#fff;box-shadow:0 2px 14px rgba(17,24,39,.05)}}
.hero .thumb img{{width:100%;aspect-ratio:16/9;height:auto;object-fit:cover;display:block}}
.hero:hover .thumb img{{transform:scale(1.015)}}
.hero-body{{padding:20px 22px 22px}}
.hero h2{{font-size:33px;line-height:1.4;margin:10px 0 10px;font-weight:800;letter-spacing:-.4px}}
.hero p{{margin:0 0 14px;color:#4b5563;font-size:15px}}
.cat{{display:inline-block;font-size:11.5px;font-weight:700;color:var(--brand2);background:#e8f2ee;padding:3px 11px;border-radius:5px}}
.cat.big{{font-size:12.5px;padding:5px 13px}}
.meta{{display:flex;align-items:center;gap:7px;font-size:12.5px;color:var(--muted)}}
.meta i{{font-style:normal;opacity:.45}}
.share{{display:flex;gap:8px;margin-top:10px;opacity:0;transition:.2s}}
.card:hover .share,.hero:hover .share{{opacity:1}}
.share a,.share button{{font-size:11.5px;color:var(--muted);border:1px solid var(--line);background:#fff;border-radius:999px;padding:3px 11px;cursor:pointer;transition:.15s}}
.share a:hover,.share button:hover{{color:var(--brand);border-color:var(--brand2)}}
.two{{display:grid;grid-template-columns:1fr 1fr;gap:20px;margin-top:20px}}
.card{{position:relative;border:1px solid var(--line);border-radius:14px;overflow:hidden;background:#fff;display:flex;flex-direction:column;transition:.2s}}
.card:hover{{box-shadow:0 8px 24px rgba(17,24,39,.09);transform:translateY(-2px)}}
.card .thumb img{{width:100%;aspect-ratio:16/9;height:auto;object-fit:cover;display:block}}
.card .thumb.noimg{{display:block;height:0}}
.card .body{{padding:14px 15px 15px;display:flex;flex-direction:column;gap:9px;flex:1}}
.card h3{{font-size:16.5px;line-height:1.55;margin:0;font-weight:700}}
.card h3 a:hover,.hero h2 a:hover{{color:var(--brand2)}}
.card .meta{{margin-top:auto}}
aside .box{{border:1px solid var(--line);border-radius:14px;padding:18px;margin-bottom:20px;background:#fff}}
aside h2{{font-size:16px;margin:0 0 14px;font-weight:800;border-right:4px solid var(--red);padding-right:10px}}
.most{{list-style:none;margin:0;padding:0}}
.most li{{display:flex;gap:12px;padding:12px 0;border-bottom:1px dashed var(--line);font-size:14px;font-weight:600;line-height:1.55}}
.most li:last-child{{border:0;padding-bottom:0}}
.most .n{{color:var(--red);font-weight:800;font-size:18px;line-height:1.2;flex:0 0 auto;min-width:18px}}
.about p{{margin:0;font-size:13px;color:#4b5563}}
.credit{{margin-top:14px;padding-top:14px;border-top:1px dashed var(--line);font-size:13px;color:var(--ink)}}
.credit b{{color:var(--brand);font-weight:800}}
.block{{padding:4px 0}}
.block-head{{display:flex;align-items:center;justify-content:space-between;border-bottom:2px solid var(--line);padding-bottom:9px;margin:28px 0 18px;position:relative}}
.block-head:after{{content:"";position:absolute;right:0;bottom:-2px;width:120px;height:3px;background:var(--c);border-radius:2px}}
.block-head h2{{font-size:20px;margin:0;font-weight:800}}
.count{{font-size:12px;color:var(--muted);background:var(--soft);padding:3px 11px;border-radius:999px}}
.grid4{{display:grid;grid-template-columns:repeat(4,1fr);gap:18px}}
.grid4 .card:nth-child(n+5){{display:none}}
.block.open .grid4 .card{{display:flex}}
.more-btn{{display:block;margin:18px auto 0;border:1px solid var(--line);background:#fff;color:var(--brand);font-weight:700;font-size:13.5px;padding:10px 26px;border-radius:999px;cursor:pointer;transition:.15s}}
.more-btn:hover{{background:var(--brand);color:#fff;border-color:var(--brand)}}
.more-list{{list-style:none;margin:8px 0 0;padding:0}}
.more-list li{{padding:13px 0;border-bottom:1px solid var(--line);display:flex;justify-content:space-between;gap:18px;font-size:15px;font-weight:600}}
.more-list .meta{{flex:0 0 auto}}
footer{{background:#0d1117;color:#9aa5a0;margin-top:38px;padding:36px 0 26px;font-size:13px}}
footer .cols{{display:flex;justify-content:space-between;gap:26px;flex-wrap:wrap}}
footer h3{{color:#fff;font-size:15px;margin:0 0 9px}}
footer a:hover{{color:#fff}}
.copy{{border-top:1px solid #232a26;margin-top:24px;padding-top:16px;font-size:12px;color:#7d8781;display:flex;justify-content:space-between;gap:12px;flex-wrap:wrap}}
.toTop{{position:fixed;left:22px;bottom:22px;width:44px;height:44px;border-radius:50%;background:var(--brand);color:#fff;border:0;font-size:18px;cursor:pointer;display:none;place-items:center;box-shadow:0 8px 20px rgba(11,79,58,.35);z-index:40}}
.toTop.show{{display:grid}}
.hide{{display:none !important}}
[data-theme="dark"]{{--ink:#e9eeec;--muted:#96a39d;--line:#243029;--bg:#0e1411;--soft:#151d19;--brand:#0f6b4f;--brand2:#3fb98c;--red:#e0455f}}
[data-theme="dark"] body{{background:var(--bg);color:var(--ink)}}
[data-theme="dark"] .masthead,[data-theme="dark"] .ticker,[data-theme="dark"] .search,[data-theme="dark"] .hero,[data-theme="dark"] .card,[data-theme="dark"] aside .box,[data-theme="dark"] .more-btn,[data-theme="dark"] .tool-btn{{background:#141b17;border-color:var(--line);color:var(--ink)}}
[data-theme="dark"] .search input{{color:var(--ink)}}
[data-theme="dark"] .cat{{background:#1b2b25;color:#7fd6b4}}
[data-theme="dark"] .share a,[data-theme="dark"] .share button{{background:#141b17;color:#96a39d;border-color:var(--line)}}
[data-theme="dark"] .more-btn{{color:#7fd6b4}}
[data-theme="dark"] .count{{background:#151d19;color:#96a39d}}
[data-theme="dark"] .hero p,[data-theme="dark"] .about p{{color:#a9b6b0}}
[data-theme="dark"] footer{{background:#080d0b}}
[data-theme="dark"] .more-list li{{border-color:var(--line)}}
.tools{{display:flex;gap:8px;align-items:center}}
.tool-btn{{border:1px solid var(--line);background:#fff;color:var(--muted);border-radius:999px;padding:8px 14px;font-size:12.5px;cursor:pointer;font-weight:600;transition:.15s;white-space:nowrap}}
.tool-btn:hover{{color:var(--brand);border-color:var(--brand2)}}
.tool-btn.on{{background:var(--brand);color:#fff;border-color:var(--brand)}}
.save{{position:absolute;top:10px;left:10px;width:34px;height:34px;border-radius:50%;border:0;background:rgba(255,255,255,.92);color:#111;font-size:15px;cursor:pointer;display:grid;place-items:center;z-index:3;box-shadow:0 2px 8px rgba(0,0,0,.18)}}
.save.on{{background:#ffd166}}
..hero .thumb,.card .thumb{{position:relative;display:block}}
.progress{{position:fixed;top:0;right:0;height:3px;background:var(--red);width:0;z-index:60;transition:width .1s linear}}
#savedBox .more-list li{{display:flex;justify-content:space-between;gap:16px;align-items:center}}
#savedBox .rm{{border:1px solid var(--line);background:transparent;color:var(--muted);border-radius:999px;padding:4px 12px;font-size:12px;cursor:pointer}}
@media(max-width:1040px){{.layout{{grid-template-columns:1fr}}.grid4{{grid-template-columns:1fr 1fr}}.hero h2{{font-size:26px}}.hero .thumb img{{max-height:300px}}.search{{min-width:0}}}}
@media(max-width:640px){{.two,.grid4{{grid-template-columns:1fr}}.search{{display:none}}.wordmark{{font-size:25px}}.logo{{width:50px;height:50px;font-size:26px}}.hero h2{{font-size:22px}}.more-list li{{flex-direction:column;gap:4px}}}}
</style>
</head>
<body>
<div class="progress" id="prog"></div>
<div class="topbar"><div class="wrap"><div>{fmt_ar(now)}</div><div>آخر تحديث <b>{fmt_time_ar(now)}</b> · تحديث تلقائي كل 3 ساعات</div></div></div>
<header class="masthead"><div class="wrap">
  <div class="brand"><div class="logo">ت</div><div><div class="wordmark">أخبار التعليم</div><div class="tagline">كل أخبار وزارة التربية والتعليم في مكان واحد</div></div></div>
  <div class="tools">
    <button class="tool-btn" id="themeBtn" type="button">الوضع الليلي</button>
    <button class="tool-btn" id="savedBtn" type="button">المحفوظات <span id="savedCount">0</span></button>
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
        "background_color": "#ffffff", "theme_color": "#0b4f3a",
        "dir": "rtl", "lang": "ar",
        "icons": [{"src": "data:image/svg+xml,<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 100 100'><rect width='100' height='100' rx='22' fill='%230b4f3a'/><text x='50' y='73' font-size='60' text-anchor='middle' fill='white'>ت</text></svg>", "sizes": "any", "type": "image/svg+xml"}],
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
