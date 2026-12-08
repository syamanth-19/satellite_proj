# Satellite Tracker

Search active satellites and watch up to 10 of them live on a 3D globe.

- **All satellites:** a switch that shows every active satellite as a dot. Click one to track it.
- **Passes:** when the selected satellite rises above your horizon in the next 3 days.
- **Close approaches:** what passes near the selected satellite in the next 1 to 7 days, ranked
  High, Medium or Low with the reasons, and a 3D replay of each one.

Passes also say whether you can see them by eye (dark sky and sunlit satellite).

- `backend/`: FastAPI. Downloads the satellite catalog from CelesTrak, searches it, and screens for close approaches.
- `frontend/`: Vue 3 + CesiumJS. Computes positions in the browser with satellite.js (SGP4).

## Maps

- Dark and Satellite: Sentinel-2 cloudless 2024 by EOX, CC BY-NC-SA 4.0 (**non-commercial use only**).
- Night lights: NASA Black Marble 2016, from NASA GIBS.

Neither needs an API key. Both need internet.

## Run

Terminal 1:

    cd backend
    uv run uvicorn app.main:app --reload

Terminal 2:

    cd frontend
    npm install
    npm run dev

Open http://localhost:5173.

## Test

    cd backend
    uv run pytest

    cd frontend
    npm test

## Close approaches: limits

- Screened objects are active satellites plus four large debris clouds, not all debris in orbit.
- Public orbit data can be wrong by kilometres.
- The collision probability rests on assumed position errors and object sizes, listed in
  `backend/app/risk.py` and in the app. It is for ranking, not for making decisions.
- On 8 December 2026, 56 pairs that used the same orbit data as CelesTrak SOCRATES matched it
  in time and miss distance (within about 1 m).
