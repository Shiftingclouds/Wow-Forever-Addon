// The profession pop-ups in the situations they meet, with what the addon's own code says in each.
(function () {
  'use strict';
  const art = (n) => `../suggested/art/${n}.png`;
  const own = (n) => `art/${n}.png`;
  const esc = (s) => s.replace(/&/g, '&amp;').replace(/</g, '&lt;');
  const link = (t) => `<button type="button" class="link">${esc(t)}</button>`;
  const pic = (src, size) => `<img class="pic" src="${src}" width="${size}" height="${size}" alt="">`;
  const mini = (n) => `<img class="mini" src="${art(n)}" width="20" height="20" alt="">`;
  const star = (kind, size, colour) => `<svg class="st ${kind}" viewBox="0 0 24 24" width="${size}" height="${size}" aria-hidden="true"${colour ? ` style="fill:${colour};stroke:${colour}"` : ''}><path d="M12 1.5c1 6.5 4 9.5 10.5 10.500-6.500 1-9.500 4-10.500 10.500-1-6.500-4-9.500-10.500-10.500C8 11 11 8 12 1.500z"/></svg>`;
  const GAIN = { orange: ['#ff9a4d', 'a point every time'], yellow: ['#ffe27a', 'a point most times'], green: ['#7fe6a4', 'a point now and then'] };

  const STATES = {
    path: { label: 'Ready to craft', prof: 'Tailoring', art: 'tailoring', skill: 62, max: 150,
      now: { icon: ITEM.bolt, lead: 'Make 11', name: 'Bolt of Woolen Cloth', from: 62, to: 72, colour: 'orange', craft: 10, why: '10 at a time, so none are wasted.' },
      mats: [{ icon: ITEM.linen, name: 'Wool Cloth', have: 34, need: 33 }],
      after: { icon: ITEM.cloak, name: 'Woolen Cape', text: 'Make 29, skill 72 to 96' } },
    short: { label: 'Something missing', prof: 'Blacksmithing', art: 'blacksmithing', own: true, skill: 60, max: 150,
      now: { icon: ITEM.ore, lead: 'Make 7', name: 'Rough Grinding Stone', from: 60, to: 64, colour: 'yellow', craft: 4, why: 'You have enough for 6. 4 at a time, so none are wasted.' },
      mats: [{ icon: ITEM.ore, name: 'Rough Stone', have: 12, need: 14, how: ['From Copper Veins in', link('The Barrens')] }],
      after: { icon: ITEM.ore, name: 'Copper Chain Belt', text: 'Make 34, skill 64 to 90' } },
    pinned: { label: 'Pinned recipe', prof: 'Tailoring', art: 'tailoring', skill: 178, max: 225, modes: true,
      now: { icon: ITEM.shirt, lead: 'Make 4', name: "Red Swashbuckler's Shirt", next: 'Red Dye' },
      mats: [{ icon: ITEM.silk, name: 'Bolt of Silk Cloth', have: 12, need: 12 },
        { icon: ITEM.dye, name: 'Red Dye', have: 6, need: 8, how: ['Sold by', link('Abigail Shiel') + ',', link('Tirisfal Glades') + ',', '50c each'] },
        { icon: ITEM.thread, name: 'Silken Thread', have: 0, need: 4, how: ['Sold by', link('Christoph Jeffcoat') + ',', link('Hillsbrad Foothills') + ',', '5s each'] }],
      total: '21s still to buy' },
    rank: { label: 'Time to train', prof: 'Tailoring', art: 'tailoring', skill: 75, max: 75,
      now: { icon: art('professions'), painted: true, lead: 'Time to visit a trainer', name: 'Learn Journeyman', say: `Nearest: ${link('Bowen Brisboise')}, ${link('Tirisfal Glades')}`, button: 'Show on map' },
      after: { icon: ITEM.cloak, name: 'Woolen Cape', text: 'Make 26, skill 75 to 96' } },
    gather: { label: 'Gathering', prof: 'Mining', art: 'mining', own: true, skill: 60, max: 150,
      now: { icon: art('farms'), painted: true, lead: 'Nothing to make here', name: 'Go and gather', say: 'Ore you mine raises this skill, not crafting.', button: 'Where to gather' } },
    done: { label: 'Finished', prof: 'Alchemy', art: 'alchemy', own: true, skill: 300, max: 300,
      now: { icon: art('favourites'), painted: true, lead: 'Skill 300', name: 'Nothing left to level' } },
  };

  function now(n) {
    let say = '', act = '';
    if (n.colour) say = `<p class="gain">${star('have', 18, GAIN[n.colour][0])}<span>Skill ${n.from} to ${n.to}, ${n.colour}: ${GAIN[n.colour][1]}</span></p>`;
    if (n.say) say = `<p class="say">${n.say}</p>`;
    if (n.craft) act = `<button type="button" class="red">Craft ${n.craft}</button><p class="why">${n.why}</p>`;
    if (n.button) act = `<button type="button" class="red">${n.button}</button>`;
    if (n.next) act = `<div class="two"><button type="button" class="red">Find ${n.next}</button><button type="button" class="btn">View plan</button></div>`;
    return `<section class="hero now"><div class="now-t">${pic(n.icon, 50)}<div><span>${n.lead}</span><h4 class="now-n">${n.painted ? n.name : link(n.name)}</h4></div></div>${say}${act}</section>`;
  }
  function mat(m) {
    const lack = m.need - m.have;
    const right = lack > 0 ? `<span class="tag">${star('lack', 16)}<span>Need ${lack} more</span></span>` : `<span class="got">${star('have', 16)}${m.have} of ${m.need}</span>`;
    return `<div class="mat">${pic(m.icon, 36)}${link(m.name)}${right}<p class="how">${lack > 0 ? m.how.join(' ') : 'You have all of it'}</p></div>`;
  }
  function pop(key) {
    const s = STATES[key], ready = s.mats && s.mats.filter((m) => m.have >= m.need).length;
    return `<section class="fc vf pop" data-popup="${key}" aria-label="Profession helper">
      <header class="pop-h"><img class="pop-i" src="${s.own ? own(s.art) : art(s.art)}" width="48" height="48" alt="">
        <div><h3 class="pop-n">${link(s.prof)}</h3><p class="far"><span class="bar"><i style="width:${(100 * s.skill / s.max).toFixed(1)}%"></i></span>${s.skill} of ${s.max}</p></div>
        <button type="button" class="x" aria-label="Close"><svg viewBox="0 0 12 12" width="11" height="11" aria-hidden="true"><path d="m1.500 1.500 9 9m0-9-9 9" stroke="currentColor" stroke-width="1.700" stroke-linecap="round"/></svg></button></header>
      ${s.modes ? '<div class="modes"><button type="button" class="mode" aria-pressed="true">Pinned recipe</button><button type="button" class="mode" aria-pressed="false">Raise my skill</button></div>' : ''}
      ${now(s.now)}
      ${s.mats ? `<section class="list mats"><div class="mats-h"><h4>Materials</h4><span>${ready} of ${s.mats.length} ready</span></div>${s.mats.map(mat).join('')}${s.total ? `<p class="total">${mini('gold')}${s.total}</p>` : ''}</section>` : ''}
      ${s.after ? `<div class="after">${pic(s.after.icon, 30)}<div>Then ${link(s.after.name)}<small>${s.after.text}</small></div><button type="button" class="chip">Full path</button></div>` : ''}
    </section>`;
  }
  const others = `<div class="others">
    <div><p>Pointing at an item</p><section class="fc vf pop card"><div class="card-t">${pic(ITEM.leaf, 40)}<div><strong>Silverleaf</strong><br><span>6 in bags, 12 in the bank</span></div></div>
      <ul><li>${mini('farms')}Gathered in Tirisfal Glades</li><li>${mini('farms')}Gathered in Silverpine Forest</li><li>${mini('gold')}Auctionator: 1s 20c each</li></ul><p class="more">3 more places: click to see all</p></section></div>
    <div><p>Right-clicking a name</p><section class="fc vf pop addr"><h4>Web address</h4><input readonly aria-label="Web address" value="https://www.wowhead.com/forever/item=765/silverleaf">
      <div class="foot"><p>Press Ctrl+C, then paste it into your web browser.</p><button type="button" class="btn close">Close</button></div></section></div></div>`;

  // Rolling-rainbow icons and the running trim, as on the Suggested page.
  const greySvg = (uri) => 'data:image/svg+xml,' + encodeURIComponent(decodeURIComponent(uri.slice(uri.indexOf(',') + 1))
    .replace(/^(<svg[^>]*>)([\s\S]*)<\/svg>$/, '$1<filter id="k"><feColorMatrix values=".42 .75 .3 0 .1 .42 .75 .3 0 .1 .42 .75 .3 0 .1 0 0 0 1 0"/></filter><g filter="url(#k)">$2</g></svg>'));
  function dress(img) {
    const src = img.getAttribute('src'), item = src.startsWith('data:'), grey = item ? greySvg(src) : window.GREY[src.match(/([a-z]+)\.png$/)[1]];
    if (!grey) return;
    const box = document.createElement('span');
    box.className = 'ic' + (item ? ' item' : '') + (img.classList.contains('mini') ? ' mini' : '');
    box.style.setProperty('--g', `url("${grey}")`);
    img.replaceWith(box);
    box.innerHTML = '<i class="halo"><b></b></i><i class="wave"></i>';
    box.firstChild.after(img);
  }
  function trim(n) {
    const led = document.createElement('span'); led.className = 'led'; n.append(led);
    const w = n.offsetWidth, h = n.offsetHeight, round = 2 * (w + h), p = round / Math.max(1, Math.round(round / 450));
    led.style.cssText = `--w:${w}px;--h:${h}px;--p:${p}px;--t:${((n.classList.contains('hero') ? 2.4 : 1) * p / 330).toFixed(2)}s`;
  }
  const stage = document.getElementById('stage');
  let state = new URLSearchParams(location.search).get('state') || 'path';
  if (!STATES[state]) state = 'path';
  document.getElementById('pick').innerHTML = Object.entries(STATES).map(([k, s]) => `<button type="button" data-pick="${k}">${s.label}</button>`).join('');
  function draw() {
    stage.innerHTML = `<div class="game">The game's own profession window stands here, unchanged</div>${pop(state)}${others}`;
    stage.querySelectorAll('.pic, .mini, .pop-i').forEach(dress);
    stage.querySelectorAll('.hero, .red, .mode[aria-pressed="true"]').forEach(trim);
    document.querySelectorAll('[data-pick]').forEach((b) => b.setAttribute('aria-pressed', String(b.dataset.pick === state)));
  }
  document.addEventListener('click', (e) => { const b = e.target.closest('[data-pick]'); if (b) { state = b.dataset.pick; draw(); } });
  draw();
  document.fonts.ready.then(draw);
})();
