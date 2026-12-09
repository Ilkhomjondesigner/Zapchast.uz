const CITIES = ["Toshkent","Samarqand","Buxoro","Andijon","Farg'ona","Namangan","Qarshi","Nukus","Urganch","Jizzax","Termiz","Navoiy","Guliston"];
const app = document.getElementById('app');
const REDUCED = matchMedia('(prefers-reduced-motion: reduce)');
let token = localStorage.getItem('token') || '';
let user = JSON.parse(localStorage.getItem('user') || 'null');
let cats = [];
let config = { bot_username: '', login_enabled: false, site_name: 'ASVA' };
const site = () => config.site_name || 'ASVA';
let routeSeq = 0;
let loginTimer = 0;

// ---------- Telegram Mini App ----------
// Telegram ilovani `#tgWebAppData=...` bilan ochadi. Ma'lumotni darhol saqlab olamiz
// (router hash ishlatadi), Telegram skripti esa faqat Telegram ichida yuklanadi.
const _h = new URLSearchParams(location.hash.slice(1));
if (_h.get('tgWebAppData')) sessionStorage.setItem('tg_init', _h.get('tgWebAppData'));
// Bot havolalari: /?l=123 yoki t.me/bot/app?startapp=l123 -> shu e'lonni ochish
const _q = new URLSearchParams(location.search);
const _deep = _q.get('l') || ((_h.get('tgWebAppStartParam') || '').match(/^l(\d+)$/) || [])[1];
if (_deep && /^\d+$/.test(_deep)) { history.replaceState(null, '', location.pathname); location.hash = '#/listing/' + _deep; }
else if (/^seller\d+$/.test(_q.get('go') || '')) { history.replaceState(null, '', location.pathname); location.hash = '#/seller/' + _q.get('go').slice(6) + '?rate=1'; }
else if (_q.get('go') === 'my') { history.replaceState(null, '', location.pathname); location.hash = '#/my'; }
else if (_q.get('q')) { history.replaceState(null, '', location.pathname); location.hash = '#/?q=' + encodeURIComponent(_q.get('q')); }
const INIT_DATA = sessionStorage.getItem('tg_init') || '';
const IN_TG = !!INIT_DATA;
// Til: tanlangan > Telegram akkaunti tili > brauzer tili (ruscha bo'lsa rus, aks holda o'zbek)
const LANG = (() => {
  try { const s = localStorage.getItem('lang'); if (s === 'uz' || s === 'ru') return s; } catch {}
  let c = ''; try { c = JSON.parse(new URLSearchParams(INIT_DATA).get('user') || '{}').language_code || ''; } catch {}
  return /^ru/i.test(c || navigator.language || '') ? 'ru' : 'uz';
})();
document.documentElement.lang = LANG;
let tg = null;
function loadTelegram() {
  return new Promise(res => {
    if (!IN_TG) return res();
    const s = document.createElement('script');
    s.src = 'https://telegram.org/js/telegram-web-app.js';
    s.onload = () => { tg = window.Telegram && window.Telegram.WebApp; if (tg) { tg.ready(); tg.expand(); try { tg.setHeaderColor('#0f2a43'); } catch {} } res(); };
    s.onerror = () => res();
    document.head.append(s);
    setTimeout(res, 2500);   // skript kelmasa ham ilova ishlayveradi
  });
}
function openTg(url) {   // Telegram ichida chatni ilova ichida ochadi
  if (tg && tg.openTelegramLink) tg.openTelegramLink(url); else window.open(url, '_blank', 'noopener');
}

const som = n => (n < 0 ? '-' : '') + String(Math.abs(n)).replace(/\B(?=(\d{3})+(?!\d))/g, '\u00a0') + " so'm";
const stars = (avg, n) => n ? `<span class="rate" title="${avg} / 5"><span aria-hidden="true">★</span> <b>${avg}</b> <span class="muted">(${n} ta baho)</span></span>` : '<span class="muted">Hali baholanmagan</span>';
const miniRate = (avg, n) => n ? `<span class="mr" title="${avg} / 5, ${n} ta baho"><span aria-hidden="true">★</span> <b>${avg}</b> <span class="muted">(${n})</span></span>` : '';
const esc = s => { const d = document.createElement('div'); d.textContent = s ?? ''; return d.innerHTML; };
const num = n => n.toLocaleString('ru-RU');
const money = n => n > 0 ? num(n) + " so'm" : "Kelishiladi";
const img = f => '/uploads/' + encodeURIComponent(f);
const partNo = id => '№ ' + String(id).padStart(4, '0');
const salePct = l => l.old_price ? Math.round((1 - l.price / l.old_price) * 100) : 0;
const saleDays = s => Math.max(1, Math.ceil((new Date(s.replace(' ', 'T') + 'Z') - Date.now()) / 864e5));
const priceBlock = l => l.old_price
  ? `<span class="pricewrap"><span class="price">${num(l.price)}<small>so'm</small></span><s class="old"><span class="sr">Eski narx </span>${num(l.old_price)}</s></span>`
  : priceHtml(l.price);
const priceHtml = n => n > 0 ? `<span class="price">${num(n)}<small>so'm</small></span>` : `<span class="price ask">Kelishiladi</span>`;
const ago = s => {
  const d = new Date(s.replace(' ', 'T') + 'Z'), m = Math.floor((Date.now() - d) / 60000);
  if (m < 1) return 'hozir'; if (m < 60) return m + ' daqiqa oldin';
  if (m < 1440) return Math.floor(m / 60) + ' soat oldin';
  return d.toLocaleDateString(LANG === 'ru' ? 'ru-RU' : 'uz-UZ');
};

const ICONS = {
  heart: '<path d="M12 20.5s-7.5-4.6-9.2-9.4C1.7 7.700 4 4.500 7.200 4.500c1.900 0 3.700 1 4.800 2.700 1.100-1.700 2.900-2.700 4.800-2.700 3.200 0 5.500 3.200 4.400 6.600-1.700 4.800-9.200 9.400-9.200 9.400z"/>',
  flag: '<path d="M5 21V4M5 4h11l-2 4 2 4H5"/>',
  send: '<path d="M21 3 3 10.500l6.500 2.500L12 20l3-5.500L21 3zM9.500 13l5.500-5"/>',
  box: '<path d="M3.500 7.500 12 3l8.500 4.500v9L12 21l-8.500-4.500z"/><path d="M3.500 7.500 12 12l8.500-4.500M12 12v9"/>',
  plus: '<path d="M12 5v14M5 12h14"/>',
  back: '<path d="M15 5l-7 7 7 7"/>',
  wheel: '<circle cx="12" cy="12" r="8.500"/><circle cx="12" cy="12" r="1.800"/><path d="M12 3.500v6.700M12 13.800v6.700M3.500 12h6.700M13.800 12h6.700M6 6l4.700 4.700M13.300 13.300 18 18M18 6l-4.700 4.700M10.700 13.300 6 18"/>',
  gear: '<circle cx="12" cy="12" r="3.200"/><path d="M12 2.800v3M12 18.200v3M2.800 12h3M18.200 12h3M5.500 5.500l2.100 2.100M16.400 16.400l2.100 2.100M18.500 5.500l-2.100 2.100M7.600 16.400l-2.100 2.100"/>',
};
const REASONS = [['scam', 'Aldov yoki firibgarlik'], ['fake_price', "Narx haqiqiy emas (qiziqtirish uchun past narx)"], ['sold', 'Allaqachon sotilgan'],
  ['wrong', "Noto'g'ri toifa yoki ma'lumot"], ['prohibited', 'Taqiqlangan mahsulot'], ['other', 'Boshqa sabab']];
Object.assign(ICONS, {
  home: '<path d="M3.5 11 12 4l8.5 7M6 9.500V20h12V9.500M10 20v-5h4v5"/>',
  cart: '<path d="M3 4h2.500l2 11h10l2-8H7"/><circle cx="9" cy="19.500" r="1.400"/><circle cx="17" cy="19.500" r="1.400"/>',
  search: '<circle cx="11" cy="11" r="6.500"/><path d="M16 16l4.500 4.500"/>',
  drop: '<path d="M12 3s6 6.5 6 10.5a6 6 0 0 1-12 0C6 9.5 12 3 12 3z"/>',
  bolt: '<path d="M13 2 4 14h7l-1 8 9-12h-7z"/>',
  disc: '<circle cx="12" cy="12" r="9"/><circle cx="12" cy="12" r="3"/><circle cx="12" cy="5.8" r=".6"/><circle cx="12" cy="18.2" r=".6"/><circle cx="5.8" cy="12" r=".6"/><circle cx="18.2" cy="12" r=".6"/>',
  spring: '<path d="M8 3h8M8 21h8M7 7l10 2M7 11l10 2M7 15l10 2"/>',
  car: '<path d="m3 14 2-5a2 2 0 0 1 2-1.500h10a2 2 0 0 1 2 1.500l2 5v4h-3v-2H6v2H3z"/><path d="M7 14h.01M17 14h.01"/>',
  wrench: '<path d="M14.700 6.300a4 4 0 0 0-5.400 5.200L3 17.800 6.200 21l6.300-6.300a4 4 0 0 0 5.200-5.400l-2.600 2.600-2.400-.6-.6-2.400z"/>',
  seat: '<path d="M8 3c-1 0-2 1-2 2l1.500 9a2 2 0 0 0 2 1.700H17v3.300"/><path d="M12 19h-1.500"/>',
  bell: '<path d="M6 16v-5a6 6 0 0 1 12 0v5l2 2H4z"/><path d="M10 21h4"/>',
  user: '<circle cx="12" cy="8" r="4"/><path d="M4 21c1-4 4-6 8-6s7 2 8 6"/>',
  help: '<circle cx="12" cy="12" r="9"/><path d="M9.500 9.500a2.500 2.500 0 1 1 3.500 2.300c-.7.4-1 .9-1 1.700M12 17h.01"/>',
});
const ico = (n, fill = false) => `<svg class="icon${fill ? ' fill' : ''}" viewBox="0 0 24 24" aria-hidden="true">${ICONS[n]}</svg>`;

function toast(msg) {
  const t = document.getElementById('toast');
  t.textContent = msg; t.classList.add('on');
  clearTimeout(toast.id); toast.id = setTimeout(() => t.classList.remove('on'), 4500);
}

async function api(path, opts = {}) {
  const headers = { ...(opts.headers || {}) };
  if (token) headers.Authorization = 'Bearer ' + token;
  if (opts.json) { headers['Content-Type'] = 'application/json'; opts.body = JSON.stringify(opts.json); }
  const r = await fetch('/api' + path, { ...opts, headers });
  let data = null; try { data = await r.json(); } catch {}
  if (!r.ok) {
    if (r.status === 401 && token) logout(false);
    const detail = data && data.detail;
    const e = new Error(Array.isArray(detail) ? "Ma'lumotlarni to'g'ri to'ldiring" : (detail || 'Xatolik yuz berdi'));
    e.status = r.status; throw e;
  }
  return data;
}

function setAuth(d) { token = d.token; user = d.user; localStorage.setItem('token', token); localStorage.setItem('user', JSON.stringify(user)); renderNav(); loadFavCats().then(renderCatNav); loadIds(); }
function logout(go = true) { token = ''; user = null; favCats = new Set(); favIds = new Set(); cartIds = new Set(); localStorage.removeItem('token'); localStorage.removeItem('user'); renderNav(); if (go) location.hash = '#/'; }
function needLogin() { sessionStorage.setItem('next', location.hash || '#/'); location.hash = '#/login'; }

// ---------- Yo'nalishlar (Avtomobil / Skuter / Velosiped / Ehtiyot qismlar) ----------
const GSHORT = { avtozapchast: 'Avto', skuter: 'Skuter', velosiped: 'Velo', 'ehtiyot-qismlar': 'Asbob' };
let favCats = new Set();
const gpanel = document.getElementById('gpanel');
let openGroup = '';
async function loadFavCats() {
  if (!user) { favCats = new Set(); return; }
  try { favCats = new Set((await api('/me/categories')).slugs); } catch {}
}
function renderCatNav() {
  const cur = parseHash().params.get('category') || '';
  document.getElementById('groups').innerHTML = cats.map(g => {
    const on = cur === g.slug || g.children.some(c => c.slug === cur);
    return `<button type="button" class="grp" data-g="${esc(g.slug)}" aria-expanded="${openGroup === g.slug}" aria-controls="gpanel"${on ? ' data-here="true"' : ''} aria-label="${esc(g.name)}">${esc(GSHORT[g.slug] || g.name)}</button>`;
  }).join('');
  document.querySelectorAll('.grp').forEach(b => b.onclick = () => { openGroup = openGroup === b.dataset.g ? '' : b.dataset.g; renderCatNav(); });
  const g = cats.find(x => x.slug === openGroup);
  gpanel.hidden = !g;
  if (!g) { gpanel.innerHTML = ''; return; }
  const row = (c, label) => `<li><a href="#/?category=${esc(c.slug)}">${ico(CAT_ICON[c.slug] || 'gear')} ${esc(label)}</a>
    <button type="button" class="favcat" data-fc="${esc(c.slug)}" aria-pressed="${favCats.has(c.slug)}" aria-label="${esc(c.name)}: sevimli kategoriya"><span aria-hidden="true">${favCats.has(c.slug) ? '★' : '☆'}</span></button></li>`;
  gpanel.innerHTML = `<ul>${row(g, 'Hammasi · ' + g.name)}${g.children.map(c => row(c, c.name)).join('')}</ul>`;
  gpanel.querySelectorAll('a').forEach(a => a.addEventListener('click', () => { openGroup = ''; renderCatNav(); }));
  gpanel.querySelectorAll('.favcat').forEach(b => b.onclick = async () => {
    if (!user) { needLogin(); return; }
    const slug = b.dataset.fc, on = favCats.has(slug);
    try {
      favCats = new Set((await api('/me/categories/' + encodeURIComponent(slug), { method: on ? 'DELETE' : 'PUT' })).slugs);
      toast(on ? "Sevimli kategoriyadan olib tashlandi" : "Sevimli kategoriyaga qo'shildi");
      renderCatNav(); gpanel.querySelector(`[data-fc="${slug}"]`)?.focus();
    } catch (x) { toast(x.message); }
  });
}
document.addEventListener('keydown', e => { if (e.key === 'Escape' && openGroup) { const g = openGroup; openGroup = ''; renderCatNav(); document.querySelector(`[data-g="${g}"]`)?.focus(); } });
document.addEventListener('click', e => { if (openGroup && !e.composedPath().some(n => n.id === 'groups' || n.id === 'gpanel')) { openGroup = ''; renderCatNav(); } });

// ---------- Kuzatish (obuna) ----------
const followBtn = (sid, following) => `<button type="button" class="follow${following ? ' on' : ''}" data-follow="${sid}" aria-pressed="${!!following}">${following ? 'Kuzatilmoqda' : '+ Kuzatish'}</button>`;
document.addEventListener('click', async e => {
  const b = e.target.closest('[data-follow]'); if (!b) return;
  e.preventDefault(); e.stopPropagation();
  if (!user) { needLogin(); return; }
  const sid = b.dataset.follow, on = b.getAttribute('aria-pressed') === 'true';
  try {
    const r = await api(`/sellers/${sid}/follow`, { method: on ? 'DELETE' : 'PUT' });
    document.querySelectorAll(`[data-follow="${sid}"]`).forEach(x => { x.setAttribute('aria-pressed', r.following); x.classList.toggle('on', r.following); x.textContent = r.following ? 'Kuzatilmoqda' : '+ Kuzatish'; });
    document.querySelectorAll(`[data-fcount="${sid}"]`).forEach(x => x.textContent = r.followers);
    toast(r.following ? "Kuzatyapsiz: yangi e'lonlari haqida Telegramda xabar olasiz" : 'Kuzatish bekor qilindi');
  } catch (x) { toast(x.message); }
});

// ---------- Brauzerdagi signallar (kirmaganlar uchun ham) ----------
const lsGet = k => { try { return JSON.parse(localStorage.getItem(k) || '[]'); } catch { return []; } };
const lsPush = (k, v, n) => { try { localStorage.setItem(k, JSON.stringify([v, ...lsGet(k).filter(x => x !== v)].slice(0, n))); } catch {} };

const TABS = [['/', 'home', 'Bosh'], ['/favorites', 'heart', 'Sevimli'], ['/search', 'search', 'Qidiruv'], ['/cart', 'cart', 'Korzina'], ['/my', 'user', 'Profil']];
function renderNav() {
  const p = parseHash().path || '/';
  const cur = h => h === '/' ? (p === '/' || p === '/feed') : p === h;
  document.getElementById('tabbar').innerHTML = TABS.map(([h, i, l]) =>
    `<a href="#${h}"${cur(h) ? ' aria-current="page"' : ''}>${ico(i)}<span>${l}</span>${h === '/cart' && cartIds.size ? `<span class="badge" aria-hidden="true">${cartIds.size}</span><span class="sr">${cartIds.size} ta</span>` : ''}</a>`).join('');
}

// ---------- Sevimli va korzina (barcha kartalarda bir xil tugmalar) ----------
let favIds = new Set(), cartIds = new Set();
async function loadIds() {
  if (!user) { favIds = new Set(); cartIds = new Set(); renderNav(); return; }
  try { const d = await api('/me/ids'); favIds = new Set(d.favorites); cartIds = new Set(d.cart); } catch {}
  renderNav();
}
const heartBtn = (id, cls = 'heart') => `<button type="button" class="${cls}${favIds.has(id) ? ' on' : ''}" data-fav="${id}" aria-pressed="${favIds.has(id)}" aria-label="Sevimli">${ico('heart', favIds.has(id))}</button>`;
const cartBtn = id => `<button type="button" class="cartb${cartIds.has(id) ? ' on' : ''}" data-cart="${id}" aria-pressed="${cartIds.has(id)}" aria-label="Korzina">${ico('cart', cartIds.has(id))}</button>`;
const favWide = on => on ? `${ico('heart', true)} Sevimlilardan olib tashlash` : `${ico('heart')} Sevimlilarga qo'shish`;
const cartWide = on => on ? `${ico('cart', true)} Korzinadan olib tashlash` : `${ico('cart')} Korzinaga qo'shish`;
function syncBtns() {
  document.querySelectorAll('[data-fav]').forEach(b => { const on = favIds.has(+b.dataset.fav); b.classList.toggle('on', on); b.setAttribute('aria-pressed', on); b.innerHTML = b.dataset.wide ? favWide(on) : ico('heart', on); });
  document.querySelectorAll('[data-cart]').forEach(b => { const on = cartIds.has(+b.dataset.cart); b.classList.toggle('on', on); b.setAttribute('aria-pressed', on); b.innerHTML = b.dataset.wide ? cartWide(on) : ico('cart', on); });
  renderNav();
}
async function toggleSet(kind, id) {
  if (!user) { needLogin(); return; }
  const set = kind === 'fav' ? favIds : cartIds, on = set.has(id), path = kind === 'fav' ? '/favorites/' + id : '/me/cart/' + id;
  try {
    await api(path, { method: on ? 'DELETE' : 'PUT' });
    on ? set.delete(id) : set.add(id); syncBtns();
    toast(kind === 'fav' ? (on ? 'Sevimlilardan olib tashlandi' : "Sevimlilarga qo'shildi") : (on ? 'Korzinadan olib tashlandi' : "Korzinaga qo'shildi"));
    const p = parseHash().path;
    if (on && ((kind === 'cart' && p === '/cart') || (kind === 'fav' && p === '/favorites'))) route();
  } catch (x) { toast(x.message); }
}
document.addEventListener('click', async e => {
  const f = e.target.closest('[data-fav]'), c = e.target.closest('[data-cart]'), b = e.target.closest('[data-buy]');
  if (f) { e.preventDefault(); await toggleSet('fav', +f.dataset.fav); }
  else if (c) { e.preventDefault(); await toggleSet('cart', +c.dataset.cart); }
  else if (b) {
    e.preventDefault();
    if (!user) { needLogin(); return; }
    try {
      const r = await api(`/listings/${b.dataset.buy}/contact`, { method: 'POST' });   // sotuvchiga botdan xabar ketadi
      openTg('https://t.me/' + r.username);
      if (r.new) toast('Sotuvchiga xabar yuborildi. Telegramda yozishingiz mumkin');
    } catch (x) { toast(x.message); }
  }
});

// Narx belgisi: faqat yetarli solishtirma bo'lsa (stats.count >= 3)
function deal(l, stats) {
  if (!stats || stats.count < 3 || l.price <= 0) return '';
  if (l.price === stats.min) return '<span class="deal">Eng arzon</span>';
  const pct = Math.round((1 - l.price / stats.median) * 100);
  return pct >= 10 ? `<span class="deal">O'rtachadan −${pct}%</span>` : '';
}

const CAT_ICON = { velosipedlar: 'wheel', 'velo-qismlar': 'wrench', 'velo-aksessuar': 'bell', dvigatel: 'gear', tormoz: 'disc', osma: 'spring',
  kuzov: 'car', elektr: 'bolt', shina: 'wheel', moy: 'drop', salon: 'seat' };

const sellerChip = l => `<a class="sn" href="#/seller/${l.user_id}"><span class="ava" aria-hidden="true">${esc((l.seller_name || '?').charAt(0).toUpperCase())}</span><span class="nm">${esc(l.seller_name || '')}</span></a>`;
function card(l, stats) {   // katta karta: rasmlar (surib ko'riladi), TOP, sevimli, narx, sotuvchi, korzina
  const own = user && user.id === l.user_id;
  const imgs = l.images && l.images.length ? l.images : (l.cover ? [l.cover] : []);
  const dl = deal(l, stats);
  return `<article class="bc${l.is_top ? ' is-top' : ''}">
    <div class="media">${imgs.length ? `<div class="strip">${imgs.map(f => `<a href="#/listing/${l.id}" tabindex="-1" aria-hidden="true"><img loading="lazy" src="${img(f)}" alt="" draggable="false"></a>`).join('')}</div>` : `<div class="noimg" aria-hidden="true">${ico('box')}</div>`}
      ${l.is_top ? '<span class="tag top">TOP</span>' : ''}${imgs.length > 1 ? `<span class="dots" aria-hidden="true">${imgs.map((_, i) => `<i${i ? '' : ' class="on"'}></i>`).join('')}</span>` : ''}
      ${heartBtn(l.id)}</div>
    <a class="body" href="#/listing/${l.id}"><span class="t">${esc(l.title)}</span>
      ${priceBlock(l)}${l.old_price ? ` <span class="off">−${salePct(l)}%</span>` : ''}${dl}
      <span class="meta">${esc(l.city)} · ${ago(l.refreshed_at || l.created_at)}</span></a>
    <div class="foot">${sellerChip(l)}${own ? '' : cartBtn(l.id)}</div></article>`;
}
function miniCard(l) {   // aksiya: kichik karta
  const own = user && user.id === l.user_id;
  return `<article class="mini"><a class="mlink" href="#/listing/${l.id}"><div class="thumb">${l.cover ? `<img loading="lazy" src="${img(l.cover)}" alt="">` : ico('box')}<span class="off">−${salePct(l)}%</span></div>
    <span class="t">${esc(l.title)}</span></a>${priceBlock(l)}${heartBtn(l.id)}
    ${own ? '' : `<button type="button" class="buy" data-buy="${l.id}">${ico('cart')} Sotib olish</button>`}</article>`;
}
// kartadagi rasmlar surilganda nuqtalar yangilanadi
document.addEventListener('scroll', e => {
  const s = e.target; if (!s.classList || !s.classList.contains('strip')) return;
  const dots = s.parentElement.querySelectorAll('.dots i'); if (!dots.length) return;
  const i = Math.round(s.scrollLeft / s.clientWidth); dots.forEach((d, k) => d.classList.toggle('on', k === i));
}, true);

const skeletons = n => `<div class="grid" aria-hidden="true">${'<div class="skel"><i class="a"></i><i class="b"></i><i class="c"></i></div>'.repeat(n)}</div>`;

function parseHash() {
  const h = location.hash.slice(1);
  if (!h.startsWith('/')) return { path: '/', params: new URLSearchParams() };   // #tgWebAppData=... va bo'sh hash
  const [path, qs] = h.split('?');
  return { path, params: new URLSearchParams(qs || '') };
}

const chip = (label, slug, on) => `<button type="button" class="chip" data-cat="${esc(slug)}" aria-pressed="${on}">${esc(label)}</button>`;

// ---------- Bosh sahifa: aksiya + e'lonlar ----------
const searchForm = (q = '') => `<form class="search" role="search" id="sf">${ico('search')}<input id="q" type="search" enterkeyhint="search" aria-label="Qidiruv" placeholder="Qidirish" value="${esc(q)}" autocomplete="off"><button>Qidirish</button></form>`;
function bindSearch() {
  document.getElementById('sf').onsubmit = e => {
    e.preventDefault();
    const q = document.getElementById('q').value.trim();
    if (q) lsPush('zv_q', q.toLowerCase(), 10);
    location.hash = q ? '#/?q=' + encodeURIComponent(q) : '#/search';
  };
}

async function homeMain(seq) {
  document.title = `${site()}: avtomobil, skuter, velosiped, asbob-uskunalar`;
  app.innerHTML = `<h1 class="sr-only" tabindex="-1" id="h">E'lonlar</h1><div id="saleSec"></div>
    <div class="sec"><h2>E'lonlar</h2><a class="more" href="#/feed">Sizga mos lenta</a></div>
    <div id="list" aria-busy="true">${skeletons(4)}</div>`;
  const [sales, data] = await Promise.all([api('/sales'), api('/listings?sort=new&page=1')]);
  if (seq !== routeSeq) return;
  if (sales.items.length) {
    const left = saleDays(sales.items[0].sale_until);
    document.getElementById('saleSec').innerHTML = `<section aria-labelledby="saleH"><div class="sec"><h2 id="saleH">Skidka / Aksiya</h2><span class="cd">${left} kun qoldi</span></div>
      <div class="hscroll" tabindex="0" role="region" aria-label="Aksiyadagi e'lonlar">${sales.items.map(miniCard).join('')}</div></section>`;
  }
  const list = document.getElementById('list');
  let page = 1;
  const paint = d => {
    list.removeAttribute('aria-busy');
    if (!d.items.length && page === 1) { list.innerHTML = `<div class="empty">Hali e'lon yo'q.<br><a href="#/new">Birinchi e'lonni siz bering</a>.</div>`; return; }
    list.querySelector('.grid')?.insertAdjacentHTML('beforeend', d.items.map(l => card(l, d.stats)).join(''));
    list.querySelector('.more-btn')?.remove();
    if (d.page < d.pages) list.insertAdjacentHTML('beforeend', `<button class="ghost more-btn" style="width:100%;margin-top:14px" type="button">Yana ko'rsatish</button>`);
    const mb = list.querySelector('.more-btn');
    if (mb) mb.onclick = async () => { mb.disabled = true; try { page++; paint(await api('/listings?sort=new&page=' + page)); } catch (x) { page--; mb.disabled = false; toast(x.message); } };
  };
  list.innerHTML = '<div class="grid"></div>'; paint(data);
}

async function home(params, seq) {
  const hasFocus = params.get('q') || params.get('category');
  const f = { q: params.get('q') || '', category: params.get('category') || '', condition: params.get('condition') || '',
    city: params.get('city') || '', min_price: params.get('min_price') || '', max_price: params.get('max_price') || '',
    // Sayt g'oyasi: arzonini topish. Qidiruv yoki toifa bo'yicha avval arzonlari chiqadi.
    sort: params.get('sort') || (hasFocus ? 'price_asc' : 'new'), page: params.get('page') || '1' };
  document.title = `${f.q ? f.q + ' | ' : ''}${site()}`;
  const go = patch => { const p = new URLSearchParams(Object.entries({ ...f, page: 1, ...patch }).filter(([, v]) => v)); location.hash = '#/?' + p; };
  const parent = cats.find(t => t.slug === f.category || t.children.some(c => c.slug === f.category));
  const active = cats.flatMap(t => [t, ...t.children]).find(c => c.slug === f.category);

  app.innerHTML = `
    <h1 class="sr-only" tabindex="-1" id="h">E'lonlar</h1>${searchForm(f.q)}
    <div class="chips" role="group" aria-label="Kategoriyalar">${chip('Hammasi', '', !f.category)}${cats.map(t => chip(t.name, t.slug, f.category === t.slug)).join('')}</div>
    ${parent ? `<div class="chips" style="margin-top:-6px" role="group" aria-label="${esc(parent.name)} bo'limlari">${parent.children.map(c => chip(c.name, c.slug, f.category === c.slug)).join('')}</div>` : ''}
    <div class="layout">
      <details class="panel filter" id="filter" style="height:fit-content">
        <summary><h2>Filtr</h2></summary>
        <label class="field"><span>Holati</span><select id="fCond"><option value="">Barchasi</option><option value="new">Yangi</option><option value="used">Ishlatilgan</option></select></label>
        <label class="field"><span>Shahar</span><select id="fCity"><option value="">Barcha shaharlar</option>${CITIES.map(c => `<option value="${esc(c)}">${esc(c)}</option>`).join('')}</select></label>
        <div class="field"><span id="pl">Narx (so'm)</span><div class="row2" role="group" aria-labelledby="pl">
          <input id="fMin" type="number" inputmode="numeric" min="0" placeholder="dan" aria-label="Narx, dan"><input id="fMax" type="number" inputmode="numeric" min="0" placeholder="gacha" aria-label="Narx, gacha"></div></div>
        <label class="field"><span>Saralash</span><select id="fSort"><option value="price_asc">Avval arzon</option><option value="new">Yangilari</option><option value="price_desc">Avval qimmat</option></select></label>
        <button style="width:100%;margin-top:16px" id="fApply">Qo'llash</button>
      </details>
      <section aria-busy="true" id="results"><p class="muted" role="status">Yuklanmoqda</p>${skeletons(6)}</section>
    </div>`;
  bindSearch();
  document.getElementById('fCond').value = f.condition;
  document.getElementById('fCity').value = f.city;
  document.getElementById('fMin').value = f.min_price;
  document.getElementById('fMax').value = f.max_price;
  document.getElementById('fSort').value = f.sort;
  app.querySelectorAll('.chip').forEach(b => b.onclick = () => go({ category: b.dataset.cat, sort: '' }));
  document.getElementById('fApply').onclick = () => go({ condition: fCond.value, city: fCity.value, min_price: fMin.value, max_price: fMax.value, sort: fSort.value });

  const data = await api('/listings?' + new URLSearchParams(Object.entries(f).filter(([, v]) => v)));
  if (seq !== routeSeq) return;
  const st = data.stats;
  const statsBar = st && st.count >= 2 ? `<div class="statsbar" role="group" aria-label="Narxlar">
      <span><span class="k">Eng arzon</span><b>${num(st.min)}</b></span><span><span class="k">O'rtacha</span><b>${num(st.median)}</b></span><span><span class="k">Eng qimmat</span><b>${num(st.max)}</b></span>
      <span class="unit">so'm · ${st.count} ta e'lon</span></div>` : '';
  const pager = data.pages > 1 ? `<nav class="pager" aria-label="Sahifalar">${Array.from({ length: data.pages }, (_, i) =>
    `<button class="${i + 1 == f.page ? '' : 'ghost'}" data-p="${i + 1}" aria-label="${i + 1}-sahifa"${i + 1 == f.page ? ' aria-current="page"' : ''}>${i + 1}</button>`).join('')}</nav>` : '';
  const res = document.getElementById('results');
  res.removeAttribute('aria-busy');
  res.innerHTML = `<p class="muted" role="status">${active ? esc(active.name) + ' · ' : ''}${data.total} ta e'lon${f.q ? ` «${esc(f.q)}» bo'yicha` : ''}</p>${statsBar}
    ${data.top && data.top.length ? `<section class="topstrip" aria-label="TOP e'lonlar"><h2>TOP e'lonlar</h2><div class="grid">${data.top.map(l => card(l, st)).join('')}</div></section>` : ''}
    ${data.items.length ? `<div class="grid">${data.items.map(l => card(l, st)).join('')}</div>`
      : `<div class="empty">Hech narsa topilmadi.<br>Filtrni o'zgartiring yoki <a href="#/new">birinchi e'lonni siz bering</a>.</div>`}${pager}`;
  res.querySelectorAll('[data-p]').forEach(b => b.onclick = () => go({ page: b.dataset.p }));
}

// ---------- Lenta: pastdan tepaga surib ko'riladi (Instagram kabi) ----------
const FEED_TABS = [['foryou', 'Sizga'], ['following', 'Obunalar'], ['favcats', 'Sevimli'], ['recent', "Ko'rilgan"]];
const FEED_EMPTY = {
  no_follows: "Hali hech kimni kuzatmayapsiz. E'londa sotuvchi yonidagi «+ Kuzatish» tugmasini bosing, uning yangi e'lonlari shu yerda chiqadi.",
  no_favcats: "Sevimli kategoriya yo'q. Yuqoridagi yo'nalishni oching va bo'lim yonidagi ☆ ni bosing.",
  recent: "Hali e'lon ko'rmagansiz.", foryou: "Hozircha e'lon yo'q. Birinchi e'lonni siz bering." };
let feedSeed = sessionStorage.getItem('zv_seed') || (sessionStorage.setItem('zv_seed', String(Math.floor(Math.random() * 1e6))), sessionStorage.getItem('zv_seed'));

function slide(l) {
  const imgs = l.images && l.images.length ? l.images : [];
  const s = l.seller || {};
  return `<article class="slide" aria-label="${esc(l.title)}">
    <div class="media">${imgs.length ? `<div class="strip" tabindex="0" role="group" aria-label="Rasmlar">${imgs.map((f, i) => `<img src="${img(f)}" alt="${i ? '' : esc(l.title)}" loading="${i ? 'lazy' : 'eager'}" draggable="false">`).join('')}</div>${imgs.length > 1 ? `<span class="cnt" aria-hidden="true">${imgs.length} ta rasm</span>` : ''}` : `<div class="noimg" aria-hidden="true">${ico('box')}</div>`}
      ${heartBtn(l.id, 'fav')}</div>
    <div class="info">
      ${l.reason ? `<span class="why">${esc(l.reason)}</span>` : ''}
      <a class="ttl" href="#/listing/${l.id}">${esc(l.title)}</a>
      <div class="pr">${priceBlock(l)}${l.old_price ? `<span class="off">−${salePct(l)}%</span>` : ''}${l.is_top ? '<span class="tag top">TOP</span>' : ''}<span class="tag${l.condition === 'new' ? ' new' : ''}">${l.condition === 'new' ? 'Yangi' : 'Ishlatilgan'}</span></div>
      <span class="meta">${esc(l.city)} · ${ago(l.refreshed_at || l.created_at)}</span>
      <div class="sel"><a href="#/seller/${s.id}" class="sn"><span class="ava" aria-hidden="true">${esc((s.name || '?').charAt(0).toUpperCase())}</span>${esc(s.name || '')}${miniRate(s.rating_avg, s.rating_count) ? ' ' + miniRate(s.rating_avg, s.rating_count) : ''}</a>${user && user.id === s.id ? '' : followBtn(s.id, s.following)}</div>
      <a class="btn open" href="#/listing/${l.id}">Batafsil</a></div></article>`;
}

async function feedPage(seq) {
  document.title = `${site()}: avtomobil, skuter, velosiped ehtiyot qismlari`;
  let tab = parseHash().params.get('tab') || sessionStorage.getItem('zv_tab') || 'foryou';
  if (!FEED_TABS.some(x => x[0] === tab)) tab = 'foryou';
  app.innerHTML = `<h1 class="sr-only" id="h" tabindex="-1">E'lonlar lentasi</h1>
    <div class="ftabs" role="tablist" aria-label="Lenta">${FEED_TABS.map(([k, n]) => `<button type="button" role="tab" data-tab="${k}" aria-selected="${k === tab}" tabindex="${k === tab ? 0 : -1}">${n}</button>`).join('')}</div>
    <div class="feed" id="feed" tabindex="0" role="region" aria-label="E'lonlar. Pastdan tepaga suring"></div>`;
  const feed = document.getElementById('feed');
  const fit = () => { feed.style.height = Math.max(380, innerHeight - feed.getBoundingClientRect().top - document.getElementById('tabbar').offsetHeight - 10) + 'px'; };
  fit(); addEventListener('resize', fit, { once: true });
  let page = 1, more = true, loading = false, run = 0, shown = new Set();
  const load = async reset => {
    if (loading && !reset) return;
    if (reset) { page = 1; more = true; shown = new Set(); feed.innerHTML = ''; feed.scrollTop = 0; run++; }
    if (!more) return;
    loading = true; const my = run;
    const p = new URLSearchParams({ tab, page, seed: feedSeed });
    const seen = lsGet('zv_seen'), qs = lsGet('zv_q');
    if (seen.length) p.set('seen', seen.join(',')); if (qs.length) p.set('qs', qs.join('|'));
    try {
      const d = await api('/feed?' + p);
      if (seq !== routeSeq || my !== run) return;
      feed.querySelector('.loading')?.remove();
      if (d.login_required) {
        feed.innerHTML = `<div class="fempty"><p>Bu bo'limni ko'rish uchun Telegram orqali kiring.</p><a class="btn" href="#/login" id="fl">${ico('send')} Kirish</a></div>`;
        document.getElementById('fl').onclick = e => { e.preventDefault(); needLogin(); }; more = false; return;
      }
      const items = d.items.filter(i => !shown.has(i.id)); items.forEach(i => shown.add(i.id));
      feed.insertAdjacentHTML('beforeend', items.map(slide).join(''));
      more = d.has_more; page++;
      if (!shown.size) feed.innerHTML = `<div class="fempty"><p>${esc(FEED_EMPTY[d.empty] || FEED_EMPTY[tab] || FEED_EMPTY.foryou)}</p></div>`;
      else if (!more) feed.insertAdjacentHTML('beforeend', `<div class="slide end"><p>Hozircha hammasi shu.</p><a class="btn" href="#/new">E'lon berish</a></div>`);
      else { feed.insertAdjacentHTML('beforeend', '<div class="loading" aria-hidden="true"></div>'); io.observe(feed.querySelector('.loading')); }
    } catch (x) { if (seq === routeSeq) feed.innerHTML = `<div class="fempty" role="alert"><p>${esc(x.message)}</p></div>`; }
    finally { if (my === run) loading = false; }
  };
  const io = new IntersectionObserver(es => { if (es.some(e => e.isIntersecting)) load(false); }, { root: feed, rootMargin: '0px 0px 120% 0px' });
  app.querySelectorAll('[data-tab]').forEach(b => b.onclick = () => {
    tab = b.dataset.tab; sessionStorage.setItem('zv_tab', tab);
    app.querySelectorAll('[data-tab]').forEach(x => { x.setAttribute('aria-selected', x === b); x.tabIndex = x === b ? 0 : -1; });
    load(true);
  });
  app.querySelector('.ftabs').addEventListener('keydown', e => {
    const k = { ArrowRight: 1, ArrowLeft: -1 }[e.key]; if (!k) return;
    const bs = [...app.querySelectorAll('[data-tab]')], n = bs[(bs.indexOf(document.activeElement) + k + bs.length) % bs.length]; n.focus(); n.click();
  });
  feed.addEventListener('click', e => { const a = e.target.closest('.slide img'); if (a) { const l = a.closest('.slide').querySelector('a.ttl'); if (l) location.hash = l.getAttribute('href'); } });
  await load(true);
}

// ---------- Narx solishtirish paneli ----------
function marketPanel(l) {
  const m = l.market;
  if (!m.enough) return `<div class="panel market"><h2>Narx solishtirish</h2><p class="muted" style="margin:0">${l.price > 0
    ? `Taqqoslash uchun shu toifada (${esc(l.category_name)}, ${l.condition === 'new' ? 'yangi' : 'ishlatilgan'}) kamida ${3} ta boshqa e'lon kerak.`
    : "Narx «Kelishiladi» deb qo'yilgan, taqqoslab bo'lmaydi. Sotuvchidan narxni so'rang."}</p></div>`;
  const lo = Math.min(m.min, l.price), hi = Math.max(m.max, l.price);
  const pos = p => hi === lo ? 50 : Math.round((p - lo) / (hi - lo) * 100);
  const verdict = m.cheaper_than_pct >= 70 ? ['Arzon', 'cheap'] : m.cheaper_than_pct >= 30 ? ["O'rtacha", 'mid'] : ['Qimmat', 'high'];
  const summary = `Shu toifadagi ${m.count} ta boshqa e'londan narxlar ${num(m.min)} dan ${num(m.max)} so'mgacha, o'rtacha ${num(m.median)} so'm. Bu e'lon ${m.cheaper_than_pct}% e'lonlardan arzon.`;
  return `<div class="panel market"><h2>Narx solishtirish <span class="verdict ${verdict[1]}">${verdict[0]}</span></h2>
    <div class="range" role="img" aria-label="${esc(summary)}"><div class="track"></div>
      <span class="tick med" style="left:${pos(m.median)}%"></span><span class="marker" style="left:${pos(l.price)}%"></span></div>
    <div class="range-lbl" aria-hidden="true"><span>${num(lo)}</span><span>${num(hi)}</span></div>
    <p class="muted" style="margin:8px 0 0">${esc(summary)}</p></div>`;
}

// ---------- E'lon sahifasi ----------
async function detail(id, seq) {
  lsPush('zv_seen', id, 40);
  app.innerHTML = `<div class="detail" aria-busy="true"><div class="skel"><i class="a"></i></div><div class="skel"><i class="b"></i><i class="c"></i></div></div>`;
  const l = await api('/listings/' + id);
  if (seq !== routeSeq) return;
  document.title = `${l.title} | ${site()}`;
  const imgs = l.images;
  const alt = i => `${l.title}, ${i + 1}/${imgs.length} rasm`;
  const initial = (l.seller.name || '?').trim().charAt(0).toUpperCase();
  const hidden = l.status === 'hidden';
  const contact = l.is_owner
    ? `<a class="btn ghost" style="width:100%" href="#/my">Bu sizning e'loningiz. Boshqarish</a>`
    : hidden ? `<a class="btn ghost" style="width:100%" href="#/admin">Moderatsiya sahifasi</a>`
    : l.status === 'sold' ? `<button class="ghost" style="width:100%" disabled>E'lon sotilgan</button>`
    : l.contact_locked
      ? `<button style="width:100%" id="login2">${ico('send')} Kirib, sotuvchiga yozish</button><p class="note">Telegram akkauntingiz bilan bir tugma bosib kirasiz. Parol kerak emas.</p>`
      : `<a class="btn" style="width:100%" id="contact" href="https://t.me/${esc(l.seller.username)}" target="_blank" rel="noopener">${ico('send')} Sotuvchiga Telegramda yozish</a>`;
  app.innerHTML = `
    <p><a class="btn ghost sm" href="#/" id="back">${ico('back')} Orqaga</a></p>
    <div class="detail enter">
      <div>
        ${hidden ? `<div class="msg err" role="status">E'lon yashirilgan: shikoyatlar sababli moderator tekshiruvida. Uni faqat egasi va moderatorlar ko'radi.</div>` : ''}
        <div class="gallery"><div class="main" id="mainImg">${imgs.length ? `<img src="${img(imgs[0])}" alt="${esc(alt(0))}">` : ico('box')}</div>
          ${imgs.length > 1 ? `<div class="thumbs" role="group" aria-label="Rasmlar">${imgs.map((f, i) => `<button type="button" data-i="${i}" aria-label="${i + 1}-rasmni ko'rsatish"${i ? '' : ' aria-current="true"'}><img src="${img(f)}" alt=""></button>`).join('')}</div>` : ''}</div>
        <div class="panel" style="margin-top:16px"><h2>Tavsif</h2>
          <div class="desc">${esc(l.description) || '<span class="muted">Tavsif kiritilmagan</span>'}</div></div>
      </div>
      <aside>
        <div class="panel sheet">
          <span class="muted">${ago(l.refreshed_at || l.created_at)} · ${l.views} ko'rish</span>${l.is_top ? ' <span class="tag top">TOP</span>' : ''}
          <h1 id="h" tabindex="-1">${esc(l.title)}</h1>
          ${priceBlock(l)}${l.old_price ? ` <span class="off">−${salePct(l)}%</span> <span class="sale-left">Aksiya: ${saleDays(l.sale_until)} kun qoldi</span>` : ''}
          ${l.status === 'sold' ? '<p><span class="tag sold">Sotilgan</span></p>' : ''}
          ${l.status === 'expired' ? `<p class="notice" role="status">Bu e'lonning muddati tugagan, xaridorlarga ko'rinmaydi. <a href="#/my">Kabinetda yangilang</a>.</p>`
            : l.is_owner && l.status === 'active' && l.days_left <= 7 ? `<p class="notice" role="status">Muddati tugashiga ${l.days_left} kun qoldi. <a href="#/my">Narxni tasdiqlab yangilang</a>.</p>` : ''}
          <dl class="kv">
            ${[['Kategoriya', l.category_name], ['Holati', l.condition === 'new' ? 'Yangi' : 'Ishlatilgan'], ...(l.brand ? [['Brend', l.brand]] : []), ['Shahar', l.city]]
              .map(([k, v]) => `<div><dt>${k}</dt><span class="lead" aria-hidden="true"></span><dd>${esc(v)}</dd></div>`).join('')}
          </dl>
          <div id="contactSlot">${contact}</div>
          <button class="ghost" style="width:100%;margin-top:8px" data-fav="${id}" data-wide="1" aria-pressed="${favIds.has(id)}">${favWide(favIds.has(id))}</button>
          ${l.is_owner ? '' : `<button class="ghost" style="width:100%;margin-top:8px" data-cart="${id}" data-wide="1" aria-pressed="${cartIds.has(id)}">${cartWide(cartIds.has(id))}</button>`}
          ${l.is_owner || hidden ? '' : `<details class="report" id="rep"><summary>${ico('flag')} Shikoyat qilish</summary>
            <form id="repForm" novalidate><label class="field"><span>Sabab</span><select name="reason" required><option value="">Tanlang</option>${REASONS.map(([v, t]) => `<option value="${v}">${esc(t)}</option>`).join('')}</select></label>
              <label class="field"><span>Izoh (ixtiyoriy)</span><textarea name="note" rows="2" maxlength="300" placeholder="Nima noto'g'ri?"></textarea></label>
              <div id="repErr" role="alert"></div><button class="danger" style="margin-top:12px;width:100%">Shikoyat yuborish</button></form></details>`}
          <p class="note">Narx, to'lov turi va yetkazib berishni sotuvchi bilan o'zingiz kelishasiz. Mahsulotni ko'rmasdan oldindan to'lov qilmang.</p>
        </div>
        ${marketPanel(l)}
        <div class="panel who"><span class="ava" aria-hidden="true">${esc(initial)}</span>
          <div><a href="#/seller/${l.seller.id}"><strong>${esc(l.seller.name)}</strong></a><br>${stars(l.seller.rating_avg, l.seller.rating_count)}<br><span class="muted"><b data-fcount="${l.seller.id}">${l.seller.followers || 0}</b> kuzatuvchi · Telegram akkaunti tasdiqlangan · ${new Date(l.seller.created_at.replace(' ', 'T') + 'Z').toLocaleDateString('uz-UZ')} dan</span></div>${user && user.id === l.seller.id ? '' : followBtn(l.seller.id, l.seller.following)}</div>
        ${l.review && l.review.can ? reviewForm(l.review.mine) : (user && !l.is_owner ? '<p class="muted hint">Sotuvchini baholash uchun avval unga Telegramda yozing.</p>' : '')}
      </aside>
    </div>`;
  bindReview(l.seller.id, () => detail(id, routeSeq));
  document.getElementById('back').onclick = e => { if (history.length > 1) { e.preventDefault(); history.back(); } };
  app.querySelectorAll('.thumbs button').forEach(t => t.onclick = () => {
    const i = +t.dataset.i;
    document.getElementById('mainImg').innerHTML = `<img src="${img(imgs[i])}" alt="${esc(alt(i))}">`;
    app.querySelectorAll('.thumbs button').forEach(x => x.removeAttribute('aria-current'));
    t.setAttribute('aria-current', 'true');
  });
  const l2 = document.getElementById('login2'); if (l2) l2.onclick = needLogin;
  const rep = document.getElementById('rep');
  if (rep) {
    rep.querySelector('summary').onclick = e => { if (!user) { e.preventDefault(); needLogin(); } };
    document.getElementById('repForm').onsubmit = async e => {
      e.preventDefault();
      const err = document.getElementById('repErr'), btn = e.target.querySelector('button');
      if (!e.target.checkValidity()) { e.target.reportValidity(); return; }
      busy(btn, true); err.innerHTML = '';
      try {
        await api(`/listings/${id}/report`, { method: 'POST', json: Object.fromEntries(new FormData(e.target)) });
        rep.outerHTML = '<p class="note" role="status">Shikoyatingiz yuborildi. Rahmat, moderator ko\'rib chiqadi.</p>';
        toast('Shikoyat yuborildi');
      } catch (x) { err.innerHTML = `<div class="msg err">${esc(x.message)}</div>`; busy(btn, false); }
    };
  }
  const c = document.getElementById('contact');
  if (c) c.onclick = async e => {
    e.preventDefault();
    try {
      const r = await api(`/listings/${id}/contact`, { method: 'POST' });   // sotuvchiga botdan xabar ketadi
      openTg('https://t.me/' + r.username);
      if (r.new) toast('Sotuvchiga xabar yuborildi. Telegramda yozishingiz mumkin');
    } catch (x) { toast(x.message); }
  };
  if (l.is_favorite && !favIds.has(id)) { favIds.add(id); syncBtns(); }
}

// ---------- Telegram orqali kirish ----------
function loginPage() {
  clearInterval(loginTimer);
  document.title = `Telegram orqali kirish | ${site()}`;
  if (user) { location.hash = '#/'; return; }
  app.innerHTML = `<section class="form panel enter"><h1 id="h" tabindex="-1" style="margin-top:0">Telegram orqali kirish</h1>
    <p>Sotuvchi ham, xaridor ham Telegram akkaunti bilan kiradi. Parol va telefon raqami kerak emas.</p>
    ${config.login_enabled ? `<button style="width:100%" id="tgLogin">${ico('send')} Telegram bilan kirish</button>`
      : `<div class="msg err" role="alert">Telegram bot hali sozlanmagan (BOT_USERNAME va BOT_API_SECRET). README'ga qarang.</div>`}
    <div id="loginState" role="status" aria-live="polite"></div></section>`;
  const btn = document.getElementById('tgLogin');
  if (!btn) return;
  btn.onclick = async () => {
    const state = document.getElementById('loginState');
    btn.disabled = true;
    try {
      const n = await api('/auth/nonce', { method: 'POST' });
      state.innerHTML = `<div class="msg">1. Telegram ochiladi. Botda <b>START</b> tugmasini bosing.<br>2. Shu sahifaga qaytsangiz, avtomatik kirasiz.
        <p style="margin:12px 0 0"><a class="btn" href="${esc(n.url)}" target="_blank" rel="noopener">${ico('send')} Telegramni ochish</a></p></div>`;
      window.open(n.url, '_blank', 'noopener');
      const my = routeSeq, t0 = Date.now();
      loginTimer = setInterval(async () => {
        if (my !== routeSeq || Date.now() - t0 > n.expires_in * 1000) { clearInterval(loginTimer); return; }
        try {
          const r = await api('/auth/nonce/' + encodeURIComponent(n.nonce));
          if (r.status === 'ok') {
            clearInterval(loginTimer); setAuth(r);
            const next = sessionStorage.getItem('next') || '#/'; sessionStorage.removeItem('next');
            location.hash = next; toast('Xush kelibsiz, ' + r.user.name);
          }
        } catch { clearInterval(loginTimer); state.innerHTML = '<div class="msg err" role="alert">Kirish havolasi eskirdi. Qaytadan urinib ko\'ring.</div>'; btn.disabled = false; }
      }, 2000);
    } catch (x) { state.innerHTML = `<div class="msg err" role="alert">${esc(x.message)}</div>`; btn.disabled = false; }
  };
}

function busy(btn, on) {
  if (on) { btn.dataset.label = btn.innerHTML; btn.disabled = true; btn.innerHTML = '<span class="spin" aria-hidden="true"></span> Yuborilmoqda'; }
  else { btn.disabled = false; btn.innerHTML = btn.dataset.label; }
}

// ---------- E'lon berish ----------
function newListing() {
  if (!user) { needLogin(); return; }
  document.title = `Yangi e'lon | ${site()}`;
  const noName = !user.username;
  app.innerHTML = `<form class="form panel enter" id="nf" novalidate><h1 id="h" tabindex="-1" style="margin-top:0">Yangi e'lon</h1>
    ${noName ? `<div class="msg err" role="alert">E'lon berish uchun Telegramda <b>username</b> kerak, xaridorlar sizga shu orqali yozadi. Telegram → Sozlamalar → Username, so'ng bu sahifaga qaytib qayta kiring.</div>`
      : `<p class="muted">Xaridorlar sizga Telegramda <b>@${esc(user.username)}</b> orqali yozadi. Narx, to'lov va yetkazib berishni ular bilan o'zingiz kelishasiz.</p>`}
    <label class="field"><span>Sarlavha</span><input name="title" required minlength="5" maxlength="100" placeholder="Masalan: Nexia 2 tormoz kolodkasi"></label>
    <label class="field"><span>Kategoriya</span><select name="category_id" required><option value="">Tanlang</option>
      ${cats.map(t => `<optgroup label="${esc(t.name)}">${t.children.map(c => `<option value="${c.id}">${esc(c.name)}</option>`).join('')}</optgroup>`).join('')}</select></label>
    <div class="row2"><label class="field"><span>Narx (so'm)</span><input name="price" type="number" inputmode="numeric" min="0" required value="0"><small class="hint">Narx ko'rsatilsa e'lon narx solishtirishda qatnashadi. 0 = «Kelishiladi»</small></label>
      <label class="field"><span>Holati</span><select name="condition"><option value="used">Ishlatilgan</option><option value="new">Yangi</option></select></label></div>
    <div class="row2"><label class="field"><span>Brend yoki model</span><input name="brand" maxlength="50" placeholder="Bosch, Shimano"></label>
      <label class="field"><span>Shahar</span><select name="city" required>${CITIES.map(c => `<option value="${esc(c)}">${esc(c)}</option>`).join('')}</select></label></div>
    <details class="renew"><summary>Chegirma qo'yish (ixtiyoriy)</summary>
      <p class="muted" style="margin-top:0">Eski narx hozirgi narxdan yuqori bo'lsa, e'lon bosh sahifadagi «Skidka / Aksiya» bo'limida chiqadi.</p>
      <div class="salebox"><label class="field"><span>Eski narx (so'm)</span><input name="old_price" type="number" inputmode="numeric" min="0" value="0"></label>
      <label class="field"><span>Necha kun</span><select name="sale_days">${[0, 3, 5, 7, 10, 14, 21, 30].map(n => `<option value="${n}">${n ? n + ' kun' : 'Chegirmasiz'}</option>`).join('')}</select></label></div></details>
    <label class="field"><span>Tavsif</span><textarea name="description" rows="5" maxlength="3000" placeholder="Qaysi mashinaga mos, holati, kafolat, yetkazib berish imkoniyati"></textarea></label>
    <label class="field"><span>Rasmlar</span><input id="files" type="file" accept="image/jpeg,image/png,image/webp" multiple><small class="hint">8 tagacha, JPG, PNG yoki WEBP, har biri 5 MB gacha</small></label>
    <div class="previews" id="prev"></div><div id="err" role="alert"></div>
    <button style="width:100%;margin-top:16px" id="sub"${noName ? ' disabled' : ''}>E'lonni joylash</button></form>`;
  const files = document.getElementById('files');
  files.onchange = () => {
    const list = [...files.files].slice(0, 8);
    document.getElementById('prev').innerHTML = '';
    list.forEach((f, i) => { const im = document.createElement('img'); im.src = URL.createObjectURL(f); im.alt = `Tanlangan rasm ${i + 1}`; document.getElementById('prev').append(im); });
  };
  document.getElementById('nf').onsubmit = async e => {
    e.preventDefault();
    const err = document.getElementById('err'), btn = document.getElementById('sub');
    if (!e.target.checkValidity()) { e.target.reportValidity(); return; }
    const d = Object.fromEntries(new FormData(e.target));
    d.price = parseInt(d.price || '0', 10); d.category_id = parseInt(d.category_id, 10);
    d.old_price = parseInt(d.old_price || '0', 10); d.sale_days = parseInt(d.sale_days || '0', 10);
    if (!d.sale_days) d.old_price = 0;
    busy(btn, true); err.innerHTML = '';
    try {
      const { id } = await api('/listings', { method: 'POST', json: d });
      const failed = [];
      for (const f of [...files.files].slice(0, 8)) {
        const fd = new FormData(); fd.append('file', f);
        try { await api(`/listings/${id}/images`, { method: 'POST', body: fd }); } catch (x) { failed.push(f.name + ': ' + x.message); }
      }
      location.hash = '#/listing/' + id;
      toast(failed.length ? `E'lon joylandi, ${failed.length} ta rasm yuklanmadi: ${failed[0]}` : "E'lon joylandi");
    } catch (x) { err.innerHTML = `<div class="msg err">${esc(x.message)}</div>`; busy(btn, false); }
  };
}

// ---------- Kabinet ----------
async function myListings(seq) {
  if (!user) { needLogin(); return; }
  document.title = `Mening e'lonlarim | ${site()}`;
  const [items, me, tx] = await Promise.all([api('/me/listings'), api('/me'), api('/me/transactions')]);
  if (seq !== routeSeq) return;
  const [d0, d1] = config.top_days || [3, 7], ppd = config.top_price_per_day || 0;
  app.innerHTML = `<h1 id="h" tabindex="-1">Profil</h1>
    <div class="profhead"><span class="ava" aria-hidden="true">${esc((user.name || '?').charAt(0).toUpperCase())}</span><div><strong>${esc(user.name)}</strong><br><span class="muted">${user.username ? '@' + esc(user.username) : "Telegram username yo'q"}</span></div></div>
    <nav class="linkrow" aria-label="Mening bo'limlarim"><a href="#/seller/${user.id}">Sotuvchi sahifam va baholarim</a><a href="#/feed?tab=following">Kuzatayotgan sotuvchilarim</a><a href="#/feed?tab=favcats">Sevimli kategoriyalar lentasi</a><a href="#/feed?tab=recent">Oxirgi ko'rilganlar</a></nav>
    <h2>Mening e'lonlarim <span class="count">${items.length}</span></h2>
    <section class="panel balance" aria-label="Balans"><div><span class="muted">Balans</span><br><strong class="bal">${som(me.balance)}</strong></div>
      <p class="muted">TOP: ${som(ppd)}/kun, ${d0}–${d1} kunga. E'lon «yangi» tartibida eng tepada va «TOP» belgisi bilan ko'rinadi.
      ${config.topup_note ? esc(config.topup_note) : "Balansni to'ldirish uchun moderatorga Telegramda yozing."}</p>
      ${tx.length ? `<details class="renew"><summary>Hisob tarixi</summary><ul class="tx">${tx.map(t => `<li><span>${esc(t.note || (t.kind === 'topup' ? "To'ldirish" : 'TOP'))} <span class="muted">${ago(t.created_at)}</span></span><b class="${t.amount > 0 ? 'plus' : ''}">${t.amount > 0 ? '+' : ''}${som(t.amount)}</b></li>`).join('')}</ul></details>` : ''}</section>
    ${items.length ? items.map(l => `<div class="mine enter"><div class="thumb">${l.cover ? `<img src="${img(l.cover)}" alt="">` : ico('box')}</div>
      <div class="info"><a href="#/listing/${l.id}"><strong>${esc(l.title)}</strong></a><br>${priceHtml(l.price)}
      ${l.status === 'sold' ? ' <span class="tag sold">Sotilgan</span>' : ''}${l.status === 'hidden' ? ' <span class="tag sold">Tekshiruvda</span>' : ''}${l.status === 'expired' ? ' <span class="tag sold">Muddati tugagan</span>' : ''}${l.status === 'active' ? ` <span class="tag${l.days_left <= 7 ? ' warn' : ''}">${l.days_left} kun qoldi</span>` : ''}${l.is_top ? ` <span class="tag top">TOP · ${esc(l.top_until.slice(0, 10))} gacha</span>` : ''}<br><span class="muted">${l.views} ko'rish · ${l.leads} ta xaridor yozdi</span>
      ${l.status === 'expired' || (l.status === 'active' && l.days_left <= l.renew_window) ? `<details class="renew"${l.status === 'expired' ? ' open' : ''}><summary>Yangilash</summary>
        <form data-r="${l.id}"><label>Narx hali amalmi? (so'm, 0 = kelishiladi)<input name="price" type="number" inputmode="numeric" min="0" value="${l.price}" required></label>
        <button class="sm" type="submit">Tasdiqlab yangilash (30 kun)</button></form></details>` : ''}
      ${l.status === 'active' ? `<details class="renew"><summary>${l.old_price ? `Chegirma: ${saleDays(l.sale_until)} kun qoldi` : "Chegirma qo'yish"}</summary>
        <form data-sale="${l.id}"><div class="salebox"><label>Eski narx (so'm)<input name="old_price" type="number" inputmode="numeric" min="1" value="${l.old_price || ''}" required></label>
          <label>Necha kun<select name="days">${[3, 5, 7, 10, 14, 21, 30].map(n => `<option value="${n}">${n} kun</option>`).join('')}</select></label></div>
        <button class="sm" type="submit">${l.old_price ? 'Chegirmani yangilash' : "Chegirmani qo'yish"}</button>${l.old_price ? ` <button class="ghost sm" type="button" data-nosale="${l.id}">Bekor qilish</button>` : ''}</form></details>` : ''}
      ${l.status === 'active' && !l.is_top ? `<details class="renew"><summary>TOPga chiqarish</summary>
        <form data-t="${l.id}"><label>Necha kun
          <select name="days">${Array.from({ length: d1 - d0 + 1 }, (_, i) => d0 + i).map(n => `<option value="${n}">${n} kun — ${som(n * ppd)}</option>`).join('')}</select></label>
        <button class="sm" type="submit">TOPga chiqarish</button></form></details>` : ''}</div>
      <div class="acts">${l.status === 'hidden' ? '<span class="muted">Moderator tekshiruvida, vaqtincha yashirilgan</span>' : l.status === 'expired' ? '' : `<button class="ghost sm" data-s="${l.id}" data-v="${l.status === 'sold' ? 'active' : 'sold'}">${l.status === 'sold' ? 'Qayta faollashtirish' : 'Sotildi deb belgilash'}</button>`}
      <button class="danger sm" data-d="${l.id}">O'chirish</button></div></div>`).join('')
      : `<div class="empty">Hali e'lon yo'q. <a href="#/new">E'lon bering</a></div>`}`;
  const out = document.getElementById('out'); if (out) out.onclick = () => logout();
  app.querySelectorAll('[data-s]').forEach(b => b.onclick = async () => { await api(`/listings/${b.dataset.s}/status`, { method: 'PATCH', json: { status: b.dataset.v } }); myListings(routeSeq); });
  app.querySelectorAll('form[data-r]').forEach(f => f.onsubmit = async e => {
    e.preventDefault();
    try { await api(`/listings/${f.dataset.r}/renew`, { method: 'POST', json: { price: parseInt(new FormData(f).get('price'), 10) } }); toast("E'lon yangilandi"); myListings(routeSeq); }
    catch (x) { toast(x.message); }
  });
  app.querySelectorAll('form[data-sale]').forEach(f => f.onsubmit = async e => {
    e.preventDefault();
    const d = new FormData(f);
    try { await api(`/listings/${f.dataset.sale}/sale`, { method: 'PUT', json: { old_price: parseInt(d.get('old_price'), 10), days: +d.get('days') } }); toast('Chegirma qo\'yildi'); myListings(routeSeq); }
    catch (x) { toast(x.message); }
  });
  app.querySelectorAll('[data-nosale]').forEach(b => b.onclick = async () => { await api(`/listings/${b.dataset.nosale}/sale`, { method: 'DELETE' }); toast('Chegirma bekor qilindi'); myListings(routeSeq); });
  app.querySelectorAll('form[data-t]').forEach(f => f.onsubmit = async e => {
    e.preventDefault();
    const days = +new FormData(f).get('days');
    if (!confirm(`Balansdan ${som(days * ppd)} yechiladi. E'lon ${days} kunga TOPga chiqarilsinmi?`)) return;
    try { await api(`/listings/${f.dataset.t}/top`, { method: 'POST', json: { days } }); toast("E'lon TOPga chiqdi"); myListings(routeSeq); }
    catch (x) { toast(x.message); }
  });
  app.querySelectorAll('[data-d]').forEach(b => b.onclick = async () => { if (confirm("E'lon o'chirilsinmi? Buni qaytarib bo'lmaydi.")) { await api('/listings/' + b.dataset.d, { method: 'DELETE' }); toast("E'lon o'chirildi"); myListings(routeSeq); } });
}

async function favorites(seq) {
  if (!user) { needLogin(); return; }
  document.title = `Sevimlilar | ${site()}`;
  const items = await api('/me/favorites');
  if (seq !== routeSeq) return;
  app.innerHTML = `<h1 id="h" tabindex="-1">Sevimlilar</h1>${items.length ? `<div class="grid">${items.map(l => card(l)).join('')}</div>`
    : '<div class="empty">Sevimli e\'lonlar yo\'q. Yoqqan e\'londagi ♡ tugmasini bosing.</div>'}`;
}

// ---------- Korzina ----------
async function cartPage(seq) {
  if (!user) { needLogin(); return; }
  document.title = `Korzina | ${site()}`;
  const items = await api('/me/cart');
  if (seq !== routeSeq) return;
  app.innerHTML = `<h1 id="h" tabindex="-1">Korzina <span class="count">${items.length}</span></h1>
    <p class="muted">Tanlab qo'ygan e'lonlaringiz. To'lov saytda emas: «Sotib olish» sotuvchi bilan Telegramda bog'laydi, narx va yetkazib berishni u bilan kelishasiz.</p>
    ${items.length ? items.map(l => `<article class="crow${l.available ? '' : ' gone'}"><a class="thumb" href="#/listing/${l.id}" tabindex="-1" aria-hidden="true">${l.cover ? `<img loading="lazy" src="${img(l.cover)}" alt="">` : ico('box')}</a>
      <div><a class="t" href="#/listing/${l.id}">${esc(l.title)}</a>${priceBlock(l)}${l.available ? '' : ' <span class="tag sold">Mavjud emas</span>'}<br><span class="muted">${esc(l.seller_name)} · ${esc(l.city)}</span></div>
      <div class="acts">${l.available ? `<button type="button" data-buy="${l.id}">${ico('cart')} Sotib olish</button>` : ''}<button type="button" class="ghost" data-cart="${l.id}" aria-pressed="true" aria-label="Korzinadan olib tashlash: ${esc(l.title)}">Olib tashlash</button></div></article>`).join('')
      : `<div class="empty">Korzina bo'sh.<br>E'londagi savat tugmasini bosib, keyin yozmoqchi bo'lganlaringizni shu yerga yig'ing.<br><a href="#/">E'lonlarga o'tish</a></div>`}`;
}

// ---------- Qidiruv ----------
function searchPage() {
  document.title = `Qidiruv | ${site()}`;
  const hist = lsGet('zv_q');
  app.innerHTML = `<h1 id="h" tabindex="-1">Qidiruv</h1><div class="searchpage">${searchForm('')}</div>
    ${hist.length ? `<h2>Oxirgi qidiruvlar</h2><div class="chips">${hist.map(q => `<a class="chip" href="#/?q=${encodeURIComponent(q)}">${esc(q)}</a>`).join('')}</div>` : ''}
    <h2>Yo'nalishlar</h2><div class="chips">${cats.map(g => `<a class="chip" href="#/?category=${esc(g.slug)}">${esc(g.name)}</a>`).join('')}</div>`;
  bindSearch();
  if (!matchMedia('(pointer:coarse)').matches) document.getElementById('q').focus();
}

// ---------- Sozlamalar ----------
function settingsPage() {
  document.title = `Sozlamalar | ${site()}`;
  app.innerHTML = `<h1 id="h" tabindex="-1">Sozlamalar</h1>
    <section class="panel"><fieldset style="border:0;margin:0;padding:0"><legend style="font-weight:700">Til</legend>
      <div class="seg"><input type="radio" name="lang" id="lu" value="uz"${LANG === 'uz' ? ' checked' : ''}><label for="lu">O'zbekcha</label>
        <input type="radio" name="lang" id="lr" value="ru"${LANG === 'ru' ? ' checked' : ''}><label for="lr">Русский</label></div></fieldset></section>
    <section class="panel" style="margin-top:12px"><h2 style="margin-top:0">Akkaunt</h2>
      ${user ? `<div class="profhead"><span class="ava" aria-hidden="true">${esc((user.name || '?').charAt(0).toUpperCase())}</span><div><strong>${esc(user.name)}</strong><br><span class="muted">${user.username ? '@' + esc(user.username) : "Telegram username yo'q"}</span></div></div>
        <div class="linkrow" style="margin:0">${user.is_admin ? '<a href="#/admin">Moderatsiya</a>' : ''}<a href="#/my">Mening e'lonlarim va balans</a></div>
        ${IN_TG ? '' : '<button class="ghost" style="width:100%;margin-top:10px" id="out">Chiqish</button>'}`
      : `<p class="muted">Sotuvchi ham, xaridor ham Telegram akkaunti bilan kiradi.</p>${IN_TG ? '' : `<a class="btn" style="width:100%" href="#/login">${ico('send')} Telegram orqali kirish</a>`}`}</section>
    <section class="panel" style="margin-top:12px"><h2 style="margin-top:0">${esc(site())}</h2><p class="muted" style="margin:0">Avtomobil, skuter, velosiped va asbob-uskunalar. Egasidan egasiga, kelishuv Telegramda.</p></section>`;
  app.querySelectorAll('[name=lang]').forEach(r => r.onchange = () => { try { localStorage.setItem('lang', r.value); } catch {} location.reload(); });
  const out = document.getElementById('out'); if (out) out.onclick = () => logout();
}

// ---------- Sotuvchi reytingi ----------
function reviewForm(mine) {
  return `<details class="renew panel" id="rv"${mine ? '' : ' open'}><summary>${mine ? "Bahoyingizni o'zgartirish" : 'Sotuvchini baholang'}</summary>
    <form id="rvForm"><fieldset class="starin"><legend>Baho (1 dan 5 gacha yulduz)</legend>
      <div class="stars-in">${[5, 4, 3, 2, 1].map(n => `<input type="radio" name="rating" id="st${n}" value="${n}" required${mine && mine.rating === n ? ' checked' : ''}><label for="st${n}"><span class="sr">${n} yulduz</span></label>`).join('')}</div></fieldset>
      <label>Sharh (ixtiyoriy)<textarea name="comment" maxlength="500" rows="3">${esc(mine ? mine.comment : '')}</textarea></label>
      <button class="sm" type="submit">Yuborish</button></form></details>`;
}
function bindReview(sellerId, after) {
  const f = document.getElementById('rvForm'); if (!f) return;
  f.onsubmit = async e => {
    e.preventDefault();
    const d = Object.fromEntries(new FormData(f)); d.rating = +d.rating;
    try { await api(`/sellers/${sellerId}/review`, { method: 'POST', json: d }); toast('Rahmat! Bahoyingiz saqlandi'); after(); }
    catch (x) { toast(x.message); }
  };
}
async function sellerPage(id, seq) {
  const [s, list] = await Promise.all([api('/sellers/' + id), api('/listings?' + new URLSearchParams({ user_id: id }))]);
  if (seq !== routeSeq) return;
  document.title = `${s.name} | ${site()}`;
  app.innerHTML = `<h1 id="h" tabindex="-1">${esc(s.name)}</h1>
    <p class="sellerhead">${stars(s.rating_avg, s.rating_count)} <span class="muted">· <b data-fcount="${id}">${s.followers}</b> kuzatuvchi · ${s.active_listings} ta faol e'lon · ${new Date(s.created_at.replace(' ', 'T') + 'Z').toLocaleDateString('uz-UZ')} dan</span> ${user && user.id === id ? '' : followBtn(id, s.following)}</p>
    ${s.review && s.review.can ? reviewForm(s.review.mine) : ''}
    <h2>Sharhlar <span class="count">${s.reviews.length}</span></h2>
    ${s.reviews.length ? s.reviews.map(r => `<article class="panel review"><span class="rate"><span aria-hidden="true">${'★'.repeat(r.rating)}</span><span class="sr">${r.rating} / 5</span></span>
      <b>${esc(r.buyer)}</b> <span class="muted">${ago(r.created_at)}</span>${r.comment ? `<p>${esc(r.comment)}</p>` : ''}</article>`).join('') : `<div class="empty">Hali sharh yo'q. Sotuvchiga yozgan xaridorlar baho qoldira oladi.</div>`}
    <h2 style="margin-top:28px">E'lonlari</h2>
    ${list.items.length ? `<div class="grid">${list.items.map(l => card(l, list.stats)).join('')}</div>` : `<div class="empty">Faol e'lon yo'q.</div>`}`;
  bindReview(id, () => sellerPage(id, routeSeq));
  if (parseHash().params.get('rate') && document.getElementById('rv')) { const rv = document.getElementById('rv'); rv.open = true; rv.scrollIntoView({ block: 'center' }); rv.querySelector('input')?.focus({ preventScroll: true }); }
}

// ---------- Moderatsiya (faqat adminlar) ----------
async function adminPage(seq) {
  if (!user) { needLogin(); return; }
  document.title = `Moderatsiya | ${site()}`;
  if (!user.is_admin) { app.innerHTML = '<div class="empty" role="alert">Bu sahifa faqat moderatorlar uchun.</div>'; return; }
  const q = await api('/admin/queue');
  if (seq !== routeSeq) return;
  const who = x => `${esc(x.seller_name)}${x.seller_username ? ' (@' + esc(x.seller_username) + ')' : ''}${x.seller_banned ? ' <span class="tag sold">Bloklangan</span>' : ''}`;
  const btns = (x, withHide) => `<div class="acts">
    <button class="ghost sm" data-a="ok" data-id="${x.id}">${x.status === 'hidden' || withHide === false ? 'Qaytarish, muammo yo\'q' : "Muammo yo'q"}</button>
    ${withHide ? `<button class="danger sm" data-a="hide" data-id="${x.id}">E'lonni yashirish</button>` : ''}
    ${x.seller_banned ? '' : `<button class="danger sm" data-a="ban" data-id="${x.id}">Sotuvchini bloklash</button>`}</div>`;
  app.innerHTML = `<h1 id="h" tabindex="-1">Moderatsiya</h1>
    <h2>Shikoyatlar <span class="count">${q.open.length}</span></h2>
    ${q.open.length ? q.open.map(x => `<article class="mod panel enter" aria-label="${esc(x.title)}">
      <div class="mod-head"><div><a href="#/listing/${x.id}"><strong>${esc(x.title)}</strong></a>
        ${x.status === 'hidden' ? ' <span class="tag sold">Yashirilgan</span>' : ''}<br>
        <span class="muted">${partNo(x.id)} · ${money(x.price)} · ${who(x)}</span></div><span class="count big">${x.n} ta shikoyat</span></div>
      <ul class="reasons">${x.reports.map(r => `<li><b>${esc(r.reason_label)}</b>${r.note ? ': ' + esc(r.note) : ''} <span class="muted">${r.reporter ? '@' + esc(r.reporter) : 'username yo\'q'}</span></li>`).join('')}</ul>
      ${btns(x, x.status !== 'hidden')}</article>`).join('') : '<div class="empty">Ko\'rib chiqiladigan shikoyat yo\'q.</div>'}
    <h2 style="margin-top:28px">Yashirilgan e'lonlar <span class="count">${q.hidden.length}</span></h2>
    ${q.hidden.length ? q.hidden.map(x => `<article class="mod panel"><div class="mod-head"><div><a href="#/listing/${x.id}"><strong>${esc(x.title)}</strong></a><br>
      <span class="muted">${partNo(x.id)} · ${money(x.price)} · ${who(x)}</span></div></div>${btns({ ...x, status: 'hidden' }, false)}</article>`).join('') : '<div class="empty">Yashirilgan e\'lon yo\'q.</div>'}
    <h2 style="margin-top:28px">Balansni to'ldirish</h2>
    <form class="panel" id="topupForm"><label>Foydalanuvchi (@username, ism yoki Telegram ID)<input name="q" minlength="1" required autocomplete="off"></label>
      <button class="sm ghost" type="submit">Qidirish</button></form>
    <div id="topupRes" aria-live="polite"></div>
    <h2 style="margin-top:28px">Bloklanganlar <span class="count">${q.banned.length}</span></h2>
    ${q.banned.length ? q.banned.map(u => `<article class="mod panel"><div class="mod-head"><div><strong>${esc(u.name)}</strong>${u.username ? ' (@' + esc(u.username) + ')' : ''}<br>
      <span class="muted">${u.hidden_n} ta yashirilgan e'lon</span></div></div>
      <div class="acts"><button class="ghost sm" data-u="${u.id}">Blokdan chiqarish</button></div></article>`).join('') : '<div class="empty">Bloklangan foydalanuvchi yo\'q.</div>'}`;
  const tf = document.getElementById('topupForm');
  tf.onsubmit = async e => {
    e.preventDefault();
    const res = document.getElementById('topupRes');
    try {
      const us = await api('/admin/users?' + new URLSearchParams({ q: new FormData(tf).get('q') }));
      res.innerHTML = us.length ? us.map(u => `<form class="tp" data-uid="${u.id}"><span><b>${esc(u.name)}</b>${u.username ? ' @' + esc(u.username) : ''} <span class="muted">· ${som(u.balance)}</span></span>
        <input name="amount" type="number" min="1000" step="1000" placeholder="Summa (so'm)" aria-label="Summa" required><input name="note" placeholder="Izoh (chek raqami)" aria-label="Izoh">
        <button class="sm" type="submit">To'ldirish</button></form>`).join('') : '<p class="muted">Topilmadi. Foydalanuvchi saytga yoki botga kamida bir marta Telegram orqali kirgan bo\'lishi kerak. Ism, @username yoki Telegram ID bilan qidiring.</p>';
      res.querySelectorAll('form.tp').forEach(f => f.onsubmit = async ev => {
        ev.preventDefault(); const d = Object.fromEntries(new FormData(f));
        if (!confirm(`${som(d.amount)} qo'shilsinmi?`)) return;
        try { const r = await api(`/admin/users/${f.dataset.uid}/topup`, { method: 'POST', json: { amount: +d.amount, note: d.note } }); toast(`Balans: ${som(r.balance)}`); tf.dispatchEvent(new Event('submit', { cancelable: true })); }
        catch (x) { toast(x.message); }
      });
    } catch (x) { toast(x.message); }
  };
  app.querySelectorAll('[data-u]').forEach(b => b.onclick = async () => {
    if (!confirm("Blokdan chiqarilsinmi? E'lonlari yashirin qoladi, ularni o'zingiz qaytarasiz.")) return;
    try { await api(`/admin/users/${b.dataset.u}/unban`, { method: 'POST' }); toast('Blok olib tashlandi'); adminPage(routeSeq); }
    catch (x) { toast(x.message); }
  });
  app.querySelectorAll('[data-a]').forEach(b => b.onclick = async () => {
    const a = b.dataset.a;
    if (a === 'ban' && !confirm("Sotuvchi bloklansinmi? Uning barcha e'lonlari yashiriladi va kira olmaydi.")) return;
    try { await api(`/admin/listings/${b.dataset.id}/moderate`, { method: 'POST', json: { action: a } }); toast({ ok: 'Bajarildi: muammo yo\'q', hide: "E'lon yashirildi", ban: 'Sotuvchi bloklandi' }[a]); adminPage(routeSeq); }
    catch (x) { toast(x.message); }
  });
}

// ---------- Router ----------
async function route() {
  const seq = ++routeSeq;
  clearInterval(loginTimer);
  const { path, params } = parseHash();
  const run = async () => {
    try {
      if (!cats.length) cats = await api('/categories');
      renderCatNav();
      document.body.classList.toggle('is-feed', path === '/feed');
      renderNav();
      let m;
      if ((path === '/' || path === '') && ![...params.keys()].length) await homeMain(seq);
      else if (path === '/' || path === '') await home(params, seq);
      else if (path === '/feed') await feedPage(seq);
      else if (path === '/search') searchPage();
      else if (path === '/cart') await cartPage(seq);
      else if (path === '/settings') settingsPage();
      else if ((m = path.match(/^\/listing\/(\d+)$/))) await detail(+m[1], seq);
      else if (path === '/new') newListing();
      else if (path === '/login') loginPage();
      else if (path === '/my') await myListings(seq);
      else if (path === '/favorites') await favorites(seq);
      else if ((m = path.match(/^\/seller\/(\d+)$/))) await sellerPage(+m[1], seq);
      else if (path === '/admin') await adminPage(seq);
      else app.innerHTML = '<div class="empty">Sahifa topilmadi</div>';
    } catch (x) { if (seq === routeSeq) app.innerHTML = `<div class="empty" role="alert">${esc(x.message)}</div>`; }
  };
  if (document.startViewTransition && !REDUCED.matches && app.childElementCount) {
    const t = document.startViewTransition(async () => { await run(); });
    await t.updateCallbackDone.catch(() => {});
  } else await run();
  if (seq !== routeSeq) return;
  window.scrollTo(0, 0);
  const h = document.getElementById('h');
  if (h && path !== '/') h.focus({ preventScroll: true });
  if (tg && tg.BackButton) { if (path === '/' ) tg.BackButton.hide(); else tg.BackButton.show(); }
}

window.addEventListener('hashchange', route);

(async function start() {
  try { config = await api('/config'); } catch {}
  await loadTelegram();
  if (tg && tg.BackButton) tg.BackButton.onClick(() => { if (history.length > 1) history.back(); else location.hash = '#/'; });
  if (IN_TG) {   // Telegram ichida: imzolangan ma'lumot bilan jimgina kirish
    try { setAuth(await api('/auth/telegram-webapp', { method: 'POST', json: { init_data: INIT_DATA } })); }
    catch (x) { logout(false); toast(x.message); }
  }
  else if (token) {   // sessiyani tekshirish va rollarni (is_admin) yangilash
    try { user = await api('/me'); localStorage.setItem('user', JSON.stringify(user)); } catch {}
  }
  renderNav();
  await Promise.all([loadFavCats(), loadIds()]);
  route();
})();
