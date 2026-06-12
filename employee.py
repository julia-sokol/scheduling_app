from dataclasses import dataclass, field
from typing import Dict, Any


@dataclass
class Employee:

    # Obligatory attributes
    employee_id: str
    name: str

    # Optional attributes
    experience: str = ""
    role: str = ""
    target_working_days: float = 0.0
    target_working_hours: float = 0.0
    max_hours_per_day: float = 0.0
    max_hours_per_week: float = 0.0
    min_hours_per_week: float = 0.0

    # User defined attributes

    def get(self, key: str, default=None):
        return self.custom_attributes.get(key, default)

    def set_custom(self, key: str, value: Any):
        setattr(self, key, value)

    def __repr__(self):
        return f"Employee({self.employee_id}, {self.name})"
