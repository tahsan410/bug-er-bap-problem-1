
from fastapi import FastAPI, Body, Query
from fastapi.responses import JSONResponse
from datetime import datetime
import re

from units import router as units_router
from dispatch import router as dispatch_router


# ==================================================
# FASTAPI APPLICATION
# ==================================================

app = FastAPI(
    title="Byte City Dispatch Desk",
    description="Emergency Dispatch Management API",
    version="1.0.0"
)


# ==================================================
# IN-MEMORY DATABASE
# ==================================================

incidents = {}
units = {}

incident_counter = 0
unit_counter = 0

# Shared storage for all routers
app.state.incidents = incidents
app.state.units = units


# ==================================================
# CONSTANTS
# ==================================================

ALLOWED_TYPES = [
    "fire",
    "medical",
    "accident",
    "crime"
]

ALLOWED_STATUSES = [
    "open",
    "assigned",
    "resolved"
]

ALLOWED_LEVELS = [
    "CRITICAL",
    "HIGH",
    "MEDIUM",
    "LOW"
]

TYPE_BONUS = {
    "medical": 10,
    "fire": 8,
    "accident": 5,
    "crime": 0
}

KEYWORDS = [
    "child",
    "trapped",
    "explosion"
]


# ==================================================
# HELPER FUNCTIONS
# ==================================================

def get_priority_score(
    incident_type,
    severity,
    people_affected,
    description
):
    score = severity * 20

    score += min(people_affected, 10) * 2

    score += TYPE_BONUS[incident_type]

    description_lower = description.lower()

    for keyword in KEYWORDS:
        if keyword in description_lower:
            score += 5

    return min(score, 100)


def get_priority_level(score):

    if score >= 80:
        return "CRITICAL"

    elif score >= 60:
        return "HIGH"

    elif score >= 40:
        return "MEDIUM"

    return "LOW"


def is_valid_timestamp(value):

    if not isinstance(value, str):
        return False

    pattern = r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z$"

    if not re.fullmatch(pattern, value):
        return False

    try:
        datetime.strptime(
            value,
            "%Y-%m-%dT%H:%M:%SZ"
        )
        return True

    except ValueError:
        return False


def validation_error():

    return JSONResponse(
        status_code=400,
        content={
            "error": "VALIDATION_ERROR"
        }
    )


# ==================================================
# HEALTH CHECK
# ==================================================

@app.get("/health")
def health_check():

    return {
        "status": "ok"
    }


# ==================================================
# RESET ALL DATA
# ==================================================

@app.post("/reset")
def reset_data():

    global incident_counter, unit_counter

    incidents.clear()
    units.clear()

    incident_counter = 0
    unit_counter = 0

    return {
        "status": "reset"
    }


# ==================================================
# CREATE INCIDENT
# ==================================================

@app.post("/incidents", status_code=201)
def create_incident(data: dict = Body(...)):

    global incident_counter

    if not isinstance(data, dict):
        return validation_error()

    required_fields = [
        "type",
        "severity",
        "district",
        "people_affected",
        "description",
        "reported_at"
    ]

    for field in required_fields:

        if field not in data:
            return validation_error()

    incident_type = data["type"]
    severity = data["severity"]
    district = data["district"]
    people_affected = data["people_affected"]
    description = data["description"]
    reported_at = data["reported_at"]

    # Type validation
    if (
        not isinstance(incident_type, str)
        or incident_type not in ALLOWED_TYPES
    ):
        return validation_error()

    # Severity validation
    if (
        isinstance(severity, bool)
        or not isinstance(severity, int)
        or not 1 <= severity <= 5
    ):
        return validation_error()

    # People affected validation
    if (
        isinstance(people_affected, bool)
        or not isinstance(people_affected, int)
        or not 0 <= people_affected <= 10000
    ):
        return validation_error()

    # District validation
    if not isinstance(district, str):
        return validation_error()

    district = district.strip()

    if not 1 <= len(district) <= 50:
        return validation_error()

    # Description validation
    if not isinstance(description, str):
        return validation_error()

    description = description.strip()

    if not 1 <= len(description) <= 500:
        return validation_error()

    # Timestamp validation
    if not is_valid_timestamp(reported_at):
        return validation_error()

    # Calculate priority
    priority_score = get_priority_score(
        incident_type,
        severity,
        people_affected,
        description
    )

    priority_level = get_priority_level(
        priority_score
    )

    # Generate incident ID
    incident_counter += 1

    incident_id = f"INC-{incident_counter:04d}"

    # Create incident
    new_incident = {
        "id": incident_id,
        "type": incident_type,
        "severity": severity,
        "district": district,
        "people_affected": people_affected,
        "description": description,
        "reported_at": reported_at,
        "priority_score": priority_score,
        "priority_level": priority_level,
        "status": "open",
        "assigned_unit": None
    }

    incidents[incident_id] = new_incident

    return JSONResponse(
        status_code=201,
        content=new_incident
    )


# ==================================================
# GET INCIDENT BY ID
# ==================================================

@app.get("/incidents/{incident_id}")
def get_incident(incident_id: str):

    incident = incidents.get(incident_id)

    if incident is None:

        return JSONResponse(
            status_code=404,
            content={
                "error": "NOT_FOUND"
            }
        )

    return incident


# ==================================================
# GET INCIDENTS
# FILTERING + SORTING + PAGINATION
# ==================================================

@app.get("/incidents")
def get_incidents(
    status: str = None,
    type: str = None,
    level: str = None,
    district: str = None,
    limit: int = Query(default=10, ge=1, le=50),
    offset: int = Query(default=0, ge=0)
):

    # Validate filters
    if status is not None and status not in ALLOWED_STATUSES:
        return validation_error()

    if type is not None and type not in ALLOWED_TYPES:
        return validation_error()

    if level is not None and level not in ALLOWED_LEVELS:
        return validation_error()

    if district is not None:

        if not isinstance(district, str):
            return validation_error()

        if not 1 <= len(district.strip()) <= 50:
            return validation_error()

    # Get all incidents
    result = list(incidents.values())

    # Apply status filter
    if status is not None:
        result = [
            item for item in result
            if item["status"] == status
        ]

    # Apply type filter
    if type is not None:
        result = [
            item for item in result
            if item["type"] == type
        ]

    # Apply priority level filter
    if level is not None:
        result = [
            item for item in result
            if item["priority_level"] == level
        ]

    # Apply district filter
    if district is not None:
        result = [
            item for item in result
            if item["district"].casefold()
            == district.strip().casefold()
        ]

    # Sort by:
    # 1. Priority score descending
    # 2. Reported time ascending
    # 3. Incident ID ascending

    result.sort(
        key=lambda item: (
            -item["priority_score"],
            item["reported_at"],
            item["id"]
        )
    )

    # Total before pagination
    total = len(result)

    # Pagination
    paginated_result = result[
        offset:offset + limit
    ]

    return {
        "total": total,
        "limit": limit,
        "offset": offset,
        "items": paginated_result
    }


# ==================================================
# INCLUDE ROUTERS
# ==================================================

app.include_router(units_router)
app.include_router(dispatch_router)
