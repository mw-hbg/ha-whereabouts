// Whereabouts – settings page: own places (0.9.0, administrators).
// Part of settings-page.js, which loads all parts and puts them together.
//
// A place: name, centre with radius (chosen on a map), valid from / to (empty = open) and optionally persons
// (none = everybody). Only for showing and evaluating: a stay on the way inside a valid place shows its name.

export default (ctx, Base) => {
  const { esc, S } = ctx;

  return class extends Base {
    async _placesSection(box) {
      const t = this._t;
      const holder = document.createElement('div');
      holder.className = 'orte-liste';
      holder.innerHTML = `<p class="kat-text">${esc(t('loading'))}</p>`;
      box.appendChild(holder);
      try {
        const info = await this._hass.callWS({ type: 'whereabouts/info' });
        this._ownPlaces = info.places || [];
      } catch (err) {
        holder.innerHTML = `<p class="kat-text schlecht">${esc(t('load_failed'))}</p>`;
        return;
      }
      this._drawPlaceList(holder);
    }

    _placeValidity(place) {
      const t = this._t;
      const day = (s) => new Date(`${s}T12:00:00`).toLocaleDateString(S.language(this._hass), { day: '2-digit', month: '2-digit', year: 'numeric' });
      if (place.valid_from && place.valid_to) return t('place_valid_between', { from: day(place.valid_from), to: day(place.valid_to) });
      if (place.valid_from) return t('place_valid_since', { from: day(place.valid_from) });
      if (place.valid_to) return t('place_valid_until', { to: day(place.valid_to) });
      return t('place_valid_always');
    }

    _drawPlaceList(holder) {
      const t = this._t;
      const places = this._ownPlaces || [];
      const nameOf = (id) => (this._data.persons.find((p) => p.entity_id === id) || { name: id }).name;
      holder.innerHTML = `${places.length ? '' : `<p class="kat-text">${esc(t('places_none'))}</p>`}
        ${places.map((p) => `<div class="zeile orte-zeile" data-ort="${esc(p.id)}">
          <div class="orte-text"><div class="orte-name">${esc(p.name)}</div>
            <div class="orte-info">${esc(this._placeValidity(p))} · ${esc(t('place_radius', { m: p.radius }))} · ${esc(p.persons && p.persons.length ? p.persons.map(nameOf).join(', ') : t('place_everybody'))}</div></div>
          <button class="rund orte-bearbeiten" type="button" title="${esc(t('place_edit'))}" aria-label="${esc(t('place_edit'))}: ${esc(p.name)}"><ha-icon icon="mdi:pencil"></ha-icon></button>
          <button class="rund orte-loeschen" type="button" title="${esc(t('place_delete'))}" aria-label="${esc(t('place_delete'))}: ${esc(p.name)}"><ha-icon icon="mdi:delete-outline"></ha-icon></button>
        </div>`).join('')}
        <div class="orte-fuss"><button class="knopf orte-neu" type="button"><ha-icon icon="mdi:map-marker-plus-outline"></ha-icon>${esc(t('place_add'))}</button></div>`;
      holder.querySelector('.orte-neu').addEventListener('click', () => this._editPlace(holder, null));
      holder.querySelectorAll('.orte-zeile').forEach((row) => {
        const place = places.find((p) => p.id === row.dataset.ort);
        row.querySelector('.orte-bearbeiten').addEventListener('click', () => this._editPlace(holder, place));
        row.querySelector('.orte-loeschen').addEventListener('click', async () => {
          if (!(await this._confirm(t('place_delete_title', { name: place.name }), t('place_delete_text'), t('place_delete'), true))) return;
          try {
            const result = await this._hass.callWS({ type: 'whereabouts/places/delete', place_id: place.id });
            this._ownPlaces = this._ownPlaces.filter((p) => p.id !== place.id);
            this._drawPlaceList(holder);
            this._toast(t('place_deleted'), false, true);
            this._placesOpen(result);
          } catch (err) {
            this._toast(t('save_failed'), true);
          }
        });
      });
    }

    async _editPlace(holder, place) {
      const t = this._t;
      const home = (this._hass.states['zone.home'] || { attributes: {} }).attributes;
      const draft = place ? { ...place, persons: [...(place.persons || [])] } : {
        name: '', latitude: Number(home.latitude) || 0, longitude: Number(home.longitude) || 0, radius: 100,
        valid_from: '', valid_to: '', persons: [],
      };
      const html = `<div class="orte-form">
        <label class="orte-feld">${esc(t('place_name'))}<input class="ein orte-titel" type="text" maxlength="60" value="${esc(draft.name)}"></label>
        <div class="orte-karte" aria-label="${esc(t('place_map'))}"></div>
        <p class="hinweis klein">${esc(t('place_map_hint'))}</p>
        <div class="orte-reihe">
          <label class="orte-feld">${esc(t('place_center'))}<input class="ein orte-mitte" type="text" inputmode="decimal" value="${esc(`${draft.latitude.toFixed(6)}, ${draft.longitude.toFixed(6)}`)}"></label>
          <label class="orte-feld schmal">${esc(t('place_radius_label'))}<input class="ein orte-radius" type="number" min="25" max="5000" step="5" value="${draft.radius}"></label>
        </div>
        <div class="orte-reihe">
          <label class="orte-feld">${esc(t('place_valid_from'))}<input class="ein orte-von" type="date" value="${esc(draft.valid_from)}"></label>
          <label class="orte-feld">${esc(t('place_valid_to'))}<input class="ein orte-bis" type="date" value="${esc(draft.valid_to)}"></label>
        </div>
        <p class="hinweis klein">${esc(t('place_valid_hint'))}</p>
        <div class="orte-feld">${esc(t('place_persons'))}
          <div class="liste-haken">${this._data.persons.map((p) => `<label><input type="checkbox" class="orte-person" value="${esc(p.entity_id)}"${draft.persons.includes(p.entity_id) ? ' checked' : ''}>${esc(p.name)}</label>`).join('')}</div>
          <p class="hinweis klein">${esc(t('place_persons_hint'))}</p></div>
        <div class="orte-fehler schlecht" hidden></div>
      </div>`;
      let map = null;
      let circle = null;
      const read = (win) => {
        const name = win.querySelector('.orte-titel').value.trim();
        const m = /^\s*(-?\d+(?:[.,]\d+)?)\s*[,;\s]\s*(-?\d+(?:[.,]\d+)?)\s*$/.exec(win.querySelector('.orte-mitte').value);
        const radius = Math.round(Number(win.querySelector('.orte-radius').value));
        const from = win.querySelector('.orte-von').value;
        const to = win.querySelector('.orte-bis').value;
        return {
          ...(place ? { id: place.id } : {}),
          name,
          latitude: m ? Number(m[1].replace(',', '.')) : NaN,
          longitude: m ? Number(m[2].replace(',', '.')) : NaN,
          radius,
          valid_from: from,
          valid_to: to,
          persons: [...win.querySelectorAll('.orte-person:checked')].map((i) => i.value),
        };
      };
      const problem = (v) => {
        if (!v.name) return t('place_err_name');
        if (!(Math.abs(v.latitude) <= 90 && Math.abs(v.longitude) <= 180)) return t('place_err_center');
        if (!(v.radius >= 25 && v.radius <= 5000)) return t('place_err_radius');
        if (v.valid_from && v.valid_to && v.valid_to < v.valid_from) return t('place_err_valid');
        return '';
      };
      const shown = this._choice(t(place ? 'place_edit_title' : 'place_add_title'), html, [
        { id: 'cancel', label: t('cancel') },
        { id: 'ok', label: t('save'), main: true },
      ], (win) => read(win));
      const win = [...this.querySelectorAll('.dialog .fenster')].pop();
      win.classList.add('orte-fenster');
      const ok = win.querySelector('[data-wahl="ok"]');
      const error = win.querySelector('.orte-fehler');
      const check = () => {
        const text = problem(read(win));
        error.textContent = text;
        error.hidden = !text;
        ok.disabled = Boolean(text);
      };
      win.querySelectorAll('input').forEach((i) => i.addEventListener('input', check));
      check();
      win.querySelector('.orte-titel').focus();
      // the map: tap sets the centre; the circle follows the fields
      try {
        await S.loadLeaflet();
        const L = window.L;
        const box = win.querySelector('.orte-karte');
        const config = { ...S.DEFAULTS_MAP, carto_api_key: (this._data.admin.options || {}).carto_api_key || '' };
        map = L.map(box, { zoomControl: true, attributionControl: true }).setView([draft.latitude, draft.longitude], 16);
        S.setTiles(map, [], config, S.mapDark(this._hass, config), box, null);
        S.drawZones(map, null, this._hass, config, t);
        circle = L.circle([draft.latitude, draft.longitude], { radius: draft.radius, color: '#7B1FA2', weight: 2, dashArray: '6 5', fillOpacity: 0.1 }).addTo(map);
        const follow = () => {
          const v = read(win);
          if (problem({ ...v, name: 'x', valid_from: '', valid_to: '' })) return;
          circle.setLatLng([v.latitude, v.longitude]);
          circle.setRadius(v.radius);
        };
        win.querySelector('.orte-mitte').addEventListener('change', () => { follow(); map.panTo(circle.getLatLng()); });
        win.querySelector('.orte-radius').addEventListener('input', follow);
        map.on('click', (e) => {
          win.querySelector('.orte-mitte').value = `${e.latlng.lat.toFixed(6)}, ${e.latlng.lng.toFixed(6)}`;
          follow();
          check();
        });
        S.whenSized(box, () => { map.invalidateSize(); map.fitBounds(circle.getBounds(), { maxZoom: 17 }); });
      } catch (err) {
        win.querySelector('.orte-karte').hidden = true; // without the map the centre can still be typed
      }
      const values = await shown;
      if (map) map.remove();
      if (!values || problem(values)) return;
      try {
        const result = await this._hass.callWS({ type: 'whereabouts/places/save', place: values });
        const saved = result.place;
        this._ownPlaces = [...(this._ownPlaces || []).filter((p) => p.id !== saved.id), saved]
          .sort((a, b) => a.name.localeCompare(b.name));
        this._drawPlaceList(holder);
        this._toast(t('place_saved'), false, true);
        this._placesOpen(result);
      } catch (err) {
        this._toast(t('save_failed'), true);
      }
    }

    // 0.9.1: the names are in the data - after a change the page asks whether to recalculate
    _placesOpen(result) {
      const a = this._data && this._data.admin;
      if (!a || !result || !result.place_changes) return;
      a.place_changes = result.place_changes;
      a.place_names = result.place_names || a.place_names;
      this._askedPlaces = false;
      this._tasksDraw();
      this._askPlaceChanges();
    }
  };
};
