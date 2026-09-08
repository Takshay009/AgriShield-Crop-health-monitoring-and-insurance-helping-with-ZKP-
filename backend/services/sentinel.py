import os
import json
import math
import requests
from datetime import datetime, timedelta

SH_CLIENT_ID = os.getenv("SH_CLIENT_ID")
SH_CLIENT_SECRET = os.getenv("SH_CLIENT_SECRET")
SNAPSHOT_MAX_CLOUD_COVERAGE = int(os.getenv("SNAPSHOT_MAX_CLOUD_COVERAGE", "30"))

def get_sh_token():
    if not SH_CLIENT_ID or not SH_CLIENT_SECRET:
        return None
    # Prefer the documented realm endpoint; fall back to the legacy URL if needed.
    token_urls = [
        "https://services.sentinel-hub.com/auth/realms/main/protocol/openid-connect/token",
        "https://services.sentinel-hub.com/oauth/token",
    ]
    payload = {
        "grant_type": "client_credentials",
        "client_id": SH_CLIENT_ID,
        "client_secret": SH_CLIENT_SECRET
    }
    for url in token_urls:
        try:
            resp = requests.post(url, data=payload)
            resp.raise_for_status()
            return resp.json().get("access_token")
        except Exception as e:
            print(f"Sentinel Hub Auth Error ({url}): {e}")
    return None

def load_polygon_latlng(boundary_geojson: str):
    """Parse the stored farm boundary (list of [lat, lng]) into a closed polygon."""
    polygon = json.loads(boundary_geojson)
    if not polygon or len(polygon) < 3:
        return None
    if polygon[0] != polygon[-1]:
        polygon = polygon + [polygon[0]]
    return polygon

def to_geojson_polygon(polygon_latlng):
    """Convert [lat, lng] points to GeoJSON [lng, lat] coordinates for Sentinel Hub."""
    return [[pt[1], pt[0]] for pt in polygon_latlng]

def polygon_bbox(polygon_latlng):
    """Compute [min_lat, min_lng, max_lat, max_lng] from a [lat, lng] polygon."""
    lats = [pt[0] for pt in polygon_latlng]
    lngs = [pt[1] for pt in polygon_latlng]
    return min(lats), min(lngs), max(lats), max(lngs)

def fetch_real_ndvi(farm_id: str, boundary_geojson: str, date_str: str) -> float:
    token = get_sh_token()
    if not token:
        # Fallback to mock if API keys not set or auth failed
        from services.core import mock_ndvi
        return mock_ndvi(farm_id, date_str)

    polygon = load_polygon_latlng(boundary_geojson)
    if not polygon:
        from services.core import mock_ndvi
        return mock_ndvi(farm_id, date_str)

    # Sentinel Hub Statistical API Request
    url = "https://services.sentinel-hub.com/api/v1/statistics"
    headers = {
        "Authorization": f"Bearer {token}",
        "Content-Type": "application/json"
    }
    
    dt = datetime.strptime(date_str, "%Y-%m-%d")
    time_from = (dt - timedelta(days=30)).strftime("%Y-%m-%dT00:00:00Z")
    time_to = dt.strftime("%Y-%m-%dT23:59:59Z")

    evalscript = """
    //VERSION=3
    function setup() {
        return {
            input: ["B04", "B08", "dataMask"],
            output: [
                { id: "default", bands: 1 },
                { id: "dataMask", bands: 1 }
            ]
        };
    }
    function evaluatePixel(samples) {
        let ndvi = (samples.B08 - samples.B04) / (samples.B08 + samples.B04);
        return {
            default: [ndvi],
            dataMask: [samples.dataMask]
        };
    }
    """

    payload = {
        "input": {
            "bounds": {
                "geometry": {
                    "type": "Polygon",
                    "coordinates": [to_geojson_polygon(polygon)]
                }
            },
            "data": [{
                "type": "sentinel-2-l2a",
                "dataFilter": {
                    "timeRange": {
                        "from": time_from,
                        "to": time_to
                    },
                    "mosaickingOrder": "leastCC",
                    "maxCloudCoverage": SNAPSHOT_MAX_CLOUD_COVERAGE
                }
            }]
        },
        "aggregation": {
            "timeRange": {
                "from": time_from,
                "to": time_to
            },
            "aggregationInterval": {
                "of": "P30D"
            },
            "evalscript": evalscript
        }
    }

    try:
        resp = requests.post(url, headers=headers, json=payload)
        resp.raise_for_status()
        data = resp.json()
        
        # Parse the statistics response to get mean NDVI
        stats = data.get("data", [])
        if stats and len(stats) > 0:
            outputs = stats[0].get("outputs", {})
            default_stats = outputs.get("default", {}).get("bands", {})
            b0_stats = default_stats.get("B0", {})
            mean_ndvi = b0_stats.get("stats", {}).get("mean")
            if mean_ndvi is not None:
                return round(float(mean_ndvi), 3)
    except Exception as e:
        print(f"Sentinel Hub Stat API Error: {e}")

    # Fallback if API fails
    from services.core import mock_ndvi
    return mock_ndvi(farm_id, date_str)


TRUE_COLOR_EVALSCRIPT = """
//VERSION=3
function setup() {
  return {
    input: ["B02", "B03", "B04", "dataMask"],
    output: { bands: 3 }
  };
}
function evaluatePixel(sample) {
  let gain = 2.0;
  return [
    sample.B04 * gain,
    sample.B03 * gain,
    sample.B02 * gain
  ];
}
"""

NDVI_EVALSCRIPT = """
//VERSION=3
function setup() {
  return {
    input: ["B04", "B08", "dataMask"],
    output: { bands: 3 }
  };
}
function evaluatePixel(sample) {
  let ndvi = (sample.B08 - sample.B04) / (sample.B08 + sample.B04);
  let c = 0.5;
  let min = -0.6;
  let max = 0.6;
  let val = Math.min(Math.max((ndvi - min) / (max - min), 0), 1);
  // Viridis-like colormap (purple -> blue -> green -> yellow)
  let r = c * (0.2675 * Math.exp(-4 * Math.pow(val - 0.45, 2)) + 0.4842 + 0.4038 * val);
  let g = c * (0.1843 * Math.exp(-4 * Math.pow(val - 0.36, 2)) + 0.5286 + 0.2795 * val);
  let b = c * (0.2855 * Math.exp(-4 * Math.pow(val - 0.55, 2)) + 0.3683 + 0.1848 * val);
  return [
    r > 1 ? 1 : r,
    g > 1 ? 1 : g,
    b > 1 ? 1 : b
  ];
}
"""

def snapshot_output_size(polygon_latlng, max_px=1024):
    """Compute output width/height matching the boundary's aspect ratio."""
    min_lat, min_lng, max_lat, max_lng = polygon_bbox(polygon_latlng)
    lon_span = max_lng - min_lng
    lat_span = max_lat - min_lat
    if lon_span <= 0 or lat_span <= 0:
        return 1024, 1024
    mid_lat = (min_lat + max_lat) / 2
    meters_x = lon_span * 111320.0 * math.cos(math.radians(mid_lat))
    meters_y = lat_span * 110574.0
    ratio = meters_x / meters_y if meters_y > 0 else 1.0

    if ratio >= 1:
        width = max_px
        height = max(256, round(max_px / ratio))
    else:
        height = max_px
        width = max(256, round(max_px * ratio))
    return int(min(width, max_px)), int(min(height, max_px))

def fetch_satellite_snapshot(boundary_geojson: str, variant: str = "rgb", date_str: str = None):
    """Fetch a PNG snapshot of the farm polygon from Sentinel-2.

    variants: 'rgb' (true color) | 'ndvi' (false color NDVI).
    Returns raw PNG bytes, or None if creds/API unavailable.
    """
    token = get_sh_token()
    if not token:
        return None

    polygon = load_polygon_latlng(boundary_geojson)
    if not polygon:
        return None

    dt = datetime.strptime(date_str or datetime.utcnow().strftime("%Y-%m-%d"), "%Y-%m-%d")
    time_from = (dt - timedelta(days=45)).strftime("%Y-%m-%dT00:00:00Z")
    time_to = dt.strftime("%Y-%m-%dT23:59:59Z")

    evalscript = NDVI_EVALSCRIPT if variant == "ndvi" else TRUE_COLOR_EVALSCRIPT
    width, height = snapshot_output_size(polygon)

    payload = {
        "input": {
            "bounds": {
                "geometry": {
                    "type": "Polygon",
                    "coordinates": [to_geojson_polygon(polygon)]
                }
            },
            "data": [{
                "type": "sentinel-2-l2a",
                "dataFilter": {
                    "timeRange": {
                        "from": time_from,
                        "to": time_to
                    },
                    "mosaickingOrder": "leastCC",
                    "maxCloudCoverage": SNAPSHOT_MAX_CLOUD_COVERAGE
                }
            }]
        },
        "evalscript": evalscript,
        "output": {
            "width": width,
            "height": height,
            "responses": [{
                "identifier": "default",
                "format": {"type": "image/png"}
            }]
        }
    }

    url = "https://services.sentinel-hub.com/api/v1/process"
    headers = {
        "Authorization": f"Bearer {token}",
        "Content-Type": "application/json"
    }

    try:
        resp = requests.post(url, headers=headers, json=payload, timeout=60)
        resp.raise_for_status()
        return resp.content
    except Exception as e:
        print(f"Sentinel Hub Process API Error ({variant}): {e}")
        return None
