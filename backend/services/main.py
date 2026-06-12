from ortools.sat.python import cp_model
import json
import csv
import pandas as pd
from fastapi import FastAPI, UploadFile, File, Form
from io import StringIO
from fastapi.middleware.cors import CORSMiddleware

from sqlalchemy import create_engine, inspect
from sqlalchemy.orm import sessionmaker
from sqlalchemy_utils import database_exists, create_database
from local_settings import posgresql as settings

from schema_extractor import extract_schema
from prompt_builder import build_prompt
from database import save_data_to_db

# from services.llm_client import call_llm

from groq import call_llm
from constraint_compiler import (
    add_no_day_overlap,
    apply_workload,
    apply_coverage,
    apply_assignment_desirability,
    apply_forbidden_pattern,
)


def get_engine(user, password, host, port, db):
    url = f"postgresql://{user}:{password}@{host}:{port}/{db}"
    if not database_exists(url):
        create_database(url)
    engine = create_engine(url, pool_size=50, echo=False)
    return engine


def get_engine_from_settings(settings):
    keys = ["pguser", "pgpassword", "pghost", "pgport", "pgdb"]
    if not all(key in keys for key in settings.keys()):
        raise Exception("Bad config file")

    return get_engine(
        settings["pguser"],
        settings["pgpassword"],
        settings["pghost"],
        settings["pgport"],
        settings["pgdb"],
    )


def get_session(settings):
    engine = get_engine_from_settings()
    session = sessionmaker(bind=engine)()
    return session


def create_model(employees_df, shifts_df):

    # Creates the model.
    model = cp_model.CpModel()

    # Creates decision variables
    employees_ids = employees_df["id"]
    shifts_ids = shifts_df["id"]
    x = {}

    for e in employees_ids:
        for s in shifts_ids:
            x[e, s] = model.new_bool_var(f"x[{e},{s}]")
    # x = {
    #     e: {s: model.new_bool_var(f"x[{e},{s}]") for s in shifts_ids}
    #     for e in employees_ids
    # }
    return model, x


def generate_schedule(settings, constraints):

    engine = get_engine_from_settings(settings)

    employees_df = pd.read_sql_table("Employee", con=engine)
    shifts_df = pd.read_sql_table("Shift", con=engine)

    model, x = create_model(employees_df, shifts_df)

    employees = employees_df.to_dict(orient="records")
    shifts = shifts_df.to_dict(orient="records")

    employees_schema = extract_schema(employees_df)
    shifts_schema = extract_schema(shifts_df)

    prompt = build_prompt(employees_schema, shifts_schema, constraints)

    llm_response = call_llm(prompt)

    constraints_json = json.loads(llm_response)

    all_deviations = []
    all_objective_terms = []  # for desirability (positive scores)

    add_no_day_overlap(model, x, employees_df, shifts_df)
    coverage_constraint = {}
    for c in constraints_json:
        if c["type"] == "apply_coverage":
            coverage_constraint.update(c)
    apply_coverage(
        model, x, coverage_constraint, employees_df, shifts_df, all_deviations
    )
    model.minimize(sum(all_deviations))

    # # for c in constraints:
    # #     if c["type"] == "workload":
    # #         apply_workload(model, x, employees_df, shifts_df, c, all_deviations)
    # #     elif c["type"] == "assignment desirability":
    # #         all_objective_terms.extend(apply_assignment_desirability(c))
    # #     elif c["type"] == "forbidden pattern":
    # #         apply_forbidden_pattern(c)

    # Build schedule
    solver = cp_model.CpSolver()

    status = solver.Solve(model)

    if status == cp_model.OPTIMAL:
        print("Solver status: OPTIMAL solution found")

    elif status == cp_model.FEASIBLE:
        print("Solver status: FEASIBLE solution found (not optimal)")

    elif status == cp_model.INFEASIBLE:
        print("ERROR: No feasible roster solution exists")

    elif status == cp_model.MODEL_INVALID:
        print("ERROR: Model is invalid")

    elif status == cp_model.UNKNOWN:
        print("ERROR: Solver did not find a solution (UNKNOWN)")

    else:
        print(f"ERROR: Unexpected solver status: {status}")

    schedule = []
    for s in shifts:
        assigned_employees = []
        for e in employees:
            if solver.Value(x[e["id"], s["id"]]) == 1:  # ← fixed key
                assigned_employees.append(
                    {
                        "id": e,  # ← fixed (was e["ID"])
                        "name": e.get("name", f"Emp{e['id']}"),
                    }
                )

        schedule.append(
            {
                "location": s.get("location", "GSC"),
                "day": s["day_of_week"],
                "start": s["start_time"],
                "end": s["finish_time"],
                "required_role": s["required_role"],
                "assigned": assigned_employees,
            }
        )

    return {"schedule": schedule}


app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("")
@app.post("/generate-roster")
async def generate_roster(
    employees_file: UploadFile = File(...),
    shifts_file: UploadFile = File(...),
    constraints: str = Form(...),
):
    employees_df = pd.read_csv(employees_file.file)
    shifts_df = pd.read_csv(shifts_file.file)
    engine = get_engine_from_settings(settings)
    inspector = inspect(engine)
    if "Employee" not in inspector.get_table_names():
        save_data_to_db(settings, employees_df, "Employee")
    if "Shift" not in inspector.get_table_names():
        save_data_to_db(settings, shifts_df, "Shift")

    return generate_schedule(settings, constraints)
