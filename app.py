
from fastapi import FastAPI, Body
from fastapi.responses import JSONResponse
from datetime import datetime
import re


# ==========================================
# APPLICATION SETUP
# ==========================================

app = FastAPI(
    title="Byte City Dispatch Desk",
    description="Emergency Dispatch Management API",
    version="1.0.0"
)


# ==========================================
# IN-MEMORY DATABASE
# ==========================================

incidents = {}
units = {}

incident_counter = 0
unit_counter = 0


# ==========================================
# INCIDENT CONFIGURATION
# ==========================================

INCIDENT_TYPES = ["fire", "medical", "accident", "crime"]

TYPE_BONUS = {
    "medical": 10,
    "fire": 8,
    "accident": 5,
    "crime": 0
}

KEYWORDS = ["child", "trapped", "explosion"]


# ==========================================
# BASIC ENDPOINTS
# ==========================================

@app.get("/health")
def health_check():
    return {"status": "ok"}


@app.post("/reset")
def reset_data():
    global incident_counter, unit_counter

    incidents.clear()
    units.clear()

    incident_counter = 0
    unit_counter = 0

    return {"status": "reset"}


# ==========================================
# INCIDENT HELPER FUNCTIONS
# ==========================================

def calculate_priority(data):
    score = data["severity"] * 20

    score += min(data["people_affected"], 10) * 2

    score += TYPE_BONUS[data["type"]]

    description = data["description"].lower()

    for keyword in KEYWORDS:
        if keyword in description:
            score += 5

    return min(score, 100)


def get_priority_level(score):
    if score >= 80:
        return "CRITICAL"
    elif score >= 60:
        return "HIGH"
    elif score >= 40:
        return "MEDIUM"
    else:
        return "LOW"


def is_valid_timestamp(value):
    if not isinstance(value, str):
        return False

    pattern = r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z$"

    if not re.fullmatch(pattern, value):
        return False

    try:
        datetime.strptime(value, "%Y-%m-%dT%H:%M:%SZ")
        return True
    except ValueError:
        return False


def validate_incident(data):
    if not isinstance(data, dict):
        return False

    incident_type = data.get("type")
    severity = data.get("severity")
    district = data.get("district")
    people = data.get("people_affected")
    description = data.get("description")
    reported_at = data.get("reported_at")

    if not isinstance(incident_type, str):
        return False

    if incident_type not in INCIDENT_TYPES:
        return False

    if type(severity) is not int or not 1 <= severity <= 5:
        return False

    if type(people) is not int or not 0 <= people <= 10000:
        return False

    if not isinstance(district, str):
        return False

    if not 1 <= len(district.strip()) <= 50:
        return False

    if not isinstance(description, str):
        return False

    if not 1 <= len(description.strip()) <= 500:
        return False

    if not is_valid_timestamp(reported_at):
        return False

    return True


# ==========================================
# CREATE INCIDENT
# ==========================================

@app.post("/incidents", status_code=201)
def create_incident(data: dict = Body(...)):
    global incident_counter

    # Validate request data
    if not validate_incident(data):
        return JSONResponse(
            status_code=400,
            content={"error": "VALIDATION_ERROR"}
        )

    # Clean text fields
    district = data["district"].strip()
    description = data["description"].strip()

    # Generate unique incident ID
    incident_counter += 1
    incident_id = f"INC-{incident_counter:04d}"

    # Prepare cleaned data for priority calculation
    clean_data = {
        "type": data["type"],
        "severity": data["severity"],
        "people_affected": data["people_affected"],
        "description": description
    }

    # Calculate priority
    priority_score = calculate_priority(clean_data)
    priority_level = get_priority_level(priority_score)

    # Create incident
    incident = {
        "id": incident_id,
        "type": data["type"],
        "severity": data["severity"],
        "district": district,
        "people_affected": data["people_affected"],
        "description": description,
        "reported_at": data["reported_at"],
        "priority_score": priority_score,
        "priority_level": priority_level,
        "status": "open",
        "assigned_unit": None
    }

    # Store incident
    incidents[incident_id] = incident

    return incident


# ==========================================
# GET SINGLE INCIDENT
# ==========================================

@app.get("/incidents/{incident_id}")
def get_incident(incident_id: str):

    # Check if incident exists
    if incident_id not in incidents:
        return JSONResponse(
            status_code=404,
            content={"error": "NOT_FOUND"}
        )

    # Return requested incident
    return incidents[incident_id]
