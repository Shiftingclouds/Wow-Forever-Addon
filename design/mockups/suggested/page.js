// The Suggested page in four situations, with example content.
(function () {
  'use strict';

  // ---- Stand-in item pictures. In the game each item brings its own icon. ----
  const slot = (inner, a, b) =>
    'data:image/svg+xml,' + encodeURIComponent(
      `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64"><defs><radialGradient id="g" cx=".5" cy=".4" r=".8"><stop offset="0" stop-color="${a}"/><stop offset="1" stop-color="${b}"/></radialGradient></defs><rect width="64" height="64" fill="url(#g)"/>${inner}</svg>`);
  const ITEM = {
    linen: slot('<path d="M12 25 34 15l18 9-21 12z" fill="#efe6cf"/><path d="M12 25v9l19 12V36z" fill="#c9b98f"/><path d="M31 36v10l21-13v-9z" fill="#ddcfa8"/><path d="M12 34v8l19 12v-8z" fill="#b3a176"/><path d="M31 46v8l21-13v-8z" fill="#cbbb90"/><path d="M20 27l21-10M25 30l21-10" stroke="#c9b98f" stroke-width="1.5"/>', '#4a4436', '#17140e'),
    bolt: slot('<rect x="13" y="20" width="38" height="25" rx="4" fill="#d9caa2"/><rect x="13" y="20" width="38" height="8" rx="4" fill="#f2e9d2"/><rect x="13" y="37" width="38" height="8" rx="4" fill="#ab9a6e"/><ellipse cx="51" cy="32.500" rx="5.500" ry="12.500" fill="#c7b687"/><ellipse cx="51" cy="32.500" rx="2.500" ry="6" fill="#6c5c38"/><path d="M25 20v25" stroke="#8d3a2c" stroke-width="4"/>', '#4a4436', '#17140e'),
    silk: slot('<rect x="13" y="20" width="38" height="25" rx="4" fill="#e9e4f4"/><rect x="13" y="20" width="38" height="8" rx="4" fill="#fff"/><rect x="13" y="37" width="38" height="8" rx="4" fill="#b4abcf"/><ellipse cx="51" cy="32.500" rx="5.500" ry="12.500" fill="#cfc7e6"/><ellipse cx="51" cy="32.500" rx="2.500" ry="6" fill="#6f6594"/><path d="M25 20v25" stroke="#7a63c4" stroke-width="4"/>', '#3d3654', '#14101f'),
    thread: slot('<rect x="20" y="12" width="24" height="7" rx="2" fill="#a8743c"/><rect x="20" y="45" width="24" height="7" rx="2" fill="#7c5026"/><rect x="23" y="19" width="18" height="26" fill="#d8d2c4"/><path d="M23 23h18M23 27h18M23 31h18M23 35h18M23 39h18" stroke="#a49c8a" stroke-width="1.500"/><path d="M41 40c10 2 6 12-4 14" fill="none" stroke="#d8d2c4" stroke-width="1.500"/>', '#3f4a3a', '#10150e'),
    cloak: slot('<path d="M25 12h14l4 8 9 32c-13 5-27 5-40 0l9-32z" fill="#b9a67a"/><path d="M32 14v41M22 20l-6 32M42 20l6 32" stroke="#8d7a50" stroke-width="2" fill="none"/><path d="M25 12h14l4 8c-7 4-15 4-22 0z" fill="#dccca2"/><circle cx="32" cy="21" r="3" fill="#e2b650"/>', '#38424e', '#0f141a'),
    meat: slot('<path d="M14 40c-4-12 10-25 24-22 12 2 15 15 7 22-9 9-26 12-31 0z" fill="#a63a34"/><path d="M19 37c0-9 9-15 18-13 7 2 7 9 2 13-7 5-18 7-20 0z" fill="#d4685a"/><path d="M24 34c4-6 9-7 14-6" stroke="#f0b7a2" stroke-width="2.500" fill="none"/><path d="m44 20 8-7" stroke="#efe6d6" stroke-width="5" stroke-linecap="round"/>', '#4e342c', '#170d0a'),
    ore: slot('<path d="m10 42 8-18 16-8 16 10 4 18-14 8H18z" fill="#6d6058"/><path d="m18 24 16-8 4 13-12 9z" fill="#8d7d72"/><path d="m26 38 12-9 12 3-4 14-14 3z" fill="#554a44"/><path d="m22 30 6-3 2 5-5 3zM37 34l7-1-1 6-6 2zM17 41l6-1 1 5-5 1z" fill="#e08a4c"/>', '#4a3f38', '#15110e'),
    leaf: slot('<path d="M32 54C30 40 31 28 34 14" stroke="#7fa08c" stroke-width="2.500" fill="none"/><path d="M33 28C22 28 15 22 13 13c11 0 19 5 20 15zM32 40c-9 1-16-3-20-11 10-2 18 2 20 11zM34 24c2-9 9-13 18-13-1 9-8 14-18 13zM32 37c3-9 10-13 20-12-2 9-10 14-20 12z" fill="#c9dcd4"/><path d="M33 28c-6-4-12-9-20-15M32 40c-6-5-12-8-20-11M34 24c5-5 10-9 18-13M32 37c6-5 12-9 20-12" stroke="#86a99b" stroke-width="1.200" fill="none"/>', '#2f4a44', '#0c1613'),
    dye: slot('<path d="M27 12h10v12l9 20c2 5-1 9-6 9H24c-5 0-8-4-6-9l9-20z" fill="#dfe8ee" opacity=".55"/><path d="M22 38h20l4 7c1 4-1 7-5 7H23c-4 0-6-3-5-7z" fill="#d1263a"/><rect x="25" y="9" width="14" height="6" rx="2" fill="#9a7142"/><path d="M27 41c3 2 7 2 10 0" stroke="#f47c88" stroke-width="2" fill="none"/>', '#43303a', '#140c10'),
    shirt: slot('<path d="m22 14-13 9 5 11 6-3v21h24V31l6 3 5-11-13-9c-5 5-15 5-20 0z" fill="#c42a2a"/><path d="M22 14c5 5 15 5 20 0l-4-1c-4 3-8 3-12 0z" fill="#f0e2c0"/><path d="M32 19v33M20 31v21M44 31v21" stroke="#8a1717" stroke-width="2"/><path d="M29 24l6 4M35 24l-6 4M29 33l6 4M35 33l-6 4" stroke="#f0e2c0" stroke-width="1.500"/>', '#4a2730', '#160a0d'),
  };

  const art = (n) => `art/${n}.png`;

  // ---- Content. Zone, dungeon and list entries match the current preview;
  // the next steps come from the addon's own levelling path. ----
  const NAV = [
    ['Explore', [['Suggested', 'home', true], ['Crafting', 'crafting'], ['Professions', 'professions'], ['Dungeons', 'dungeons'], ['Farms & gold', 'farms']]],
    ['Library', [['Favourites', 'favourites'], ['Recent', 'recent']]],
    ['', [['Settings', 'settings']]],
  ];
  const PROFS = [
    { name: 'Tailoring', art: 'tailoring', skill: 62, max: 150, step: 'Make 11 Bolt of Woolen Cloth' },
    { name: 'Enchanting', art: 'enchanting', skill: 54, max: 75, step: 'Make 21 Enchant Chest - Minor Absorption' },
  ];
  const FAVOURITES = [
    ['Linen Cloth', 'Item', ITEM.linen], ['Shadowfang Keep', 'Dungeon', art('dungeons')], ['Bolt of Linen Cloth', 'Recipe', ITEM.bolt],
    ['Tirisfal Glades', 'Zone', art('zone')], ['Tirisfal Farmer', 'Creature', art('npc')],
  ];
  const RECENT = [
    ['Ruins of Lordaeron', 'Dungeon', art('dungeons')], ['Bolt of Linen Cloth', 'Item', ITEM.bolt], ['Silverpine Forest', 'Zone', art('zone')],
    ['Enchanting', 'Profession', art('enchanting')], ['Coarse Thread', 'Item', ITEM.thread], ['Linen Cloak', 'Recipe', ITEM.cloak],
  ];

  const esc = (s) => s.replace(/&/g, '&amp;').replace(/</g, '&lt;');
  const link = (t) => `<button type="button" class="link">${esc(t)}</button>`;
  const ARROW = '<svg class="arrow" viewBox="0 0 16 16" width="16" height="16" aria-hidden="true"><path d="M2 8h11M9 4l4 4-4 4" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"/></svg>';
  const STAR = '<svg class="star" viewBox="0 0 24 24" width="16" height="16" aria-hidden="true"><path d="M12 0c1 7 5 11 12 12-7 1-11 5-12 12-1-7-5-11-12-12C7 11 11 7 12 0z" fill="currentColor"/></svg>';

  function heroZone(v) {
    return `<section class="hero" data-testid="${v}-zone-card">
      <img class="hero-art" src="${art('valley')}" width="1245" height="550" alt="">
      <div class="hero-t">
        <h4 class="hero-title">Tirisfal Glades</h4>
        <p class="hero-d">53 materials here, such as ${link('Stringy Wolf Meat')}, ${link('Copper Ore')} and ${link('Silverleaf')}.</p>
        <div class="hero-a"><button type="button" class="red">Nearby farms</button><button type="button" class="btn">Zone guide</button></div>
      </div></section>`;
  }
  // The real floor map: tiles, route and boss places come from the addon's data pack.
  const M = { w: 1002, h: 668, box: [52, 258, 704, 388] };
  const at = (x, y) => [x * M.w, y * M.h];
  function mapPicture() {
    const line = ROUTE.map((pts) => `<path d="M${pts.map((n, i) => (i % 2 ? (n * M.h) : (n * M.w)).toFixed(1)).join(' ')}"/>`).join('');
    const boss = (n, name, x, y, next, side) => { const [a, b] = at(x, y);
      return `<g class="boss${next ? ' is-next' : ''}" transform="translate(${a} ${b})">${next ? '<circle class="ping" r="13"/>' : ''}<circle class="dot" r="11"/><text class="no" y="4.600">${n}</text><text class="who" ${side ? `x="${side * 19}" y="6" text-anchor="${side > 0 ? 'start' : 'end'}"` : 'y="36" text-anchor="middle"'}>${next ? 'Next: ' : ''}${name}</text></g>`; };
    const [ux, uy] = at(0.6015, 0.4945);
    return `<svg class="map" viewBox="${M.box.join(' ')}" preserveAspectRatio="xMidYMid meet" role="img" aria-label="Map of The Courtyard with the route, the bosses and you">
      <g class="route-b">${line}</g><g class="route">${line}</g>
      ${boss(4, 'Commander Springvale', 0.2792, 0.6045, false, 1)}${boss(1, 'Rethilgore', 0.6641, 0.7219, true, 0)}
      <g class="you" transform="translate(${ux} ${uy})"><circle class="ping" r="9"/><circle class="dot" r="7"/><text class="who" x="-14" y="5" text-anchor="end">You</text></g></svg>`;
  }
  const CHEV = '<svg class="chev" viewBox="0 0 16 16" width="14" height="14" aria-hidden="true"><path d="m3 6 5 5 5-5" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/></svg>';
  function heroDungeon(v) {
    return `<section class="hero is-map" data-testid="${v}-dungeon-card">
      ${mapPicture()}
      <div class="hero-t">
        <div class="map-t"><h4 class="hero-title">Shadowfang Keep</h4><p class="floor">The Courtyard</p></div>
        <p class="hero-d">After Rethilgore, free the prisoner to open the way to the courtyard.</p>
        <div class="hero-a"><button type="button" class="red">Full guide</button><button type="button" class="btn">I'm lost</button></div>
      </div>
      <button type="button" class="handle" data-testid="${v}-map-size" data-toggle-map><span>${bigMap ? 'Show the sections below' : 'Bigger map'}</span>${CHEV}</button></section>`;
  }
  const star = (on) => `<svg class="st ${on ? 'have' : 'lack'}" viewBox="0 0 24 24" width="20" height="20" aria-hidden="true"><path d="M12 1.500c1 6.500 4 9.500 10.500 10.500-6.500 1-9.500 4-10.500 10.500-1-6.500-4-9.500-10.500-10.500C8 11 11 8 12 1.500z"/></svg>`;
  function heroPinned(v) {
    const small = (a) => `<img class="mini" src="${art(a)}" width="300" height="300" alt="">`;
    return `<section class="hero is-pinned" data-testid="${v}-pinned-card">
      <div class="pin-top">
        <img class="pic pin-pic" src="${ITEM.shirt}" width="64" height="64" alt="">
        <div class="pin-n"><h4 class="hero-title">Red Swashbuckler's Shirt</h4><p class="hero-d">Pinned: making 4</p></div>
        <div class="pin-p" data-testid="${v}-materials"><span>2 of 3 materials ready</span><span class="stars">${star(1)}${star(1)}${star(0)}</span></div>
      </div>
      <div class="pin-step" data-testid="${v}-next-material">
        <img class="pic" src="${ITEM.dye}" width="64" height="64" alt="">
        <div class="pin-w"><div class="pin-h"><button type="button" class="link pin-name">Red Dye</button><span class="tag" data-testid="${v}-short-tag">${star(0)}${star(0)}<span>Need 2 more</span></span></div>
          <p>${small('npc')}${link('Mallen Swain')}${small('zone')}${link('Hillsbrad Foothills')}${small('gold')}<span>1s total</span></p></div>
        <button type="button" class="red with-pic">${small('pin')}<span>Show on map</span></button>
      </div></section>`;
  }

  const rows = (v, key, list) => `<ul class="rows">${list.map(([n, k, img]) =>
    `<li><button type="button" class="row" data-testid="${v}-${key}-${n.toLowerCase().replace(/[^a-z]+/g, '-')}"><img class="pic" src="${img}" width="64" height="64" alt=""><span class="row-n">${esc(n)}</span><span class="row-k">${k}</span></button></li>`).join('')}</ul>`;
  const panel = (v, title, key, list, empty) => `<section class="list" data-testid="${v}-${key}">
      <header><h4>${title}</h4>${list.length ? '<button type="button" class="chip">View all</button>' : ''}</header>
      ${list.length ? rows(v, key, list) : `<div class="empty"><p>${empty[0]}</p><button type="button" class="btn">${empty[1]}</button></div>`}
    </section>`;

  let bigMap = true;
  function win(id, state) {
    const v = id.toLowerCase();
    const inDungeon = state === 'dungeon', pinned = state === 'pinned', empty = state === 'empty';
    return `<div class="fc v${v}" data-variant="${id}" data-state="${state}"${inDungeon ? ` data-map="${bigMap ? 'big' : 'small'}"` : ''}>
      <header class="bar-t"><img class="book" src="${art('book')}" width="312" height="302" alt=""><h3 class="brand">Forever Compendium</h3>
        <label class="search"><img src="${art('search')}" width="314" height="308" alt=""><input type="search" placeholder="Search items, recipes, places…" aria-label="Search the Compendium"></label>
        <button type="button" class="btn close">Close</button></header>
      <nav class="nav" aria-label="Sections ${id}">${NAV.map(([h, items]) => `<div class="nav-g">${h ? `<h4>${h}</h4>` : ''}${items.map(([n, a, on]) =>
        `<button type="button" class="nav-b" data-testid="${v}-nav-${a}"${on ? ' aria-current="page"' : ''}><img src="${art(a)}" width="300" height="300" alt=""><span>${esc(n)}</span>${on ? STAR : ''}</button>`).join('')}</div>`).join('')}
        <div class="notes"><p class="note">Right-click any name for its Wowhead page.</p></div></nav>
      <div class="main">
        <h3 class="page-t">Suggested</h3>
        ${pinned ? heroPinned(v) : inDungeon ? heroDungeon(v) : heroZone(v)}
        <div class="cards">${PROFS.map((p) => `<button type="button" class="prof" data-testid="${v}-card-${p.art}"><img src="${art(p.art)}" width="330" height="314" alt="">
          <span class="prof-t"><span class="prof-n">${p.name} <span class="num">${p.skill} of ${p.max}</span></span><span class="prof-s">${p.step.replace(" - ", "\u00a0- ")}</span><span class="bar"><i style="width:${(100 * p.skill / p.max).toFixed(1)}%"></i></span></span>${ARROW}</button>`).join('')}</div>
        ${pinned || inDungeon ? '' : `<p class="hint" data-testid="${v}-hint">${link('Choose a recipe')} and pin it to track its materials here.</p>`}
        <div class="cols">
          ${panel(v, 'Favourites', 'favourites', empty ? [] : FAVOURITES, ['Nothing saved yet. Use the Favourite button on any page to keep it here.', 'Browse recipes'])}
          ${panel(v, 'Recent', 'recent', empty ? [] : RECENT, ['Pages you open will be listed here.', 'Find a farm'])}
        </div>
      </div>
      <footer class="strip">${inDungeon ? '<span>Shadowfang Keep</span><span>Level 25</span>' : `<span>${link('Tirisfal Glades')} · Brill</span><span>Level 14</span>`}<span>${link('Tailoring')} 62</span><span>${link('Enchanting')} 54</span></footer>
    </div>`;
  }

  // ---- Switching between the situations ----
  let state = new URLSearchParams(location.search).get('state') || 'zone';
  const stage = document.getElementById('stage');
  function draw() {
    stage.innerHTML = win('F', state);
    finishF(state);
    document.querySelectorAll('[data-state-pick]').forEach((b) => b.setAttribute('aria-pressed', String(b.dataset.statePick === state)));
  }
  document.addEventListener('click', (e) => {
    const pick = e.target.closest('[data-state-pick]');
    if (pick) { state = pick.dataset.statePick; draw(); }
    if (e.target.closest('[data-toggle-map]')) {
      bigMap = !bigMap;
      stage.firstElementChild.dataset.map = bigMap ? 'big' : 'small';
      stage.querySelector('[data-toggle-map] span').textContent = bigMap ? 'Show the sections below' : 'Bigger map';
      setTimeout(measureTrim, 260);
    }
  });
  draw();
})();
