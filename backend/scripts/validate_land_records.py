"""
Validate backend/data/land_records.json

Checks:
  1. 14-digit numeric ULPIN (^\\d{14}$) + global uniqueness
  2. State LGD code prefix correct (first 2 digits)
  3. Hierarchy fields non-empty (village, taluka, district, state)
  4. Coordinates within India bbox (6-38 N, 68-98 E)
  5. Polygon closed (first == last) + roughly scaled to acreage
  6. Crop in allowlist
  7. Survey number non-empty
  8. landAreaAcres parseable as float > 0
"""
import json, re, math, sys, os

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_PATH = os.path.join(SCRIPT_DIR, "..", "data", "land_records.json")

# State LGD codes
STATE_LGD = {
    "maharashtra": "27", "gujarat": "24", "karnataka": "29",
    "punjab": "03", "rajasthan": "08", "uttar pradesh": "09",
    "madhya pradesh": "23", "tamil nadu": "33", "west bengal": "19",
    "haryana": "06", "bihar": "10", "odisha": "21",
    "telangana": "36", "andhra pradesh": "28", "kerala": "32",
    "chhattisgarh": "22", "jharkhand": "20", "uttarakhand": "05",
    "himachal pradesh": "02", "assam": "18",
}

# Crop allowlist (frontend CROP_TYPES + extended)
CROP_ALLOWLIST = {
    "Rice", "Wheat", "Maize", "Cotton", "Soybean",
    "Sugarcane", "Groundnut", "Chickpea", "Pigeon Pea",
    "Millet", "Sorghum", "Mustard", "Tomato", "Onion", "Potato",
    # Extended crops for mock data
    "Coconut", "Coffee", "Ragi", "Jute", "Tobacco",
    "Bajra", "Paddy", "Tea", "Rubber", "Apple", "Chilli",
}

ULPIN_RE = re.compile(r"^\d{14}$")

def polygon_area_acres(polygon):
    """Approximate area of a lat/lng polygon in acres using Shoelace formula."""
    # Convert to metres relative to centroid
    if not polygon or len(polygon) < 3:
        return 0.0
    lats = [p[0] for p in polygon]
    lngs = [p[1] for p in polygon]
    clat = sum(lats) / len(lats)
    # metres per degree
    m_per_deg_lat = 111320
    m_per_deg_lng = 111320 * math.cos(math.radians(clat))
    # Convert to metres
    xs = [(lng - lngs[0]) * m_per_deg_lng for lng in lngs]
    ys = [(lat - lats[0]) * m_per_deg_lat for lat in lats]
    # Shoelace
    n = len(xs)
    area = 0.0
    for i in range(n):
        j = (i + 1) % n
        area += xs[i] * ys[j]
        area -= xs[j] * ys[i]
    area_m2 = abs(area) / 2.0
    return area_m2 / 4046.86  # to acres


def main():
    with open(DATA_PATH, "r", encoding="utf-8") as f:
        data = json.load(f)

    errors = []
    warnings = []
    all_ulpins = []
    total_records = 0

    for state_key, records in data.items():
        if state_key not in STATE_LGD:
            errors.append(f"Unknown state key: {state_key}")
            continue

        expected_prefix = STATE_LGD[state_key]

        for i, rec in enumerate(records):
            rid = f"{state_key}[{i}] ({rec.get('surveyNumber', '?')})"
            total_records += 1

            # 1. ULPIN format
            ulpin = rec.get("ulpin", "")
            if not ULPIN_RE.match(ulpin):
                errors.append(f"{rid}: ULPIN '{ulpin}' is not 14-digit numeric")
            else:
                if ulpin[:2] != expected_prefix:
                    errors.append(f"{rid}: ULPIN prefix '{ulpin[:2]}' != expected '{expected_prefix}' for {state_key}")
                all_ulpins.append(ulpin)

            # 2. Hierarchy fields
            for field in ("village", "taluka", "district", "state"):
                if not rec.get(field, "").strip():
                    errors.append(f"{rid}: empty {field}")

            # 3. Survey number
            if not rec.get("surveyNumber", "").strip():
                errors.append(f"{rid}: empty surveyNumber")

            # 4. Coordinates in India bbox
            coords = rec.get("coordinates", [])
            if len(coords) != 2:
                errors.append(f"{rid}: coordinates must be [lat, lng]")
            else:
                lat, lng = coords
                if not (6.0 <= lat <= 38.0):
                    errors.append(f"{rid}: lat {lat} outside India (6-38)")
                if not (68.0 <= lng <= 98.0):
                    errors.append(f"{rid}: lng {lng} outside India (68-98)")

            # 5. Polygon closed + area check
            polygon = rec.get("polygon", [])
            if len(polygon) < 4:
                errors.append(f"{rid}: polygon has < 4 vertices")
            else:
                if polygon[0] != polygon[-1]:
                    errors.append(f"{rid}: polygon not closed (first != last)")
                # Area check
                try:
                    acres_str = rec.get("landAreaAcres", "0")
                    declared_acres = float(acres_str)
                    computed_acres = polygon_area_acres(polygon)
                    if declared_acres > 0 and computed_acres > 0:
                        ratio = computed_acres / declared_acres
                        if ratio < 0.5 or ratio > 1.5:
                            warnings.append(
                                f"{rid}: polygon area {computed_acres:.2f} acres "
                                f"vs declared {declared_acres:.2f} (ratio {ratio:.2f})"
                            )
                except (ValueError, TypeError):
                    pass

            # 6. landAreaAcres
            try:
                a = float(rec.get("landAreaAcres", ""))
                if a <= 0:
                    errors.append(f"{rid}: landAreaAcres <= 0")
            except (ValueError, TypeError):
                errors.append(f"{rid}: landAreaAcres not a valid number")

            # 7. Crop in allowlist
            crop = rec.get("cropType", "")
            if crop not in CROP_ALLOWLIST:
                errors.append(f"{rid}: crop '{crop}' not in allowlist")

    # 8. ULPIN uniqueness
    seen = {}
    for u in all_ulpins:
        if u in seen:
            errors.append(f"Duplicate ULPIN: {u}")
        seen[u] = True

    # Report
    print(f"Validated {total_records} records across {len(data)} states")
    print(f"ULPINs: {len(set(all_ulpins))} unique / {len(all_ulpins)} total")
    print()

    if warnings:
        print(f"WARNINGS ({len(warnings)}):")
        for w in warnings:
            print(f"  ! {w}")
        print()

    if errors:
        print(f"ERRORS ({len(errors)}):")
        for e in errors:
            print(f"  X {e}")
        sys.exit(1)
    else:
        print("ALL CHECKS PASSED")
        sys.exit(0)


if __name__ == "__main__":
    main()
