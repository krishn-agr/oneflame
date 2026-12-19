"""
OneFlame — AWS Lambda Backend (Python 3.12)
Connects API Gateway (HTTP API) to Amazon DynamoDB (Table: OneFlameSpots).

Supported Routes:
  GET  /health                     -> Service status check
  GET  /spots                      -> List active spots + live impact totals (auto-seeds 4 demo spots if empty)
  POST /spots                      -> Create a new bonfire spot and return its 4-digit Host PIN
  POST /spots/{id}/checkin         -> 3-tap guest check-in with auto-capacity lock
  POST /spots/{id}/ping            -> Guest "Still burning?" ping
  POST /spots/{id}/verify          -> Guest "I'm here — it's real" verification
  POST /spots/{id}/flag            -> Anti-fake "No fire here" report (auto-removes at 2 flags)
  POST /spots/{id}/host-action     -> PIN-protected host controls (confirm, ending soon, +30m, full, end)
  POST /host/lookup                -> Unlock Host Panel by 4-digit PIN
  POST /impact/merge               -> Record an avoided fire when a user merges into a nearby spot
"""

import base64
import json
import random
import time
import uuid
from decimal import Decimal
import boto3

# =============================================================================
# DYNAMODB SETUP
# =============================================================================
TABLE_NAME = "OneFlameSpots"
dynamodb = boto3.resource("dynamodb")
table = dynamodb.Table(TABLE_NAME)

CLEAN_FUELS = {"Dry Wood", "Eco-Briquettes", "Smokeless Coal", "Outdoor Heater"}
BASE_FIRES_AVOIDED = 4  # Starting baseline for seeded community merges
_PARTITION_KEY = None


# =============================================================================
# HELPER FUNCTIONS
# =============================================================================
def _get_partition_key():
    """Detect whether the DynamoDB table uses 'id' or 'spotId' as its partition key."""
    global _PARTITION_KEY
    if not _PARTITION_KEY:
        schema = table.key_schema
        _PARTITION_KEY = schema[0]["AttributeName"]
    return _PARTITION_KEY


def _put_item_safe(item):
    """Ensure the table's exact partition key attribute is always present before writing."""
    pk = _get_partition_key()
    doc = dict(item)
    spot_id = doc.get("id") or doc.get("spotId")
    doc["id"] = spot_id
    doc[pk] = spot_id
    table.put_item(Item=_to_ddb(doc))


def _get_item_safe(spot_id):
    """Fetch an item using whichever partition key name the table was created with."""
    pk = _get_partition_key()
    return table.get_item(Key={pk: spot_id}).get("Item")


def _to_ddb(obj):
    """Convert Python floats to Decimal so DynamoDB accepts them."""
    return json.loads(json.dumps(obj), parse_float=Decimal)


def _json_default(obj):
    """Serialize DynamoDB Decimal values cleanly back into JSON numbers."""
    if isinstance(obj, Decimal):
        return int(obj) if obj % 1 == 0 else float(obj)
    raise TypeError(f"Object of type {type(obj)} is not JSON serializable")


def _resp(status_code, payload):
    """Build a standard API Gateway HTTP response with open CORS headers."""
    return {
        "statusCode": status_code,
        "headers": {
            "Content-Type": "application/json",
            "Access-Control-Allow-Origin": "*",
            "Access-Control-Allow-Headers": "*",
            "Access-Control-Allow-Methods": "GET,POST,OPTIONS",
        },
        "body": json.dumps(payload, default=_json_default),
    }


def _parse_body(event):
    """Safely decode and parse JSON request bodies from API Gateway."""
    raw = event.get("body") or ""
    if event.get("isBase64Encoded") and raw:
        raw = base64.b64decode(raw).decode("utf-8")
    if not raw:
        return {}
    try:
        return json.loads(raw)
    except Exception:
        return {}


def _public_spot(item, now):
    """Prepare a spot item for the frontend (hides hostPin, updates ending-soon status)."""
    spot = dict(item)
    if "id" not in spot and "spotId" in spot:
        spot["id"] = spot["spotId"]
    spot.pop("hostPin", None)
    spot.pop("itemType", None)

    expires_at = int(spot.get("expiresAt", now + 3600))
    status = spot.get("status", "ACTIVE")
    if status == "ACTIVE" and (expires_at - now) <= 1500:
        spot["status"] = "ENDING_SOON"
    return spot


def _compute_impact(items):
    """Calculate Fires Avoided, Wood Saved (kg), and Est. CO2 Prevented (kg)."""
    merges = 0
    for it in items:
        item_id = it.get("id") or it.get("spotId")
        if item_id == "__META__":
            merges += int(it.get("extraMerges", 0))
        else:
            merges += int(it.get("merges", 0))

    fires_avoided = BASE_FIRES_AVOIDED + merges
    wood_saved_kg = round(fires_avoided * 2.0, 1)
    co2_saved_kg = round(wood_saved_kg * 1.7, 1)
    return {
        "firesAvoided": fires_avoided,
        "woodSavedKg": wood_saved_kg,
        "co2SavedKg": co2_saved_kg,
    }


def _seed_if_empty(now):
    """Seed 4 realistic North Delhi sample spots on first load so the map is never blank."""
    existing = table.scan(Limit=1).get("Items", [])
    if existing:
        return

    demo_spots = [
        {
            "id": "sp-gate2",
            "title": "Park Gate 2 Christmas Bonfire",
            "areaLabel": "Near Park Gate 2",
            "lat": 28.6914,
            "lng": 77.2116,
            "vibe": "Christmas Hangout",
            "accessTier": "Public",
            "fuelType": "Dry Wood",
            "cleanBurn": True,
            "verified": True,
            "confirmations": 3,
            "fakeFlags": 0,
            "status": "ACTIVE",
            "currentCount": 5,
            "maxCapacity": 10,
            "expiresAt": now + 75 * 60,
            "lastConfirmedAt": now - 5 * 60,
            "hostReply": "Yes, 1+ hr left",
            "stillBurningPings": 1,
            "wishList": ["Dry Wood", "Chai / Cups", "Peanuts", "Guitar"],
            "hostNote": "Warm tea and peanuts available. Everyone welcome.",
            "incomingGuests": [
                {"name": "Aman", "eta": "10 mins", "bringing": "Peanuts"},
                {"name": "Riya", "eta": "5 mins", "bringing": "Chai / Cups"},
            ],
            "photoUrl": None,
            "photoTimestamp": None,
            "hostPin": "4821",
            "merges": 0,
            "createdAt": now - 1200,
            "ttl": now + 18000,
        },
        {
            "id": "sp-hostel",
            "title": "Hostel Lawn Eco-Fire",
            "areaLabel": "Central Hostel Lawn",
            "lat": 28.6938,
            "lng": 77.2145,
            "vibe": "Chill Acoustic",
            "accessTier": "Campus",
            "fuelType": "Eco-Briquettes",
            "cleanBurn": True,
            "verified": True,
            "confirmations": 2,
            "fakeFlags": 0,
            "status": "ACTIVE",
            "currentCount": 7,
            "maxCapacity": 8,
            "expiresAt": now + 100 * 60,
            "lastConfirmedAt": now - 8 * 60,
            "hostReply": "Yes, 1+ hr left",
            "stillBurningPings": 0,
            "wishList": ["Chai / Cups", "Guitar", "Peanuts"],
            "hostNote": "Low-smoke eco-briquettes. One spot left.",
            "incomingGuests": [
                {"name": "Kabir", "eta": "5 mins", "bringing": "Guitar"}
            ],
            "photoUrl": None,
            "photoTimestamp": None,
            "hostPin": "3190",
            "merges": 0,
            "createdAt": now - 1500,
            "ttl": now + 18000,
        },
        {
            "id": "sp-gate4",
            "title": "Gate 4 Chai Circle",
            "areaLabel": "Gate 4 Corner",
            "lat": 28.6876,
            "lng": 77.2074,
            "vibe": "Chai & Stories",
            "accessTier": "Public",
            "fuelType": "Dry Wood",
            "cleanBurn": True,
            "verified": False,
            "confirmations": 0,
            "fakeFlags": 0,
            "status": "ENDING_SOON",
            "currentCount": 4,
            "maxCapacity": 10,
            "expiresAt": now + 20 * 60,
            "lastConfirmedAt": now - 12 * 60,
            "hostReply": "Ending in 20 mins",
            "stillBurningPings": 0,
            "wishList": ["Dry Wood", "Chai / Cups"],
            "hostNote": "Quick warmth stop near the market gate.",
            "incomingGuests": [],
            "photoUrl": None,
            "photoTimestamp": None,
            "hostPin": "6504",
            "merges": 0,
            "createdAt": now - 1800,
            "ttl": now + 18000,
        },
        {
            "id": "sp-blockc",
            "title": "Block C Terrace Fire",
            "areaLabel": "Block C Sector",
            "lat": 28.6922,
            "lng": 77.2058,
            "vibe": "Just Warmth",
            "accessTier": "Society",
            "fuelType": "Smokeless Coal",
            "cleanBurn": True,
            "verified": True,
            "confirmations": 4,
            "fakeFlags": 0,
            "status": "FULL",
            "currentCount": 10,
            "maxCapacity": 10,
            "expiresAt": now + 55 * 60,
            "lastConfirmedAt": now - 4 * 60,
            "hostReply": "Yes, 1+ hr left",
            "stillBurningPings": 0,
            "wishList": ["Peanuts", "Chai / Cups"],
            "hostNote": "Full for tonight — please check nearby open spots.",
            "incomingGuests": [
                {"name": "Neha", "eta": "10 mins", "bringing": "Peanuts"}
            ],
            "photoUrl": None,
            "photoTimestamp": None,
            "hostPin": "8812",
            "merges": 0,
            "createdAt": now - 2100,
            "ttl": now + 18000,
        },
    ]

    for spot in demo_spots:
        _put_item_safe(spot)


# =============================================================================
# MAIN LAMBDA HANDLER
# =============================================================================
def lambda_handler(event, context):
    try:
        http_ctx = event.get("requestContext", {}).get("http", {})
        method = (http_ctx.get("method") or event.get("httpMethod") or "GET").upper()

        # Always answer CORS preflight requests
        if method == "OPTIONS":
            return _resp(200, {"ok": True})

        raw_path = event.get("rawPath") or event.get("path") or "/"
        parts = [p for p in raw_path.strip("/").split("/") if p]

        # Strip optional API Gateway stage prefix if present
        if parts and parts[0] in ("default", "$default", "prod", "dev", "v1"):
            parts = parts[1:]

        now = int(time.time())
        body = _parse_body(event)

        # 1. Health Check: GET / or GET /health
        if not parts or parts == ["health"]:
            return _resp(200, {"ok": True, "service": "OneFlame AWS API"})

        # 2. List Active Spots + Impact: GET /spots
        if method == "GET" and parts == ["spots"]:
            _seed_if_empty(now)
            all_items = table.scan().get("Items", [])
            active_spots = []

            for it in all_items:
                item_id = it.get("id") or it.get("spotId")
                if item_id == "__META__":
                    continue
                status = it.get("status", "ACTIVE")
                expires_at = int(it.get("expiresAt", now + 3600))
                if status != "ENDED" and expires_at > now:
                    active_spots.append(_public_spot(it, now))

            active_spots.sort(key=lambda s: int(s.get("createdAt", 0)), reverse=True)
            return _resp(
                200,
                {
                    "spots": active_spots,
                    "impact": _compute_impact(all_items),
                },
            )

        # 3. Create New Spot: POST /spots
        if method == "POST" and parts == ["spots"]:
            spot_id = "sp-" + uuid.uuid4().hex[:8]
            host_pin = str(random.randint(1000, 9999))
            duration_mins = max(30, min(240, int(body.get("durationMinutes") or 120)))
            current_count = max(1, min(50, int(body.get("currentCount") or 2)))
            max_capacity = max(current_count, min(50, int(body.get("maxCapacity") or 10)))
            fuel_type = str(body.get("fuelType") or "Dry Wood")

            # Keep optional camera photo comfortably under DynamoDB's 400KB item limit
            photo_url = body.get("photoUrl")
            if not isinstance(photo_url, str) or len(photo_url) > 250000:
                photo_url = None

            item = {
                "id": spot_id,
                "title": str(body.get("title") or "Neighborhood Bonfire").strip()[:80],
                "areaLabel": str(body.get("areaLabel") or "Nearby Spot").strip()[:80],
                "lat": float(body.get("lat") or 28.6900),
                "lng": float(body.get("lng") or 77.2100),
                "vibe": str(body.get("vibe") or "Christmas Hangout"),
                "accessTier": str(body.get("accessTier") or "Public"),
                "fuelType": fuel_type,
                "cleanBurn": fuel_type in CLEAN_FUELS,
                "verified": False,
                "confirmations": 0,
                "fakeFlags": 0,
                "status": "FULL" if current_count >= max_capacity else "ACTIVE",
                "currentCount": current_count,
                "maxCapacity": max_capacity,
                "expiresAt": now + duration_mins * 60,
                "lastConfirmedAt": now,
                "hostReply": "Just lit",
                "stillBurningPings": 0,
                "wishList": list(body.get("wishList") or ["Dry Wood", "Chai / Cups"]),
                "hostNote": str(body.get("hostNote") or "").strip()[:200],
                "incomingGuests": [],
                "photoUrl": photo_url,
                "photoTimestamp": now if photo_url else None,
                "hostPin": host_pin,
                "merges": 0,
                "createdAt": now,
                "ttl": now + duration_mins * 60 + 7200,
            }
            _put_item_safe(item)
            return _resp(201, {"spot": _public_spot(item, now), "hostPin": host_pin})

        # 4. Unlock Host Panel by 4-Digit PIN: POST /host/lookup
        if method == "POST" and parts == ["host", "lookup"]:
            pin = str(body.get("pin") or "").strip()
            all_items = table.scan().get("Items", [])
            for it in all_items:
                item_id = it.get("id") or it.get("spotId")
                if item_id == "__META__":
                    continue
                if str(it.get("hostPin")) == pin and it.get("status") != "ENDED":
                    return _resp(200, {"spot": _public_spot(it, now)})
            return _resp(404, {"error": "No active spot found for that PIN"})

        # 5. Record a 500m "Join Existing Fire Instead" Merge: POST /impact/merge
        if method == "POST" and parts == ["impact", "merge"]:
            meta = _get_item_safe("__META__") or {
                "id": "__META__",
                "extraMerges": 0,
            }
            meta["extraMerges"] = int(meta.get("extraMerges", 0)) + 1
            _put_item_safe(meta)
            all_items = table.scan().get("Items", [])
            return _resp(200, {"impact": _compute_impact(all_items)})

        # 6. Per-Spot Actions: POST /spots/{id}/{action}
        if method == "POST" and len(parts) == 3 and parts[0] == "spots":
            spot_id, action = parts[1], parts[2]
            item = _get_item_safe(spot_id)
            if not item or item.get("status") == "ENDED":
                return _resp(404, {"error": "Spot not found"})

            # 6a. Guest 3-Tap Check-In
            if action == "checkin":
                current_count = int(item.get("currentCount", 0))
                max_capacity = int(item.get("maxCapacity", 10))
                if item.get("status") == "FULL" or current_count >= max_capacity:
                    return _resp(409, {"error": "Spot is full"})

                guest = {
                    "name": str(body.get("name") or "Guest").strip()[:30],
                    "eta": str(body.get("eta") or "10 mins"),
                    "bringing": str(body.get("bringing") or "Just coming for warmth"),
                }
                guests = list(item.get("incomingGuests", []))
                guests.append(guest)
                item["incomingGuests"] = guests[-25:]
                item["currentCount"] = current_count + 1
                item["merges"] = int(item.get("merges", 0)) + 1
                if item["currentCount"] >= max_capacity:
                    item["status"] = "FULL"

                _put_item_safe(item)
                all_items = table.scan().get("Items", [])
                return _resp(
                    200,
                    {
                        "spot": _public_spot(item, now),
                        "impact": _compute_impact(all_items),
                    },
                )

            # 6b. "Still burning?" Ping
            if action == "ping":
                item["stillBurningPings"] = int(item.get("stillBurningPings", 0)) + 1
                _put_item_safe(item)
                return _resp(200, {"spot": _public_spot(item, now)})

            # 6c. Community Verification ("I'm here — it's real")
            if action == "verify":
                item["confirmations"] = int(item.get("confirmations", 0)) + 1
                item["verified"] = True
                item["lastConfirmedAt"] = now
                _put_item_safe(item)
                return _resp(200, {"spot": _public_spot(item, now)})

            # 6d. Anti-Fake 2-Strike Auto-Removal ("No fire here")
            if action == "flag":
                flags = int(item.get("fakeFlags", 0)) + 1
                item["fakeFlags"] = flags
                removed = flags >= 2
                if removed:
                    item["status"] = "ENDED"
                _put_item_safe(item)
                return _resp(
                    200,
                    {"removed": removed, "spot": _public_spot(item, now)},
                )

            # 6e. PIN-Protected Host Panel Actions
            if action == "host-action":
                pin = str(body.get("pin") or "").strip()
                if pin != str(item.get("hostPin")):
                    return _resp(403, {"error": "Incorrect 4-digit PIN"})

                cmd = str(body.get("action") or "")
                if cmd == "confirm_1hr":
                    item["lastConfirmedAt"] = now
                    item["hostReply"] = "Yes, 1+ hr left"
                    item["stillBurningPings"] = 0
                    item["expiresAt"] = max(int(item.get("expiresAt", now)), now + 3600)
                    if item.get("status") == "ENDING_SOON":
                        item["status"] = "ACTIVE"
                elif cmd == "ending_20m":
                    item["lastConfirmedAt"] = now
                    item["hostReply"] = "Ending in 20 mins"
                    item["stillBurningPings"] = 0
                    item["status"] = "ENDING_SOON"
                    item["expiresAt"] = now + 20 * 60
                elif cmd == "extend_30m":
                    item["expiresAt"] = max(int(item.get("expiresAt", now)), now) + 30 * 60
                    item["lastConfirmedAt"] = now
                    item["stillBurningPings"] = 0
                    if item.get("status") == "ENDING_SOON":
                        item["status"] = "ACTIVE"
                elif cmd == "toggle_full":
                    if item.get("status") == "FULL":
                        item["status"] = "ACTIVE"
                        if int(item.get("currentCount", 0)) >= int(item.get("maxCapacity", 10)):
                            item["maxCapacity"] = int(item.get("maxCapacity", 10)) + 2
                    else:
                        item["status"] = "FULL"
                    item["lastConfirmedAt"] = now
                elif cmd == "end_fire":
                    item["status"] = "ENDED"
                    item["hostReply"] = "Ended"
                    item["stillBurningPings"] = 0
                else:
                    return _resp(400, {"error": f"Unknown host action: {cmd}"})

                _put_item_safe(item)
                return _resp(200, {"spot": _public_spot(item, now)})

        return _resp(404, {"error": f"Unknown route: {method} {raw_path}"})

    except Exception as exc:
        return _resp(
            500,
            {
                "error": str(exc),
                "hint": "Check that DynamoDB table 'OneFlameSpots' exists in the same AWS region as Lambda and that Lambda has AmazonDynamoDBFullAccess.",
            },
        )
