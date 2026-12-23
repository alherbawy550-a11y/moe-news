(function(){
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
})();