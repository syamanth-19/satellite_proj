"""Builds docs/Satellite_Tracker_Reference.pdf.

Update the content below when a feature, data source, library or account changes, add a
line to CHANGES, then run from the project folder:

    uv run --no-project --with reportlab docs/build_reference.py

Never put passwords, email addresses or keys in this file.
"""

from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import (
    KeepTogether,
    ListFlowable,
    PageBreak,
    Paragraph,
    SimpleDocTemplate,
    Table,
    TableStyle,
)

UPDATED = "9 December 2026"
OUTPUT = Path(__file__).with_name("Satellite_Tracker_Reference.pdf")

CHANGES = [
    ("9 Dec 2026", "README rewritten with screenshots and a user guide."),
    ("9 Dec 2026", "Navigation satellites on the globe by country, a position planner with NavIC "
                   "focus, and Asteroid Watch."),
    ("9 Dec 2026", "Removed the glow effects from the theme. Important numbers are green."),
    ("9 Dec 2026", "Cyber theme: neon panels and bundled fonts. Colours and fonts are in "
                   "frontend/src/theme.css."),
    ("9 Dec 2026", "Wider side panels, with a full-screen glass view for each. My field pictures "
                   "now come through the backend."),
    ("9 Dec 2026", "My field: satellite pictures and greenness of any spot, and when the next "
                   "pictures are taken. Cloud forecast added to Sky tonight."),
    ("8 Dec 2026", "Phone layout and lighter graphics on touch devices. Can be opened over the home "
                   "network."),
    ("8 Dec 2026", "Animation of sky passes with a sky chart. Pass times now use the time zone of the "
                   "chosen place."),
    ("8 Dec 2026", "Sky tonight list with calendar reminders. Orbit change detector tested against "
                   "official manoeuvre logs, and one missed-change bug fixed."),
    ("8 Dec 2026", "Watchlist and alerts, orbit change detector, re-entry watch, debris search "
                   "and debris view. Space-Track now also supplies history and re-entry messages."),
    ("8 Dec 2026", "Added this reference document."),
    ("8 Dec 2026", "Space-Track account connected. Close approaches now screen 33,003 objects."),
    ("8 Dec 2026", "Replay of close approaches, collision risk ranking, naked-eye visibility."),
    ("8 Dec 2026", "Close-approach screening, pass predictions, All satellites switch."),
    ("7 Dec 2026", "3D globe, search, live tracking of up to 10 satellites, three map styles."),
]

styles = getSampleStyleSheet()
BODY = styles["BodyText"]
BODY.fontSize, BODY.leading, BODY.spaceAfter = 9.5, 13, 4
CELL = styles["BodyText"].clone("cell", fontSize=8.5, leading=11, spaceAfter=0)
HEAD = CELL.clone("head", fontName="Helvetica-Bold")
WIDTH = A4[0] - 32 * mm


def h1(text):
    return Paragraph(text, styles["Heading1"])


def h2(text):
    return Paragraph(text, styles["Heading2"])


def p(text):
    return Paragraph(text, BODY)


def bullets(*items):
    return ListFlowable([p(item) for item in items], bulletType="bullet", leftIndent=12)


def link(url, label=None):
    return f'<a href="{url}" color="#1d4ed8">{label or url.removeprefix("https://")}</a>'


def table(rows, widths, header=True):
    cells = [
        [Paragraph(str(value), HEAD if header and r == 0 else CELL) for value in row]
        for r, row in enumerate(rows)
    ]
    style = [
        ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#c7cfdb")),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
    ]
    if header:
        style.append(("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#e8eef7")))
    result = Table(cells, colWidths=[WIDTH * w for w in widths], repeatRows=int(header))
    result.setStyle(TableStyle(style))
    result.spaceBefore, result.spaceAfter = 4, 8
    return result


def source(title, rows):
    return KeepTogether([h2(title), table(rows, [0.22, 0.78], header=False)])


story = [
    Paragraph("Satellite Tracker: Project Reference", styles["Title"]),
    p(f"Last updated {UPDATED}. Object counts are a snapshot from that day and change daily. "
      "Terms and limits of outside services can change, so check their sites before relying on them."),

    h1("1. Which data is used where"),
    table([
        ["Part of the app", "Data from", "Objects"],
        ["Globe, search, All satellites, passes", "CelesTrak", "16,923 active satellites"],
        ["Close approaches, risk, replay, watchlist", "CelesTrak and Space-Track", "33,003 objects"],
        ["All debris view and debris search", "Space-Track (objects not on the active list)",
         "16,080 objects"],
        ["Orbit change detector", "Space-Track history", "One object at a time, 180 days"],
        ["Re-entry watch", "Space-Track messages and low orbits", "(changes daily)"],
        ["Sky tonight", "CelesTrak", "ISS, Tiangong, Hubble and your selection"],
        ["My field: pictures and greenness", "Microsoft Planetary Computer", "(not orbit data)"],
        ["My field: next pictures", "CelesTrak", "6 imaging satellites"],
        ["Navigation and position planner", "CelesTrak", "NavIC 9, GPS 32, Galileo 32, GLONASS 28, "
         "BeiDou 37, QZSS 6"],
        ["Asteroids", "NASA JPL", "43 approaches in 60 days"],
        ["Cloud forecast", "Open-Meteo", "(not orbit data)"],
        ["Map pictures", "EOX and NASA", "(not orbit data)"],
    ], [0.42, 0.32, 0.26]),
    p("For the 16,923 active satellites the orbit data comes from CelesTrak. For the other 16,080 "
      "objects it comes from Space-Track:"),
    table([
        ["Type of the extra objects", "Count"],
        ["Debris", "10,418"],
        ["Satellites not on CelesTrak's active list (probably mostly dead)", "2,862"],
        ["Old rocket bodies", "2,219"],
        ["Unidentified", "581"],
        ["Total", "16,080"],
    ], [0.75, 0.25]),
    h2("Why we keep both CelesTrak and Space-Track"),
    p("Space-Track could supply all the orbit data (CelesTrak's largely comes from the same US "
      "Space Force tracking). We keep CelesTrak because:"),
    bullets(
        "It provides a ready list of which satellites are <b>active</b>. The Space-Track data we "
        "download gives the object type, but not whether a satellite still works.",
        "It needs no login, so the main app works for anyone who has the code.",
        "Relying on one account would be risky: if it were suspended, everything would stop "
        "updating.",
        "Space-Track restricts sharing its data, which matters for a public website.",
    ),
    h2("Why the app does not show everything in orbit"),
    p("It was a choice to show only active satellites. Some military satellites have no public "
      "orbits, and very small debris cannot be tracked one by one. The ESA 2025 report gave about "
      "40,000 tracked objects; ESA models for 2026 estimate about 68,000 objects larger than 10 cm "
      f"and 1.5 million from 1 to 10 cm. Sources: "
      f"{link('https://www.esa.int/articles/esa-space-environment-report-2025', 'ESA report 2025')}, "
      f"{link('https://sdup.esoc.esa.int/discosweb/statistics/embed/bythenumbers', 'ESA statistics')}."),

    PageBreak(),
    h1("2. Outside services and accounts"),
    source("CelesTrak (orbit data)", [
        ["Run by", "CelesTrak, a non-profit service by Dr. T.S. Kelso"],
        ["Website", link("https://celestrak.org")],
        ["We get", "Orbit data (OMM, JSON) for the groups active, fengyun-1c-debris, "
                   "cosmos-2251-debris, iridium-33-debris, cosmos-1408-debris. Address: "
                   "celestrak.org/NORAD/elements/gp.php?GROUP=(name)&amp;FORMAT=json"],
        ["Used for", "Everything on the globe, search and passes. The debris groups are only a "
                     "fallback when Space-Track is unavailable."],
        ["Account / key", "None. Free."],
        ["Limits", "Data updates every 2 hours; repeated downloads can get you blocked. We save "
                   "a copy and download at most every 2 hours."],
        ["Code", "backend/app/catalog.py"],
    ]),
    source("Space-Track.org (fuller catalog)", [
        ["Run by", "US Space Force"],
        ["Website", link("https://www.space-track.org") + ", "
                    + link("https://www.space-track.org/documentation", "documentation")],
        ["We get", "gp: everything not decayed with orbit data from the last 30 days.<br/>"
                   "gp_history: 180 days of past orbit data for one object.<br/>"
                   "tip: tracking and impact predictions (re-entry within days).<br/>"
                   "decay (60day_msg): the 60-day re-entry forecast."],
        ["Used for", "Close approaches, watchlist, debris search and view, orbit changes, "
                     "re-entry watch"],
        ["Account", "Yes, a free account (created 8 December 2026). Login is stored in "
                    "backend/.env as SPACETRACK_USER and SPACETRACK_PASSWORD. Git ignores this "
                    "file. Never commit or share it."],
        ["Limits", "gp: once per hour. gp_history: <b>once ever per object</b>, then keep it. "
                   "tip: once per hour. decay: once per day (60-day forecast weekly). All "
                   "requests: under 30 per minute and 300 per hour."],
        ["Our schedule", "gp and tip at most every 6 hours; forecast every 7 days; history once, "
                         "stored in backend/data/history and extended from the gp downloads. "
                         "<b>Do not delete that folder.</b>"],
        ["Terms", "Sharing the data is restricted. Read the user agreement before putting the "
                  "app online."],
        ["Code", "backend/app/spacetrack.py, history.py, reentry.py"],
    ]),
    source("Microsoft Planetary Computer (My field pictures)", [
        ["Run by", "Microsoft"],
        ["Website", link("https://planetarycomputer.microsoft.com")],
        ["We get", "Which days have a Sentinel-2 picture of a spot, a cut-out of the picture, and "
                   "average greenness over the cloud-free pixels. About 100 kB for 6 months."],
        ["Used for", "My field"],
        ["Account / key", "None. Free."],
        ["Privacy", "The exact spot is sent to them. The browser asks our backend, which asks them."],
        ["Known gaps", "A few single dates fail to load. Its Landsat 8 archive was missing late "
                       "November 2026 (we do not use its Landsat pictures)."],
        ["Terms", "Sentinel data is free to use with the credit: contains modified Copernicus "
                  "Sentinel data. The free service has no uptime promise."],
        ["Code", "frontend/src/fieldData.js, backend/app/pictures.py"],
    ]),
    source("Open-Meteo (cloud forecast)", [
        ["Website", link("https://open-meteo.com") + ", " + link("https://open-meteo.com/en/terms", "terms")],
        ["We get", "Hourly cloud cover for the next 16 days"],
        ["Used for", "Sky tonight and My field"],
        ["Account / key", "None"],
        ["Terms", "Free for <b>non-commercial use</b>, with credit (CC BY 4.0). The place is sent "
                  "rounded to about 10 km."],
        ["Code", "frontend/src/weather.js"],
    ]),
    source("NASA JPL close approach data (Asteroids)", [
        ["Website", link("https://ssd-api.jpl.nasa.gov/doc/cad.html", "API documentation")],
        ["We get", "Asteroid passes within 0.05 au of Earth in the next 60 days: time, distance, "
                   "speed, brightness and measured size if known"],
        ["Account / key", "None. Free."],
        ["Our schedule", "At most every 6 hours"],
        ["Code", "backend/app/asteroids.py"],
    ]),
    source("Navigation satellite lists", [
        ["From", "CelesTrak groups gps-ops, glo-ops, galileo and beidou (at most every 6 hours). "
                 "NavIC and QZSS are picked by name from the active list."],
        ["NavIC status", "Kept by hand: NVS-01, NVS-03, IRNSS-1G and IRNSS-1I give position signals. "
                         "From news reports of ISRO's announcement of 4 December 2026 (for example "
                         + link("https://insidegnss.com/navic-returns-to-four-satellite-service-as-nvs-03-is-declared-operational/", "Inside GNSS")
                         + "); we found no official list. <b>Update it when ISRO announces a change.</b>"],
        ["Code", "backend/app/navigation.py"],
    ]),
    source("USGS Landsat catalog (testing only)", [
        ["Website", link("https://landsatlook.usgs.gov")],
        ["Used for", "Checking the Landsat picture times. The app itself does not use it."],
        ["Account / key", "None for searching"],
    ]),
    source("International DORIS Service (testing only)", [
        ["Run by", "An international scientific service for the DORIS tracking system"],
        ["Website", link("https://ids-doris.org") + ", "
                    + link("https://ids-doris.org/documents/BC/satellites/", "manoeuvre logs")],
        ["We get", "The official time and size of every engine firing of some research satellites"],
        ["Used for", "Checking the orbit change detector (backend/tools/check_detector.py). "
                     "The app itself does not use it."],
        ["Account / key", "None"],
    ]),
    source("EOX Sentinel-2 cloudless (map pictures)", [
        ["Run by", "EOX IT Services GmbH"],
        ["Website", link("https://cloudless.eox.at") + ", "
                    + link("https://cloudless.eox.at/license-non-commercial", "licence")],
        ["We get", "2024 satellite photo tiles of Earth, about 10 m detail"],
        ["Used for", "The Dark and Satellite map styles"],
        ["Account / key", "None"],
        ["Terms", "CC BY-NC-SA 4.0: <b>non-commercial use only</b>, with credit. Contains modified "
                  "Copernicus Sentinel data 2024."],
    ]),
    source("NASA GIBS (night map)", [
        ["Run by", "NASA"],
        ["Website", link("https://nasa-gibs.github.io/gibs-api-docs/", "GIBS documentation")],
        ["We get", "Black Marble 2016 night-light tiles"],
        ["Used for", "The Night lights map style"],
        ["Account / key", "None. Free."],
    ]),
    source("Natural Earth II (offline map)", [
        ["Website", link("https://www.naturalearthdata.com")],
        ["Used for", "Backup map under the online ones. Comes inside the CesiumJS package. "
                     "Public domain."],
    ]),
    source("GitHub (code storage)", [
        ["Website", link("https://github.com")],
        ["Used for", "The repository holding the project code: " + link("https://github.com/syamanth-19/satellite_proj")],
        ["Account", "Yes (your own)"],
    ]),
    h2("Checked or considered, but not used"),
    bullets(
        f"{link('https://celestrak.org/SOCRATES/', 'CelesTrak SOCRATES')}: used once to check our "
        "screening, not by the app. For 56 pairs using the same orbit data, time and miss "
        "distance matched (within about 1 m).",
        "CARTO dark map: needs an API key. Cesium ion: needs an account (its logo still shows). "
        "Esri imagery: expects a token.",
    ),

    h1("3. Features and how they work"),
    table([
        ["Feature", "How it works", "Runs in"],
        ["3D globe", "CesiumJS with three map styles", "Browser"],
        ["Search", "By name or NORAD number: Satellites, Debris or All (Hubble is listed as HST)",
         "Backend"],
        ["Live tracking", "Up to 10 satellites. Positions calculated from orbit data with the "
         "SGP4 model, not measured by GPS", "Browser"],
        ["All satellites / All debris", "Two switches. Satellites are light blue, debris orange. "
         "Debris means everything not on the active list: fragments, rocket bodies, inactive and "
         "unidentified objects. 60 frames per second with both on the development PC", "Browser"],
        ["Full screen panels", "Either side opens over the globe as a frosted-glass sheet (less "
         "blur on phones, for speed). Esc closes it; starting an animation closes it", "Browser"],
        ["Phone view", "Bottom bar with Satellite, Globe and Sky and more. Touch devices draw fewer "
         "pixels, 30 frames per second, and move the dots every 5 s. Open over the home network; "
         "no login, and My location and notifications need https", "Browser"],
        ["Passes", "Next 3 days, above 10 degrees, for a chosen location", "Browser"],
        ["Sky tonight", "Visible passes over 7 nights for the ISS, Tiangong, Hubble and selected "
         "objects: when and where to look, with calendar reminders 10 minutes before. 16 passes "
         "matched the Skyfield library (start within 1 s)", "Browser"],
        ["Pass animation", "Globe view of the pass over your location with a time slider, and a chart "
         "of your sky (middle is straight up, edge is the horizon). Runs from rising to setting",
         "Browser"],
        ["Time zones", "Passes and Sky tonight use the zone of the chosen place, worked out offline "
         "(approximate near borders). Other panels use the computer's time zone", "Browser"],
        ["Navigation satellites", "Six systems, any combination, each with its own marker. NavIC also "
         "shows ground paths, approximate service area and lines to usable satellites", "Browser"],
        ["Position planner", "Usable satellites at least 10 degrees up, now and for 24 hours, with "
         "PDOP (how well spread they are). Ignores buildings, trees and receiver support. NavIC "
         "alone was checked against the Skyfield library: poor, because two working satellites sit "
         "at almost the same spot", "Browser"],
        ["Asteroid watch", "Passes in the next 60 days with distance, speed and size (estimated "
         "from brightness unless measured)", "Backend"],
        ["My field pictures", "Real Sentinel-2 picture of a chosen spot, 10 m detail. Greenness "
         "(NDVI) of a 100 m, 300 m or 1 km square over 6 or 12 months, using only days when at "
         "least 90% of it is cloud free", "Browser"],
        ["Next pictures", "Daytime flights in the next 16 days that put the spot inside the camera "
         "strip of Sentinel-2A, 2B, 2C, Landsat 8, 9 or Resourcesat-2A (test results below)",
         "Browser"],
        ["Cloud forecast", "Clear (under 30% cloud), Partly cloudy or Cloudy (70% or more). Rough "
         "beyond 7 days", "Browser"],
        ["Naked-eye visibility", "Sky dark (Sun 6 degrees below horizon) and satellite sunlit. "
         "Ignores brightness; Sky tonight adds the cloud forecast", "Browser"],
        ["Close approaches", "Skips objects at other altitudes, samples the rest every 60 s, "
         "then second by second around each near miss", "Backend"],
        ["Risk ranking", "Estimated collision probability with reasons", "Backend"],
        ["Replay", "Both objects from 60 s before to 60 s after closest approach", "Browser"],
        ["Watchlist and alerts", "Up to 20 satellites checked every 6 hours, 3 days ahead, for "
         "Medium and High risks within 10 km. Browser notifications while the page is open. Only "
         "works while the backend runs", "Backend"],
        ["Orbit change detector", "Finds sudden steps in altitude (0.2 km or more) or tilt (0.01 "
         "degrees or more) after removing the smooth drift. Misses small or continuous thrust and "
         "sideways turns of the orbit (test results below)", "Backend"],
        ["Re-entry watch", "Official predictions, plus objects with a lowest point under 250 km. "
         "We do not predict dates ourselves", "Backend"],
    ], [0.2, 0.65, 0.15]),

    h2("Orbit change detector: test against official logs"),
    p("Eight research satellites (Jason-3, Sentinel-3A and 3B, Sentinel-6A, CryoSat-2, SWOT, "
      "HaiYang-2C and 2D), 180 days up to 8 December 2026:"),
    table([
        ["Official change in height", "Found"],
        ["0.2 km or more", "2 of 2 (a small sample)"],
        ["Under 0.05 km (routine fine adjustments)", "2 of 43 (both through their tilt change)"],
        ["Reported by us but not in the logs", "0"],
    ], [0.6, 0.4]),
    p("A reported change can be trusted. An empty list does not mean the satellite never fired "
      "its engine. The test found one bug (a raise undone two days later was shown only as a "
      "raise), now fixed."),

    h2("Next pictures: test against real archives"),
    p("Eight places in India, Spain and the USA, 30 days up to 7 December 2026. Every real picture "
      "had been predicted. Predicted days that really had a picture:"),
    table([
        ["Satellite", "Had a picture"],
        ["Sentinel-2B", "30 of 30"],
        ["Sentinel-2C", "28 of 30"],
        ["Sentinel-2A", "18 of 30 (it skips some flights, and the app says so)"],
        ["Landsat 9", "18 of 18"],
        ["Landsat 8", "18 of 19"],
        ["Resourcesat-2A", "Not tested"],
    ], [0.35, 0.65]),

    h2("Collision risk: levels and assumptions"),
    table([
        ["Level", "Chance of collision"],
        ["High", "Above 1 in 10,000"],
        ["Medium", "Between 1 in 10 million and 1 in 10,000"],
        ["Low", "Below 1 in 10 million"],
    ], [0.25, 0.75]),
    p("The two limits follow NASA's collision team (CARA): "
      f"{link('https://www.nasa.gov/cara/step-2-close-approach-risk-assessment', 'NASA CARA')}. "
      "Public data does not say how accurate an orbit is or how big an object is, so we assume:"),
    bullets(
        "Position error up/down and left/right: 0.3 km, plus 0.1 km per day of data age.",
        "Position error ahead/behind: 1 km, plus 1 km per day of data age.",
        "Radius: ISS 55 m, Tiangong 25 m, Starlink 8 m, rocket bodies 5 m, debris 0.5 m, "
        "others 3 m.",
    ),
    p("<b>These results are estimates for ranking, not collision warnings.</b> Public orbit data "
      "can be wrong by kilometres. The assumptions live in backend/app/risk.py."),

    h1("4. Software used"),
    table([
        ["Library", "Version", "Licence", "Purpose", "Website"],
        ["Vue", "3.5", "MIT", "User interface", link("https://vuejs.org")],
        ["CesiumJS", "1.148", "Apache 2.0", "3D globe", link("https://cesium.com/platform/cesiumjs/", "cesium.com")],
        ["satellite.js", "7.2", "MIT", "Orbit maths in the browser", link("https://github.com/shashwatak/satellite-js", "GitHub")],
        ["tz-lookup", "11.8", "CC0", "Time zone of a location", link("https://github.com/photostructure/tz-lookup", "GitHub")],
        ["Rajdhani font", "5 (Fontsource)", "OFL 1.1", "Text, bundled so it works offline", link("https://fontsource.org/fonts/rajdhani", "Fontsource")],
        ["Orbitron font", "5 (Fontsource)", "OFL 1.1", "Headings", link("https://fontsource.org/fonts/orbitron", "Fontsource")],
        ["Vite", "8.4", "MIT", "Frontend build tool", link("https://vite.dev")],
        ["FastAPI", "0.165", "MIT", "Backend API", link("https://fastapi.tiangolo.com", "fastapi.tiangolo.com")],
        ["Uvicorn", "0.55", "BSD", "Backend server", link("https://www.uvicorn.org", "uvicorn.org")],
        ["HTTPX", "0.29", "BSD", "Downloads", link("https://www.python-httpx.org", "python-httpx.org")],
        ["NumPy", "2.5", "BSD and others", "Fast maths", link("https://numpy.org")],
        ["sgp4", "2.27", "MIT", "Orbit maths in the backend", link("https://pypi.org/project/sgp4/", "PyPI")],
        ["python-dotenv", "1.2", "BSD", "Reads backend/.env", link("https://pypi.org/project/python-dotenv/", "PyPI")],
    ], [0.16, 0.09, 0.14, 0.29, 0.32]),

    h1("5. Running the project"),
    p("Backend: <font face='Courier'>cd backend</font>, then "
      "<font face='Courier'>uv run uvicorn app.main:app --reload</font>"),
    p("Frontend: <font face='Courier'>cd frontend</font>, then "
      "<font face='Courier'>npm install</font> and <font face='Courier'>npm run dev</font>. "
      "Open http://localhost:5173."),
    p("Tests: <font face='Courier'>uv run pytest</font> in backend, "
      "<font face='Courier'>npm test</font> in frontend."),

    h1("6. Ideas for later"),
    bullets(
        "Alerts by email or Telegram (needs the app to be hosted).",
        "Put it online (decided on 8 Dec 2026 to stay offline for now): host the frontend and backend so others can open it by a web address. "
        "Check the EOX and Space-Track terms first.",
    ),

    h1("7. Change history"),
    table([["Date", "Change"], *CHANGES], [0.18, 0.82]),
]


def footer(canvas, doc):
    canvas.setFont("Helvetica", 8)
    canvas.drawRightString(A4[0] - 16 * mm, 9 * mm, f"Page {doc.page}")


SimpleDocTemplate(
    str(OUTPUT), pagesize=A4, title="Satellite Tracker: Project Reference",
    leftMargin=16 * mm, rightMargin=16 * mm, topMargin=14 * mm, bottomMargin=16 * mm,
).build(story, onFirstPage=footer, onLaterPages=footer)
print(OUTPUT)
