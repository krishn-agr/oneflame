OneFlame

One shared community bonfire instead of ten small smoky ones.

Live App: https://oneflame.amplify.app

GitHub Repo: https://github.com/krishn-agr/oneflame

Built for: WeMakeDevs Winter Hacks (AWS)

AWS Region: ap-southeast-2 (Sydney)

The Problem

During peak North Indian winter evenings—especially around Christmas and New Year—dozens of small, uncoordinated bonfires get lit within the same neighborhood, campus, or residential block. Many burn wet wood or trash, worsening already hazardous winter air quality (AQI 200–400+), while neighbors looking for warmth or company have no real-time way to know where a safe, active bonfire already exists.

The Solution

OneFlame is a real-time, location-aware community bonfire map that encourages neighbors to merge before they light. Instead of starting a new fire every 200 meters, residents can discover verified nearby bonfires, check capacity and remaining burn time, request host approval to join, and coordinate clean fuel or chai—turning cold evenings into warmer, safer, and cleaner community gatherings.

Key Features

500m "Merge Before You Light" Radar: Automatically checks Haversine distance against active spots within 500 meters when creating a new bonfire and nudges users to join an existing nearby fire instead.

Real-Time Live Impact Indicator: Calculates Active Fires, Fires Avoided, Wood Saved (kg) (~2 kg/hr per avoided fire), and Estimated CO₂ Prevented (kg) (~1.7 kg CO₂ per kg wood) strictly from bonfires burning right now—resetting automatically when fires end.

Accounts, Unique @username & Social Identity:

Gmail/email registration and login with salted PBKDF2-HMAC-SHA256 password hashing and 30-day HMAC-SHA256 signed session tokens.

Unique public @username claim, mandatory Instagram username, and optional Snapchat username.

Always-visible My Account panel showing @username, live community star rating, socials, and active hosted bonfires.

Optional Continue with Google OAuth 2.0 support built in.

Host-Only Private Join Requests & Auto Host Panel:

Guests tapping I'm Coming submit their Phone Number and Instagram ID—strictly visible only to the host.

Hosted fires link directly to the creator's account for automatic Host Panel access (plus a backup 4-digit Host PIN).

Hosts inspect pending requesters' @username, star rating, private phone, and Instagram before clicking Accept or Decline.

2/2 Mutual-Exclusive Community Trust & Anti-Fake Checks:

Both Real fire (2/2) and No real fire (2/2) require 2 confirmations.

Voting on one immediately locks out the opposite button (0 attempts left).

Spots reaching 2/2 "No real fire" flags are automatically removed from the map.

Star-Only Member Reviews (1–5 Stars):

Connected bonfire circle members (Host + Accepted guests) can rate each other 1 to 5 stars by @username—zero chat clutter.

Live average ratings carry over to future join requests and host cards.

Interactive Map, AQI & Cozy Experience:

Leaflet.js + OpenStreetMap with crisp Streets and Night modes, live GPS (Locate me / Use my GPS), Pick on map, 500m Radar overlay, and Fit all fires.

Live AQI & High-Smog Advisory powered by Open-Meteo Air Quality API.

Cozy Winter Night / Warm Day theme toggle, subtle Web Audio UI chimes, optional Fire Crackle ambience, and one-tap Google Maps Directions.

AWS Serverless Architecture

OneFlame runs 100% serverlessly on AWS with zero idle servers to manage:

AWS Amplify: Hosts index.html with automatic HTTPS (required for browser Live GPS) and GitHub CI/CD via amplify.yml.

Amazon API Gateway (HTTP API): Low-latency REST routing (ANY /{proxy+}) with CORS enabled for all /auth/*, /spots/*, /host/*, and /impact/* routes.

AWS Lambda (Python 3.12): Runs all backend logic—PBKDF2 hashing, HMAC session tokens, 500m merge math, host-only join requests, 2/2 voting, 1–5 star reviews, and real-time impact calculations.

Amazon DynamoDB: Single-table NoSQL storage (OneFlameSpots) for active bonfires, join requests, user profiles (__USER__#), unique usernames (__USERNAME__#), rating maps, and TTL auto-cleanup.

Repository Structure

index.html — Complete responsive frontend (UI, Leaflet map, Auth Gate, Host Panel, AWS API client)

lambda_function.py — AWS Lambda Python 3.12 backend connected to Amazon DynamoDB

amplify.yml — AWS Amplify static deployment build spec

README.md — Project documentation

API Endpoints

GET /health — Service health check

POST /auth/register — Create account (email, password, unique @username, mandatory IG, optional Snap)

POST /auth/login — Sign in with email and password

POST /auth/google — Optional Google Sign-In ID token verification

GET / POST /auth/me — Fetch signed-in user profile and live star rating

POST /auth/profile — Update display name, @username, IG, and Snap

GET /spots — Fetch active non-expired spots + live burning impact (auto-seeds 4 demo spots if empty)

POST /spots — Create a new bonfire spot (returns auto-linked Host PIN)

POST /spots/{id}/checkin — Send private host-only join request (Phone + IG)

POST /spots/{id}/ping — Send a "Still burning?" ping (once per user)

POST /spots/{id}/verify — Confirm "Real fire" (2/2 required; mutually exclusive with flag)

POST /spots/{id}/flag — Report "No real fire" (2/2 auto-removes; mutually exclusive with verify)

POST /spots/{id}/host-action — Host controls (accept_guest, decline_guest, confirm_1hr, ending_20m, extend_30m, toggle_full, end_fire)

POST /spots/{id}/rate — Submit 1–5 star rating for a connected member by @username

POST /host/lookup — Unlock Host Panel by 4-digit PIN

POST /impact/merge — Return live burning impact on 500m merge

Quick Demo Guide (For Judges)

Open https://oneflame.amplify.app and confirm the green Live AWS badge.

Create an account (Gmail, unique @username, mandatory Instagram) or sign in.

Click Locate me to enable Live GPS and toggle Night Mode or 500m Radar.

Click + List a Spot, place a pin using Use my GPS or Pick on map, and launch a bonfire (it auto-links to your account with Your Fire and a 4-digit PIN).

From a second account, tap I'm Coming to send a private join request (Phone + IG), then accept it from the host's Host Panel.

Test 2/2 community checks and rate connected members 1–5 stars inside the Bonfire Circle.

License

MIT License — built for community warmth and cleaner winter air.
