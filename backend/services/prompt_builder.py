def build_prompt(employee_schema, shift_schema, user_query):
    return f"""

EMPLOYEE SCHEMA: {employee_schema}

SHIFT SCHEMA: {shift_schema}

USER REQUEST: CONVERT THIS TO A CONSTRAINT:
{user_query}
"""
