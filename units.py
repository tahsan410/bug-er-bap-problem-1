
from fastapi import APIRouter, Request
from fastapi.routing import APIRoute
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BaseModel, ConfigDict, Field, field_validator
from typing import Literal


# --------------------------------------------------
# CUSTOM VALIDATION HANDLER
# --------------------------------------------------

class UnitValidationRoute(APIRoute):

    def get_route_handler(self):

        original_handler = super().get_route_handler()

        async def custom_handler(request: Request):

            try:
                return await original_handler(request)

            except RequestValidationError as exc:

                errors = exc.errors()

                # Invalid JSON syntax
                for error in errors:

                    if error["type"] == "json_invalid":

                        return JSONResponse(
                            status_code=400,
                            content={
                                "error": "INVALID_JSON"
                            }
                        )

                # Other validation errors
                return JSONResponse(
                    status_code=400,
                    content={
                        "error": "VALIDATION_ERROR"
                    }
                )

        return custom_handler


# --------------------------------------------------
# ROUTER
# --------------------------------------------------

router = APIRouter(route_class=UnitValidationRoute)


# --------------------------------------------------
# CONSTANTS
# --------------------------------------------------

ALLOWED_TYPES = [
    "fire_truck",
    "ambulance",
    "police"
]

ALLOWED_STATUSES = [
    "available",
    "busy"
]


# --------------------------------------------------
# REQUEST MODEL
# --------------------------------------------------

class UnitCreate(BaseModel):

    model_config = ConfigDict(extra="ignore")

    name: str = Field(min_length=1, max_length=30)

    type: Literal[
        "fire_truck",
        "ambulance",
        "police"
    ]

    district: str = Field(min_length=1, max_length=50)

    @field_validator("name", "district", mode="before")
    @classmethod
    def trim_strings(cls, value):

        if isinstance(value, str):
            return value.strip()

        return value


# --------------------------------------------------
# RESPONSE MODEL
# --------------------------------------------------

class UnitResponse(BaseModel):

    id: str
    name: str
    type: str
    district: str
    status: str


# --------------------------------------------------
# SHARED STORAGE ACCESS
# --------------------------------------------------

def get_units_storage(request: Request):

    return request.app.state.units


# --------------------------------------------------
# SEQUENTIAL UNIT ID GENERATOR
# --------------------------------------------------

def generate_unit_id(units: dict):

    max_id = 0

    for unit_id in units.keys():

        if not isinstance(unit_id, str):
            continue

        if unit_id.startswith("UNIT-"):

            try:
                number = int(unit_id[5:])

                if number > max_id:
                    max_id = number

            except ValueError:
                continue

    next_id = max_id + 1

    return f"UNIT-{next_id:03d}"


# --------------------------------------------------
# POST /units
# --------------------------------------------------

@router.post(
    "/units",
    status_code=201,
    response_model=UnitResponse
)
def create_unit(
    request: Request,
    unit: UnitCreate
):

    units = get_units_storage(request)

    # Check duplicate names
    for existing_unit in units.values():

        if (
            existing_unit["name"].casefold()
            == unit.name.casefold()
        ):

            return JSONResponse(
                status_code=409,
                content={
                    "error": "DUPLICATE_UNIT"
                }
            )

    # Generate ID
    unit_id = generate_unit_id(units)

    # Create unit with exactly five fields
    new_unit = {
        "id": unit_id,
        "name": unit.name,
        "type": unit.type,
        "district": unit.district,
        "status": "available"
    }

    # Save in shared storage
    units[unit_id] = new_unit

    return new_unit


# --------------------------------------------------
# GET /units
# --------------------------------------------------

@router.get("/units")
def get_units(
    request: Request,
    status: str = None
):

    # Validate status
    if (
        status is not None
        and status not in ALLOWED_STATUSES
    ):

        return JSONResponse(
            status_code=400,
            content={
                "error": "VALIDATION_ERROR"
            }
        )

    units = get_units_storage(request)

    # Convert dictionary values to list
    result = list(units.values())

    # Sort by numeric Unit ID
    result.sort(
        key=lambda unit: int(unit["id"].split("-")[1])
    )

    # Apply status filter
    if status is not None:

        result = [
            unit for unit in result
            if unit["status"] == status
        ]

    return {
        "items": result
    }
