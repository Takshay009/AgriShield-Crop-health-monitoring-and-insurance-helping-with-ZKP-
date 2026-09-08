from typing import Optional, Dict, Any, List
import json, os, math

# ---------------------------------------------------------------------------
# Standardised response schema
# ---------------------------------------------------------------------------
# {
#   "ownerName": str,
#   "surveyNumber": str,
#   "landArea": str,        # in hectares (converted from acres in JSON)
#   "landAreaAcres": str,   # original acres value from JSON (pass-through)
#   "village": str,
#   "taluka": str,
#   "district": str,
#   "state": str,
#   "coordinates": [lat, lng],   # centre of the parcel
#   "polygon": [[lat,lng], ...], # boundary vertices (WGS-84)
#   "cropType": str,
#   "surveyFormat": str,         # per-state format identifier
#   "source": str
# }
# ---------------------------------------------------------------------------

# ── JSON data loader ────────────────────────────────────────────────
_DATA_PATH = os.path.join(
    os.path.dirname(os.path.abspath(__file__)), "..", "data", "land_records.json"
)

def _load_land_records() -> Dict[str, List[Dict[str, Any]]]:
    """Load all land records from the central JSON file."""
    try:
        with open(_DATA_PATH, "r", encoding="utf-8") as f:
            return json.load(f)
    except FileNotFoundError:
        return {}

_ALL_RECORDS: Dict[str, List[Dict[str, Any]]] = _load_land_records()

ACRES_TO_HA = 0.404686


def _build_demo_records(state_key: str) -> Dict[str, Dict[str, Any]]:
    """
    Build a DEMO_RECORDS dict keyed by survey number (upper-cased)
    from the central JSON for a given state.
    """
    records = _ALL_RECORDS.get(state_key, [])
    demo: Dict[str, Dict[str, Any]] = {}
    for rec in records:
        key = rec.get("surveyNumber", "").strip().upper()
        if key:
            demo[key] = rec
    return demo


class LandRecordAdapter:
    """
    Common interface for all State Land Record Adapters.
    Returns a standardised dictionary or raises ValueError.
    """
    STATE_KEY: str = ""

    def __init__(self):
        self.DEMO_RECORDS = _build_demo_records(self.STATE_KEY)

    def lookup(self, survey_number: Optional[str] = None, ulpin: Optional[str] = None) -> Dict[str, Any]:
        """
        1. Try matching a survey_number (case-insensitive) or ulpin (exact 14-digit)
           in local DEMO_RECORDS.
        2. Convert acres → hectares for the response.
        3. If not found, raise ValueError explaining how to get real access.
        """
        s_clean = (survey_number or "").strip().upper()
        u_clean = (ulpin or "").strip()

        matched = None

        # Direct key lookup (survey number)
        if s_clean and s_clean in self.DEMO_RECORDS:
            matched = self.DEMO_RECORDS[s_clean]

        # Scan values for matching surveyNumber (case-insensitive) or ulpin (exact)
        if not matched:
            for rec in self.DEMO_RECORDS.values():
                if s_clean and rec.get("surveyNumber", "").strip().upper() == s_clean:
                    matched = rec
                    break
                if u_clean and rec.get("ulpin", "").strip() == u_clean:
                    matched = rec
                    break

        if not matched:
            raise ValueError(self._unavailable_message())

        return self._convert_response(matched)

    def _convert_response(self, rec: Dict[str, Any]) -> Dict[str, Any]:
        """Convert acres → hectares and return standardised response."""
        result = dict(rec)  # shallow copy

        # Convert landAreaAcres → landArea (hectares)
        acres_str = result.get("landAreaAcres", result.get("landArea", "0"))
        try:
            acres = float(acres_str)
            hectares = acres * ACRES_TO_HA
            result["landArea"] = f"{hectares:.2f}"
            result["landAreaAcres"] = f"{acres:.2f}"
        except (ValueError, TypeError):
            result["landArea"] = acres_str
            result["landAreaAcres"] = acres_str

        return result

    def _unavailable_message(self) -> str:
        demo_keys = list(self.DEMO_RECORDS.keys())
        if demo_keys:
            keys_str = ", ".join(demo_keys[:5])
            return (
                f"Official government API requires authorised credentials and/or CAPTCHA. "
                f"Try survey numbers: {keys_str} for the demo. "
                f"Otherwise, switch to Manual Entry."
            )
        return (
            "Official government API requires authorised credentials and/or CAPTCHA. "
            "Please use Manual Entry."
        )


# ==========================================================================
# STATE ADAPTERS  – 20 states, all with demo records from JSON
# ==========================================================================

class MaharashtraAdapter(LandRecordAdapter):
    """Maharashtra – Mahabhulekh / Bhu-naksha"""
    STATE_KEY = "maharashtra"

    def _unavailable_message(self):
        demo_keys = ", ".join(self.DEMO_RECORDS.keys())
        return (
            "Maharashtra Mahabhulekh integration requires Mahabhumi API Gateway access. "
            f"Try survey numbers: {demo_keys} for the demo. "
            "Otherwise, switch to Manual Entry."
        )


class GujaratAdapter(LandRecordAdapter):
    """Gujarat – AnyRoR / e-Dhara"""
    STATE_KEY = "gujarat"

    def _unavailable_message(self):
        demo_keys = ", ".join(self.DEMO_RECORDS.keys())
        return (
            "Gujarat AnyRoR integration requires enterprise API credentials and CAPTCHA validation. "
            f"Try survey numbers: {demo_keys} for the demo. "
            "Otherwise, switch to Manual Entry."
        )


class KarnatakaAdapter(LandRecordAdapter):
    """Karnataka – Bhoomi / Kaveri-GIS"""
    STATE_KEY = "karnataka"

    def _unavailable_message(self):
        demo_keys = ", ".join(self.DEMO_RECORDS.keys())
        return (
            "Karnataka Bhoomi integration requires state XML-RPC credentials. "
            f"Try survey numbers: {demo_keys} for the demo. "
            "Otherwise, switch to Manual Entry."
        )


class PunjabAdapter(LandRecordAdapter):
    """Punjab – PLRS"""
    STATE_KEY = "punjab"

    def _unavailable_message(self):
        demo_keys = ", ".join(self.DEMO_RECORDS.keys())
        return (
            "Punjab PLRS integration requires official portal API authorization. "
            f"Try survey numbers: {demo_keys} for the demo. "
            "Otherwise, switch to Manual Entry."
        )


class RajasthanAdapter(LandRecordAdapter):
    """Rajasthan – Apna Khata"""
    STATE_KEY = "rajasthan"

    def _unavailable_message(self):
        demo_keys = ", ".join(self.DEMO_RECORDS.keys())
        return (
            "Rajasthan Apna Khata integration requires secure department credentials. "
            f"Try survey numbers: {demo_keys} for the demo. "
            "Otherwise, switch to Manual Entry."
        )


class UttarPradeshAdapter(LandRecordAdapter):
    """Uttar Pradesh – Bhulekh UP"""
    STATE_KEY = "uttar pradesh"

    def _unavailable_message(self):
        demo_keys = ", ".join(self.DEMO_RECORDS.keys())
        return (
            "Uttar Pradesh Bhulekh UP integration requires NIC API gateway permissions. "
            f"Try survey numbers: {demo_keys} for the demo. "
            "Otherwise, switch to Manual Entry."
        )


class MadhyaPradeshAdapter(LandRecordAdapter):
    """Madhya Pradesh – MP Bhulekh"""
    STATE_KEY = "madhya pradesh"

    def _unavailable_message(self):
        demo_keys = ", ".join(self.DEMO_RECORDS.keys())
        return (
            "Madhya Pradesh MP Bhulekh integration requires department logins. "
            f"Try survey numbers: {demo_keys} for the demo. "
            "Otherwise, switch to Manual Entry."
        )


class TamilNaduAdapter(LandRecordAdapter):
    """Tamil Nadu – Tamil Nilam"""
    STATE_KEY = "tamil nadu"

    def _unavailable_message(self):
        demo_keys = ", ".join(self.DEMO_RECORDS.keys())
        return (
            "Tamil Nadu Tamil Nilam integration requires secure API tokens from NIC Tamil Nadu. "
            f"Try survey numbers: {demo_keys} for the demo. "
            "Otherwise, switch to Manual Entry."
        )


class WestBengalAdapter(LandRecordAdapter):
    """West Bengal – BanglarBhumi"""
    STATE_KEY = "west bengal"

    def _unavailable_message(self):
        demo_keys = ", ".join(self.DEMO_RECORDS.keys())
        return (
            "West Bengal BanglarBhumi integration requires secure Web GIS API access. "
            f"Try survey numbers: {demo_keys} for the demo. "
            "Otherwise, switch to Manual Entry."
        )


class HaryanaAdapter(LandRecordAdapter):
    """Haryana – Jamabandi"""
    STATE_KEY = "haryana"

    def _unavailable_message(self):
        demo_keys = ", ".join(self.DEMO_RECORDS.keys())
        return (
            "Haryana Jamabandi integration requires NIC Haryana API gateway setup. "
            f"Try survey numbers: {demo_keys} for the demo. "
            "Otherwise, switch to Manual Entry."
        )


<<<<<<< Updated upstream
# Remaining states – no demo records, single generic fallback (mock data only
# lives in the 10 DEMO_RECORDS adapters above).
_UNAVAILABLE_MESSAGES = {
    "bihar": "Bihar Bihar Bhumi integration requires official registry credentials. Please use Manual Entry.",
    "odisha": "Odisha Bhulekh integration requires Department of Revenue authorization. Please use Manual Entry.",
    "telangana": "Telangana Dharani integration requires state API keys. Please use Manual Entry.",
    "andhra pradesh": "Andhra Pradesh Mee Bhoomi integration requires state gateway authentication. Please use Manual Entry.",
    "kerala": "Kerala e-Rekha integration requires authentication credentials. Please use Manual Entry.",
    "chhattisgarh": "Chhattisgarh Bhuiyan integration requires NIC CG API keys. Please use Manual Entry.",
    "jharkhand": "Jharkhand Jharbhoomi integration requires NIC JH state credentials. Please use Manual Entry.",
    "uttarakhand": "Uttarakhand Bhulekh integration requires NIC UK API permissions. Please use Manual Entry.",
    "himachal pradesh": "Himachal Pradesh HimBhoomi integration requires revenue department access. Please use Manual Entry.",
    "assam": "Assam Dharitree integration requires NIC Assam API gateway credentials. Please use Manual Entry.",
}


class GenericUnavailableAdapter(LandRecordAdapter):
    """Fallback for states with no demo records."""

    def __init__(self, state_key: str = ""):
        self._state_key = state_key

    def _unavailable_message(self):
        return _UNAVAILABLE_MESSAGES.get(
            self._state_key,
            "Official government API requires authorised credentials and/or CAPTCHA. Please use Manual Entry.",
=======
class BiharAdapter(LandRecordAdapter):
    """Bihar – Bihar Bhumi"""
    STATE_KEY = "bihar"

    def _unavailable_message(self):
        demo_keys = ", ".join(self.DEMO_RECORDS.keys())
        return (
            "Bihar Bihar Bhumi integration requires official registry credentials. "
            f"Try survey numbers: {demo_keys} for the demo. "
            "Otherwise, switch to Manual Entry."
        )


class OdishaAdapter(LandRecordAdapter):
    """Odisha – Bhulekh"""
    STATE_KEY = "odisha"

    def _unavailable_message(self):
        demo_keys = ", ".join(self.DEMO_RECORDS.keys())
        return (
            "Odisha Bhulekh integration requires Department of Revenue authorization. "
            f"Try survey numbers: {demo_keys} for the demo. "
            "Otherwise, switch to Manual Entry."
        )


class TelanganaAdapter(LandRecordAdapter):
    """Telangana – Dharani"""
    STATE_KEY = "telangana"

    def _unavailable_message(self):
        demo_keys = ", ".join(self.DEMO_RECORDS.keys())
        return (
            "Telangana Dharani integration requires state API keys. "
            f"Try survey numbers: {demo_keys} for the demo. "
            "Otherwise, switch to Manual Entry."
        )


class AndhraPradeshAdapter(LandRecordAdapter):
    """Andhra Pradesh – Mee Bhoomi"""
    STATE_KEY = "andhra pradesh"

    def _unavailable_message(self):
        demo_keys = ", ".join(self.DEMO_RECORDS.keys())
        return (
            "Andhra Pradesh Mee Bhoomi integration requires state gateway authentication. "
            f"Try survey numbers: {demo_keys} for the demo. "
            "Otherwise, switch to Manual Entry."
        )


class KeralaAdapter(LandRecordAdapter):
    """Kerala – e-Rekha"""
    STATE_KEY = "kerala"

    def _unavailable_message(self):
        demo_keys = ", ".join(self.DEMO_RECORDS.keys())
        return (
            "Kerala e-Rekha integration requires authentication credentials. "
            f"Try survey numbers: {demo_keys} for the demo. "
            "Otherwise, switch to Manual Entry."
        )


class ChhattisgarhAdapter(LandRecordAdapter):
    """Chhattisgarh – Bhuiyan"""
    STATE_KEY = "chhattisgarh"

    def _unavailable_message(self):
        demo_keys = ", ".join(self.DEMO_RECORDS.keys())
        return (
            "Chhattisgarh Bhuiyan integration requires NIC CG API keys. "
            f"Try survey numbers: {demo_keys} for the demo. "
            "Otherwise, switch to Manual Entry."
        )


class JharkhandAdapter(LandRecordAdapter):
    """Jharkhand – Jharbhoomi"""
    STATE_KEY = "jharkhand"

    def _unavailable_message(self):
        demo_keys = ", ".join(self.DEMO_RECORDS.keys())
        return (
            "Jharkhand Jharbhoomi integration requires NIC JH state credentials. "
            f"Try survey numbers: {demo_keys} for the demo. "
            "Otherwise, switch to Manual Entry."
        )


class UttarakhandAdapter(LandRecordAdapter):
    """Uttarakhand – Bhulekh"""
    STATE_KEY = "uttarakhand"

    def _unavailable_message(self):
        demo_keys = ", ".join(self.DEMO_RECORDS.keys())
        return (
            "Uttarakhand Bhulekh integration requires NIC UK API permissions. "
            f"Try survey numbers: {demo_keys} for the demo. "
            "Otherwise, switch to Manual Entry."
        )


class HimachalPradeshAdapter(LandRecordAdapter):
    """Himachal Pradesh – HimBhoomi"""
    STATE_KEY = "himachal pradesh"

    def _unavailable_message(self):
        demo_keys = ", ".join(self.DEMO_RECORDS.keys())
        return (
            "Himachal Pradesh HimBhoomi integration requires revenue department access. "
            f"Try survey numbers: {demo_keys} for the demo. "
            "Otherwise, switch to Manual Entry."
        )


class AssamAdapter(LandRecordAdapter):
    """Assam – Dharitree"""
    STATE_KEY = "assam"

    def _unavailable_message(self):
        demo_keys = ", ".join(self.DEMO_RECORDS.keys())
        return (
            "Assam Dharitree integration requires NIC Assam API gateway credentials. "
            f"Try survey numbers: {demo_keys} for the demo. "
            "Otherwise, switch to Manual Entry."
>>>>>>> Stashed changes
        )


# ==========================================================================
# ADAPTER REGISTRY
# ==========================================================================

ADAPTER_REGISTRY: Dict[str, Any] = {
    "gujarat": GujaratAdapter,
    "maharashtra": MaharashtraAdapter,
    "karnataka": KarnatakaAdapter,
    "rajasthan": RajasthanAdapter,
    "uttar pradesh": UttarPradeshAdapter,
    "madhya pradesh": MadhyaPradeshAdapter,
    "tamil nadu": TamilNaduAdapter,
    "punjab": PunjabAdapter,
    "haryana": HaryanaAdapter,
    "west bengal": WestBengalAdapter,
}
# Backwards-compat aliases (deprecated): all resolve to generic fallback.
BiharAdapter = GenericUnavailableAdapter
OdishaAdapter = GenericUnavailableAdapter
TelanganaAdapter = GenericUnavailableAdapter
AndhraPradeshAdapter = GenericUnavailableAdapter
KeralaAdapter = GenericUnavailableAdapter
ChhattisgarhAdapter = GenericUnavailableAdapter
JharkhandAdapter = GenericUnavailableAdapter
UttarakhandAdapter = GenericUnavailableAdapter
HimachalPradeshAdapter = GenericUnavailableAdapter
AssamAdapter = GenericUnavailableAdapter


class LandRecordService:
    @staticmethod
    def get_adapter(state: str) -> LandRecordAdapter:
        state_key = state.lower().strip()
        adapter_cls = ADAPTER_REGISTRY.get(state_key)
        if adapter_cls:
            return adapter_cls()
        if state_key in _UNAVAILABLE_MESSAGES:
            return GenericUnavailableAdapter(state_key)
        raise ValueError(f"No land record adapter configured for state: '{state}'")

    @staticmethod
    def lookup(state: str, survey_number: Optional[str] = None, ulpin: Optional[str] = None) -> Dict[str, Any]:
        adapter = LandRecordService.get_adapter(state)
        return adapter.lookup(survey_number=survey_number, ulpin=ulpin)
