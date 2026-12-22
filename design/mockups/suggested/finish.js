// F's finishing touches: rolling-rainbow icons, the running trim, and the bottom strip.
(function () {
  'use strict';
  const greySvg = (uri) => 'data:image/svg+xml,' + encodeURIComponent(decodeURIComponent(uri.slice(uri.indexOf(',') + 1))
    .replace(/^(<svg[^>]*>)([\s\S]*)<\/svg>$/, '$1<filter id="k"><feColorMatrix values=".42 .75 .3 0 .1 .42 .75 .3 0 .1 .42 .75 .3 0 .1 0 0 0 1 0"/></filter><g filter="url(#k)">$2</g></svg>'));

  function dressIcon(img) {
    const item = img.src.startsWith('data:'), name = item ? null : img.src.match(/([a-z]+)\.png$/)[1];
    const grey = item ? greySvg(img.getAttribute('src')) : window.GREY[name];
    if (!grey) return;
    const box = document.createElement('span');
    box.className = 'ic' + (item ? ' item' : '') + (img.classList.contains('mini') ? ' mini' : '');
    box.style.setProperty('--g', `url("${grey}")`);
    img.replaceWith(box);
    box.innerHTML = '<i class="halo"><b></b></i><i class="wave"></i>';
    box.firstChild.after(img);
  }

  // One pattern fits each edge a whole number of times, so the trim never jumps.
  window.measureTrim = function () {
    document.querySelectorAll('.vf .led').forEach((led) => {
      const n = led.parentElement, w = n.offsetWidth, h = n.offsetHeight, round = 2 * (w + h), p = round / Math.max(1, Math.round(round / 450));
      const slow = n.classList.contains('hero') ? 2.4 : 1;
      led.style.cssText = `--w:${w}px;--h:${h}px;--p:${p}px;--t:${(slow * p / 330).toFixed(2)}s`;
    });
  };

  window.finishF = function (state) {
    const STAR = '<svg class="star" viewBox="0 0 24 24" width="16" height="16" aria-hidden="true"><path d="M12 0c1 7 5 11 12 12-7 1-11 5-12 12-1-7-5-11-12-12C7 11 11 7 12 0z" fill="currentColor"/></svg>';
    document.querySelectorAll('.vf .strip > span').forEach((n, i) => {
      const m = n.lastChild.nodeType === 3 && n.lastChild.data.match(/^(.*?)\s*(\d+)$/);   // numbers use the clearer letters
      if (m) { n.lastChild.data = m[1]; n.insertAdjacentHTML('beforeend', `<span class="n">${m[2]}</span>`); }
      const pic = [state === 'dungeon' ? 'dungeons' : 'zone', null, 'tailoring', 'enchanting'][i];
      n.insertAdjacentHTML('afterbegin', pic ? `<img src="art/${pic}.png" width="300" height="300" alt="">` : STAR);
    });
    document.querySelectorAll('.vf .strip img, .vf .book, .vf .nav-b > img, .vf .prof > img, .vf .pic, .vf .mini').forEach(dressIcon);
    document.querySelectorAll('.vf .hero, .vf .nav-b, .vf .prof, .vf .row, .vf .red').forEach((n) => {
      const led = document.createElement('span'); led.className = 'led'; n.append(led);
    });
    measureTrim();
  };
})();
