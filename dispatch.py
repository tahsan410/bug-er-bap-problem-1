
from fastapi import APIRouter, Request
from fastapi.responses import JSONResponse

router = APIRouter()

UNIT_TYPES = {
    "fire": "fire_truck",
    "medical": "ambulance",
    "accident": "ambulance",
    "crime": "police"
}


@router.post("/incidents/{incident_id}/assign")
def assign_incident(incident_id: str, request: Request):

    incidents = request.app.state.incidents
    units = request.app.state.units

    # Find incident
    incident = next(
        (i for i in incidents if i["id"] == incident_id), None
    )

    if incident is None:
        return JSONResponse(status_code=404, content={
            "error": "NOT_FOUND",
            "message": "Incident not found"
        })

    # Check incident state
    if incident["status"] != "open":
        return JSONResponse(status_code=409, content={
            "error": "INVALID_STATE",
            "message": "Incident cannot be assigned"
        })

    # Find required unit type
    required_type = UNIT_TYPES[incident["type"]]

    # Get available matching units
    candidates = [
        u for u in units
        if u["type"] == required_type
        and u["status"] == "available"
    ]

    if not candidates:
        return JSONResponse(status_code=409, content={
            "error": "NO_UNIT_AVAILABLE",
            "message": "No available unit"
        })

    # Same district first, then name, then ID
    candidates.sort(key=lambda u: (
        u["district"].casefold() != incident["district"].casefold(),
        u["name"].casefold(),
        u["id"]
    ))

    unit = candidates[0]

    # Update both objects
    incident["status"] = "assigned"
    incident["assigned_unit"] = unit["id"]
    unit["status"] = "busy"

    return {
        "incident": incident,
        "unit": unit
    }


@router.post("/incidents/{incident_id}/resolve")
def resolve_incident(incident_id: str, request: Request):

    incidents = request.app.state.incidents
    units = request.app.state.units

    # Find incident
    incident = next(
        (i for i in incidents if i["id"] == incident_id), None
    )

    if incident is None:
        return JSONResponse(status_code=404, content={
            "error": "NOT_FOUND",
            "message": "Incident not found"
        })

    # Only assigned incidents can be resolved
    if incident["status"] != "assigned":
        return JSONResponse(status_code=409, content={
            "error": "INVALID_STATE",
            "message": "Incident is not assigned"
        })

    # Find assigned unit
    unit = next(
        (u for u in units if u["id"] == incident["assigned_unit"]),
        None
    )

    if unit is None:
        return JSONResponse(status_code=409, content={
            "error": "INVALID_STATE",
            "message": "Assigned unit not found"
        })

    # Update both objects
    incident["status"] = "resolved"
    unit["status"] = "available"

    return {
        "incident": incident,
        "unit": unit
    }
