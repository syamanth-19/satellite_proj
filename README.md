<div align="center">

# 🛰️ Satellite Tracker

**Watch what is flying above you, and put it to use.**

Live satellites on a 3D globe, passes you can see tonight, India's NavIC, collision screening,
pictures of your own field from space, and asteroids passing by.

![Vue](https://img.shields.io/badge/Vue-3-42b883?style=flat-square)
![CesiumJS](https://img.shields.io/badge/CesiumJS-3D_globe-2f86d6?style=flat-square)
![FastAPI](https://img.shields.io/badge/FastAPI-Python-009688?style=flat-square)
![Space-Track](https://img.shields.io/badge/Space--Track_account-free,_optional-39ff9c?style=flat-square)

<img src="docs/images/hero.jpg" alt="The Earth surrounded by dots: blue satellites and orange debris" width="100%">

<sub><b>16,915 satellites</b> (blue) and <b>16,083 pieces of debris</b> (orange) on 9 December 2026. The full debris set needs the free Space-Track account.</sub>

[Features](#-features) · [Get started](#-get-started) · [User guide](#-user-guide) ·
[How accurate is it](#-how-accurate-is-it) · [Data and credits](#-data-and-credits)

</div>

---

## ✨ Features

<table>
<tr>
<td width="50%" valign="top">

**🇮🇳 NavIC close-up**<br>
India's navigation satellites, their figure-8 paths and the area they serve.

<img src="docs/images/navic.jpg" alt="NavIC service area and figure-8 ground paths over India">
</td>
<td width="50%" valign="top">

**🧭 Every navigation system**<br>
NavIC, GPS, Galileo, GLONASS, BeiDou and QZSS, in any combination.

<img src="docs/images/navigation-all.jpg" alt="Navigation satellites around the Earth, each system in its own colour">
</td>
</tr>
<tr>
<td width="50%" valign="top">

**☾ Sky tonight**<br>
When to look up, and the pass animated on the globe.

<img src="docs/images/pass-animation.jpg" alt="A space station pass over India, animated on the globe with a chart of the sky">
</td>
<td width="50%" valign="top">

**🪟 Full-screen glass view**<br>
Open either side panel over the globe.

<img src="docs/images/full-screen.jpg" alt="Sky tonight opened full screen over a blurred globe">
</td>
</tr>
<tr>
<td width="50%" valign="top">

**🌱 My field**<br>
Real satellite pictures of any spot, how green it has been, and when the next picture will be taken.

<img src="docs/images/my-field.jpg" alt="A satellite picture of farmland with a chart of its greenness over six months">
</td>
<td width="50%" valign="top">

**☄️ Asteroid watch**<br>
Known asteroids passing near Earth in the next 60 days, with distance, size and speed.

<img src="docs/images/asteroids.jpg" alt="A list of asteroids with their distance compared with the Moon">
</td>
</tr>
</table>

### 📱 Works on a phone

<p align="center">
<img src="docs/images/phone-globe.jpg" alt="Globe on a phone" width="30%">
<img src="docs/images/phone-sky.jpg" alt="Sky tonight on a phone" width="30%">
<img src="docs/images/phone-navigation.jpg" alt="Navigation systems on a phone" width="30%">
</p>

### Everything it does

| Feature | What you get |
|---|---|
| **Live tracking** | Up to 10 satellites with position, altitude, speed and orbit |
| **Whole fleet** | Every active satellite as a dot. Click one to track it |
| **Sky tonight** | What you can see by eye over 7 nights, cloud forecast, animation, calendar reminders |
| **Passes** | When the selected satellite rises above your horizon in the next 3 days |
| **Navigation** | Satellites by country, and how good a position fix will be at your place |
| **Close approaches** | What passes near a satellite in 1 to 7 days, ranked by risk, with a 3D replay |
| **Watchlist** | Saved satellites are checked every 6 hours, with alerts |
| **Orbit changes** | Engine firings found in 180 days of history *(needs Space-Track)* |
| **Re-entry watch** | Objects about to fall back to Earth *(official predictions need Space-Track)* |
| **Debris view** | Dead satellites, rocket bodies and fragments *(the full set needs Space-Track)* |
| **My field** | Sentinel-2 pictures and greenness (NDVI) of any place |
| **Asteroids** | Close passes in the next 60 days |

---

## 🚀 Get started

You need [uv](https://docs.astral.sh/uv/) (it installs Python for you) and
[Node.js](https://nodejs.org) 22.12 or newer. No API keys are needed. Most features work without any
account; a few need a free Space-Track login ([see below](#space-track)).

```bash
git clone https://github.com/syamanth-19/satellite_proj.git
cd satellite_proj
```

**Terminal 1, the backend:**

```bash
cd backend
uv run uvicorn app.main:app --reload
```

**Terminal 2, the frontend:**

```bash
cd frontend
npm install
npm run dev
```

Open **http://localhost:5173**. The first load downloads the satellite list and the map, so give it
a moment. You need an internet connection.

<a id="space-track"></a>

<details>
<summary><b>🔑 Optional: add a free Space-Track account for the full catalog</b></summary>

<br>

Without it the app still works: close approaches and the debris view use active satellites plus
four large debris clouds, and orbit changes and official re-entry predictions are not available.

1. Register at [space-track.org](https://www.space-track.org) and accept their user agreement.
2. Create the file `backend/.env`:

       SPACETRACK_USER=your-email
       SPACETRACK_PASSWORD=your-password

Git ignores this file. Never commit or share it.

`backend/data/` holds your watchlist and downloads. **Do not delete `backend/data/history/`:**
Space-Track allows each history to be downloaded only once.
</details>

<details>
<summary><b>📱 Optional: open it on your phone</b></summary>

<br>

Start the frontend so that other devices on your network can reach it:

```bash
npm run dev -- --host
```

Open `http://<your computer's address>:5173` on the phone.

- There is **no login**, so use only a network you trust.
- "My location" and notifications need https, so they do not work this way. Type or paste your
  coordinates instead.
</details>

---

## 📖 User guide

On a computer, satellites are on the **left** and the other tools on the **right**. On a phone, use
the bottom buttons: **Satellite**, **Globe** and **Sky & more**.

<details open>
<summary><b>🌐 The basics</b></summary>

- **Drag** to turn the globe, **scroll or pinch** to zoom.
- **Search** by name or catalog (NORAD) number. Hubble is listed as `HST`.
- Click a name in your list to focus it. **×** removes it.
- Top right: choose the **Dark**, **Satellite** or **Night lights** map.
- **Full screen left / right panel** opens that side over the globe. **Esc** closes it.
</details>

<details>
<summary><b>☾ See satellites with your own eyes (Sky tonight)</b></summary>

1. Open **Sky tonight** and pick a city, or type your latitude and longitude.
2. Each entry says when to look, which direction, how high, and whether it will be cloudy.
3. **▶ Animate** shows the pass on the globe and on a chart of your sky.
4. **Add to calendar** sets a reminder 10 minutes before.

"10° up" is about the width of your fist held at arm's length.
</details>

<details>
<summary><b>🧭 Navigation satellites and the position planner</b></summary>

1. Open **Navigation**. NavIC is switched on first.
2. Switch other countries on or off, or press **All countries**.
3. **See the satellites** zooms far out. **India close-up** shows NavIC's paths and service area.
4. Tap a satellite's name to see its details.
5. In **Position planner**, choose your place to see how many satellites are above you now and over
   the next 24 hours, and the best time. **PDOP** measures how well spread they are: lower is better.
</details>

<details>
<summary><b>🌱 Look at a field, lake or building site (My field)</b></summary>

1. In Google Maps, right-click the spot (press and hold on a phone) and copy the two numbers.
2. Open **My field**, paste them and press **Show**.
3. Choose the size to measure: 100 m, 300 m or 1 km.
4. Click the chart to see the picture from that date. Click the picture to move the square.

Greenness (NDVI) tells you *that* something changed, not why. Compare a place with itself over time.
Your spot is sent to Microsoft's Planetary Computer, and rounded to about 10 km for the weather.
</details>

<details>
<summary><b>⚠️ Check for close approaches</b></summary>

1. Select a satellite and open **Close approaches** on the left.
2. Choose how far ahead and how near, then press **Find close approaches**.
3. Open **Why High / Medium / Low?** for the reasons, or **▶ Replay** to watch it.
4. Press **☆ Watch** on a satellite to have it checked automatically (see **Watchlist**).
</details>

<details>
<summary><b>☄️ Asteroids, re-entry and orbit changes</b></summary>

- **Asteroids:** filter by "Near the Moon" or "100 m or more". Passing is not hitting.
- **Re-entry:** official predictions first, then very low orbits.
- **Orbit changes** (left panel): looks for engine firings in the last 180 days.
</details>

---

## 🎯 How accurate is it

Checked against other sources, 7 to 9 December 2026.

| What was checked | Result |
|---|---|
| **Close approaches** against CelesTrak SOCRATES | 56 pairs with the same orbit data matched in time and miss distance (within about 1 m) |
| **Sky passes** against the Skyfield library | 16 of 16 matched, start time within 1 second |
| **Next field pictures** against real archives | Every real picture was predicted. Sentinel-2A skips some flights (18 of 30 days had one) |
| **Orbit change detector** against official logs, 8 satellites | Changes of 0.2 km or more: 2 of 2 found. Under 0.05 km: 2 of 43. No false reports |

**Please keep in mind**

- Public orbit data can be wrong by kilometres. The collision risk is for **ranking, not for
  decisions**. Its assumptions are in `backend/app/risk.py`.
- An empty orbit change list does not mean the satellite never fired its engine.
- The list of working NavIC satellites is kept **by hand** in `backend/app/navigation.py`, from news
  reports of ISRO's announcements. Update it when ISRO announces a change.

---

## 🛠️ Under the hood

```mermaid
flowchart LR
    subgraph Browser["Browser: Vue 3 + CesiumJS"]
        UI[Globe and panels]
        Math[Orbit maths: satellite.js]
    end
    subgraph Server["Backend: FastAPI"]
        Cache[Download and cache]
        Screen[Screening and analysis]
    end
    UI <--> Cache
    UI <--> Screen
    Cache --> CelesTrak
    Cache --> SpaceTrack[Space-Track]
    Cache --> JPL[NASA JPL]
    Cache --> PC[Planetary Computer]
    UI --> Weather[Open-Meteo]
    UI --> Maps[EOX and NASA maps]
```

```bash
cd backend && uv run pytest     # backend tests
cd frontend && npm test         # frontend tests
cd backend && uv run python tools/check_detector.py   # test the orbit change detector
```

[`docs/Satellite_Tracker_Reference.pdf`](docs/Satellite_Tracker_Reference.pdf) records every data
source, limit and library. To rebuild it:
`uv run --no-project --with reportlab docs/build_reference.py`.

---

## 🙏 Data and credits

| Source | Used for |
|---|---|
| [CelesTrak](https://celestrak.org) | Orbit data |
| [Space-Track](https://www.space-track.org) (US Space Force) | Full catalog, history, re-entry messages |
| [NASA JPL](https://ssd-api.jpl.nasa.gov/doc/cad.html) | Asteroid close approaches |
| [Copernicus Sentinel-2](https://sentinels.copernicus.eu) via [Microsoft Planetary Computer](https://planetarycomputer.microsoft.com) | Field pictures. Contains modified Copernicus Sentinel data |
| [Open-Meteo](https://open-meteo.com) | Cloud forecast |
| [Sentinel-2 cloudless 2024](https://cloudless.eox.at) by EOX IT Services GmbH (contains modified Copernicus Sentinel data 2024) | Dark and Satellite maps, CC BY-NC-SA 4.0 |
| [NASA GIBS](https://nasa-gibs.github.io/gibs-api-docs/) | Night lights map (Black Marble 2016) |

> **Non-commercial use:** the Dark and Satellite maps and the free weather service are for
> non-commercial use only.
