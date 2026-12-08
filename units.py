
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import Literal
from uuid import uuid4

router = APIRouter()

# Unit data storage
units_db = []


# Unit create request
class UnitCreate(BaseModel):
    name: str


# Unit response structure
class Unit(BaseModel):
    unit_id: str
    name: str
    status: Literal["available", "busy"]


# 1. POST /units
@router.post("/units")
def create_unit(unit: UnitCreate):

    # Check duplicate name
    for existing_unit in units_db:

        if existing_unit["name"].casefold() == unit.name.strip().casefold():

            raise HTTPException(
                status_code=409,
                detail="Unit name already exists"
            )

    # Generate unique ID
    new_id = "U" + uuid4().hex[:8].upper()

    # Create new unit
    new_unit = {
        "unit_id": new_id,
        "name": unit.name.strip(),
        "status": "available"
    }

    units_db.append(new_unit)

    return new_unit


# 2. GET /units
@router.get("/units")
def get_units(status: str = None):

    if status is not None:

        if status not in ["available", "busy"]:
            raise HTTPException(
                status_code=400,
                detail="Invalid unit status"
            )

        result = []

        for unit in units_db:

            if unit["status"] == status:
                result.append(unit)

        return result

    return units_db
