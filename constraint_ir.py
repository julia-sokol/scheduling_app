from typing import Dict, Any, List

SUPPORTED_CONSTRAINT_TYPES = {
    "no_overlap": "An employee cannot be assigned overlapping shifts",
    "shift_coverage": "Each shift must have required number of employees",
    "max_shifts_per_week": "Limit number of shifts per employee per week",
    "min_shifts_per_week": "Minimum number of shifts per employee per week",
    "max_hours_per_week": "Limit total working hours per week per employee",
    "min_rest_hours": "Minimum rest time between shifts",
    "availability": "Employee availability constraint (allowed/unallowed days/times)",
    "preferred_shifts": "Soft constraint: preferred shifts for employees",
    "forbidden_shifts": "Hard constraint: employee cannot work specific shifts",
}


# ------------------------------------------------------------
# 2. Constraint IR schema (simple dict-based structure)
# ------------------------------------------------------------

ConstraintIR = Dict[str, Any]

IRSchema = {
    "constraints": [
        {
            "type": "string",  # must match SUPPORTED_CONSTRAINT_TYPES keys
            "scope": "string | None",  # e.g. "employee", "shift", "global"
            "employee_id": "int | None",
            "shift_id": "str | None",
            "day": "str | None",
            "value": "int | float | dict | None",
            "min": "int | None",
            "max": "int | None",
            "weight": "float | None",  # for soft constraints
        }
    ]
}


# ------------------------------------------------------------
# 3. Example IR (what NLP should output)
# ------------------------------------------------------------

EXAMPLE_IR: ConstraintIR = {
    "constraints": [
        {"type": "no_overlap", "scope": "employee"},
        {"type": "shift_coverage", "shift_id": "A1", "min": 2, "max": 3},
        {"type": "max_shifts_per_week", "scope": "employee", "value": 5},
        {"type": "min_rest_hours", "scope": "employee", "value": 12},
    ]
}


# ------------------------------------------------------------
# 4. Basic validation helpers
# ------------------------------------------------------------


def validate_constraint(constraint: Dict[str, Any]) -> bool:
    """
    Light validation for a single constraint.
    (Not strict yet — just catches obvious errors)
    """

    if "type" not in constraint:
        raise ValueError("Constraint missing 'type' field")

    if constraint["type"] not in SUPPORTED_CONSTRAINT_TYPES:
        raise ValueError(f"Unsupported constraint type: {constraint['type']}")

    return True


def validate_ir(ir: ConstraintIR) -> bool:
    """
    Validate full IR object.
    """

    if "constraints" not in ir:
        raise ValueError("IR must contain 'constraints' key")

    if not isinstance(ir["constraints"], list):
        raise ValueError("'constraints' must be a list")

    for c in ir["constraints"]:
        validate_constraint(c)

    return True


# ------------------------------------------------------------
# 5. Utility: add constraint safely
# ------------------------------------------------------------


def add_constraint(ir: ConstraintIR, constraint: Dict[str, Any]) -> None:
    """
    Safely append constraint to IR.
    """
    validate_constraint(constraint)
    ir["constraints"].append(constraint)


# IDEAS:
# No overlapping times of the shifts constraint

# def shifts_overlap(s1, s2):
#     return not (a.end_min <= b.start_min or b.end_min <= a.start_min)

# for e in employees:
#     for s1 in shifts:
#         for s2 in shifts:
#             if shifts_overlap(s1, s2):
#                 x[e,s1] + x[e,s2] <= 1


# Availability constraint
