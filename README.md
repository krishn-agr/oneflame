OneFlame
One shared community bonfire instead of ten small smoky ones.
Live App: https://oneflame.amplify.app  
Built for: WeMakeDevs Winter Hacks (AWS)
---
The Problem
During peak North Indian winter evenings—especially around Christmas and New Year—dozens of small, separate bonfires get lit within the same neighborhood, campus, or residential block. Many burn wet wood or trash, worsening already hazardous winter air quality (AQI 200–400+), while neighbors looking for warmth or company have no real-time way to know where a safe, active bonfire already exists.
The Solution
OneFlame is a real-time, location-aware community bonfire map that encourages neighbors to merge before they light. Instead of starting a new fire every 200 meters, residents can discover verified nearby bonfires, check capacity and remaining burn time, reserve a spot in 3 taps, and coordinate clean fuel or chai—cutting wood consumption and smoke by an estimated ~70% per avoided fire.
---
Key Features
500m "Merge Before You Light" Radar: When a user tries to list a new bonfire, OneFlame automatically calculates Haversine distance against active spots within 500 meters and prompts them to join an existing nearby fire instead.
Live Impact Tracker: Tracks community Fires Avoided, Wood Saved (kg) (~2 kg dry wood per avoided fire), and Estimated CO₂ Prevented (kg) (~1.7 kg CO₂ per kg dry wood).
Real-Time AQI & High-Smog Mode: Fetches live air quality via the Open-Meteo Air Quality API and automatically activates a calm High-Smog advisory banner when local AQI reaches poor levels ($\ge 200$).
Live GPS & Interactive Map: Displays active, ending-soon, and full spots on a clean map with real-time browser GPS ("Locate me" + "Use my GPS" pin drop) and automatic distance sorting.
3-Tap Guest Check-In (No Account Needed): Guests enter a first name, ETA, and optional contribution from the host's wish list (e.g., Dry Wood, Chai/Cups, Peanuts, Guitar). Spots auto-lock as Full when capacity is reached and offer a 1-tap "Jump to nearest open fire" button.
Community Trust & Anti-Fake Protection:
Live camera snapshot capture (no gallery uploads).
Guest "Still burning?" pings and "I'm here — it's real" community verification.
2-strike auto-removal when two users flag "No fire here".
Automatic expiry timers so stale bonfires disappear cleanly from the map.
PIN-Protected Host Panel: Hosts receive a 4-digit PIN upon listing a spot to confirm burn status (`Yes, 1+ hr left`, `Ending in 20 mins`), extend duration (`+30 mins`), toggle capacity (`Mark Full / Reopen`), or end the fire early.
---
AWS Serverless Architecture
OneFlame runs 100% serverlessly on AWS with zero dedicated servers to manage:
```text
Browser (HTML / Tailwind CSS / Leaflet.js / Live GPS)
        │
        ├──▶ AWS Amplify Hosting (CI/CD auto-deployed from GitHub)
        │
        ├──▶ Open-Meteo Air Quality API (Live AQI)
        │
        └──▶ Amazon API Gateway (HTTP API, CORS enabled)
                     │
                     ▼
             AWS Lambda (Python 3.12 — lambda_function.py)
                     │
                     ▼
             Amazon DynamoDB (Table: OneFlameSpots + TTL auto-cleanup)
```
AWS Services Used
Service	Role in OneFlame
AWS Amplify	Hosts the static frontend (`index.html`) with automatic HTTPS (required for browser Live GPS) and GitHub CI/CD via `amplify.yml`.
Amazon API Gateway (HTTP API)	Exposes low-latency REST routes (`GET /spots`, `POST /spots`, `/checkin`, `/ping`, `/verify`, `/flag`, `/host-action`, `/host/lookup`, `/impact/merge`).
AWS Lambda (Python 3.12)	Runs stateless serverless API logic, input validation, PIN verification, capacity locks, 2-strike auto-removal, and impact calculations.
Amazon DynamoDB	Stores active bonfire spots, incoming guest lists, flags, and community merge counters with automatic TTL expiration.
---
Repository Structure
```text
oneflame/
├── index.html           # Complete responsive frontend (UI, Leaflet map, Live GPS, AWS API client)
├── lambda_function.py   # AWS Lambda Python 3.12 backend connected to DynamoDB
├── amplify.yml          # AWS Amplify static deployment build spec
└── README.md            # Project documentation
```
---
API Endpoints
Method	Endpoint	Description
`GET`	`/health`	Service health check
`GET`	`/spots`	Fetch active non-expired spots + live impact totals
`POST`	`/spots`	Create a new bonfire spot and receive a 4-digit Host PIN
`POST`	`/spots/{id}/checkin`	3-tap guest check-in with automatic capacity lock
`POST`	`/spots/{id}/ping`	Send a "Still burning?" ping to the host
`POST`	`/spots/{id}/verify`	Mark a spot as community verified
`POST`	`/spots/{id}/flag`	Flag "No fire here" (auto-removes at 2 flags)
`POST`	`/spots/{id}/host-action`	PIN-protected host updates (`confirm_1hr`, `ending_20m`, `extend_30m`, `toggle_full`, `end_fire`)
`POST`	`/host/lookup`	Unlock the Host Panel using a 4-digit PIN
`POST`	`/impact/merge`	Increment the community avoided-fire counter on 500m merge
---
Quick Demo Guide (For Judges)
Open https://oneflame.amplify.app and verify the green Live AWS badge in the top-left header.
Click Locate me on the map to enable Live GPS and calculate distances from your location.
Click any active bonfire → click I'm Coming → complete the 3-tap check-in → refresh the page to confirm persistence in Amazon DynamoDB.
Click + List a Spot and drop a pin near an existing active fire to trigger the 500m Merge Before You Light radar.
Click Host Panel and unlock with your newly generated 4-digit PIN (or demo PIN `4821` if seeded spots are active) to test live host updates.
---
License
MIT License — built for community warmth and cleaner winter air.
