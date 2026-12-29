(() => {
  'use strict';
  const root = document.documentElement;
  root.classList.add('js');
  const reduced = matchMedia('(prefers-reduced-motion: reduce)');
  let paused = reduced.matches;
  try { paused = paused || localStorage.getItem('churn-motion') === 'paused'; } catch (_) {}
  const motion = document.querySelector('#motion-toggle');
  let resetInteractions = () => {}; 
  const updateMotion = () => {
    root.classList.toggle('motion-paused', paused);
    if (paused) resetInteractions();
    motion.setAttribute('aria-pressed', String(paused));
    motion.innerHTML = paused ? '<span aria-hidden="true">▷</span> Resume motion' : '<span aria-hidden="true">Ⅱ</span> Pause motion';
    document.querySelectorAll('.reveal').forEach(el => { if (paused) el.classList.add('visible'); });
  };
  updateMotion();
  const reveal = new IntersectionObserver(entries => entries.forEach(entry => {
    if (entry.isIntersecting) { entry.target.classList.add('visible'); reveal.unobserve(entry.target); }
  }), { threshold: 0.06 });
  document.querySelectorAll('.reveal').forEach(el => reveal.observe(el));
  const menu = document.querySelector('.menu-toggle');
  const nav = document.querySelector('#navigation');
  function closeMenu() { menu.setAttribute('aria-expanded', 'false'); menu.setAttribute('aria-label', 'Open navigation'); nav.classList.remove('open'); }
  menu.addEventListener('click', () => {
    const open = menu.getAttribute('aria-expanded') !== 'true';
    menu.setAttribute('aria-expanded', String(open)); menu.setAttribute('aria-label', open ? 'Close navigation' : 'Open navigation'); nav.classList.toggle('open', open);
  });
  nav.querySelectorAll('a').forEach(a => a.addEventListener('click', closeMenu));
  document.addEventListener('keydown', event => { if (event.key === 'Escape' && nav.classList.contains('open')) { closeMenu(); menu.focus(); } });
  document.addEventListener('click', event => { if (!event.target.closest('.header')) closeMenu(); });
  const modules = [
    ['START WITH CONTEXT', 'The whole story, at a glance.', 'Explore the benchmark customer base, churn patterns and contract segments. Clear metrics and interactive charts bring the big picture into focus.', ['Customer and churn summaries', 'Contract-segment filtering', 'Interactive analysis charts']],
    ['ONE CUSTOMER. A CLEARER CONVERSATION.', 'Make the next conversation count.', 'Enter a customer profile and get a churn probability, risk label and local SHAP explanation. Save the result only when you choose.', ['Validated customer inputs', 'Probability and risk band', 'Explicit save to history']],
    ['FROM A CSV TO A CLEARER PICTURE', 'Think in customers. Work in batches.', 'Upload a UTF-8 CSV using the bundled template. Score up to 10,000 rows and export results, with clear feedback when inputs need attention.', ['Up to 10,000 rows / 5 MiB', 'Input validation', 'Scored CSV export']],
    ['UNDERSTAND THE WHY', 'Bring the model into the light.', 'Explore SHAP feature contributions and see how they combine with the baseline to explain the model’s probability. Interpret the model without mistaking association for causation.', ['Local SHAP explanations', 'Contribution waterfalls', 'Global feature importance']],
    ['MEASURE BEFORE YOU TRUST', 'Compare the evidence.', 'Review Logistic Regression, Random Forest and XGBoost on held-out customers. Inspect metrics, calibration and the trade-offs behind the selected threshold.', ['Three-model comparison', 'ROC and calibration charts', 'Held-out evaluation metrics']],
    ['A RECORD YOU CONTROL', 'Save the decisions that matter.', 'Search saved customers, filter risk bands and export matching records. Explicit deletion and local SQLite backups keep the workflow in your hands.', ['Search and risk filters', 'Confirmation-gated deletion', 'SQLite backup export']],
    ['WATCH FOR CHANGE', 'Keep an eye on your inputs.', 'Explore saved prediction volumes, risk distributions, input quality and exploratory drift signals. Without real outcome labels, these are not live accuracy measurements.', ['Saved-prediction trends', 'Input-distribution drift', 'Local MLflow run references']]
  ];
  const moduleButtons = [...document.querySelectorAll('[data-module]')];
  moduleButtons.forEach(button => button.addEventListener('click', () => {
    const i = Number(button.dataset.module), [tag, title, description, points] = modules[i];
    moduleButtons.forEach(b => { const active = b === button; b.classList.toggle('active', active); b.setAttribute('aria-pressed', String(active)); });
    document.querySelector('#module-number').textContent = String(i + 1).padStart(2, '0');
    document.querySelector('#module-tag').textContent = tag;
    document.querySelector('#module-title').textContent = title;
    document.querySelector('#module-description').textContent = description;
    document.querySelector('#module-points').replaceChildren(...points.map(point => { const li = document.createElement('li'); li.textContent = point; return li; }));
    document.querySelectorAll('.visual-bars i').forEach((bar, n) => { bar.style.height = `${28 + ((n * 17 + i * 11) % 73)}%`; });
  }));
  document.querySelector('#copy-checksum').addEventListener('click', async () => {
    const value = document.querySelector('#checksum-value').textContent;
    const status = document.querySelector('#copy-status');
    try { await navigator.clipboard.writeText(value); status.textContent = 'Checksum copied.'; }
    catch (_) { status.textContent = 'Select the checksum above to copy it, or download the checksum file.'; }
  });
  // A direct relative download works without JS. This small HEAD request only
  // explains a missing file; it never uploads user data or downloads the EXE.
  if (location.protocol === 'http:' || location.protocol === 'https:') {
    fetch('ChurnStudio.exe', { method: 'HEAD', cache: 'no-store' }).then(response => {
      if (!response.ok) document.querySelectorAll('[data-availability]').forEach(el => {
        el.textContent = 'Download not yet available here. The site owner needs to place ChurnStudio.exe beside index.html.'; el.hidden = false;
      });
    }).catch(() => {});
  }
  const canvas = document.querySelector('#signal-canvas');
  const ctx = canvas.getContext('2d');
  const art = document.querySelector('.hero-art'), scene = document.querySelector('#scene');
  let width = 1, height = 1, time = 0, last = 0, frame = 0, onScreen = true;
  const pointer = { x: 0, y: 0, tx: 0, ty: 0 };
  const particles = Array.from({length: 96}, (_, i) => {
    const y = 1 - 2 * (i + .5) / 96, theta = i * Math.PI * (3 - Math.sqrt(5));
    const radius = Math.sqrt(1 - y * y);
    return { x: Math.cos(theta) * radius, y, z: Math.sin(theta) * radius };
  });
  function draw() {
    if (!ctx) return;
    ctx.clearRect(0, 0, width, height);
    const radius = Math.min(width, height) * .43, angle = time * .12 + pointer.x * .45, pitch = .32 + pointer.y * .22;
    const points = particles.map(p => {
      const x = p.x * Math.cos(angle) - p.z * Math.sin(angle), z = p.x * Math.sin(angle) + p.z * Math.cos(angle);
      const y = p.y * Math.cos(pitch) - z * Math.sin(pitch), depth = p.y * Math.sin(pitch) + z * Math.cos(pitch);
      const scale = 3.4 / (3.4 + depth);
      return { x: width / 2 + x * radius * scale, y: height / 2 + y * radius * scale, z: depth, alpha: .18 + (1 - depth) * .22 };
    });
    for (let i = 0; i < points.length; i++) {
      const a = points[i];
      for (let j = i + 1; j < points.length; j++) {
        const b = points[j], d = Math.hypot(a.x - b.x, a.y - b.y);
        if (d < radius * .26 && Math.abs(a.z - b.z) < .4) {
          ctx.strokeStyle = `rgba(56,137,218,${(1 - d / (radius * .26)) * .13})`;
          ctx.beginPath(); ctx.moveTo(a.x,a.y); ctx.lineTo(b.x,b.y); ctx.stroke();
        }
      }
      ctx.fillStyle = `rgba(42,134,221,${a.alpha})`; ctx.beginPath(); ctx.arc(a.x,a.y,a.z < 0 ? 1.5 : .9,0,Math.PI * 2); ctx.fill();
    }
  }
  function resize() {
    const rect = art.getBoundingClientRect(), dpr = Math.min(devicePixelRatio || 1, 1.5);
    width = rect.width; height = rect.height; canvas.width = Math.round(width * dpr); canvas.height = Math.round(height * dpr);
    if (ctx) ctx.setTransform(dpr,0,0,dpr,0,0);
    draw();
  }
  function animate(stamp) {
    frame = 0;
    if (paused || !onScreen || document.hidden || !ctx) return;
    if (stamp - last >= 33) {
      time += Math.min((stamp - last) / 1000, .05); last = stamp;
      pointer.x += (pointer.tx - pointer.x) * .16;
      pointer.y += (pointer.ty - pointer.y) * .16;
      scene.style.setProperty('--rx', `${6 - pointer.y * 14}deg`);
      scene.style.setProperty('--ry', `${-12 + pointer.x * 25}deg`);
      draw();
    }
    frame = requestAnimationFrame(animate);
  }
  function syncAnimation() { if (frame) cancelAnimationFrame(frame); frame = 0; last = performance.now(); draw(); if (!paused && onScreen && !document.hidden && ctx) frame = requestAnimationFrame(animate); }
  motion.addEventListener('click', () => { paused = !paused; try { localStorage.setItem('churn-motion', paused ? 'paused' : 'running'); } catch (_) {} updateMotion(); syncAnimation(); });
  reduced.addEventListener('change', event => { paused = event.matches; updateMotion(); syncAnimation(); });
  document.addEventListener('visibilitychange', syncAnimation);
  new IntersectionObserver(entries => { onScreen = entries[0].isIntersecting; syncAnimation(); }).observe(art);
  new ResizeObserver(resize).observe(art);
  const hero = document.querySelector('.hero');
  const orb = document.querySelector('.pointer-orb');
  const fine = matchMedia('(hover: hover) and (pointer: fine) and (min-width: 761px)');
  const tilted = [...document.querySelectorAll('[data-tilt]')];
  const clamp = value => Math.max(-1, Math.min(1, value));
  let cursorFrame = 0, cursorX = 0, cursorY = 0;
  const interactive = event => !paused && fine.matches && event.pointerType !== 'touch';
  const resetCard = card => {
    ['--tilt-x','--tilt-y','--spot-x','--spot-y','--glare'].forEach(name => card.style.removeProperty(name));
  };
  resetInteractions = () => {
    pointer.x = pointer.y = pointer.tx = pointer.ty = 0;
    scene.style.removeProperty('--rx'); scene.style.removeProperty('--ry');
    hero.classList.remove('has-pointer');
    ['--light-x','--light-y','--shine-x','--shine-y'].forEach(name => hero.style.removeProperty(name));
    orb.classList.remove('visible','over-control');
    if (cursorFrame) cancelAnimationFrame(cursorFrame);
    cursorFrame = 0; tilted.forEach(resetCard);
  };
  document.addEventListener('pointermove', event => {
    if (!interactive(event)) return;
    cursorX = event.clientX; cursorY = event.clientY;
    orb.classList.add('visible');
    orb.classList.toggle('over-control', !!event.target.closest('a,button,summary'));
    if (!cursorFrame) cursorFrame = requestAnimationFrame(() => {
      cursorFrame = 0;
      orb.style.transform = `translate3d(${cursorX}px,${cursorY}px,0) translate(-50%,-50%)`;
    });
  }, {passive:true});
  document.documentElement.addEventListener('pointerleave', () => orb.classList.remove('visible'));
  hero.addEventListener('pointermove', event => {
    if (!interactive(event)) return;
    const box = hero.getBoundingClientRect();
    pointer.tx = clamp((event.clientX - box.left) / box.width * 2 - 1);
    pointer.ty = clamp((event.clientY - box.top) / box.height * 2 - 1);
    const x = `${(pointer.tx + 1) * 50}%`, y = `${(pointer.ty + 1) * 50}%`;
    hero.style.setProperty('--light-x', x); hero.style.setProperty('--light-y', y);
    hero.style.setProperty('--shine-x', x); hero.style.setProperty('--shine-y', y);
    hero.classList.add('has-pointer');
  }, {passive:true});
  hero.addEventListener('pointerleave', () => {
    pointer.tx = pointer.ty = 0; hero.classList.remove('has-pointer');
  });
  tilted.forEach(card => {
    card.addEventListener('pointermove', event => {
      if (!interactive(event)) return;
      const box = card.getBoundingClientRect();
      const x = clamp((event.clientX - box.left) / box.width * 2 - 1);
      const y = clamp((event.clientY - box.top) / box.height * 2 - 1);
      card.style.setProperty('--tilt-x', `${-y * 7}deg`);
      card.style.setProperty('--tilt-y', `${x * 9}deg`);
      card.style.setProperty('--spot-x', `${(x + 1) * 50}%`);
      card.style.setProperty('--spot-y', `${(y + 1) * 50}%`);
      card.style.setProperty('--glare', '1');
    }, {passive:true});
    card.addEventListener('pointerleave', () => resetCard(card));
  });
  fine.addEventListener('change', () => { resetInteractions(); syncAnimation(); });
  document.addEventListener('visibilitychange', () => { if (document.hidden) resetInteractions(); });
  updateMotion();
  resize(); syncAnimation();
})();
