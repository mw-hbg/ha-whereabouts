// Whereabouts – shared helpers for both cards.
// Loaded by whereabouts-cards.js with the same "?v=<version>" as the cards.

const SCRIPT_URL = new URL(import.meta.url);
export const BASE = SCRIPT_URL.pathname.replace(/\/[^/]*$/, ''); // /whereabouts_static
export const QUERY = SCRIPT_URL.search; // ?v=<version>

// Distinct colours for persons without a configured colour. A person gets the
// colour of its position among ALL persons in Home Assistant, so both cards
// show the same colour without any configuration.
export const PALETTE = [
  '#378ADD', '#D6409F', '#2E9E5B', '#E8833A', '#8E5CD6',
  '#C9A227', '#1FA5A5', '#D94848', '#6B7A8F', '#9C6B3F',
];

export const DEFAULTS_MAP = {
  tiles: 'esri', // esri | osm | carto
  carto_api_key: '',
  carto_light: 'voyager', // CARTO style in light mode (see CARTO_STYLES)
  carto_dark: 'dark_matter', // ... and in dark mode
  map_link: 'google', // google | apple | osm | waze | here | none
  map_link_choice: true, // phones/tablets: ask which map app opens the coordinates
  show_zones: true,
  zone_names_zoom: 14,
  zone_color_home: '#2E7D32',
  zone_color: '#EF6C00',
  height_mode: 'auto', // auto (full height in a panel view) | full | fixed
  height: 450,
  time_display: 'both', // places in another time zone: both | ha (Home Assistant's time) | local
};

// --- translations ---------------------------------------------------------
const translations = {};

export async function loadTranslations(lang) {
  const want = [lang, 'en'].filter(Boolean);
  for (const code of want) {
    if (translations[code]) return translations[code];
    try {
      const response = await fetch(`${BASE}/i18n/${code}.json${QUERY}`);
      if (response.ok) {
        translations[code] = await response.json();
        if (code !== 'en' && !translations.en) await loadTranslations('en');
        return translations[code];
      }
    } catch (err) {
      // try the next language
    }
  }
  return {};
}

export function language(hass) {
  return ((hass && ((hass.locale && hass.locale.language) || hass.language)) || 'en').split('-')[0];
}

export function translator(hass) {
  const lang = language(hass);
  return (key, vars = {}) => {
    const text = (translations[lang] && translations[lang][key]) || (translations.en && translations.en[key]) || key;
    // {n|one|many}: the word for one or for several, depending on the number n.
    return text.replace(/\{(\w+)\|([^|{}]*)\|([^{}]*)\}/g, (_, name, one, many) => (Number(vars[name]) === 1 ? one : many)).replace(/\{(\w+)\}/g, (_, name) => (name in vars ? String(vars[name]) : `{${name}}`));
  };
}

// --- Leaflet (bundled with the integration, no CDN) -------------------------
let leafletPromise = null;

// 0.9.1: zooming with one finger in every map. Double tap zooms in at that spot; double tap, hold and
// move: down = in, up = out, without steps. Popups, panning and zooming with two fingers stay as they are.
// The second tap never reaches the map as a click (the evaluation and the places dialog set the centre once).
const TAP_MS = 300;
const TAP_PX = 30;
const PX_PER_ZOOM = 120;

function oneFingerZoom(map) {
  const box = map.getContainer();
  let last = null; // end of the last single tap: { t, x, y }
  let gesture = null; // { y, zoom, point, moved }
  let quietUntil = 0; // clicks and dblclicks after a gesture are swallowed
  const xy = (touch) => { const r = box.getBoundingClientRect(); return [touch.clientX - r.left, touch.clientY - r.top]; };
  const stop = (e) => { e.stopPropagation(); if (e.cancelable) e.preventDefault(); };
  box.addEventListener('touchstart', (e) => {
    if (e.touches.length !== 1) { gesture = null; last = null; return; }
    const [x, y] = xy(e.touches[0]);
    if (last && Date.now() - last.t < TAP_MS && Math.hypot(x - last.x, y - last.y) < TAP_PX) {
      gesture = { y, zoom: map.getZoom(), point: window.L.point(x, y), moved: false };
      last = null;
      stop(e);
    }
  }, { capture: true, passive: false });
  box.addEventListener('touchmove', (e) => {
    if (!gesture) return;
    if (e.touches.length !== 1) { gesture = null; return; }
    stop(e);
    const dy = xy(e.touches[0])[1] - gesture.y;
    if (!gesture.moved && Math.abs(dy) < 8) return;
    gesture.moved = true;
    const snap = map.options.zoomSnap;
    map.options.zoomSnap = 0;
    const zoom = Math.max(map.getMinZoom(), Math.min(map.getMaxZoom(), gesture.zoom + dy / PX_PER_ZOOM));
    map.setZoomAround(gesture.point, zoom, { animate: false });
    map.options.zoomSnap = snap;
  }, { capture: true, passive: false });
  box.addEventListener('touchend', (e) => {
    if (gesture) {
      stop(e);
      if (!gesture.moved) map.setZoomAround(gesture.point, Math.min(map.getMaxZoom(), Math.round(map.getZoom()) + 1));
      gesture = null;
      quietUntil = Date.now() + 500;
      return;
    }
    if (e.changedTouches.length === 1 && !e.touches.length) {
      const [x, y] = xy(e.changedTouches[0]);
      last = { t: Date.now(), x, y };
    }
  }, { capture: true, passive: false });
  const swallow = (e) => { if (Date.now() < quietUntil) { e.stopPropagation(); e.preventDefault(); } };
  box.addEventListener('click', swallow, true);
  box.addEventListener('dblclick', swallow, true);
}

function addOneFingerZoom() {
  const L = window.L;
  if (!L || !L.Map || L.Map._waOneFinger) return;
  L.Map._waOneFinger = true;
  L.Map.addInitHook(function () { oneFingerZoom(this); });
}

export function loadLeaflet() {
  if (window.L && window.L.map) { addOneFingerZoom(); return Promise.resolve(); }
  if (!leafletPromise) {
    leafletPromise = new Promise((resolve, reject) => {
      const script = document.createElement('script');
      script.src = `${BASE}/leaflet/leaflet.js`;
      script.onload = () => { addOneFingerZoom(); resolve(); };
      script.onerror = () => {
        script.remove();
        leafletPromise = null;
        reject(new Error('Leaflet could not be loaded'));
      };
      document.head.appendChild(script);
    });
  }
  return leafletPromise;
}

// Heatmap plugin (Leaflet.heat), only loaded when the heatmap is shown.
let heatPromise = null;
export function loadHeat() {
  if (window.L && window.L.heatLayer) return Promise.resolve();
  if (!heatPromise) {
    heatPromise = loadLeaflet().then(() => new Promise((resolve, reject) => {
      const script = document.createElement('script');
      script.src = `${BASE}/leaflet-heat/leaflet-heat.js${QUERY}`;
      script.onload = resolve;
      script.onerror = () => {
        script.remove();
        heatPromise = null;
        reject(new Error('Leaflet.heat could not be loaded'));
      };
      document.head.appendChild(script);
    }));
  }
  return heatPromise;
}

// Leaflet's CSS has to live inside the card (Home Assistant uses Shadow DOM).
export function leafletCss() {
  return `<link rel="stylesheet" data-whereabouts-leaflet href="${BASE}/leaflet/leaflet.css">`;
}

export function waitForCss(root) {
  const link = root.querySelector('link[data-whereabouts-leaflet]');
  return new Promise((resolve) => {
    if (!link || link.sheet) return resolve();
    link.addEventListener('load', () => resolve(), { once: true });
    link.addEventListener('error', () => resolve(), { once: true });
  });
}

// --- map tiles ----------------------------------------------------------------
export function isDark(hass, style) {
  if (style === 'dark') return true;
  if (style === 'light') return false;
  const themes = hass && hass.themes;
  if (themes && typeof themes.darkMode === 'boolean') return themes.darkMode;
  return window.matchMedia('(prefers-color-scheme: dark)').matches;
}

// Light or dark of the map: always like Home Assistant. A card's own
// "map_style" (card editor) wins.
export function mapDark(hass, config) {
  return isDark(hass, (config && config.map_style) || 'auto');
}

// Replaces the tile layers of `map` (the array `layers` is changed in place
// and returned). If the chosen provider delivers no tiles at all (e.g. the
// CARTO key was blocked), the map falls back: CARTO -> Esri -> OpenStreetMap.
// `notice(text)`: shows a hint (administrators only), or nothing.
export const FALLBACK = { carto: 'esri', esri: 'osm' };

// CARTO raster styles: our name -> path of the tile URL
export const CARTO_STYLES = {
  voyager: 'rastertiles/voyager',
  voyager_nolabels: 'rastertiles/voyager_nolabels',
  positron: 'light_all',
  positron_nolabels: 'light_nolabels',
  dark_matter: 'dark_all',
  dark_matter_nolabels: 'dark_nolabels',
};

export function setTiles(map, layers, config, dark, container, notice) {
  const L = window.L;
  layers.splice(0).forEach((layer) => map.removeLayer(layer));
  const oldHint = container.querySelector('.wa-ersatz');
  if (oldHint) oldHint.remove();
  // OpenStreetMap refuses tiles without a Referer (Home Assistant sends none by default).
  const add = (url, options) => {
    // capture: tiles must be readable for the map picture (CORS).
    const extra = config.capture ? { crossOrigin: 'anonymous' } : {};
    const layer = L.tileLayer(url, { referrerPolicy: 'strict-origin-when-cross-origin', ...extra, ...options }).addTo(map);
    layers.push(layer);
    return layer;
  };
  container.style.background = dark ? '#262626' : '#f2efe9';
  container.classList.toggle('wa-osm-dark', false);
  container.classList.toggle('wa-dark', dark);
  let tiles = config.tiles || 'esri';
  if (tiles === 'carto' && !config.carto_api_key) tiles = 'esri'; // no key: Esri needs none
  let main;
  if (tiles === 'carto') {
    // CARTO delivers tiles with a key only up to zoom 18 -> scale up above.
    const style = CARTO_STYLES[dark ? config.carto_dark : config.carto_light] || (dark ? 'dark_all' : 'rastertiles/voyager');
    main = add(`https://{s}.basemaps.cartocdn.com/${style}/{z}/{x}/{y}{r}.png?key=${encodeURIComponent(config.carto_api_key)}`, {
      attribution: '&copy; OpenStreetMap &copy; CARTO', subdomains: 'abcd', maxNativeZoom: 18, maxZoom: 20,
    });
  } else if (tiles === 'osm') {
    main = add('https://tile.openstreetmap.org/{z}/{x}/{y}.png', {
      attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>', maxNativeZoom: 19, maxZoom: 20,
    });
    // OpenStreetMap has no dark style: darken the tiles with a filter.
    container.classList.toggle('wa-osm-dark', dark);
  } else if (dark) {
    main = add('https://server.arcgisonline.com/ArcGIS/rest/services/Canvas/World_Dark_Gray_Base/MapServer/tile/{z}/{y}/{x}', {
      attribution: 'Tiles &copy; Esri &mdash; Esri, HERE, Garmin, &copy; OpenStreetMap', maxNativeZoom: 16, maxZoom: 20,
    });
    add('https://server.arcgisonline.com/ArcGIS/rest/services/Canvas/World_Dark_Gray_Reference/MapServer/tile/{z}/{y}/{x}', {
      maxNativeZoom: 16, maxZoom: 20,
    });
  } else {
    main = add('https://server.arcgisonline.com/ArcGIS/rest/services/World_Street_Map/MapServer/tile/{z}/{y}/{x}', {
      attribution: 'Tiles &copy; Esri &mdash; Esri, HERE, Garmin, &copy; OpenStreetMap', maxNativeZoom: 19, maxZoom: 20,
    });
  }
  // Only a provider that delivers nothing at all is replaced - single missing
  // tiles (bad network) are not enough.
  let loaded = 0;
  let failed = 0;
  main.on('tileload', () => { loaded += 1; });
  main.on('tileerror', () => {
    failed += 1;
    const next = FALLBACK[tiles];
    if (loaded || failed < 6 || !next || !navigator.onLine || !layers.includes(main)) return;
    setTiles(map, layers, { ...config, tiles: next }, dark, container, notice);
    if (notice) notice(tiles, next);
  });
  return layers;
}

// CSS shared by both cards for the map itself.
export const MAP_CSS = `
  .leaflet-container { font: inherit; }
  /* No hairlines between tiles at browser zoom != 100 % */
  .leaflet-tile-container img.leaflet-tile { mix-blend-mode: plus-lighter; }
  .leaflet-tile-pane, .leaflet-tile-container { isolation: isolate; }
  .wa-osm-dark .leaflet-tile-pane { filter: invert(1) hue-rotate(180deg) brightness(.9) contrast(.9); }
  .zonen-name { background: transparent; border: none; box-shadow: none; font-weight: 600;
                color: #555; text-shadow: 0 0 3px #fff, 0 0 3px #fff; padding: 0; }
  .wa-dark .zonen-name { color: #ddd; text-shadow: 0 0 3px #000, 0 0 3px #000; }
  .zonen-name::before { display: none; }
  .zonen-aus .zonen-name { display: none; }
  .wa-ersatz { position: absolute; left: 50%; bottom: 8px; transform: translateX(-50%); z-index: 900; max-width: calc(100% - 140px);
               padding: 6px 12px; border-radius: 8px; font-size: 12px; line-height: 1.4; text-align: center;
               background: rgba(0,0,0,.72); color: #fff; pointer-events: none; }
  @media (max-width: 640px) {
    /* Narrow: controls bottom left stay above the licence line */
    .leaflet-bottom.leaflet-left { bottom: 16px; }
  }
  .leaflet-bar a.wa-uebersicht, .leaflet-bar a.wa-zahnrad { display: flex; align-items: center; justify-content: center; }
  .leaflet-bar a.wa-uebersicht svg, .leaflet-bar a.wa-zahnrad svg { width: 18px; height: 18px; fill: currentColor; }
  /* Dark map: controls, licence line and popups dark too */
  .wa-dark .leaflet-bar { border-color: rgba(255,255,255,.18); }
  .wa-dark .leaflet-bar a, .wa-dark .leaflet-bar a:hover { background: #2b2d30; color: #e8e8e8; border-bottom-color: #44474b; }
  .wa-dark .leaflet-bar a:hover { background: #383b3f; }
  .wa-dark .leaflet-bar a.leaflet-disabled { background: #232527; color: #6b6e72; }
  .wa-dark .leaflet-control-attribution { background: rgba(32,33,36,.75); color: #bbb; }
  .wa-dark .leaflet-control-attribution a { color: #8ab4f8; }
  .wa-dark .leaflet-popup-content-wrapper, .wa-dark .leaflet-popup-tip { background: #2b2d30; color: #e8e8e8; }
`;

// Button bottom right above the zoom buttons: back to the overview of everything
// shown (not "my location"). Added after the zoom control, so Leaflet puts it on top.
const FIT_ICON = 'M17 4h3a2 2 0 0 1 2 2v2h-2V6h-3V4M4 8V6h3V4H4a2 2 0 0 0-2 2v2h2m16 8v2h-3v2h3a2 2 0 0 0 2-2v-2h-2M7 18H4v-2H2v2a2 2 0 0 0 2 2h3v-2M18 8H6v8h12V8m-2 6H8v-4h8v4Z';
export function overviewControl(map, title, onClick) {
  const L = window.L;
  const control = L.control({ position: 'bottomright' });
  control.onAdd = () => {
    const bar = L.DomUtil.create('div', 'leaflet-bar leaflet-control');
    const a = L.DomUtil.create('a', 'wa-uebersicht', bar);
    a.href = '#';
    a.title = title;
    a.setAttribute('role', 'button');
    a.setAttribute('aria-label', title);
    a.innerHTML = `<svg viewBox="0 0 24 24" aria-hidden="true"><path d="${FIT_ICON}"/></svg>`;
    L.DomEvent.disableClickPropagation(bar);
    L.DomEvent.on(a, 'click', (ev) => { L.DomEvent.preventDefault(ev); onClick(); });
    return bar;
  };
  return control.addTo(map);
}

// Administrators: a way to the settings when the dashboard or its settings view is
// hidden (above the overview button). Kept in step with the info by updateGear().
const GEAR_ICON = 'M12 15.5A3.5 3.5 0 0 1 8.5 12 3.5 3.5 0 0 1 12 8.5a3.5 3.5 0 0 1 3.5 3.5 3.5 3.5 0 0 1-3.5 3.5m7.43-2.53c.04-.32.07-.64.07-.97 0-.33-.03-.66-.07-1l2.11-1.63c.19-.15.24-.42.12-.64l-2-3.46c-.12-.22-.39-.31-.61-.22l-2.49 1c-.52-.39-1.06-.73-1.69-.98l-.37-2.65A.506.506 0 0 0 14 2h-4c-.25 0-.46.18-.5.42l-.37 2.65c-.63.25-1.17.59-1.69.98l-2.49-1c-.22-.09-.49 0-.61.22l-2 3.46c-.13.22-.07.49.12.64L4.57 11c-.04.34-.07.67-.07 1 0 .33.03.65.07.97l-2.11 1.66c-.19.15-.25.42-.12.64l2 3.46c.12.22.39.3.61.22l2.49-1.01c.52.4 1.06.74 1.69.99l.37 2.65c.04.24.25.42.5.42h4c.25 0 .46-.18.5-.42l.37-2.65c.63-.26 1.17-.59 1.69-.99l2.49 1.01c.22.08.49 0 .61-.22l2-3.46c.12-.22.07-.49-.12-.64l-2.11-1.66Z';
export function gearNeeded(info) {
  if (!info || !info.is_admin) return false;
  const settings = info.settings || {};
  return info.panel_shown === false || settings.view_settings === false;
}
export function updateGear(map, holder, info, title) {
  const L = window.L;
  const want = !!(map && gearNeeded(info));
  if (!want) {
    if (holder.gear) { holder.gear.remove(); holder.gear = null; }
    return;
  }
  if (holder.gear) return;
  const control = L.control({ position: 'bottomright' });
  control.onAdd = () => {
    const bar = L.DomUtil.create('div', 'leaflet-bar leaflet-control');
    const a = L.DomUtil.create('a', 'wa-zahnrad', bar);
    a.href = `${(info && info.panel_url) || '/whereabouts'}/settings`;
    a.title = title;
    a.setAttribute('aria-label', title);
    a.innerHTML = `<svg viewBox="0 0 24 24" aria-hidden="true"><path d="${GEAR_ICON}"/></svg>`;
    L.DomEvent.disableClickPropagation(bar);
    L.DomEvent.on(a, 'click', (ev) => {
      L.DomEvent.preventDefault(ev);
      history.pushState(null, '', a.getAttribute('href'));
      window.dispatchEvent(new CustomEvent('location-changed'));
    });
    return bar;
  };
  holder.gear = control.addTo(map);
}

// Narrow screens: licence line without "Leaflet", so it fits next to the legend.
// (The map services' attribution itself always stays.)
export function compactAttribution(map) {
  const control = map && map.attributionControl;
  if (!control || !window.matchMedia) return;
  const full = control.options.prefix;
  const narrow = window.matchMedia('(max-width: 640px)');
  const apply = () => control.setPrefix(narrow.matches ? false : full);
  apply();
  if (narrow.addEventListener) narrow.addEventListener('change', apply);
}

// Run fn once the element really has a size (a view that is just being shown
// again has none for a moment). Gives up after a few seconds.
export function whenSized(el, fn, tries = 100) {
  if (!el) return;
  if (el.isConnected && el.clientWidth > 0 && el.clientHeight > 0) { fn(); return; }
  if (tries <= 0) return;
  requestAnimationFrame(() => setTimeout(() => whenSized(el, fn, tries - 1), 30));
}

// Hint on the map that the chosen map service failed (for administrators).
export function fallbackNotice(container, t) {
  return (from, to) => {
    let hint = container.querySelector('.wa-ersatz');
    if (!hint) {
      hint = document.createElement('div');
      hint.className = 'wa-ersatz';
      container.appendChild(hint);
    }
    const name = { esri: 'Esri', osm: 'OpenStreetMap', carto: 'CARTO' };
    hint.textContent = t(from === 'carto' ? 'tiles_fallback_carto' : 'tiles_fallback', { from: name[from], to: name[to] });
  };
}

// --- zones (both cards) -----------------------------------------------------------
export function zoneStates(hass, config) {
  if (!config.show_zones) return [];
  const states = hass.states;
  const hidden = new Set(config.hidden_zones || []);
  return Object.keys(states).filter((id) => id.startsWith('zone.') && !hidden.has(id)).map((id) => states[id])
    .filter((z) => z.attributes && !z.attributes.passive
      && Number.isFinite(Number(z.attributes.latitude)) && Number.isFinite(Number(z.attributes.longitude)));
}

export function zoneSignature(hass, config) {
  return [config.zone_color_home, config.zone_color, JSON.stringify(config.zone_colors || {}), ...zoneStates(hass, config).map((z) => {
    const a = z.attributes;
    return [z.entity_id, a.latitude, a.longitude, a.radius, a.friendly_name].join('|');
  })].join(';');
}

// Draws the zones as circles with their names; returns the new layer.
export function drawZones(map, oldLayer, hass, config, t) {
  const L = window.L;
  if (oldLayer) map.removeLayer(oldLayer);
  const layer = L.layerGroup().addTo(map);
  zoneStates(hass, config).forEach((z) => {
    const a = z.attributes;
    const home = z.entity_id === 'zone.home';
    const base = home ? safeColor(config.zone_color_home, '#2E7D32') : safeColor(config.zone_color, '#EF6C00');
    const color = safeColor((config.zone_colors || {})[z.entity_id], base);
    L.circle([Number(a.latitude), Number(a.longitude)], {
      radius: Number(a.radius) || 100, color, weight: 1.5, opacity: 0.7, fillColor: color, fillOpacity: 0.1, interactive: false,
    }).addTo(layer).bindTooltip(escapeHtml(home ? t('home') : (a.friendly_name || z.entity_id)), {
      permanent: true, direction: 'center', offset: [0, 14], className: 'zonen-name',
    });
  });
  return layer;
}

// 0.9.0: own places. A stay on the way inside a place valid on that day gets its name (zones always win:
// only stays outside every zone are "not_home"); of several places the nearest (measured in its radius) wins.
export function placeValid(place, from, to = from) {
  return (!place.valid_from || place.valid_from <= to) && (!place.valid_to || from <= place.valid_to);
}

export function placeFor(places, person, date, lat, lon, state = 'not_home') {
  if (state !== 'not_home' || !Array.isArray(places) || !places.length) return '';
  const la = Number(lat);
  const lo = Number(lon);
  if (lat == null || lon == null || !Number.isFinite(la) || !Number.isFinite(lo)) return '';
  let best = '';
  let bestShare = 2;
  places.forEach((place) => {
    if (place.persons && place.persons.length && !place.persons.includes(person)) return;
    if (!placeValid(place, date)) return;
    const share = distanceM(la, lo, Number(place.latitude), Number(place.longitude)) / Math.max(1, Number(place.radius) || 1);
    if (share <= 1 && share < bestShare) { best = place.name; bestShare = share; }
  });
  return best;
}

// The circles of the places valid in the period (dashed, so they differ from zones); returns the new layer.
export function drawPlaces(map, oldLayer, places, from, to, persons, color) {
  const L = window.L;
  if (oldLayer) map.removeLayer(oldLayer);
  const layer = L.layerGroup().addTo(map);
  (places || []).filter((place) => placeValid(place, from, to)
    && (!place.persons || !place.persons.length || place.persons.some((p) => persons.includes(p)))).forEach((place) => {
    const c = safeColor(color, '#7B1FA2');
    L.circle([Number(place.latitude), Number(place.longitude)], {
      radius: Number(place.radius) || 100, color: c, weight: 1.5, opacity: 0.8, dashArray: '6 5', fillColor: c, fillOpacity: 0.06, interactive: false,
    }).addTo(layer).bindTooltip(escapeHtml(place.name), {
      permanent: true, direction: 'center', offset: [0, 14], className: 'zonen-name',
    });
  });
  return layer;
}

// Zone names only from a zoom level on (class on the map container).
export function watchZoneNames(map, container, config) {
  const apply = () => container.classList.toggle('zonen-aus', map.getZoom() < Number(config.zone_names_zoom || 14));
  map.on('zoomend', apply);
  apply();
}

// Several cards share one style scope in Home Assistant (no Shadow DOM per
// card here, Leaflet needs the light DOM) - so every rule is prefixed with the
// card's root selector. Handles @media blocks; @keyframes stay global.
export function scopeCss(css, scope) {
  let out = '';
  let i = 0;
  const text = css.replace(/\/\*[\s\S]*?\*\//g, '');
  while (i < text.length) {
    const open = text.indexOf('{', i);
    if (open < 0) { out += text.slice(i); break; }
    const head = text.slice(i, open).trim();
    // find the matching closing brace
    let depth = 1;
    let j = open + 1;
    while (j < text.length && depth) { if (text[j] === '{') depth += 1; else if (text[j] === '}') depth -= 1; j += 1; }
    const body = text.slice(open + 1, j - 1);
    if (head.startsWith('@media') || head.startsWith('@supports')) out += `${head} { ${scopeCss(body, scope)} }\n`;
    else if (head.startsWith('@')) out += `${head} {${body}}\n`;
    else {
      const selectors = head.split(',').map((sel) => sel.trim()).filter(Boolean)
        .map((sel) => (sel.startsWith(scope) ? sel : `${scope} ${sel}`));
      out += `${selectors.join(', ')} {${body}}\n`;
    }
    i = j;
  }
  return out;
}

// --- persons ----------------------------------------------------------------
export function allPersonIds(hass) {
  return Object.keys((hass && hass.states) || {}).filter((id) => id.startsWith('person.')).sort();
}

export function personSettings(config, entityId) {
  return ((config && config.person_settings) || {})[entityId] || {};
}

export function personColor(hass, config, entityId) {
  const own = personSettings(config, entityId).color;
  if (own) return own;
  const index = allPersonIds(hass).indexOf(entityId);
  return PALETTE[(index < 0 ? 0 : index) % PALETTE.length];
}

// In which map a person appears ("both" | "live" | "history")
export function showsIn(config, entityId, kind) {
  const where = personSettings(config, entityId).show_in || 'both';
  return where === 'both' || where === kind;
}

// Picture: own URL from the card settings, otherwise the person's picture.
export function personPicture(hass, config, entityId) {
  const own = safeUrl(personSettings(config, entityId).picture);
  if (own) return own;
  const st = hass && hass.states[entityId];
  return safeUrl(st && st.attributes.entity_picture) || '';
}

// Only paths on this Home Assistant and http(s) addresses (they end up in CSS url()).
export function safeUrl(value) {
  if (typeof value !== 'string') return '';
  const url = value.trim();
  if (!url || /["'\\()<>\s]/.test(url)) return '';
  if (url.startsWith('/') && !url.startsWith('//')) return url;
  return /^https?:\/\//i.test(url) ? url : '';
}

export function personName(hass, config, entityId) {
  const own = personSettings(config, entityId).name;
  if (own) return own;
  const st = hass && hass.states[entityId];
  return (st && st.attributes.friendly_name) || entityId.split('.')[1];
}

// --- positions --------------------------------------------------------------
export function distanceM(lat1, lon1, lat2, lon2) {
  const r = 6371000;
  const rad = Math.PI / 180;
  const dLat = (lat2 - lat1) * rad;
  const dLon = (lon2 - lon1) * rad;
  const h = Math.sin(dLat / 2) ** 2 + Math.cos(lat1 * rad) * Math.cos(lat2 * rad) * Math.sin(dLon / 2) ** 2;
  return 2 * r * Math.asin(Math.sqrt(Math.min(1, h)));
}

const num = (v) => (v === null || v === undefined || v === '' ? NaN : Number(v));

export function zoneFor(states, name) {
  if (name === 'home') return states['zone.home'];
  return Object.keys(states).filter((id) => id.startsWith('zone.')).map((id) => states[id])
    .find((z) => z.attributes && z.attributes.friendly_name === name);
}

// Position of a person - the same rule the integration uses when recording:
// own coordinates; otherwise (e.g. a Wi-Fi tracker is the source) the GPS
// tracker if it lies inside the current zone, else the zone centre; away
// without zone: the GPS tracker.
export function position(states, st) {
  const a = st.attributes || {};
  const lat = num(a.latitude);
  const lon = num(a.longitude);
  if (Number.isFinite(lat) && Number.isFinite(lon)) return { lat, lon, accuracy: num(a.gps_accuracy) || 0 };
  const gpsId = (a.device_trackers || []).find((id) => states[id] && states[id].attributes.source_type === 'gps');
  const gps = gpsId ? states[gpsId].attributes : {};
  const glat = num(gps.latitude);
  const glon = num(gps.longitude);
  const gpsOk = Number.isFinite(glat) && Number.isFinite(glon);
  const zone = st.state !== 'not_home' ? zoneFor(states, st.state) : null;
  if (zone) {
    const zlat = num(zone.attributes.latitude);
    const zlon = num(zone.attributes.longitude);
    if (!Number.isFinite(zlat) || !Number.isFinite(zlon)) return null;
    const radius = (num(zone.attributes.radius) || 100) + (num(gps.gps_accuracy) || 0);
    if (gpsOk && distanceM(glat, glon, zlat, zlon) <= radius) return { lat: glat, lon: glon, accuracy: num(gps.gps_accuracy) || 0 };
    return { lat: zlat, lon: zlon, accuracy: 0 };
  }
  return gpsOk ? { lat: glat, lon: glon, accuracy: num(gps.gps_accuracy) || 0 } : null;
}

// The phone's geocoded location sensor (Companion app): a sensor on the same
// device as one of the person's trackers that carries address attributes.
export function findAddressSensor(hass, personState) {
  const entities = hass.entities || {};
  const trackers = (personState && personState.attributes.device_trackers) || [];
  for (const trackerId of trackers) {
    const device = entities[trackerId] && entities[trackerId].device_id;
    if (!device) continue;
    const match = Object.values(entities).find((e) => {
      if (e.device_id !== device || !e.entity_id.startsWith('sensor.')) return false;
      const st = hass.states[e.entity_id];
      const a = (st && st.attributes) || {};
      return ('Location' in a || 'location' in a) && ('Locality' in a || 'locality' in a || 'Thoroughfare' in a || 'thoroughfare' in a);
    });
    if (match) return match.entity_id;
  }
  return null;
}

// "Street No, City[, Country]" - the country only outside the country Home Assistant is set to.
export function phoneAddress(hass, sensorId) {
  const st = sensorId && hass.states[sensorId];
  if (!st) return '';
  const a = st.attributes || {};
  const value = (...names) => {
    for (const n of names) {
      const v = a[n];
      if (v !== undefined && v !== null && v !== '' && v !== 'null' && v !== 'N/A') return String(v);
    }
    return '';
  };
  const street = [value('thoroughfare', 'Thoroughfare'), value('sub_thoroughfare', 'Sub Thoroughfare')].filter(Boolean).join(' ');
  const city = value('locality', 'Locality') || value('sub_locality', 'Sub Locality');
  const parts = [street, city].filter(Boolean);
  const code = value('iso_country_code', 'ISO Country Code').toUpperCase();
  const country = value('country', 'Country');
  const home = ((hass.config && hass.config.country) || '').toUpperCase();
  if (country && code !== home) parts.push(country);
  if (parts.length) return parts.join(', ');
  return st.state && !['unknown', 'unavailable'].includes(st.state) ? st.state.split('\n').map((s) => s.trim()).filter(Boolean).join(', ') : '';
}

// --- texts --------------------------------------------------------------------
export function placeText(t, state) {
  if (state === 'home') return t('home');
  if (state === 'not_home') return t('not_home');
  if (!state || state === 'unknown' || state === 'unavailable') return t('unknown');
  return state;
}

export function clock(hass, date, seconds = false) {
  const options = { hour: '2-digit', minute: '2-digit' };
  if (seconds) options.second = '2-digit';
  return date.toLocaleTimeString(language(hass), options);
}

// --- time zones (0.7) ------------------------------------------------------
// Stored times are Home Assistant's local time with their UTC offset ("+01:00").
// A place in another time zone (IANA name) also shows its local time.
export function offsetSeconds(text) {
  const m = /^([+-])(\d{2}):?(\d{2})$/.exec(String(text || ''));
  if (!m) return null;
  const seconds = Number(m[2]) * 3600 + Number(m[3]) * 60;
  return m[1] === '-' ? -seconds : seconds;
}

// Milliseconds of a stored time, or null without a valid offset
export function storedInstant(date, clock, offset) {
  const shift = offsetSeconds(offset);
  const d = /^(\d{4})-(\d{2})-(\d{2})$/.exec(String(date || ''));
  const c = /^(\d{2}):(\d{2})(?::(\d{2}))?/.exec(String(clock || ''));
  if (shift === null || !d || !c) return null;
  return Date.UTC(Number(d[1]), Number(d[2]) - 1, Number(d[3]), Number(c[1]), Number(c[2]), Number(c[3] || 0)) - shift * 1000;
}

const ZONE_FORMATS = new Map();
// { date: 'YYYY-MM-DD', time: 'HH:MM' } of a moment in a time zone; null if the zone is unknown
export function zoneParts(ms, zone) {
  if (!zone || ms === null || ms === undefined) return null;
  let format = ZONE_FORMATS.get(zone);
  if (format === undefined) {
    try {
      format = new Intl.DateTimeFormat('en-CA', { timeZone: zone, year: 'numeric', month: '2-digit', day: '2-digit', hour: '2-digit', minute: '2-digit', hourCycle: 'h23' });
    } catch (err) {
      format = null;
    }
    ZONE_FORMATS.set(zone, format);
  }
  if (!format) return null;
  const p = {};
  format.formatToParts(new Date(ms)).forEach((x) => { p[x.type] = x.value; });
  return { date: `${p.year}-${p.month}-${p.day}`, time: `${p.hour === '24' ? '00' : p.hour}:${p.minute}` };
}

// Short name of a time zone at a moment ("UTC-5", "EST"…)
export function zoneLabel(hass, zone, ms) {
  try {
    const part = new Intl.DateTimeFormat(language(hass), { timeZone: zone, timeZoneName: 'short' })
      .formatToParts(new Date(ms)).find((x) => x.type === 'timeZoneName');
    if (part && part.value) return part.value.replace(/^GMT(?=[+-−])/, 'UTC');
  } catch (err) {
    // unknown zone: no label
  }
  return zone;
}

// Times of a place in another time zone, following the setting "time_display":
// haText as it is ("ha", or the place has the same time as Home Assistant),
// only the local time ("local") or both ("both", default). moments: milliseconds
// (start and end); haDate: the day the entry belongs to (Home Assistant's day).
export function withLocalTime(hass, t, mode, haText, moments, zone, haDate = '') {
  if (mode === 'ha' || !zone) return haText;
  const home = hass && hass.config && hass.config.time_zone;
  const times = moments.filter((ms) => ms !== null && ms !== undefined);
  if (!times.length) return haText;
  const local = times.map((ms) => zoneParts(ms, zone));
  if (local.some((x) => !x)) return haText;
  const own = times.map((ms) => zoneParts(ms, home));
  const differs = local.some((x, i) => !own[i] || x.time !== own[i].time || x.date !== own[i].date);
  if (!differs) return haText;
  const day = haDate || (own[0] && own[0].date) || '';
  const lang = language(hass);
  const dayText = (value) => {
    const [y, m, d] = value.split('-').map(Number);
    return new Date(Date.UTC(y, m - 1, d)).toLocaleDateString(lang, { weekday: 'short', day: '2-digit', month: '2-digit', timeZone: 'UTC' });
  };
  const pieces = local.map((x) => (x.date !== day ? `${dayText(x.date)}, ${x.time}` : x.time));
  const span = pieces.length > 1 && pieces[1] !== pieces[0] ? `${pieces[0]} – ${pieces[1]}` : pieces[0];
  const text = t('local_time', { time: span, zone: zoneLabel(hass, zone, times[0]) });
  return mode === 'local' ? text : `${haText} · ${text}`;
}

export function sinceText(hass, t, iso) {
  const dt = new Date(iso);
  if (Number.isNaN(dt.getTime())) return '–';
  const same = (a, b) => a.toDateString() === b.toDateString();
  const time = t('time', { time: clock(hass, dt) });
  if (same(dt, new Date())) return time;
  if (same(dt, new Date(Date.now() - 86400000))) return t('yesterday', { time });
  return `${dt.toLocaleDateString(language(hass), { day: '2-digit', month: '2-digit' })} ${time}`;
}

// How current shown data is: "2 minutes ago", from one hour on the time,
// then "yesterday 14:05", older ones with the full date.
export function standText(hass, t, date) {
  const dt = date instanceof Date ? date : new Date(date);
  if (Number.isNaN(dt.getTime())) return '–';
  const minutes = Math.floor((Date.now() - dt.getTime()) / 60000);
  if (minutes < 1) return t('just_now');
  if (minutes < 60) return minutes === 1 ? t('minute_ago') : t('minutes_ago', { n: minutes });
  const time = t('time', { time: clock(hass, dt) });
  const same = (a, b) => a.toDateString() === b.toDateString();
  if (same(dt, new Date())) return time;
  if (same(dt, new Date(Date.now() - 86400000))) return t('yesterday', { time });
  return `${dt.toLocaleDateString(language(hass), { day: '2-digit', month: '2-digit', year: 'numeric' })} ${time}`;
}

export function agoText(t, iso) {
  const dt = new Date(iso);
  if (Number.isNaN(dt.getTime())) return '–';
  const s = Math.max(0, Math.round((Date.now() - dt.getTime()) / 1000));
  if (s < 60) return t('just_now');
  const m = Math.round(s / 60);
  if (m < 60) return m === 1 ? t('minute_ago') : t('minutes_ago', { n: m });
  const h = Math.round(m / 60);
  if (h < 24) return h === 1 ? t('hour_ago') : t('hours_ago', { n: h });
  const d = Math.round(h / 24);
  return d === 1 ? t('day_ago') : t('days_ago', { n: d });
}

export const MAP_APPS = ['google', 'apple', 'osm', 'waze', 'here'];

export function mapLink(kind, lat, lon) {
  const la = lat.toFixed(6);
  const lo = lon.toFixed(6);
  const q = `${la},${lo}`;
  if (kind === 'none') return '';
  if (kind === 'apple') return `https://maps.apple.com/?ll=${q}&q=${encodeURIComponent(q)}`;
  if (kind === 'osm') return `https://www.openstreetmap.org/?mlat=${la}&mlon=${lo}#map=17/${la}/${lo}`;
  if (kind === 'waze') return `https://www.waze.com/ul?ll=${encodeURIComponent(q)}&navigate=no`;
  if (kind === 'here') return `https://share.here.com/l/${q}`;
  if (kind === 'geo') return `geo:${q}?q=${q}`;
  return `https://www.google.com/maps/search/?api=1&query=${encodeURIComponent(q)}`;
}

function platform() {
  const ua = navigator.userAgent || '';
  if (/iPad|iPhone|iPod/.test(ua) || (/Macintosh/.test(ua) && navigator.maxTouchPoints > 1)) return 'ios';
  if (/Android/.test(ua)) return 'android';
  return 'other';
}

function touchDevice() {
  return window.matchMedia && window.matchMedia('(pointer: coarse)').matches;
}

// Map apps offered in the chooser: the chosen ones (default Apple + Google),
// never Apple Maps on Android; the preferred one first.
export function chooserApps(preferred, chosen, os = platform()) {
  let apps = (Array.isArray(chosen) && chosen.length ? chosen : ['apple', 'google']).filter((a) => MAP_APPS.includes(a));
  if (os === 'android') apps = apps.filter((a) => a !== 'apple');
  const order = os === 'ios' ? ['apple', 'google', 'waze', 'osm', 'here'] : ['google', 'apple', 'waze', 'osm', 'here'];
  apps.sort((x, y) => order.indexOf(x) - order.indexOf(y));
  if (apps.includes(preferred)) apps = [preferred, ...apps.filter((a) => a !== preferred)];
  return apps;
}

// Fills an <a> for coordinates: link to the preferred map. On phones and
// tablets a tap asks which app opens them (if switched on); with only one app
// left, that one opens directly.
export function bindMapLink(a, config, t, lat, lon) {
  const kind = config.map_link || 'google';
  let href = mapLink(kind, lat, lon);
  const asking = Boolean(href) && config.map_link_choice !== false && touchDevice();
  const apps = asking ? chooserApps(kind, config.map_link_apps) : [];
  // Only one app left: a normal link to it (a real tap on a link opens the app on
  // iPhone; opening it from script would only open the browser).
  if (apps.length === 1) href = mapLink(apps[0], lat, lon);
  if (href) { a.href = href; a.target = '_blank'; a.rel = 'noopener noreferrer'; } else a.removeAttribute('href');
  a.onclick = (e) => {
    if (apps.length < 2) return;
    e.preventDefault();
    showMapChooser(t, lat, lon, kind, apps);
  };
}

const CHOOSER_CSS = `
  .wa-chooser { position: fixed; inset: 0; z-index: 10000; display: flex; align-items: flex-end; justify-content: center;
                background: rgba(0,0,0,0); transition: background .2s; font-family: var(--paper-font-body1_-_font-family, system-ui, sans-serif); }
  .wa-chooser.offen { background: rgba(0,0,0,.35); }
  .wa-chooser .blatt { width: min(420px, 100%); box-sizing: border-box; margin: 0 8px calc(8px + env(safe-area-inset-bottom));
                       background: var(--card-background-color, #fff); color: var(--primary-text-color, #222);
                       border-radius: 16px; padding: 8px 0; box-shadow: 0 6px 30px rgba(0,0,0,.3);
                       transform: translateY(110%); transition: transform .25s cubic-bezier(.2,.8,.2,1); }
  .wa-chooser.offen .blatt { transform: none; }
  .wa-chooser .titel { padding: 10px 18px 6px; font-size: 13px; color: var(--secondary-text-color, #666); }
  .wa-chooser a, .wa-chooser button { display: block; width: 100%; box-sizing: border-box; padding: 14px 18px; font: inherit; font-size: 16px;
                                      text-align: left; color: inherit; text-decoration: none; background: none; border: none; cursor: pointer; }
  .wa-chooser a:active, .wa-chooser button:active { background: rgba(127,127,127,.15); }
  .wa-chooser button.abbrechen { margin-top: 4px; border-top: 1px solid var(--divider-color, rgba(0,0,0,.12)); text-align: center;
                                 color: var(--primary-color, #03a9f4); font-weight: 600; }
`;

export function showMapChooser(t, lat, lon, preferred, apps = null) {
  if (!document.getElementById('wa-chooser-css')) {
    const style = document.createElement('style');
    style.id = 'wa-chooser-css';
    style.textContent = CHOOSER_CSS;
    document.head.appendChild(style);
  }
  const box = document.createElement('div');
  box.className = 'wa-chooser';
  box.innerHTML = `<div class="blatt" role="dialog" aria-label="${escapeHtml(t('open_with'))}">
      <div class="titel">${escapeHtml(t('open_with'))}</div>
      ${(apps || chooserApps(preferred)).map((app) => `<a href="${escapeHtml(mapLink(app, lat, lon))}" target="_blank" rel="noopener noreferrer">${escapeHtml(t(`ed_link_${app}`))}</a>`).join('')}
      <button class="abbrechen" type="button">${escapeHtml(t('cancel'))}</button>
    </div>`;
  const close = () => { box.classList.remove('offen'); setTimeout(() => box.remove(), 250); };
  box.addEventListener('click', (e) => { if (e.target === box || e.target.closest('a, button')) close(); });
  document.body.appendChild(box);
  requestAnimationFrame(() => box.classList.add('offen'));
}

export function escapeHtml(text) {
  return String(text).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');
}

// Colours from the user's config end up in CSS - allow only real colour values.
export function safeColor(value, fallback) {
  return typeof value === 'string' && /^#[0-9a-fA-F]{3,8}$/.test(value) ? value : fallback;
}

// Is the card inside a panel view (one card filling the page)?
function inPanelView(el) {
  let node = el;
  for (let i = 0; node && i < 12; i += 1) {
    if (node.tagName === 'HUI-PANEL-VIEW') return true;
    node = node.parentElement || (node.getRootNode && node.getRootNode().host) || null;
  }
  return false;
}

// Height: full screen height (panel view) or a fixed height.
export function applyHeight(el, config) {
  const mode = config.height_mode || 'auto';
  if (mode === 'fill') { el.style.height = '100%'; return; } // sidebar page
  const panel = mode === 'auto' && inPanelView(el);
  if (panel) {
    el.style.height = CSS.supports('height', '100dvh') ? 'calc(100dvh - var(--header-height, 56px))' : 'calc(100vh - 56px)';
  } else if (mode === 'full') {
    // Exactly down to the bottom of the window, measured from where the card
    // starts (a sections view adds margins the card cannot know otherwise).
    const fit = () => {
      if (!el.isConnected) return;
      const top = el.getBoundingClientRect().top + (window.scrollY || 0);
      const viewport = window.visualViewport ? window.visualViewport.height : window.innerHeight;
      el.style.height = `${Math.max(300, Math.floor(viewport - top - 16))}px`;
    };
    el.style.height = CSS.supports('height', '100dvh') ? 'calc(100dvh - var(--header-height, 56px) - 32px)' : 'calc(100vh - 88px)';
    requestAnimationFrame(() => requestAnimationFrame(fit));
    if (!el._waFit) {
      el._waFit = fit;
      window.addEventListener('resize', () => el._waFit && el._waFit());
    }
  } else {
    el.style.height = `${Math.max(200, Number(config.height) || 450)}px`;
  }
}

// Configuration of a card: built-in defaults < the user's settings (settings
// page) < what is set in this card. Person settings are merged per person.
export function cardConfig(defaults, settings, raw, kind) {
  const own = { ...(settings || {}) };
  const interval = own[kind === 'live' ? 'live_refresh_interval' : 'history_refresh_interval'];
  const auto = own[kind === 'live' ? 'live_auto_refresh' : 'history_auto_refresh'];
  ['live_refresh_interval', 'history_refresh_interval', 'live_auto_refresh', 'history_auto_refresh',
    'view_live', 'view_history', 'view_settings', 'start_view'].forEach((key) => delete own[key]);
  if (interval) own.refresh_interval = interval;
  if (auto !== undefined) own.auto_refresh = auto;
  // Zones in this map?
  if (own.zones_in) own.show_zones = own.zones_in === 'both' || own.zones_in === kind;
  delete own.zones_in;
  // CARTO style of this map
  const map = kind === 'live' ? 'live' : 'history';
  if (own[`carto_${map}_light`]) own.carto_light = own[`carto_${map}_light`];
  if (own[`carto_${map}_dark`]) own.carto_dark = own[`carto_${map}_dark`];
  ['carto_live_light', 'carto_live_dark', 'carto_history_light', 'carto_history_dark'].forEach((key) => delete own[key]);
  if (!own.carto_api_key) delete own.carto_api_key;
  const persons = { ...(own.person_settings || {}) };
  Object.entries((raw && raw.person_settings) || {}).forEach(([id, entry]) => { persons[id] = { ...(persons[id] || {}), ...entry }; });
  const config = { ...DEFAULTS_MAP, ...defaults, ...own, ...(raw || {}), person_settings: persons };
  config.persons = raw && raw.persons && raw.persons.length ? raw.persons : (own.persons || []);
  return config;
}

// WCAG contrast ratio of two colours (1 … 21).
export function contrastRatio(a, b) {
  const lum = (hex) => {
    const m = /^#?([0-9a-f]{2})([0-9a-f]{2})([0-9a-f]{2})/i.exec(hex || '');
    if (!m) return null;
    const [r, g, bl] = [m[1], m[2], m[3]].map((h) => { const c = parseInt(h, 16) / 255; return c <= 0.03928 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4; });
    return 0.2126 * r + 0.7152 * g + 0.0722 * bl;
  };
  const la = lum(a);
  const lb = lum(b);
  if (la === null || lb === null) return 21;
  return (Math.max(la, lb) + 0.05) / (Math.min(la, lb) + 0.05);
}
// Lighter (amount > 0) or darker (amount < 0) version of a colour.
export function shade(color, amount) {
  const m = /^#?([0-9a-f]{2})([0-9a-f]{2})([0-9a-f]{2})/i.exec(color || '');
  if (!m) return color;
  const mix = (h) => {
    const v = parseInt(h, 16);
    const out = amount < 0 ? v * (1 + amount) : v + (255 - v) * amount;
    return Math.round(Math.max(0, Math.min(255, out))).toString(16).padStart(2, '0');
  };
  return `#${mix(m[1])}${mix(m[2])}${mix(m[3])}`;
}
// A colour used as text: as it is, or lighter/darker until it reads (3:1) on the background.
// The setting itself stays unchanged.
export function readableColor(color, background) {
  if (contrastRatio(color, background) >= 3) return color;
  const lighter = contrastRatio(background, '#000000') < contrastRatio(background, '#FFFFFF');
  for (let step = 0.1; step <= 1; step += 0.1) {
    const c = shade(color, lighter ? step : -step);
    if (contrastRatio(c, background) >= 3) return c;
  }
  return lighter ? '#FFFFFF' : '#000000';
}
// Background of cards: dark or light theme of Home Assistant.
export function cardBackground(hass) {
  return hass && hass.themes && hass.themes.darkMode ? '#1C1C1C' : '#FFFFFF';
}

// Below this contrast a pin, route or zone is hard to see on the map. Deliberately lower than
// WCAG's 3:1 for graphics: the pins have a white rim and shadow, and at 3:1 even the built-in
// colours (e.g. Home Assistant's zone orange) would be flagged.
export const MIN_MAP_CONTRAST = 2;

// Typical background of the map services (light / dark), for the contrast check.
export const MAP_BACKGROUNDS = { light: '#EDEAE4', dark: '#262626' };
// Text on a coloured background: black or white, whichever reads better.
export function textOn(color) {
  return contrastRatio(color, '#000000') >= contrastRatio(color, '#FFFFFF') ? '#000000' : '#FFFFFF';
}

// Perceived colour difference (CIE76 in Lab). Below ~25 two pins are hard to tell apart.
const toLab = (hex) => {
  const m = /^#?([0-9a-f]{2})([0-9a-f]{2})([0-9a-f]{2})/i.exec(hex || '');
  const rgb = m ? [parseInt(m[1], 16), parseInt(m[2], 16), parseInt(m[3], 16)] : null;
  if (!rgb) return null;
  const [r, g, b] = rgb.map((v) => { const c = v / 255; return c > 0.04045 ? ((c + 0.055) / 1.055) ** 2.4 : c / 12.92; });
  const f = (t) => (t > 0.008856 ? Math.cbrt(t) : 7.787 * t + 16 / 116);
  const x = f((r * 0.4124 + g * 0.3576 + b * 0.1805) / 0.95047);
  const y = f(r * 0.2126 + g * 0.7152 + b * 0.0722);
  const z = f((r * 0.0193 + g * 0.1192 + b * 0.9505) / 1.08883);
  return [116 * y - 16, 500 * (x - y), 200 * (y - z)];
};
const SIMILAR = 25;
export function similarColors(entries) {
  const pairs = [];
  entries.forEach((a, i) => entries.slice(i + 1).forEach((b) => {
    const la = toLab(a.color);
    const lb = toLab(b.color);
    if (la && lb && Math.hypot(la[0] - lb[0], la[1] - lb[1], la[2] - lb[2]) < SIMILAR) pairs.push([a.name, b.name]);
  }));
  return pairs;
}


// --- integration ---------------------------------------------------------------
// One subscription per page: the integration sends what the cards need
// (enabled cards, shown persons, the user's rights) at once and again
// whenever its options change - open cards follow without reloading.
const infoListeners = new Set();
let infoSubscription = null;
let lastInfo = null;

export function subscribeInfo(hass, listener) {
  infoListeners.add(listener);
  if (lastInfo) listener(lastInfo);
  if (!infoSubscription) {
    infoSubscription = hass.connection
      .subscribeMessage((info) => {
        lastInfo = info;
        infoListeners.forEach((l) => l(info));
      }, { type: 'whereabouts/subscribe' })
      .catch((err) => {
        // Integration not loaded at all (unknown command)
        console.warn('Whereabouts: integration not available', err);
        infoSubscription = null;
        lastInfo = { available: false };
        infoListeners.forEach((l) => l(lastInfo));
      });
  }
  return () => infoListeners.delete(listener);
}

export function messageHtml(text) {
  return `<ha-card><div style="padding:16px;color:var(--secondary-text-color)">${escapeHtml(text)}</div></ha-card>`;
}
