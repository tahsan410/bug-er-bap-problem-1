
from fastapi import FastAPI

app = FastAPI(
    title="Byte City Dispatch Desk",
    description="Emergency Dispatch Management API",
    version="1.0.0"
)


# In-memory storage
incidents = {}
units = {}

# ID counters
incident_counter = 0
unit_counter = 0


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
