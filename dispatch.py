
from fastapi import APIRouter, Request
from fastapi.responses import JSONResponse

router = APIRouter()


# --------------------------------------------------
# CONSTANTS
# --------------------------------------------------

UNIT_TYPES = {
    "fire": "fire_truck",
    "medical": "ambulance",
    "accident": "ambulance",
    "crime": "police"
}


# --------------------------------------------------
# ASSIGN INCIDENT
# --------------------------------------------------

@router.post("/incidents/{incident_id}/assign")
def assign_incident(incident_id: str, request: Request):

    incidents = request.app.state.incidents
    units = request.app.state.units

    incident = incidents.get(incident_id)

    if incident is None:
        return JSONResponse(
            status_code=404,
            content={"error": "NOT_FOUND"}
        )

    if incident["status"] != "open":
        return JSONResponse(
            status_code=409,
            content={"error": "INVALID_STATE"}
        )

    required_type = UNIT_TYPES[incident["type"]]

    candidates = [
        u for u in units.values()
        if u["type"] == required_type
        and u["status"] == "available"
    ]

    if not candidates:
        return JSONResponse(
            status_code=409,
            content={"error": "NO_UNIT_AVAILABLE"}
        )

    candidates.sort(key=lambda u: (
        u["district"].casefold() != incident["district"].casefold(),
        u["name"].casefold(),
        u["id"]
    ))

    unit = candidates[0]

    incident["status"] = "assigned"
    incident["assigned_unit"] = unit["id"]
    unit["status"] = "busy"

    return {
        "incident": incident,
        "unit": unit
    }


# --------------------------------------------------
# RESOLVE INCIDENT
# --------------------------------------------------

@router.post("/incidents/{incident_id}/resolve")
def resolve_incident(incident_id: str, request: Request):

    incidents = request.app.state.incidents
    units = request.app.state.units

    incident = incidents.get(incident_id)

    if incident is None:
        return JSONResponse(
            status_code=404,
            content={"error": "NOT_FOUND"}
        )

    if incident["status"] != "assigned":
        return JSONResponse(
            status_code=409,
            content={"error": "INVALID_STATE"}
        )

    unit = units.get(incident["assigned_unit"])

    if unit is None:
        return JSONResponse(
            status_code=409,
            content={"error": "INVALID_STATE"}
        )

    incident["status"] = "resolved"
    unit["status"] = "available"

    return {
        "incident": incident,
        "unit": unit
    }
