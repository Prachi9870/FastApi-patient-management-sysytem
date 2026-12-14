
from fastapi import FastAPI, Path, HTTPException, Query
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field, computed_field
from typing import Annotated, Literal, Optional
import json

app = FastAPI()


# --------------------------------
# PATIENT MODEL
# --------------------------------

class Patient(BaseModel):

    id: Annotated[str, Field(..., description="ID of the patient", examples=["P001"])]
    name: Annotated[str, Field(..., description="Name of the patient")]
    city: Annotated[str, Field(..., description="City where the patient is living")]
    age: Annotated[int, Field(..., gt=0, lt=120, description="Age of the patient")]
    gender: Annotated[Literal["male", "female", "others"], Field(..., description="Gender of the patient")]
    height: Annotated[float, Field(..., gt=0, description="Height in meters")]
    weight: Annotated[float, Field(..., gt=0, description="Weight in kg")]

    @computed_field
    @property
    def bmi(self) -> float:
        bmi = round(self.weight / (self.height ** 2), 2)
        return bmi

    @computed_field
    @property
    def verdict(self) -> str:

        if self.bmi < 18.5:
            return "underweight"

        elif self.bmi < 25:
            return "normal"

        elif self.bmi < 30:
            return "overweight"

        else:
            return "obese"


# --------------------------------
# PATIENT UPDATE MODEL
# --------------------------------

class PatientUpdate(BaseModel):

    name: Annotated[Optional[str], Field(default=None)]
    city: Annotated[Optional[str], Field(default=None)]
    age: Annotated[Optional[int], Field(default=None, gt=0, lt=120)]
    gender: Annotated[Optional[Literal["male", "female", "others"]], Field(default=None)]
    height: Annotated[Optional[float], Field(default=None, gt=0)]
    weight: Annotated[Optional[float], Field(default=None, gt=0)]


# --------------------------------
# LOAD DATA
# --------------------------------

def load_data():

    with open("patients.json", "r") as f:
        data = json.load(f)

    return data


# --------------------------------
# SAVE DATA
# --------------------------------

def save_data(data):

    with open("patients.json", "w") as f:
        json.dump(data, f, indent=4)


# --------------------------------
# HOME API
# --------------------------------

@app.get("/")
def hello():

    return {"message": "Patient Management System API"}


# --------------------------------
# ABOUT API
# --------------------------------

@app.get("/about")
def about():

    return {"message": "Manage your patient records"}


# --------------------------------
# VIEW ALL PATIENTS
# --------------------------------

@app.get("/view")
def view():

    data = load_data()

    return data


# --------------------------------
# VIEW SINGLE PATIENT
# --------------------------------

@app.get("/patient/{patient_id}")
def view_patient(
    patient_id: str = Path(
        ...,
        description="ID of the patient in the DB",
        examples=["P001"]
    )
):

    data = load_data()

    if patient_id in data:
        return data[patient_id]

    raise HTTPException(
        status_code=404,
        detail="Patient not found"
    )


# --------------------------------
# SORT PATIENTS
# --------------------------------

@app.get("/sort")
def sort_patients(

    sort_by: str = Query(
        ...,
        description="Sort on the basis of height, weight or age"
    ),

    order: str = Query(
        "asc",
        description="Sort in ascending or descending order"
    )
):

    data = load_data()

    if sort_by not in ["height", "weight", "age"]:
        raise HTTPException(
            status_code=400,
            detail="Invalid field. Choose height, weight or age"
        )

    if order not in ["asc", "desc"]:
        raise HTTPException(
            status_code=400,
            detail="Invalid order. Choose asc or desc"
        )

    sort_order = True if order == "desc" else False

    sorted_data = sorted(
        data.values(),
        key=lambda x: x.get(sort_by, 0),
        reverse=sort_order
    )

    return sorted_data


# --------------------------------
# CREATE PATIENT (POST)
# --------------------------------

@app.post("/create")
def create_patient(patient: Patient):

    data = load_data()

    # Check if patient already exists
    if patient.id in data:
        raise HTTPException(
            status_code=400,
            detail="Patient already exists"
        )

    # Add new patient
    data[patient.id] = patient.model_dump()

    # Save data
    save_data(data)

    return JSONResponse(
        status_code=201,
        content={"message": "Patient created successfully"}
    )


# --------------------------------
# UPDATE PATIENT (PUT)
# --------------------------------

@app.put("/edit/{patient_id}")
def update_patient(
    patient_id: str,
    patient_update: PatientUpdate
):

    data = load_data()

    # Check if patient exists
    if patient_id not in data:
        raise HTTPException(
            status_code=404,
            detail="Patient not found"
        )

    # Get existing patient details
    existing_patient_info = data[patient_id]

    # Preserve ID
    existing_patient_info.setdefault("id", patient_id)

    # Get only fields supplied by the user
    updated_patient_info = patient_update.model_dump(
        exclude_unset=True
    )

    # Update existing details
    existing_patient_info.update(updated_patient_info)

    # Validate updated patient and calculate BMI
    updated_patient = Patient(**existing_patient_info)

    # Save updated details
    data[patient_id] = updated_patient.model_dump()

    save_data(data)

    return {
        "message": "Patient updated successfully",
        "patient": updated_patient.model_dump()
    }


# --------------------------------
# DELETE PATIENT (DELETE)
# --------------------------------

@app.delete("/delete/{patient_id}")
def delete_patient(patient_id: str):

    data = load_data()

    # Check if patient exists
    if patient_id not in data:
        raise HTTPException(
            status_code=404,
            detail="Patient not found"
        )

    # Delete patient
    del data[patient_id]

    # Save updated data
    save_data(data)

    return JSONResponse(
        status_code=200,
        content={"message": "Patient deleted successfully"}
    )
