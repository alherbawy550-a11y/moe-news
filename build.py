#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Build the Arabic education news portal from news.json."""
import json, os, re, html, datetime, urllib.parse, hashlib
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
    """Ask Bing for a 1200x675 crop. rs=1 is what stops it padding the sides with white."""
    if not u:
        return ""
    u = u.replace("http://", "https://")
    if "bing.com/th" in u:
        u = re.sub(r"&(w|h|c|rs|qlt|qlt)=\d+", "", u)
        u = u + "&w=1200&h=675&c=7&rs=1"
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

def is_new(i):
    return (datetime.datetime.now(datetime.timezone.utc) - i["dt"]).total_seconds() < 5400

def hot_topics(items, n=9):
    from collections import Counter
    stop = set("من في على إلى عن أن إن ما لا مع هذا هذه ذلك التي الذي و أو ثم قد كل بعد قبل بين عند منذ حتى هو هي هم كان كانت يكون وقال قالت مصر التعليمية".split())
    c = Counter()
    for i in items[:140]:
        for w in re.findall(r"[\u0600-\u06FF]{3,}", i["title"]):
            if w in stop:
                continue
            c[w] += 1
    return [w for w, _ in c.most_common(n)]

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

ICONS = {
    "wa": '<svg width="15" height="15" viewBox="0 0 24 24" fill="currentColor"><path d="M12 2a10 10 0 0 0-8.5 15.2L2 22l4.9-1.4A10 10 0 1 0 12 2zm5.3 14.1c-.2.6-1.2 1.2-1.7 1.2-.4 0-1 .1-3.2-.9s-3.5-3.4-3.6-3.6c-.1-.2-.9-1.3-.9-2.4s.6-1.7.8-1.9c.2-.2.4-.3.6-.3h.5c.2 0 .4 0 .6.5l.8 1.9c.1.2.1.4 0 .6l-.4.5c-.1.2-.3.3-.1.6.1.3.6 1 1.2 1.5.8.7 1.4.9 1.6 1 .2.1.4.1.6-.1l.7-.8c.2-.2.3-.2.6-.1l1.8.9c.3.1.5.2.5.3.1.2.1.7-.1 1.2z"/></svg>',
    "fb": '<svg width="15" height="15" viewBox="0 0 24 24" fill="currentColor"><path d="M13.5 21v-8h2.7l.4-3h-3.1V8.1c0-.9.2-1.5 1.5-1.5h1.7V3.9c-.3 0-1.3-.1-2.4-.1-2.4 0-4 1.5-4 4.2V10H7.6v3h2.7v8h3.2z"/></svg>',
    "x": '<svg width="13" height="13" viewBox="0 0 24 24" fill="currentColor"><path d="M17.5 3h3.2l-7 8 8.2 10h-6.4l-5-6.1L4.7 21H1.5l7.5-8.6L1.2 3h6.6l4.5 5.6L17.5 3zm-1.1 16.1h1.8L6.7 4.8H4.8l11.6 14.3z"/></svg>',
    "tg": '<svg width="15" height="15" viewBox="0 0 24 24" fill="currentColor"><path d="M21.9 4.3 18.7 20c-.2 1-.9 1.3-1.8.8l-4.9-3.6-2.4 2.3c-.3.3-.5.5-1 .5l.4-5 9.1-8.2c.4-.4-.1-.6-.6-.2L6.3 13.1l-4.8-1.5c-1-.3-1-1 .2-1.5l18.8-7.3c.9-.3 1.6.2 1.4 1.5z"/></svg>',
    "link": '<svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><path d="M10 13.5a4 4 0 0 0 5.7 0l2.8-2.8a4 4 0 0 0-5.7-5.7L11.5 6"/><path d="M14 10.5a4 4 0 0 0-5.7 0l-2.8 2.8a4 4 0 0 0 5.7 5.7l1.3-1.3"/></svg>',
}

def share_html(i):
    u = esc(i["link"]); t = esc(i["title"])
    eu = urllib.parse.quote(i["link"], safe=""); et = urllib.parse.quote(i["title"], safe="")
    return ('<div class="share">'
            '<a class="si" href="https://api.whatsapp.com/send?text=%s%%20%s" target="_blank" rel="noopener" aria-label="واتساب" title="واتساب">%s</a>'
            '<a class="si" href="https://www.facebook.com/sharer/sharer.php?u=%s" target="_blank" rel="noopener" aria-label="فيسبوك" title="فيسبوك">%s</a>'
            '<a class="si" href="https://twitter.com/intent/tweet?url=%s&amp;text=%s" target="_blank" rel="noopener" aria-label="إكس" title="إكس">%s</a>'
            '<a class="si" href="https://t.me/share/url?url=%s&amp;text=%s" target="_blank" rel="noopener" aria-label="تليجرام" title="تليجرام">%s</a>'
            '<button class="copy si" data-link="%s" type="button" aria-label="نسخ الرابط" title="نسخ الرابط">%s</button>'
            '</div>' % (et, eu, ICONS["wa"], eu, ICONS["fb"], eu, et, ICONS["x"], eu, et, ICONS["tg"], u, ICONS["link"]))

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
      document.querySelectorAll('.grid4').forEach(function(g){g.classList.remove('hide');});
      document.querySelectorAll('.block').forEach(function(b){b.classList.remove('open');});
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
      var cat=b.dataset.cat||'';
      var catMatch = cat.length>2 && (cat.indexOf(v)>-1 || v.indexOf(cat)>-1);
      var any=false;
      b.querySelectorAll('.card, .more-list li').forEach(function(c){
        var hit=catMatch || (c.dataset.title||'').indexOf(v)>-1;
        c.classList.toggle('hide', !hit); if(hit) any=true;
      });
      var grid=b.querySelector('.grid4');
      if(grid){
        var gridCards=Array.prototype.slice.call(grid.querySelectorAll('.card'));
        grid.classList.toggle('hide', !gridCards.some(function(c){ return !c.classList.contains('hide'); }));
      }
      b.classList.remove('hide'); if(!any) b.classList.add('hide');
      b.classList.toggle('open', any);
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

  /* hot topics */
  document.querySelectorAll('.chip').forEach(function(c){
    c.addEventListener('click', function(){
      q.value = c.dataset.q; q.dispatchEvent(new Event('input'));
      window.scrollTo({top:0, behavior:'smooth'});
    });
  });

  /* hero slider */
  var slider = document.getElementById('slider');
  function initSlider(){
    if(!slider) return;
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

  /* owner overrides (overrides.json, written from /admin.html) */
  function applyOverrides(o){
    if(!o) return;
    (o.hidden || []).forEach(function(u){
      document.querySelectorAll('[data-url]').forEach(function(n){ if(n.dataset.url === u) n.remove(); });
    });
    if(o.pinned && o.pinned.length && slider){
      var order = o.pinned;
      var sl = Array.prototype.slice.call(slider.querySelectorAll('.slide'));
      sl.sort(function(a,b){
        var ia = order.indexOf(a.dataset.url), ib = order.indexOf(b.dataset.url);
        return (ia < 0 ? 999 : ia) - (ib < 0 ? 999 : ib);
      });
      var dots = slider.querySelector('.dots');
      sl.forEach(function(n){ slider.insertBefore(n, dots); n.classList.remove('on'); });
      if(sl[0]) sl[0].classList.add('on');
    }
    if(o.breaking && o.breaking.length){
      var tk = document.querySelectorAll('.ticker .tk');
      for(var i=0;i<tk.length;i++){ if(o.breaking[i]) tk[i].textContent = o.breaking[i]; }
    }
  }
  if(window.fetch){
    fetch('overrides.json', {cache:'no-store'}).then(function(r){ return r.ok ? r.json() : null; })
      .then(function(o){ applyOverrides(o); initSlider(); })
      .catch(function(){ initSlider(); });
  } else { initSlider(); }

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
  try{ applyTheme(localStorage.getItem('moe-theme') || 'dark'); }catch(e){ applyTheme('dark'); }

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

ADMIN_HTML = r"""<!DOCTYPE html>
<html lang="ar" dir="rtl">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>لوحة المالك | أخبار التعليم</title>
<meta name="robots" content="noindex">
<style>
:root{--ink:#12141a;--muted:#71757f;--line:#e9eaee;--bg:#fff;--soft:#f7f8fa;--accent:#d6202b}
*{box-sizing:border-box}
body{margin:0;background:var(--soft);color:var(--ink);font-family:"Noto Kufi Arabic","Segoe UI",Tahoma,sans-serif;line-height:1.7}
a{color:inherit;text-decoration:none}
.wrap{max-width:900px;margin:0 auto;padding:28px 18px 60px}
.card{background:#fff;border:1px solid var(--line);border-radius:16px;padding:22px;margin-bottom:18px}
h1{font-size:22px;margin:0 0 4px;font-weight:800}
h2{font-size:16px;margin:0 0 12px;font-weight:800}
p{font-size:13.5px;color:var(--muted);margin:0 0 14px}
label{display:block;font-size:12.5px;font-weight:700;margin:12px 0 5px}
input[type=password],input[type=text]{width:100%;height:44px;border:1px solid var(--line);border-radius:10px;padding:0 14px;font:inherit;font-size:14px;background:var(--soft)}
input:focus{outline:0;border-color:var(--accent);background:#fff}
button{border:0;border-radius:10px;background:var(--accent);color:#fff;font:inherit;font-weight:700;font-size:14px;height:44px;padding:0 22px;cursor:pointer}
button.ghost{background:#fff;border:1px solid var(--line);color:var(--ink)}
button.sm{height:32px;font-size:12.5px;padding:0 12px;border-radius:8px}
.row{display:flex;gap:10px;flex-wrap:wrap;align-items:center}
.list{list-style:none;margin:0;padding:0}
.list li{display:flex;gap:12px;align-items:center;justify-content:space-between;padding:12px 0;border-bottom:1px solid var(--line);font-size:13.5px;font-weight:600}
.list li:last-child{border:0}
.t{flex:1;min-width:0}
.tag{font-size:11px;font-weight:800;padding:2px 9px;border-radius:999px;background:var(--soft);color:var(--muted)}
.tag.pin{background:#fdeced;color:var(--accent)}
.tag.hide{background:#eef0f3;color:#5b6068}
.hide{display:none!important}
.msg{font-size:13px;margin-top:12px;font-weight:700}
.msg.ok{color:#0a7a4a}.msg.err{color:var(--accent)}
.back{font-size:13px;color:var(--muted);display:inline-block;margin-bottom:14px}
</style>
</head>
<body>
<div class="wrap">
<a class="back" href="./">← رجوع للموقع</a>

<div class="card" id="gate">
  <h1>لوحة المالك</h1>
  <p>ادخل كلمة السر عشان تقدر تتحكم في الأخبار.</p>
  <label for="pw">كلمة السر</label>
  <input id="pw" type="password" autocomplete="current-password" placeholder="••••••••">
  <div class="row" style="margin-top:16px"><button id="loginBtn">دخول</button></div>
  <div class="msg err hide" id="gateMsg">كلمة السر غلط.</div>
</div>

<div id="panel" class="hide">
  <div class="card">
    <h2>الريبو والتوكن</h2>
    <p>عشان التعديلات تتحفظ وتظهر لكل الزوار، لازم توكن GitHub بصلاحية كتابة على الريبو. بيتخزن في المتصفح ده بس، ومش بيتبعت لأي حد.</p>
    <label for="token">GitHub token</label>
    <input id="token" type="password" placeholder="github_pat_...">
    <div class="row" style="margin-top:14px">
      <button id="saveTok">حفظ التوكن</button>
      <button class="ghost" id="loadBtn">تحميل الأخبار</button>
    </div>
    <div class="msg hide" id="tokMsg"></div>
  </div>

  <div class="card">
    <h2>عناوين عاجل</h2>
    <p>أول ٣ عناوين بتظهر في الشريط الأحمر فوق.</p>
    <label for="brk">عنوان في كل سطر</label>
    <textarea id="brk" rows="3" style="width:100%;border:1px solid var(--line);border-radius:10px;padding:10px 14px;font:inherit;font-size:14px;background:var(--soft)"></textarea>
  </div>

  <div class="card">
    <h2>الأخبار</h2>
    <p>ثبّت خبر يطلع في السلايدر، أو اخفي خبر مش عايزه يظهر.</p>
    <div class="row" style="margin-bottom:10px">
      <input id="filter" type="text" placeholder="فلتر بالكلمة" style="flex:1;min-width:180px">
    </div>
    <ul class="list" id="newsList"></ul>
  </div>

  <div class="card">
    <div class="row">
      <button id="publish">نشر التعديلات</button>
      <button class="ghost" id="reset">إلغاء كل التعديلات</button>
    </div>
    <div class="msg hide" id="pubMsg"></div>
  </div>
</div>
</div>
<script>
var OWNER="alherbawy550-a11y", REPO="moe-news", FILE="overrides.json";
var PASS_HASH="__HASH__";
var state={hidden:[],pinned:[],breaking:[],title:"",credit:""};
var sha=null, news=[];

function el(id){return document.getElementById(id);}
function show(m,ok){m.className="msg "+(ok?"ok":"err");m.classList.remove("hide");}

async function digest(s){
  var b=new TextEncoder().encode(s);
  var h=await crypto.subtle.digest("SHA-256",b);
  return Array.from(new Uint8Array(h)).map(function(x){return x.toString(16).padStart(2,"0");}).join("");
}

el("loginBtn").addEventListener("click", async function(){
  var h=await digest(el("pw").value);
  if(h===PASS_HASH){ el("gate").classList.add("hide"); el("panel").classList.remove("hide"); init(); }
  else { el("gateMsg").classList.remove("hide"); }
});

function init(){
  var t=localStorage.getItem("gh-token")||"";
  el("token").value=t;
  loadOverrides();
}
el("saveTok").addEventListener("click", function(){
  localStorage.setItem("gh-token", el("token").value.trim());
  show(el("tokMsg"),true); el("tokMsg").textContent="اتحفظ في المتصفح.";
});

async function ghGet(){
  var t=(el("token").value||localStorage.getItem("gh-token")||"").trim();
  if(!t){ return null; }
  var r=await fetch("https://api.github.com/repos/"+OWNER+"/"+REPO+"/contents/"+FILE+"?ref=main",{headers:{Authorization:"Bearer "+t,Accept:"application/vnd.github+json"}});
  if(r.status===404) return {content:null,sha:null};
  if(!r.ok) throw new Error("GitHub "+r.status);
  var j=await r.json();
  var txt=decodeURIComponent(escape(atob(j.content.replace(/\n/g,""))));
  return {content:JSON.parse(txt||"{}"),sha:j.sha};
}

async function loadOverrides(){
  try{
    var g=await ghGet();
    if(g&&g.content){ state=Object.assign(state,g.content); sha=g.sha; }
    else {
      var r=await fetch(FILE,{cache:"no-store"});
      if(r.ok){ state=Object.assign(state,await r.json()); }
    }
  }catch(e){}
  el("brk").value=(state.breaking||[]).join("\n");
  render();
}

el("loadBtn").addEventListener("click", async function(){
  try{
    var r=await fetch("news.json",{cache:"no-store"});
    news=await r.json();
    render(); show(el("tokMsg"),true); el("tokMsg").textContent="اتحمّل "+news.length+" خبر.";
  }catch(e){ show(el("tokMsg"),false); el("tokMsg").textContent="مش قادر أحمّل الأخبار."; }
});

function render(){
  var f=(el("filter").value||"").trim();
  var list=el("newsList"); list.innerHTML="";
  var rows=news.filter(function(n){ return !f || n.title.indexOf(f)>-1; }).slice(0,300);
  if(!rows.length){ list.innerHTML='<li style="color:#71757f;font-weight:500">اضغط "تحميل الأخبار" الأول.</li>'; return; }
  rows.forEach(function(n){
    var li=document.createElement("li");
    var pinned=state.pinned.indexOf(n.link)>-1, hidden=state.hidden.indexOf(n.link)>-1;
    li.innerHTML='<span class="t">'+n.title+(pinned?' <span class="tag pin">مثبّت</span>':'')+(hidden?' <span class="tag hide">مخفي</span>':'')+'</span>';
    var box=document.createElement("span"); box.className="row";
    var b1=document.createElement("button"); b1.className="sm ghost"; b1.textContent=pinned?"إلغاء التثبيت":"تثبيت";
    b1.onclick=function(){ toggle("pinned",n.link); };
    var b2=document.createElement("button"); b2.className="sm ghost"; b2.textContent=hidden?"إظهار":"إخفاء";
    b2.onclick=function(){ toggle("hidden",n.link); };
    box.appendChild(b1); box.appendChild(b2); li.appendChild(box);
    list.appendChild(li);
  });
}
function toggle(k,link){
  var a=state[k]; var i=a.indexOf(link);
  if(i>-1) a.splice(i,1); else a.push(link);
  render();
}
el("filter").addEventListener("input", render);

el("reset").addEventListener("click", function(){ state={hidden:[],pinned:[],breaking:[],title:"",credit:""}; el("brk").value=""; render(); });

el("publish").addEventListener("click", async function(){
  var t=(el("token").value||"").trim();
  if(!t){ show(el("pubMsg"),false); el("pubMsg").textContent="محتاج التوكن الأول."; return; }
  state.breaking=el("brk").value.split("\n").map(function(s){return s.trim();}).filter(Boolean);
  var body=JSON.stringify(state,null,1);
  try{
    var cur=await ghGet();
    var payload={message:"owner: update overrides",content:btoa(unescape(encodeURIComponent(body))),branch:"main"};
    if(cur&&cur.sha) payload.sha=cur.sha;
    var r=await fetch("https://api.github.com/repos/"+OWNER+"/"+REPO+"/contents/"+FILE,{
      method:"PUT",
      headers:{Authorization:"Bearer "+t,Accept:"application/vnd.github+json","Content-Type":"application/json"},
      body:JSON.stringify(payload)
    });
    if(!r.ok){ throw new Error("GitHub "+r.status); }
    show(el("pubMsg"),true); el("pubMsg").textContent="اتنشرت. حدّث صفحة الموقع بعد دقيقة.";
  }catch(e){ show(el("pubMsg"),false); el("pubMsg").textContent="مش قادر أنشر: "+e.message; }
});
</script>
</body>
</html>
"""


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
        nb = '<span class="new">جديد</span>' if is_new(i) else ''
        return ('<article class="card rv" data-cat="%s" data-title="%s" data-url="%s">%s%s'
                '<div class="body">%s<span class="cat">%s</span>'
                '<h3><a href="%s" target="_blank" rel="noopener">%s</a></h3>%s%s</div></article>'
                % (esc(i["cat"]), esc(i["title"]), esc(i["link"]), img, save_btn(i), nb, esc(i["cat"]),
                   esc(i["link"]), esc(i["title"]), meta_html(i), share_html(i)))

    slide_html = ""
    for n, i in enumerate(slides):
        slide_html += ("""
      <article class="slide%s" data-title="%s" data-url="%s">
        <a class="simg" href="%s" target="_blank" rel="noopener"><img src="%s" alt="%s"%s></a>
        <div class="sbody">
          <span class="cat big">%s</span>
          <h2><a href="%s" target="_blank" rel="noopener">%s</a></h2>
          <p>%s</p>
          %s
        </div>
        %s
      </article>""" % (" on" if n == 0 else "", esc(i["title"]), esc(i["link"]), esc(i["link"]), esc(i["image"]), esc(i["title"]),
                        ' fetchpriority="high"' if n == 0 else ' loading="lazy"',
                        esc(i["cat"]), esc(i["link"]), esc(i["title"]), esc(i["excerpt"]),
                        meta_html(i, light=True), save_btn(i, 16)))

    dots_html = "".join('<button class="dot-btn%s" type="button" aria-label="خبر %d"></button>'
                        % (" on" if n == 0 else "", n + 1) for n in range(len(slides)))
    second_html = "".join(card(i) for i in second)
    most_html = "".join(
        '<li><span class="n">%d</span><a href="%s" target="_blank" rel="noopener">%s</a></li>'
        % (n, esc(i["link"]), esc(i["title"])) for n, i in enumerate(most_read, 1))
    topics_html = "".join('<button class="chip" type="button" data-q="%s">%s</button>' % (esc(t), esc(t))
                          for t in hot_topics(items))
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
        '<li data-title="%s" data-url="%s"><a href="%s" target="_blank" rel="noopener">%s</a>%s</li>'
        % (esc(i["title"]), esc(i["link"]), esc(i["link"]), esc(i["title"]), meta_html(i)) for i in rest)

    now = datetime.datetime.now(CAIRO)
    nav = "".join('<a href="#cat-%s" data-cat="%s">%s</a>' % (esc(n), esc(n), esc(n)) for n, _c, _k in CATS)

    doc = f"""<!DOCTYPE html>
<html lang="ar" dir="rtl" data-theme="dark">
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
  <div class="topics" id="topics"><span class="tl">الأكثر تداولاً</span>{topics_html}</div>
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
    open(os.path.join(HERE, "admin.html"), "w", encoding="utf-8").write(
        ADMIN_HTML.replace("__HASH__", hashlib.sha256(b"herbawy2026").hexdigest()))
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
