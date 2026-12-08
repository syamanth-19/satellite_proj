# Satellite Tracker

Search active satellites and watch up to 10 of them live on a 3D globe.

- **All satellites:** a switch that shows every active satellite as a dot. Click one to track it.
- **Passes:** when the selected satellite rises above your horizon in the next 3 days.
- **Close approaches:** what passes near the selected satellite in the next 1 to 7 days, ranked
  High, Medium or Low with the reasons, and a 3D replay of each one.

Passes also say whether you can see them by eye (dark sky and sunlit satellite).

- **All debris:** a second switch and search filter for everything that is not a working satellite.
- **Watchlist:** saved satellites are checked every 6 hours while the backend runs.
- **Orbit changes:** finds engine firings in 180 days of history (needs Space-Track).
- **Re-entry watch:** official predictions and very low orbits (needs Space-Track for predictions).
- **Sky tonight:** what you can see by eye from your location over 7 nights, with calendar reminders.
  **Animate** plays a pass on the globe and on a chart of your sky. Pass times use the time zone of
  the chosen place. Each pass shows the cloud forecast.
- **My field:** paste the coordinates of a field, lake or site to see real Sentinel-2 pictures of it,
  how green it has been over 6 or 12 months (NDVI), and when the next pictures will be taken, with
  the cloud forecast. Needs internet. The spot is sent to Microsoft's Planetary Computer; the
  weather service (Open-Meteo, free for non-commercial use) gets it rounded to about 10 km.
- **Navigation:** show the satellites of NavIC (India), GPS, Galileo, GLONASS, BeiDou and QZSS on the
  globe, in any combination, and plan how good a position fix will be at your place. The list of
  working NavIC satellites is kept by hand in `backend/app/navigation.py`; update it when ISRO
  announces a change.
- **Asteroids:** known asteroids passing near Earth in the next 60 days (NASA JPL).
- **Full screen:** either side panel can be opened over the globe as a see-through sheet.
  Esc closes it.

`backend/data/` holds your watchlist and downloaded histories. Do not delete `data/history/`:
Space-Track allows each history to be downloaded only once.

- `backend/`: FastAPI. Downloads the satellite catalog from CelesTrak, searches it, and screens for close approaches.
- `frontend/`: Vue 3 + CesiumJS. Computes positions in the browser with satellite.js (SGP4).

## Reference document

`docs/Satellite_Tracker_Reference.pdf` records data sources, accounts, features and libraries.
After a change, edit `docs/build_reference.py` and run
`uv run --no-project --with reportlab docs/build_reference.py`.

## Maps

- Dark and Satellite: Sentinel-2 cloudless 2024 by EOX, CC BY-NC-SA 4.0 (**non-commercial use only**).
- Night lights: NASA Black Marble 2016, from NASA GIBS.

Neither needs an API key. Both need internet.

## Space-Track (optional)

Register at https://www.space-track.org and create `backend/.env`:

    SPACETRACK_USER=your-email
    SPACETRACK_PASSWORD=your-password

Git ignores this file. The catalog is downloaded at most every 6 hours.

## Run

Terminal 1:

    cd backend
    uv run uvicorn app.main:app --reload

Terminal 2:

    cd frontend
    npm install
    npm run dev

Open http://localhost:5173.

## Use it on a phone

Start the frontend so that other devices on your network can open it:

    cd frontend
    npm run dev -- --host

Open `http://<this computer's address>:5173` on the phone. The first load can be slow.
There is no login,
so use only a network you trust. "My location" and notifications need https, so they do not work
this way.

## Test

    cd backend
    uv run pytest

    cd frontend
    npm test

## Orbit change detector: how good is it

    cd backend
    uv run python tools/check_detector.py

On 8 December 2026, against official logs for 8 satellites (180 days): both manoeuvres that
changed the height by 0.2 km or more were found, only 2 of 43 smaller ones, and nothing was
reported that the logs did not show. So "no changes" does not mean no engine firing.

## Close approaches: limits

- With a Space-Track login, screening covers everything in its public catalog with orbit data
  from the last 30 days. Without one: active satellites plus four large debris clouds.
- Public orbit data can be wrong by kilometres.
- The collision probability rests on assumed position errors and object sizes, listed in
  `backend/app/risk.py` and in the app. It is for ranking, not for making decisions.
- On 8 December 2026, 56 pairs that used the same orbit data as CelesTrak SOCRATES matched it
  in time and miss distance (within about 1 m).
