from typing import Dict, Any, List
from ortools.sat.python import cp_model
from fastapi import HTTPException


#
def matches_filter(object, filter):
    for attribute, value in filter.items():
        if object[attribute] != value:
            return False
    return True


def time_to_minutes(t):
    hours, minutes = map(int, t.split(":"))
    return hours * 60 + minutes


# Calculates the duration of a shift in hours. Used in apply_workload
def shift_length(shift):
    finish = time_to_minutes(shift["finish_time"])
    start = time_to_minutes(shift["start_time"])
    rest = int(shift["break_duration"])
    return finish - start - rest


# Basic constraint applied to every roster: no employee can work two shifts at the same day


def add_no_day_overlap(model, x, employees_df, shifts_df):

    days = [
        "Mon",
        "Tue",
        "Wed",
        "Thu",
        "Fri",
        "Sat",
        "Sun",
    ]

    day_shifts = []
    employees = employees_df.to_dict(orient="records")
    shifts = shifts_df.to_dict(orient="records")
    employees_ids = employees_df["id"]
    shifts_ids = shifts_df["id"]

    for day in days:
        day_shifts = [s for s in shifts if s["day_of_week"] == day]
        for e in employees_ids:
            model.add_exactly_one(x[(e, s["id"])] for s in day_shifts)


# {
#   "type": "coverage",
#   "employee_filter": {"filter_attribute":"filter_value"},
#   "shift_filter": {"filter_attribute":"filter_value"},
#   "operator": "minimum",
#   "staff_count": 2
# }

# ALLOWED_OPERATORS = {
#     "minimum",
#     "maximum",
#     "exact",
#     "target"
# }


# Makes sure the required number of qualified employees is assigned to each shift
def apply_coverage(
    model, assignment_vars, constraints, employees_df, shifts_df, all_deviations
):

    x = assignment_vars
    shifts = shifts_df.to_dict(orient="records")
    employees = employees_df.to_dict(orient="records")

    for s in shifts:
        x = assignment_vars
        staff_count = s["staff_count"]
        required_role = s["required_role"]
        filtered_employees = [e for e in employees if required_role in e["roles"]]
        if s["operator"] == "min":
            model.Add(
                sum(x[(e["id"], s["id"])] for e in filtered_employees) >= staff_count
            )
        elif s["operator"] == "max":
            model.Add(
                sum(x[(e["id"], s["id"])] for e in filtered_employees) <= staff_count
            )
        elif s["operator"] == "target":
            assigned = sum(x[(e["id"], s["id"])] for e in filtered_employees)
            deviation = model.NewIntVar(0, 100, f"deviation_shift_{s['id']}")
            model.Add(deviation >= assigned - staff_count)
            model.Add(deviation >= staff_count - assigned)
            all_deviations.append(deviation)
        elif s["operator"] == "exact":
            model.Add(
                sum(x[(e["id"], s["id"])] for e in filtered_employees) == staff_count
            )

        return all_deviations

    # employee_filter_attribute = constraints.get("employee_filter", {}).get(
    #     "filter_attribute"
    # )
    # employee_filter_value = constraints.get("employee_filter", {}).get("filter_value")

    # shift_filter_attribute = constraints.get("shift_filter", {}).get("filter_attribute")
    # shift_filter_value = constraints.get("shift_filter", {}).get("filter_value")

    # operator = constraints.get("operator")
    # # if not constraints.get("operator"):
    # #     raise HTTPException(status_code=400, detail="Missing required field: operator")
    # staff_count = constraints.get("staff_count")

    # if shift_filter_attribute:
    #     filtered_shifts = [
    #         shift
    #         for shift in shifts
    #         if shift[shift_filter_attribute] == shift_filter_value
    #     ]
    # else:
    #     filtered_shifts = shifts
    # if employee_filter_attribute:
    #     filtered_employees = [
    #         employee
    #         for employee in employees
    #         if employee[employee_filter_attribute] == employee_filter_value
    #     ]
    # else:
    #     filtered_employees = employees
    # for s in filtered_shifts:
    #     x = assignment_vars
    #     if operator == "min":
    #         model.Add(sum(x[(e["id"], s["id"])] for e in filtered_employees) >= staff_count)
    #     elif operator == "max":
    #         model.Add(sum(x[(e["id"], s["id"])] for e in filtered_employees) <= staff_count)
    #     elif operator == "target":
    #         assigned = sum(x[(e["id"], s["id"])] for e in filtered_employees)
    #         deviation = model.NewIntVar(0, 100, "deviation")
    #         model.Add(deviation >= assigned - staff_count)
    #         model.Add(deviation >= staff_count - assigned)
    #         all_deviations.append(deviation)
    #     elif operator == "exact":
    #         model.Add(sum(x[(e["id"], s["id"])] for e in filtered_employees) == staff_count)


# workload
# {
#   "type": "workload",
#   "employee_filter": {},
#   "shift_filter":
#   "within_period":{}
#   "format":
#   "value":
#   "bound_type":
# }
# allowed bound type: min, max, target
# allowed format: days, hours
# the only allowed format of "within period" is "days"

# employees.csv should contain column/columns with contract hours/days: min/max/target/exact. the columns should be named accordingly: min hours/max days.


# Makes sure employees get their contract number of hours
def apply_workload(
    model, assignment_vars, employees, shifts, constraints, all_deviations
):
    x = assignment_vars
    for e in employees:
        employees_col_names = employees[0].keys()

        if any(
            col in employees_col_names
            for col in ["min_hours", "max_hours", "target_hours", "exact_hours"]
        ):

            scheduled_minutes = sum(
                shift_length(s) * x[(e["id"], s["id"])] for s in shifts
            )
            if "min_hours" in employees_col_names:
                model.Add(scheduled_minutes >= e["min_hours"] * 60)
            if "max_hours" in employees_col_names:
                model.Add(scheduled_minutes <= e["max_hours"] * 60)

            if "target_hours" in employees_col_names:
                hours_dev_vars = {}
                hours_dev_vars[f"hours_dev_{e['id']}"] = model.NewIntVar(
                    0, 1000, "deviation"
                )
                model.Add(
                    hours_dev_vars[f"hours_dev_{e['id']}"]
                    >= scheduled_minutes - e["target_hours"] * 60
                )
                model.Add(
                    hours_dev_vars[f"hours_dev_{e['id']}"]
                    >= e["target_hours"] * 60 - scheduled_minutes
                )
                all_deviations.append(hours_dev_vars[f"hours_dev_{e['id']}"])
            if "exact_hours" in employees_col_names:
                model.Add(scheduled_minutes == e["exact_hours"] * 60)
        if any(
            col in employees_col_names
            for col in ["min_days", "max_days", "target_days", "exact_days"]
        ):
            for e in employees:
                scheduled_days = sum(x[(e["id"], s["id"])] for s in shifts)
                if "min_days" in employees_col_names:
                    model.Add(scheduled_days >= employees[e["id"]]["min_days"])

                if "max_days" in employees_col_names:
                    model.Add(scheduled_days <= employees[e["id"]]["max_days"])

                if "target_days" in employees_col_names:
                    days_dev_vars = {}
                    for e in employees:
                        days_dev_vars[f"days_dev_{e['id']}"] = model.NewIntVar(
                            0, 100, "deviation"
                        )
                        target_days = employees[e["id"]]["target_days"]
                        model.Add(
                            days_dev_vars[f"days_dev_{e['id']}"]
                            >= scheduled_days - target_days
                        )
                        model.Add(
                            days_dev_vars[f"days_dev_{e['id']}"]
                            >= target_days - scheduled_days
                        )
                        all_deviations.append(days_dev_vars[f"days_dev_{e['id']}"])

                if "exact_days" in employees_col_names:
                    model.Add(scheduled_days == employees[e["id"]]["exact_days"])


# assignment_desirability
# {
#   "type": "assignment_desirability",
#   "employee_filter": {},
#   "shift_filter": {},
#   "desirable": boolean
#   "weight"
# }
# allowed desirability levels: avoid, preferred, obligatory


# Allows specific employees or groups of employees to be assigned or vice versa not to be assigned to specific days or hours.
def apply_assignment_desirability(
    model, assignment_vars, employees, shifts, constraints
):
    employees_filter = constraints["employees_filter"]
    shifts_filter = constraints["shifts_filter"]
    desirable = constraints["desirable"]
    weight = constraints["weight"]

    objective_terms = []

    for e in employees:
        if matches_filter(e, employees_filter):
            for s in shifts:
                if matches_filter(s, shifts_filter):
                    if desirable:
                        objective_terms.append(
                            weight * assignment_vars[(e["id"], s["id"])]
                        )
                    else:
                        objective_terms.append(
                            -weight * assignment_vars[(e["id"], s["id"])]
                        )

    return objective_terms


# forbidden_pattern
# {
#    "type": "forbidden_pattern"
#    "employees_filter": {},
#    "shift_filters":[filter1, filter2 etc}

#   "max_gap": {
#     "format": "hours",
#     "value": 12
#   },

#   "within_max_period": {
#     "format": "days",
#     "value": 7
#   },

#    "min_repetitions":
#
# }
# allowed gap format: days, hours

# Allows to prohibit schedules with certain sequences of shifts. Examples: early openning shift after late closing shif; 3 openings in a row;
# more than 2 late night shifts within a week.
# To describe the prohibited pattern, user can mention the type of employees to whome the pattern aplies;
# types of the shifts (first type in the list of  types corresponds to the 1st shift in the
# pattern, the 2nd to the 2nd etc), duration of the max time gap between shifts, duration of the max period within which all the mentioned shifts
# take place, and the min number of repetitions. Patterns that satisfy all the requirements mentioned by the user will not appear in the
# generated schedule.

day_to_int = {
    "Monday": 0,
    "Tuesday": 1,
    "Wednesday": 2,
    "Thursday": 3,
    "Friday": 4,
    "Saturday": 5,
    "Sunday": 6,
}


# "08:30" → minutes
def daytime_to_minutes(t):
    h, m = map(int, t.split(":"))
    return h * 60 + m


# WEEK_MINUTES = 7 * 24 * 60


def shift_to_minutes_from_weekstart(shift):
    day_index = day_to_int[shift["day_of_week"]]

    start = day_index * 1440 + daytime_to_minutes(shift["start_time"])
    end = day_index * 1440 + daytime_to_minutes(shift["end_time"])

    # handle overnight shifts
    if end < start:
        end += 1440

    return {
        # **shift,
        "start_min": start,
        "end_min": end,
    }


def apply_forbidden_pattern(model, assignment_vars, employees, shifts, constraints):

    if "employees_filter" in constraints.keys():
        filtered_employees = [
            e for e in employees if matches_filter(e, constraints["employees_filter"])
        ]
    else:
        filtered_employees = employees

    if "shift_filters" in constraints.keys():
        shifts_filters = [s_f for s_f in constraints["shifts_filters"]]
        filtered_shifts = {}
        for s_f in shifts_filters:
            count = 1
            filtered_shifts[f"filtered_shifts_{count}"] = [
                s for s in shifts if matches_filter(s, s_f)
            ]
            count += 1
    else:
        shift_filters = []
        filtered_shifts_1 = shifts

    prohibited_pattern = []
    prohibited_pattern.extend = filtered_shifts

    if "max_gap" in constraints.keys():
        gap_value = constraints["max_gap"]["value"]
        gap_format = constraints["max_gap"]["format"]

        if gap_format == "minutes":
            multiplier = 1
        elif gap_format == "hours":
            multiplier = 60

        shifts_with_minutes = []
        for s in shifts:
            s.extend(shift_to_minutes_from_weekstart(s))

        num_shifts_in_pattern = len(shifts_filters)

        violating_pairs = []

        for i in range(num_shifts_in_pattern):
            count = 1
            for s1 in filtered_shifts[f"filtered_shifts_{count}"]:
                for s2 in filtered_shifts[f"filtered_shifts{count + 1}"]:
                    if s1["end_min"] + gap_value * multiplier < s2["start_min"]:
                        violating_pairs.append((s1["id"], s2["id"]))
            count += 1

        for employee in filtered_employees:
            for s1, s2 in violating_pairs:
                model.Add(
                    assignment_vars[(employee["id"], s1)]
                    + assignment_vars[(employee["id"], s2)]
                    <= 1
                )

    # if "within_max_period" in constraints.keys():
    # if "max_repetitions" in constraints.keys():


# allowed bound types: min, max, target
#
## {
#   "type": "coverage",
#   "employee_filter": {"filter_attribute":"filter_value"},
#   "shift_filter": {"filter_attribute":"filter_value"},
#   "operator": "minimum",
#   "staff_count": 2
# }
#
# workload
# {
#   "type": "workload",
#   "employee_filter":,
#   "shift_filter":
#   "within_period":
#   "contract_format":
#   "contract_value":
#   "bound_type":
# }
# allowed bound type: min, max, target
# allowed format: days, hours
#
#
#

# assignment_desirability
# {
#   "type": "assignment_desirability",
#   "employee_filter": {},
#   "shift_filter": {},
#   "desirable": boolean
#   "weight"
# }
# allowed desirability levels: avoid, preferred, obligatory
#
#
#
# forbidden_pattern
# {
#    "type": "forbidden_pattern"
#    "employees_filter": {},
#    "shift_filters":[filter1, filter2 etc}

#   "max_gap": {
#     "format": "hours",
#     "value": 12
#   },

#   "within_max_period": {
#     "format": "days",
#     "value": 7
#   },

#    "min_repetitions":
#
# }
# allowed gap format: days, hours
#
# pattern is a sequence of certain number of shifts each with certain properties apperaing one after another with certain gap inbetween
# (gap may include other shifts not fron this pattern)

# “after night shift wait 24h before morning”
# but after morning → evening only 8h required this should be coded as two separate  constraints. thus i realized that we can allow unlimited number of shift filters, one gap filter, and one boolean: allow shift in between/no.

# Prohibited patterns example:
#
# "more than 2 closing shifts per week are prohibited"
#    "shift_filters":{closing, }
#    "within_period_format": "day"
#    "within_period_value": 7
#    "max_repetitions": 2
#
#  opening shift cannot happen on the next day after closing
#    "shift_filters":{opening, closing}
#    "within_period_format": day
#    "within_period_value": 2
#
#  minimum rest between shifts is 12 hours. for some shops with varying closing and opening hours on different days it must be coded
#  using gap rather than number of shifts hapenning withi some time period: on some days opening after closing will be allowed, on others will not
#    "shift_filters":{} # missng filter stands for ANY shift
#    "gap_format": hours
#    "gap_value": <12
#    "within_period_format"
#    "within_period_value"
#    "max_repetitions":


# - If input is unclear, return an empty list: []
# EXAMPLE 1

#         INPUT:
#         No employee should work more than 40 hours.

#         OUTPUT:
#         [
#         {
#             "type": "",
#             "employee_filter": {},
#             "shift_filter": {},
#             "maximum": 40,
#             "priority": "hard"
#         }
#         ]

#         EXAMPLE 2

#         INPUT:
#         Every Friday closing shift must include one senior employee.

#         OUTPUT:
#         [
#         {
#             "type": "minimum_matching_employees",
#             "employee_filter": {
#             "senior": "yes"
#             },
#             "shift_filter": {
#             "day": "Friday",
#             "shift_type": "closing"
#             },
#             "minimum": 1,
#             "priority": "hard"
#         }
#         ]

#         EXAMPLE 3

#         INPUT:
#         No employee should work more than 40 hours. Every Friday closing shift must include one senior employee.

#         OUTPUT:
#         [
#         {
#             "type": "maximum_hours",
#             "employee_filter": {},
#             "shift_filter": {},
#             "maximum": 40,
#             "priority": "hard"
#         },
#         {
#             "type": "minimum_matching_employees",
#             "employee_filter": {
#             "senior": "yes"
#             },
#             "shift_filter": {
#             "day": "Friday",
#             "shift_type": "closing"
#             },
#             "minimum": 1,
#             "priority": "hard"
