# Whereabouts

[English](#english) · [Deutsch](#deutsch)

[![Open in the Marketplace](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=mw-hbg&repository=ha-whereabouts&category=integration)
[![Add integration](https://my.home-assistant.io/badges/config_flow_start.svg)](https://my.home-assistant.io/redirect/config_flow_start/?domain=whereabouts)
[![Test](https://github.com/mw-hbg/ha-whereabouts/actions/workflows/test.yaml/badge.svg)](https://github.com/mw-hbg/ha-whereabouts/actions/workflows/test.yaml)
[![Release](https://img.shields.io/github/v/release/mw-hbg/ha-whereabouts?label=release)](https://github.com/mw-hbg/ha-whereabouts/releases)
![Marketplace: add from link](https://img.shields.io/badge/Marketplace-add%20from%20link-41BDF5)
![Stage: experimental](https://img.shields.io/badge/stage-experimental-orange)
[![Ko-fi](https://img.shields.io/badge/Ko--fi-support-FF5E5B?logo=ko-fi&logoColor=white)](https://ko-fi.com/mwhbg)

## English

Live map and long-term location history for the persons in Home Assistant –
one integration with its own page in the sidebar, two dashboard cards and
sensors, everything set up in the UI.

> **Status: in development (0.x)** – experimental until version 1.0.

### What it does

| | |
|---|---|
| **Sidebar page** | "Where is…?", "Location history" and a settings page in one place – like the Energy or Logbook page. Each user chooses which tabs they see. |
| **"Where is…?" card** | All persons live on a full-screen map: place, "since", address or own place when on the way, last fix. The map follows everyone until you move it yourself. |
| **"Location history" card** | Where a person was on a day or in a period – as a route, a heatmap or a table. Stays instead of a cloud of points ("Home 08:00 – 15:03"), addresses and own places on the way, distance as the crow flies, deleting single entries. |
| **Evaluation of a place** | How often and how long persons were at a place: a circle on the map or an own place, any period, per day, month or year – also as Excel and PDF. |
| **Own places** | Named circles with a validity (e.g. the old school, a former home): stays on the way show their name. |
| **Sensors** | Per person: stay since, distance today and this month, time in every zone, time on the way, places today, last address – for automations and dashboards. |
| **Recording** | Stores a stay whenever a recorded person moves; kept until *you* delete it – not only the 10 days of the Home Assistant recorder. |
| **Import and export** | CSV and GPX, import from the Home Assistant history. Your history is never locked in. |

Both maps also exist as cards for your own dashboards. You can use Whereabouts
with or without the sidebar entry.

### Why Whereabouts?

There are good projects for parts of this – e.g. the
[Location Timeline Card](https://github.com/konewka17/timeline_card) (a timeline of
the recorder history), [GPS Timeline](https://github.com/iamyacin/gps-timeline)
(unlimited point storage) and [Dawarich](https://dawarich.app) (a separate
server). Whereabouts puts the whole thing into **one integration**:

- **Live map and history together** – one installation, the same look in both cards
  (a person gets the same colour automatically).
- **Stays instead of raw points** – consecutive points at the same place become
  one entry with a time span; inside a zone the exact position does not matter.
- **Addresses that are right** – the geocoded location of the Companion app is only
  used when its position matches the point; OpenStreetMap fills the gaps.
- **Evaluate, not only look** – visits to a place over years, distances, sensors.
- **Settings per user, rights per user** – everybody chooses their own colours,
  names, pictures and views; the administrator sets defaults, locks categories
  and decides who may see and delete whose history (e.g. children only their own person).
- **Clean data** – plain CSV files in your configuration folder, part of every
  backup; every change of the data goes through a log and a trash first.
- **Privacy first** – nothing is recorded until you choose persons; nothing
  leaves Home Assistant except, for places on the way without an address from the
  Companion app, a request to OpenStreetMap (can be switched off).

### Installation

Requires Home Assistant **2026.11** or newer. Whereabouts is installed through the
**Marketplace** (built into Home Assistant since 2026.11). Click **Open in the Marketplace** above, or by hand:

1. **Settings → Marketplace → Add from link** → `https://github.com/mw-hbg/ha-whereabouts`.
   The first time, Home Assistant asks you to connect GitHub (a code you enter on GitHub; read-only).
2. Open **Whereabouts** → **Install**. A restart is usually not needed – if it is,
   a repair notice says so (**Settings → System → Repairs**).
3. Click **Add integration** above, or **Settings → Devices & services → + Add integration → Whereabouts**.

Updates appear in the Marketplace and under **Settings → Updates**; after an
update, restart Home Assistant when the repair notice asks for it.

### Set-up

**For addresses:** switch on the sensor **Geocoded location** in the Home Assistant
Companion app on every phone (app settings → Companion app → Sensors / Manage
sensors → Geocoded location). Without it, addresses come only from OpenStreetMap.

Set-up asks in two steps: first which persons Whereabouts works with (all are
ticked; everywhere else only these can be chosen later), whether you want an
entry in the sidebar and the address source; then whose history is recorded.
After the installation Whereabouts offers to take over what the Home Assistant
history (recorder) still has – usually the last 10 days (**Import**, **Later**
or **Do not offer again**).

Then open **Whereabouts** in the sidebar (German: **Standorte**) → **Settings**.
Next to every setting an ⓘ explains what it does; actions that delete or
overwrite something ask first. The categories come in four groups:

| Group | Category | What you can set |
|---|---|---|
| Open tasks (administrators) | Tasks and progress | the running background job with progress bar and **Cancel**; what is still open: missing addresses (**Fetch**), changed zones, the offer to import from the Home Assistant history |
| General (every user) | Views | which views the dashboard shows, the start view (light or dark always follows Home Assistant) |
| | Persons | who appears, order, display name, colour, profile picture (drop, choose or load one from the internet and crop it – stored as 256 × 256), in which card; warnings for similar colours and colours that are hard to see on the map |
| | Map | map style (Esri, OpenStreetMap, CARTO with own key, automatic fallback if a service fails), CARTO styles for light and dark, preferred map app and – on phones and tablets – which apps are offered; for places in another time zone: both times (default), only Home Assistant's or only the local time |
| Advanced (every user) | Zones, "Where is…?" display, "Location history" display | in which card zones are shown, zone colours, single zones; info bar, status bar, accuracy circle, following; start view (route, heatmap or table), start period, legend, lines of the route, "Export" and "Evaluate" buttons, hiding the points of long routes, automatic refresh |
| Administration | Persons in Whereabouts | which Home Assistant persons Whereabouts works with at all |
| | Users (only when there are other users) | rights per user (see live / see history / delete history: all persons, own person, nobody), settings view, synchronising, "Edit" for the standard or a user, fixing categories or single settings |
| | Dashboard | hide in the sidebar, name, icon |
| | Recording | recorded persons; store interval (60 s), "same place" radius (50 m), ignoring positions less accurate than 100 m (a change of zone is always stored), deleting old history (default: never) |
| | Addresses | Companion app, otherwise OpenStreetMap (default) · only Companion app · only OpenStreetMap · none; distance up to which the phone's address is used; address sensor per person |
| | Places | own places – see [Own places](#own-places) |
| | Sensors | create sensors (default: on) – see [Sensors](#sensors) |
| | Import and export | export: everybody (own rights); import: administrators – see [Import and export](#import-and-export) |
| | Data maintenance | adapt data to the recording rules, recalculate zones, add time zones, complete the edges of days, fetch missing addresses |
| | Log and trash | every change of the data with its trash (restore), keeping the trash (30 days) |
| | Diagnostics | trackers, geocoded-location sensor and stored days per person; **Download diagnostics** (counts and settings only – persons, coordinates, addresses and keys are redacted; also under **Devices & services → Whereabouts → ⋮ → Download diagnostics**) |

**Own values and the standard:** a blue dot marks a setting with an own value
(hovering shows the standard); the arrow next to it goes back to the standard,
and for 30 seconds **Restore** brings the value back. **Reset to standard** sets a
whole category to the built-in values. Switches and selections save at once; text
and number fields with **Save** or Enter. Unsaved values are offered again on return.

**More users:** everything about other users only appears when there is at least
one user who is not an administrator. The category **Users** shows the rules for
all users (the standard) and every user: rights, what applies (standard, own
settings, synchronised with the administrator, fixed settings) and whether they
see the settings view. **Edit** switches the page to that user's settings until
**Done**; **Set for all users** turns your values of a category into the standard.
When a new user appears, the next administrator is asked which settings and rights
they start with.

**Always a way back to the settings:** the dashboard and the settings view can be
hidden. The settings stay reachable at `/whereabouts/settings`, under **Settings →
Devices & services → Whereabouts → Configure → Open settings**, and – for
administrators, while they are hidden – with a gear above the zoom buttons in both maps.

**Note on "see live":** this limits what Whereabouts shows. Every logged-in user
can in principle see the persons' positions elsewhere in Home Assistant too; the
**history**, however, is only handed out to users who may see it.

**Wi-Fi trackers (optional):** a person can have several trackers, e.g. the
Companion app (GPS) and a router tracker. Add them to the person under
**Settings → People**; Whereabouts uses the combined person state. Only add
devices that also run the Companion app – otherwise a phone lying at home makes
the person "home".

### The cards

Add them like any other card: **Edit dashboard → + Add card → "Where is…?"** or
**"Location history"**. A card uses the viewer's settings from the settings page;
what you set in the card's editor applies to this card only and wins. For one card
filling the page use a view of type **Panel**.

| Setting | "Where is…?" | "Location history" |
|---|---|---|
| Title | optional | optional |
| Persons | as allowed and chosen on the settings page (or fewer); a tick per person hides it until reload | same, only persons with a history you may see; the person buttons hide and show persons |
| Per person (this card only) | display name, colour, picture, address sensor | display name, colour, picture |
| Map | light/dark/like Home Assistant, Esri / OpenStreetMap / CARTO, coordinates open in Google Maps (default), Apple Maps, OpenStreetMap, Waze or HERE | light/dark/like Home Assistant, Esri / OpenStreetMap / CARTO |
| Zones | on/off, colour of Home and of the other zones, names from zoom | same; own places are drawn with them (dashed) |
| Display | info bar, status bar, GPS accuracy, follow at start, automatic refresh | start with route, heatmap or table, start period, legend, "Export" and "Evaluate" buttons, hiding points of long routes, automatic refresh |
| Height | automatic (full height in a panel view), full screen or fixed | same |

**Choosing the period** (history card and evaluation): suggestions on the left
(today, last 7 days, this month, last year, since the start …), a calendar on the
right – one tap picks a day, two taps a period. The dates can also be typed in the
fields **From** and **To** (e.g. 29.11.2026, 1.3.25 or 2026-11-29). A tap on the
month in the header shows the months of the year, a tap on the year there shows
twelve years – so you jump directly to another month or year. Days, months and
years without data are greyed out.

**Route without lines:** the switch "Show lines" in the legend (also a setting and
a card option, `show_lines`) leaves out the lines – then all points are shown (the
setting "Hide points from …" does not apply), and with very many a note points to
the heatmap.

**Zooming with one finger** (all maps): double tap zooms in at that spot; double
tap, hold and move down zooms in, up zooms out.

**Heatmap:** where a person spent time; short stays count little, from 2 hours
fully. In the legend: "By number of visits instead of duration" and "Grade
colours by total time per place".

**Distance:** the status bar shows "approx. … km" per person, the table a row per
day with the day's distance – as the crow flies between consecutive stays; hops
under 50 m are GPS jitter and do not count. By road it is further.

In YAML the live card looks like this (the history card takes the same keys where they apply):

```yaml
type: custom:whereabouts-live-card
persons: [person.alex, person.sam]
person_settings:
  person.alex: { color: "#378ADD" }
  person.sam: { name: Sam, color: "#D6409F", picture: /local/pictures/sam.jpg }
tiles: esri          # esri | osm | carto (key on the settings page)
carto_light: voyager # CARTO: voyager | positron | dark_matter (each also *_nolabels)
carto_dark: dark_matter
map_style: auto      # auto | light | dark
map_link: google     # google | apple | osm | waze | here | none
map_link_choice: true
zone_color_home: "#2E7D32"
zone_color: "#EF6C00"
```

### Evaluation of a place

**Evaluate** in the status bar of the history card: choose a circle on the map (tap
sets the centre, drag the centre or the edge) or an **own place**, a period (no
upper limit; with many daily files a note says it may take a few minutes), the
persons and the minimum duration. The table shows visits, days with a visit, total
time and the longest visit per day, month or year, with a total per person, and
below every single visit. Stays less than 15 minutes apart count as one visit
(also across midnight); visits shorter than the minimum duration (default 10
minutes) are passing through and only count with **Count passing through**.

The calculation runs month by month on the server and can be cancelled; the result
stays for 30 minutes. **Excel** (.xlsx, sheets "Summary" and "Visits") and **PDF**
(A4, selection in the header) can be downloaded and – where the device can – shared;
in the Home Assistant apps through a signed link ("Download", on iOS "Open"). The
files stay for 24 hours. Everybody may evaluate the persons whose history they may see.

### Own places

**Settings → Places** (administrators): a name, a centre with radius chosen on a
map, **valid from / to** (empty = open – e.g. the old school or a former home) and
optionally persons (none = everybody).

- A stay on the way (not in a zone) inside a place that is valid on that day gets
  the name of the place – in the history card (map, table, popup), in "Where
  is…?", in the export and in the sensors. **Zones always come first.** Inside two
  places the nearer one (measured in its radius) wins.
- The name goes into the data: the recording stores new points with it (the
  address is still looked up and kept), and **Recalculate zones in the data**
  gives it to stored entries. After a place was added, changed or removed, the
  settings page asks whether to recalculate (or later, under "Tasks and
  progress"). A removed place keeps its name in the data until you recalculate;
  then the entries are "Away" again with their address.
- **Zone history:** when a zone is deleted in Home Assistant, Whereabouts keeps it
  as an own place (same name, centre and radius, valid until that day). When a
  zone is moved or resized, its old position becomes an own place with the same
  name, valid until the day before; the new position counts from that day on,
  not for older data. A zone that is only renamed keeps no old place. Recalculating
  uses for every day the zones and places valid then.
- The history card draws the places valid in the period as dashed circles
  (with the switch "Show zones").
- The evaluation can take a zone or a place as its circle; the period is limited
  to the place's validity, and Excel and PDF name it.
- Users see the places without persons and those of the persons whose history they may see.

### Sensors

On by default (**Settings → Sensors**). Per recorded person a device
**Whereabouts <name>** with:

| Sensor | Value |
|---|---|
| Stay since | start of the current stay (also across midnight) |
| Distance today / Distance this month | km as the crow flies, like the history card |
| Time in <zone> today | minutes in every zone (including Home); a new zone gets its sensor, a deleted one loses it |
| Time on the way today | minutes outside every zone and own place |
| Places today | different places with at least 10 minutes (zone, own place or address) |
| Last address | the latest address on the way; inside an own place its name (attributes `time`, `address`) – **disabled at first** |

A device **Whereabouts** carries the diagnostic sensors **Size of the history** (MB)
and **Missing addresses** – e.g. for a notification when addresses are missing.

The values come from the daily files and survive a restart; they follow every
stored point, changes of the data, every 5 minutes and midnight. **Privacy:** every
Home Assistant user sees sensors, whatever their rights in Whereabouts, and the
recorder stores their values – that is why "Last address" is disabled until you
enable it under **Settings → Devices & services → Entities**. Switched off, all
sensors and devices of Whereabouts are removed; a person no longer recorded loses theirs.

### Import and export

**Export** (history card or settings, everybody for the persons they may see): a day
or a period, persons, CSV or GPX, one file or a ZIP with one file per day and/or
person; in the history card also a picture of the map (JPG) and the selected
entries of the table. Long periods (more than about three months, administrators)
run as a background job month by month into a ZIP file (one file per person and
year), then **Download** (the file stays for 24 hours). Directly:
`/api/whereabouts/export?persons=person.x&from=2026-01-01&to=2026-01-31&format=csv`
(optional `split_day=1`, `split_person=1`).

**Import** (administrators, **Settings → Import and export**):

- **From a file:** the Whereabouts CSV format, GPX (tracks, routes, waypoints) and
  the daily files of the original script version (single file or ZIP). The format
  is described in [FORMAT.md](FORMAT.md#english). A prompt for an AI assistant
  converts other apps' data (also Google Maps Timeline exports and large files).
- **From the Home Assistant history (recorder):** one person and day per step,
  only gaps are filled. Home Assistant keeps its history for 10 days by default.

By default existing days are merged: only entries that fall into a gap are added;
you can also skip days with data or replace whole days. Every point gets the zone
it lies in, and the recording rules apply. A preview shows per day what would
happen, and you tick the days to import. Missing addresses can be fetched afterwards.

**Data maintenance** (administrators): **Adapt data to the recording rules**,
**Recalculate zones in the data** (after zones were added, changed, renamed or
removed; the settings page asks once), **Add time zones** (for data from before
0.7), **Complete the edges of days** and **Fetch missing addresses** (OpenStreetMap,
one request per second, pause/resume/cancel). The long actions run as one
background job with progress: **Cancel** stops after the current day, a restart of
Home Assistant does not lose it, and only one job runs at a time.

**Log and trash:** before the data maintenance, an import, deleting entries or the
automatic deletion of old days change a day, the old file goes to the trash
(`<config>/whereabouts/trash/`, log `journal.json`) for 30 days by default – every
change can be restored from the log.

### Privacy and security

- The history is stored only in `<config>/whereabouts/history/` – outside `www/`,
  so it is **not** reachable via `/local/` or any other web address.
- The cards read the history only through Home Assistant's authenticated
  connection; every request is checked against the logged-in user and their rights.
- Deleted entries disappear completely once the trash is emptied (default after 30 days).
- Sensors are visible to every Home Assistant user and stored by the recorder (see
  [Sensors](#sensors)); "Last address" is therefore disabled at first.
- Downloads (exports, evaluations) are only reachable through a signed link that
  expires; the files are deleted after 24 hours.
- The diagnostics download contains no positions, addresses, names or keys.

### Connections to the outside

| What | From where | Sends |
|---|---|---|
| Recording, history, evaluation, sensors, import, export | Home Assistant | nothing – works fully local |
| Addresses from the Companion app (geocoded location) | Home Assistant | nothing – the app already sent them |
| Addresses from OpenStreetMap (default: only if the Companion app has none; can be switched off) | Home Assistant → `nominatim.openstreetmap.org` | coordinates of places on the way (max. one request per 1.5 s, results cached, as the [usage policy](https://operations.osmfoundation.org/policies/nominatim/) requires) |
| Map tiles | **your browser / app** → Esri, OpenStreetMap or CARTO | the visible map area (like any online map) |
| Map library (Leaflet), PDF and Excel | Home Assistant itself | nothing – bundled, no CDN |
| Time zone of a place (tzfpy) | Home Assistant | nothing – offline |

Without internet the recording, the history and the sensors keep working; only the
map background stays empty.

### Uninstalling

Remove the integration under **Devices & services**, then in the **Marketplace**. The recorded
history is **kept on purpose** in `<config>/whereabouts/` – delete the folder if
you don't need it any more. If you add the integration again, the history is
there again. Settings and own places are in `.storage/whereabouts.*`.

### Languages

English and German. New languages: see [TRANSLATING.md](TRANSLATING.md).

### Support

Everything I build is free and stays free. If this project is useful to you, you're welcome to buy me a coffee – entirely voluntary, nothing in return, just a thank-you that keeps me motivated. ☕ Note: payments to a private person are not tax-deductible donations.

[![Ko-fi](https://img.shields.io/badge/Ko--fi-Buy_me_a_coffee-FF5E5B?logo=ko-fi&logoColor=white)](https://ko-fi.com/mwhbg)

### License

MIT – see [LICENSE](LICENSE). Third-party software and services: [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md). Map data © OpenStreetMap contributors.

## Deutsch

Live-Karte und dauerhafter Standortverlauf für die Personen in Home Assistant –
eine Integration mit eigener Seite in der Seitenleiste, zwei Dashboard-Karten und
Sensoren, alles in der Oberfläche eingerichtet.

> **Stand: in Entwicklung (0.x)** – experimentell bis Version 1.0.

### Was es kann

| | |
|---|---|
| **Seite in der Seitenleiste** | „Wo ist…?“, „Standortverlauf“ und eine Einstellungsseite an einem Ort – wie die Seiten Energie oder Logbuch. Jeder Benutzer wählt, welche Reiter er sieht. |
| **Karte „Wo ist…?“** | Alle Personen live auf einer Vollbildkarte: Ort, „seit“, unterwegs Adresse oder eigener Ort, letzte Ortung. Die Karte folgt allen, bis du sie selbst verschiebst. |
| **Karte „Standortverlauf“** | Wo eine Person an einem Tag oder in einem Zeitraum war – als Route, Heatmap oder Tabelle. Aufenthalte statt Punktwolke („Zuhause 08:00 – 15:03“), Adressen und eigene Orte unterwegs, Strecke als Luftlinie, einzelne Einträge löschen. |
| **Orts-Auswertung** | Wie oft und wie lange Personen an einem Ort waren: Kreis auf der Karte oder eigener Ort, beliebiger Zeitraum, nach Tag, Monat oder Jahr – auch als Excel und PDF. |
| **Eigene Orte** | Benannte Kreise mit Gültigkeit (z. B. die alte Schule, ein früheres Zuhause): Aufenthalte unterwegs zeigen ihren Namen. |
| **Sensoren** | Je Person: Aufenthalt seit, Strecke heute und diesen Monat, Zeit in jeder Zone, Zeit unterwegs, Orte heute, letzte Adresse – für Automationen und Dashboards. |
| **Aufzeichnung** | Speichert einen Aufenthalt, sobald sich eine aufgezeichnete Person bewegt; bleibt, bis *du* ihn löschst – nicht nur die 10 Tage des Home-Assistant-Recorders. |
| **Import und Export** | CSV und GPX, Import aus dem Verlauf von Home Assistant. Dein Verlauf ist nie eingesperrt. |

Beide Karten gibt es auch als Karten für eigene Dashboards. Whereabouts
funktioniert mit oder ohne Eintrag in der Seitenleiste.

### Warum Whereabouts?

Für Teile davon gibt es gute Projekte – z. B. die
[Location Timeline Card](https://github.com/konewka17/timeline_card) (Zeitleiste aus
dem Recorder-Verlauf), [GPS Timeline](https://github.com/iamyacin/gps-timeline)
(unbegrenzte Punktspeicherung) und [Dawarich](https://dawarich.app) (eigener
Server). Whereabouts bringt das Ganze in **eine Integration**:

- **Live-Karte und Verlauf zusammen** – eine Installation, dasselbe Aussehen in
  beiden Karten (eine Person bekommt automatisch dieselbe Farbe).
- **Aufenthalte statt Rohpunkte** – aufeinanderfolgende Punkte am selben Ort werden
  ein Eintrag mit Zeitspanne; in einer Zone spielt die genaue Position keine Rolle.
- **Adressen, die stimmen** – der geokodierte Standort der Companion App wird nur
  genutzt, wenn seine Position zum Punkt passt; OpenStreetMap füllt die Lücken.
- **Auswerten, nicht nur anschauen** – Besuche eines Orts über Jahre, Strecken, Sensoren.
- **Einstellungen und Rechte pro Benutzer** – jeder wählt eigene Farben, Namen,
  Bilder und Ansichten; der Administrator legt Standards fest, sperrt Kategorien
  und bestimmt, wer wessen Verlauf sehen und löschen darf (z. B. Kinder nur die eigene Person).
- **Saubere Daten** – einfache CSV-Dateien im Konfigurationsordner, Teil jedes
  Backups; jede Änderung der Daten läuft vorher über Protokoll und Papierkorb.
- **Datenschutz zuerst** – aufgezeichnet wird erst, wenn du Personen auswählst;
  nichts verlässt Home Assistant außer – für Orte unterwegs ohne Adresse der
  Companion App – eine Anfrage an OpenStreetMap (abschaltbar).

### Installation

Benötigt Home Assistant **2026.11** oder neuer. Whereabouts wird über den
**Marketplace** installiert (seit 2026.11 in Home Assistant eingebaut). Klicke oben auf **Open in the Marketplace** oder von Hand:

1. **Einstellungen → Marketplace → Aus Link hinzufügen** → `https://github.com/mw-hbg/ha-whereabouts`.
   Beim ersten Mal bittet Home Assistant, GitHub zu verbinden (ein Code, den du bei GitHub eingibst; nur lesend).
2. **Whereabouts** öffnen → **Installieren**. Ein Neustart ist meist nicht nötig – falls doch,
   sagt es ein Reparaturhinweis (**Einstellungen → System → Reparaturen**).
3. Oben auf **Add integration** klicken oder **Einstellungen → Geräte & Dienste → + Integration hinzufügen → Whereabouts**.

Updates erscheinen im Marketplace und unter **Einstellungen → Updates**; nach einem
Update Home Assistant neu starten, wenn der Reparaturhinweis darum bittet.

### Einrichtung

**Für Adressen:** In der Home-Assistant-Companion-App auf jedem Handy den Sensor
**Geokodierter Standort** einschalten (App-Einstellungen → Companion App →
Sensoren / Sensoren verwalten → Geokodierter Standort). Ohne ihn kommen Adressen
nur von OpenStreetMap.

Die Einrichtung fragt in zwei Schritten: zuerst, mit welchen Personen Whereabouts
arbeitet (alle sind angehakt; überall sonst sind später nur diese wählbar), ob du
einen Eintrag in der Seitenleiste willst und die Adressquelle; dann, wessen Verlauf
aufgezeichnet wird. Nach der Installation bietet Whereabouts an, zu übernehmen, was
der Verlauf von Home Assistant (Recorder) noch hat – meist die letzten 10 Tage
(**Importieren**, **Später** oder **Nicht mehr anbieten**).

Danach in der Seitenleiste **Standorte** → **Einstellungen** öffnen. Neben jeder
Einstellung erklärt ein ⓘ, was sie bewirkt; Aktionen, die etwas löschen oder
überschreiben, fragen vorher. Die Kategorien stehen in vier Gruppen:

| Gruppe | Kategorie | Was du einstellst |
|---|---|---|
| Offene Aufgaben (Administratoren) | Aufgaben und Fortschritt | der laufende Hintergrundauftrag mit Fortschrittsbalken und **Abbrechen**; was noch offen ist: fehlende Adressen (**Nachladen**), geänderte Zonen, das Angebot zum Import aus dem Verlauf |
| Allgemein (jeder Benutzer) | Ansichten | welche Ansichten das Dashboard zeigt, die Startansicht (hell oder dunkel folgt immer Home Assistant) |
| | Personen | wer erscheint, Reihenfolge, Anzeigename, Farbe, Profilbild (ablegen, wählen oder aus dem Internet laden und zuschneiden – gespeichert als 256 × 256), in welcher Karte; Warnungen bei ähnlichen und schlecht sichtbaren Farben |
| | Karte | Kartenstil (Esri, OpenStreetMap, CARTO mit eigenem Schlüssel, automatischer Ersatz, wenn ein Dienst ausfällt), CARTO-Stile für hell und dunkel, bevorzugte Karten-App und – auf Handys und Tablets – welche Apps angeboten werden; für Orte in einer anderen Zeitzone: beide Zeiten (Standard), nur die von Home Assistant oder nur die Ortszeit |
| Erweitert (jeder Benutzer) | Zonen, Anzeige „Wo ist…?“, Anzeige „Standortverlauf“ | in welcher Karte Zonen erscheinen, Zonenfarben, einzelne Zonen; Infoleiste, Statusleiste, Genauigkeitskreis, Folgen; Startansicht (Route, Heatmap oder Tabelle), Startzeitraum, Legende, Linien der Route, Knöpfe „Export“ und „Auswertung“, Punkte langer Routen ausblenden, automatische Aktualisierung |
| Verwaltung | Personen in Whereabouts | mit welchen Personen von Home Assistant Whereabouts überhaupt arbeitet |
| | Benutzer (nur wenn es weitere Benutzer gibt) | Rechte je Benutzer (live sehen / Verlauf sehen / Verlauf löschen: alle Personen, eigene Person, niemand), Einstellungsansicht, Synchronisieren, „Bearbeiten“ für den Standard oder einen Benutzer, Kategorien oder einzelne Einstellungen festlegen |
| | Dashboard | in der Seitenleiste ausblenden, Name, Symbol |
| | Aufzeichnung | aufgezeichnete Personen; Speicherabstand (60 s), Umkreis „gleicher Ort“ (50 m), Positionen ungenauer als 100 m ignorieren (ein Zonenwechsel wird immer gespeichert), alten Verlauf löschen (Standard: nie) |
| | Adressen | Companion App, sonst OpenStreetMap (Standard) · nur Companion App · nur OpenStreetMap · keine; bis zu welchem Abstand die Adresse des Handys gilt; Adresssensor je Person |
| | Orte | eigene Orte – siehe [Eigene Orte](#eigene-orte) |
| | Sensoren | Sensoren anlegen (Standard: an) – siehe [Sensoren](#sensoren) |
| | Import und Export | Export: jeder (eigene Rechte); Import: Administratoren – siehe [Import und Export](#import-und-export) |
| | Datenpflege | Daten an die Aufzeichnungsregeln anpassen, Zonen neu berechnen, Zeitzonen ergänzen, Tagesrand ergänzen, fehlende Adressen nachladen |
| | Protokoll und Papierkorb | jede Änderung der Daten mit ihrem Papierkorb (wiederherstellen), Aufbewahrung des Papierkorbs (30 Tage) |
| | Diagnose | Tracker, Sensor „Geokodierter Standort“ und gespeicherte Tage je Person; **Diagnose herunterladen** (nur Zähler und Einstellungen – Personen, Koordinaten, Adressen und Schlüssel sind geschwärzt; auch unter **Geräte & Dienste → Whereabouts → ⋮ → Diagnose herunterladen**) |

**Eigene Werte und der Standard:** Ein blauer Punkt markiert eine Einstellung mit
eigenem Wert (darüberfahren zeigt den Standard); der Pfeil daneben geht zum Standard
zurück, 30 Sekunden lang holt **Wiederherstellen** den Wert zurück. **Auf Standard
zurücksetzen** setzt eine ganze Kategorie auf die eingebauten Werte. Schalter und
Auswahlen speichern sofort, Text- und Zahlenfelder mit **Speichern** oder Enter.
Nicht gespeicherte Werte werden beim Zurückkommen wieder angeboten.

**Weitere Benutzer:** Alles zu weiteren Benutzern erscheint erst, wenn es mindestens
einen Benutzer gibt, der kein Administrator ist. Die Kategorie **Benutzer** zeigt die
Regeln für alle Benutzer (den Standard) und jeden Benutzer: Rechte, was gilt
(Standard, eigene Einstellungen, mit dem Administrator synchronisiert, festgelegte
Einstellungen) und ob er die Einstellungsansicht sieht. **Bearbeiten** schaltet die
Seite bis **Fertig** auf die Einstellungen dieses Benutzers; **Für alle Benutzer festlegen** macht deine Werte einer Kategorie zum Standard. Erscheint ein neuer
Benutzer, wird der nächste Administrator gefragt, mit welchen Einstellungen und
Rechten er startet.

**Immer ein Weg zurück zu den Einstellungen:** Dashboard und Einstellungsansicht
lassen sich ausblenden. Die Einstellungen bleiben erreichbar unter
`/whereabouts/settings`, über **Einstellungen → Geräte & Dienste → Whereabouts →
Konfigurieren → Einstellungen öffnen** und – für Administratoren, solange sie
ausgeblendet sind – mit einem Zahnrad über den Zoom-Knöpfen in beiden Karten.

**Hinweis zu „live sehen“:** Das begrenzt, was Whereabouts zeigt. Jeder angemeldete
Benutzer kann die Positionen der Personen grundsätzlich auch anderswo in Home
Assistant sehen; den **Verlauf** bekommen aber nur Benutzer, die ihn sehen dürfen.

**WLAN-Tracker (optional):** Eine Person kann mehrere Tracker haben, z. B. die
Companion App (GPS) und einen Router-Tracker. Füge sie der Person unter
**Einstellungen → Personen** hinzu; Whereabouts nutzt den zusammengefassten Zustand
der Person. Nur Geräte hinzufügen, auf denen auch die Companion App läuft – sonst
macht ein zu Hause liegendes Handy die Person „zuhause“.

### Die Karten

Hinzufügen wie jede andere Karte: **Dashboard bearbeiten → + Karte hinzufügen →
„Wo ist…?“** oder **„Standortverlauf“**. Eine Karte nutzt die Einstellungen des
Betrachters von der Einstellungsseite; was du im Editor der Karte einstellst, gilt
nur für diese Karte und hat Vorrang. Für eine Karte über die ganze Seite eine
Ansicht vom Typ **Panel** verwenden.

| Einstellung | „Wo ist…?“ | „Standortverlauf“ |
|---|---|---|
| Titel | optional | optional |
| Personen | wie auf der Einstellungsseite erlaubt und gewählt (oder weniger); ein Haken je Person blendet sie bis zum Neuladen aus | ebenso, nur Personen mit einem Verlauf, den du sehen darfst; die Personenknöpfe blenden Personen aus und ein |
| Je Person (nur diese Karte) | Anzeigename, Farbe, Bild, Adresssensor | Anzeigename, Farbe, Bild |
| Karte | hell/dunkel/wie Home Assistant, Esri / OpenStreetMap / CARTO, Koordinaten öffnen in Google Maps (Standard), Apple Karten, OpenStreetMap, Waze oder HERE | hell/dunkel/wie Home Assistant, Esri / OpenStreetMap / CARTO |
| Zonen | an/aus, Farbe von Zuhause und der übrigen Zonen, Namen ab Zoomstufe | ebenso; eigene Orte werden mit ihnen gezeichnet (gestrichelt) |
| Anzeige | Infoleiste, Statusleiste, GPS-Genauigkeit, beim Start folgen, automatische Aktualisierung | Start mit Route, Heatmap oder Tabelle, Startzeitraum, Legende, Knöpfe „Export“ und „Auswertung“, Punkte langer Routen ausblenden, automatische Aktualisierung |
| Höhe | automatisch (volle Höhe in einer Panel-Ansicht), Vollbild oder fest | ebenso |

**Zeitraum wählen** (Verlaufskarte und Auswertung): links Vorschläge (heute,
letzte 7 Tage, dieser Monat, letztes Jahr, seit Beginn …), rechts ein Kalender – ein
Tipp wählt einen Tag, zwei Tipps einen Zeitraum. Die Daten lassen sich auch in den
Feldern **Von** und **Bis** eingeben (z. B. 29.11.2026, 1.3.25 oder 2026-11-29).
Ein Tipp auf den Monat oben zeigt die Monate des Jahres, dort ein Tipp auf das Jahr
zwölf Jahre – so springst du direkt zu einem anderen Monat oder Jahr. Tage, Monate
und Jahre ohne Daten sind ausgegraut.

**Route ohne Linien:** Der Schalter „Linien zeigen“ in der Legende (auch als
Einstellung und Kartenoption `show_lines`) lässt die Linien weg – dann werden alle
Punkte gezeigt (die Einstellung „Punkte ausblenden ab …“ gilt nicht), und bei sehr
vielen weist ein Hinweis auf die Heatmap.

**Zoomen mit einem Finger** (alle Karten): Doppeltipp zoomt an die Stelle hinein;
Doppeltipp, halten und nach unten wischen zoomt hinein, nach oben heraus.

**Heatmap:** wo sich eine Person aufgehalten hat; kurze Aufenthalte zählen wenig,
ab 2 Stunden voll. In der Legende: „Nach Besuchen statt nach Dauer“ und
„Farben nach Gesamtzeit pro Ort abstufen“.

**Strecke:** Die Statusleiste zeigt „ca. … km“ je Person, die Tabelle eine Zeile pro
Tag mit der Strecke des Tages – als Luftlinie zwischen aufeinanderfolgenden
Aufenthalten; Sprünge unter 50 m sind GPS-Zittern und zählen nicht. Auf der Straße
ist es weiter.

In YAML sieht die Live-Karte so aus (die Verlaufskarte nimmt dieselben Schlüssel, wo sie passen):

```yaml
type: custom:whereabouts-live-card
persons: [person.alex, person.sam]
person_settings:
  person.alex: { color: "#378ADD" }
  person.sam: { name: Sam, color: "#D6409F", picture: /local/pictures/sam.jpg }
tiles: esri          # esri | osm | carto (Schlüssel auf der Einstellungsseite)
carto_light: voyager # CARTO: voyager | positron | dark_matter (jeweils auch *_nolabels)
carto_dark: dark_matter
map_style: auto      # auto | light | dark
map_link: google     # google | apple | osm | waze | here | none
map_link_choice: true
zone_color_home: "#2E7D32"
zone_color: "#EF6C00"
```

### Orts-Auswertung

**Auswertung** in der Statusleiste der Verlaufskarte: einen Kreis auf der Karte
wählen (Tippen setzt den Mittelpunkt, Mittelpunkt oder Rand ziehen) oder einen
**eigenen Ort**, einen Zeitraum (ohne Obergrenze; bei vielen Tagesdateien weist ein
Hinweis darauf hin, dass es einige Minuten dauern kann), die Personen und die
Mindestdauer. Die Tabelle zeigt Besuche, Tage mit Besuch, Gesamtdauer und den
längsten Besuch je Tag, Monat oder Jahr mit einer Summe je Person, darunter jeden
einzelnen Besuch. Aufenthalte mit weniger als 15 Minuten Abstand zählen als ein
Besuch (auch über Mitternacht); Besuche unter der Mindestdauer (Standard 10 Minuten)
gelten als Durchfahrt und zählen nur mit **Durchfahrten zählen**.

Die Berechnung läuft Monat für Monat auf dem Server und lässt sich abbrechen; das
Ergebnis bleibt 30 Minuten. **Excel** (.xlsx, Blätter „Übersicht“ und „Besuche“) und
**PDF** (A4, Auswahl im Kopf) lassen sich herunterladen und – wo das Gerät es kann –
teilen; in den Home-Assistant-Apps über einen signierten Link („Herunterladen“, auf
iOS „Öffnen“). Die Dateien bleiben 24 Stunden. Jeder darf die Personen auswerten,
deren Verlauf er sehen darf.

### Eigene Orte

**Einstellungen → Orte** (Administratoren): Name, Mittelpunkt mit Radius auf der
Karte gewählt, **gültig von / bis** (leer = offen – z. B. die alte Schule oder ein
früheres Zuhause) und optional Personen (keine = alle).

- Ein Aufenthalt unterwegs (in keiner Zone) in einem Ort, der an diesem Tag gilt,
  bekommt den Namen des Orts – in der Verlaufskarte (Karte, Tabelle, Popup), in
  „Wo ist…?“, im Export und in den Sensoren. **Zonen gehen immer vor.** In zwei
  Orten gewinnt der nähere (gemessen an seinem Radius).
- Der Name kommt in die Daten: Die Aufzeichnung speichert neue Punkte gleich mit
  ihm (die Adresse wird weiter geholt und bleibt), und **Zonen in den Daten neu
  berechnen** gibt ihn gespeicherten Einträgen. Nachdem ein Ort hinzugefügt,
  geändert oder gelöscht wurde, fragt die Einstellungsseite, ob neu berechnet
  werden soll (oder später unter „Aufgaben und Fortschritt“). Ein gelöschter Ort
  bleibt bis zur Neuberechnung in den Daten; danach sind die Einträge wieder
  „Unterwegs“ mit ihrer Adresse.
- **Zonen-Geschichte:** Wird eine Zone in Home Assistant gelöscht, behält
  Whereabouts sie als eigenen Ort (gleicher Name, Mittelpunkt und Radius, gültig
  bis zu diesem Tag). Wird eine Zone verschoben oder in der Größe geändert, wird
  ihre alte Lage ein eigener Ort mit gleichem Namen, gültig bis zum Vortag; die
  neue Lage gilt ab dem Tag der Änderung, nicht für ältere Daten. Eine nur
  umbenannte Zone behält keinen alten Ort. Die Neuberechnung nimmt für jeden Tag
  die damals gültigen Zonen und Orte.
- Die Verlaufskarte zeichnet die im Zeitraum gültigen Orte als gestrichelte Kreise
  (mit dem Schalter „Zonen zeigen“).
- Die Auswertung kann eine Zone oder einen Ort als Kreis nehmen; der Zeitraum wird
  auf die Gültigkeit des Orts begrenzt, Excel und PDF nennen ihn.
- Benutzer sehen die Orte ohne Personen und die der Personen, deren Verlauf sie sehen dürfen.

### Sensoren

Standardmäßig an (**Einstellungen → Sensoren**). Je aufgezeichneter Person ein
Gerät **Whereabouts <Name>** mit:

| Sensor | Wert |
|---|---|
| Aufenthalt seit | Beginn des aktuellen Aufenthalts (auch über Mitternacht) |
| Strecke heute / Strecke diesen Monat | km als Luftlinie, wie in der Verlaufskarte |
| Zeit in <Zone> heute | Minuten in jeder Zone (auch Zuhause); eine neue Zone bekommt ihren Sensor, eine gelöschte verliert ihn |
| Zeit unterwegs heute | Minuten außerhalb aller Zonen und eigenen Orte |
| Orte heute | verschiedene Orte mit mindestens 10 Minuten (Zone, eigener Ort oder Adresse) |
| Letzte Adresse | die letzte Adresse unterwegs; in einem eigenen Ort dessen Name (Attribute `time`, `address`) – **zunächst deaktiviert** |

Ein Gerät **Whereabouts** trägt die Diagnose-Sensoren **Größe des Verlaufs** (MB) und
**Fehlende Adressen** – z. B. für eine Benachrichtigung, wenn Adressen fehlen.

Die Werte kommen aus den Tagesdateien und überstehen einen Neustart; sie folgen
jedem gespeicherten Punkt, Änderungen der Daten, alle 5 Minuten und um Mitternacht.
**Datenschutz:** Sensoren sieht jeder Benutzer von Home Assistant, unabhängig von den
Rechten in Whereabouts, und der Recorder speichert ihre Werte – deshalb ist „Letzte
Adresse“ deaktiviert, bis du sie unter **Einstellungen → Geräte & Dienste →
Entitäten** einschaltest. Ausgeschaltet werden alle Sensoren und Geräte von
Whereabouts entfernt; eine Person, die nicht mehr aufgezeichnet wird, verliert ihre.

### Import und Export

**Export** (Verlaufskarte oder Einstellungen, jeder für die Personen, die er sehen
darf): ein Tag oder ein Zeitraum, Personen, CSV oder GPX, eine Datei oder eine ZIP
mit einer Datei je Tag und/oder Person; in der Verlaufskarte auch ein Bild der Karte
(JPG) und die ausgewählten Einträge der Tabelle. Lange Zeiträume (mehr als etwa drei
Monate, Administratoren) laufen als Hintergrundauftrag Monat für Monat in eine
ZIP-Datei (eine Datei je Person und Jahr), danach **Herunterladen** (die Datei bleibt
24 Stunden). Direkt:
`/api/whereabouts/export?persons=person.x&from=2026-01-01&to=2026-01-31&format=csv`
(optional `split_day=1`, `split_person=1`).

**Import** (Administratoren, **Einstellungen → Import und Export**):

- **Aus einer Datei:** das Whereabouts-CSV-Format, GPX (Tracks, Routen, Wegpunkte)
  und die Tagesdateien der ursprünglichen Skript-Version (einzelne Datei oder ZIP).
  Das Format steht in [FORMAT.md](FORMAT.md#deutsch). Ein Prompt für einen
  KI-Assistenten wandelt Daten anderer Apps um (auch Exporte der Google-Maps-Zeitachse
  und große Dateien).
- **Aus dem Verlauf von Home Assistant (Recorder):** eine Person und ein Tag pro
  Schritt, es werden nur Lücken gefüllt. Home Assistant behält seinen Verlauf
  standardmäßig 10 Tage.

Standardmäßig werden vorhandene Tage zusammengeführt: Nur Einträge, die in eine Lücke
fallen, kommen hinzu; du kannst auch Tage mit Daten überspringen oder ganze Tage
ersetzen. Jeder Punkt bekommt die Zone, in der er liegt, und die Aufzeichnungsregeln
gelten. Eine Vorschau zeigt je Tag, was passieren würde, und du hakst die Tage zum
Importieren an. Fehlende Adressen lassen sich danach nachladen.

**Datenpflege** (Administratoren): **Daten an die Aufzeichnungsregeln anpassen**,
**Zonen in den Daten neu berechnen** (nachdem Zonen hinzugefügt, geändert,
umbenannt oder entfernt wurden; die Einstellungsseite fragt einmal), **Zeitzonen
ergänzen** (für Daten aus der Zeit vor 0.7), **Tagesrand ergänzen** und
**Fehlende Adressen nachladen** (OpenStreetMap, eine Anfrage pro Sekunde,
Pausieren/Fortsetzen/Abbrechen). Die langen Aktionen laufen als ein
Hintergrundauftrag mit Fortschritt: **Abbrechen** hält nach dem aktuellen Tag an,
ein Neustart von Home Assistant verliert ihn nicht, und es läuft immer nur ein
Auftrag gleichzeitig.

**Protokoll und Papierkorb:** Bevor Datenpflege, Import, das Löschen von Einträgen
oder das automatische Löschen alter Tage einen Tag ändern, kommt die alte Datei in den
Papierkorb (`<config>/whereabouts/trash/`, Protokoll `journal.json`), standardmäßig
für 30 Tage – jede Änderung lässt sich aus dem Protokoll wiederherstellen.

### Datenschutz und Sicherheit

- Der Verlauf liegt nur in `<config>/whereabouts/history/` – außerhalb von `www/`,
  also **nicht** über `/local/` oder eine andere Webadresse erreichbar.
- Die Karten lesen den Verlauf nur über die angemeldete Verbindung von Home
  Assistant; jede Anfrage wird gegen den angemeldeten Benutzer und seine Rechte geprüft.
- Gelöschte Einträge verschwinden ganz, sobald der Papierkorb geleert ist
  (standardmäßig nach 30 Tagen).
- Sensoren sieht jeder Benutzer von Home Assistant, und der Recorder speichert sie
  (siehe [Sensoren](#sensoren)); „Letzte Adresse“ ist deshalb zunächst deaktiviert.
- Downloads (Exporte, Auswertungen) sind nur über einen signierten Link erreichbar,
  der abläuft; die Dateien werden nach 24 Stunden gelöscht.
- Der Diagnose-Download enthält keine Positionen, Adressen, Namen oder Schlüssel.

### Verbindungen nach außen

| Was | Von wo | Sendet |
|---|---|---|
| Aufzeichnung, Verlauf, Auswertung, Sensoren, Import, Export | Home Assistant | nichts – läuft komplett lokal |
| Adressen aus der Companion App (geokodierter Standort) | Home Assistant | nichts – die App hat sie schon geschickt |
| Adressen von OpenStreetMap (Standard: nur wenn die Companion App keine hat; abschaltbar) | Home Assistant → `nominatim.openstreetmap.org` | Koordinaten von Orten unterwegs (höchstens eine Anfrage pro 1,5 s, Ergebnisse zwischengespeichert, wie es die [Nutzungsrichtlinie](https://operations.osmfoundation.org/policies/nominatim/) verlangt) |
| Kartenkacheln | **dein Browser / deine App** → Esri, OpenStreetMap oder CARTO | den sichtbaren Kartenausschnitt (wie jede Online-Karte) |
| Kartenbibliothek (Leaflet), PDF und Excel | Home Assistant selbst | nichts – mitgeliefert, kein CDN |
| Zeitzone eines Orts (tzfpy) | Home Assistant | nichts – offline |

Ohne Internet laufen Aufzeichnung, Verlauf und Sensoren weiter; nur der
Kartenhintergrund bleibt leer.

### Deinstallieren

Die Integration unter **Geräte & Dienste** entfernen, danach im **Marketplace**. Der
aufgezeichnete Verlauf bleibt **absichtlich** in `<config>/whereabouts/` – lösche den
Ordner, wenn du ihn nicht mehr brauchst. Fügst du die Integration wieder hinzu, ist
der Verlauf wieder da. Einstellungen und eigene Orte liegen in `.storage/whereabouts.*`.

### Sprachen

Englisch und Deutsch. Neue Sprachen: siehe [TRANSLATING.md](TRANSLATING.md).

### Unterstützen

Alles, was ich baue, ist kostenlos und bleibt es auch. Wenn dir dieses Projekt nützt, kannst du mir gern einen Kaffee ausgeben – völlig freiwillig und ohne Gegenleistung, einfach als Dankeschön, das motiviert. ☕ Hinweis: Zahlungen an eine Privatperson sind keine steuerlich absetzbaren Spenden.

[![Ko-fi](https://img.shields.io/badge/Ko--fi-Kaffee_ausgeben-FF5E5B?logo=ko-fi&logoColor=white)](https://ko-fi.com/mwhbg)

### Lizenz

MIT – siehe [LICENSE](LICENSE). Fremde Software und Dienste: [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md). Kartendaten © OpenStreetMap-Mitwirkende.
