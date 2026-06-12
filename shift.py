from dataclasses import dataclass, field
from typing import Dict, Any


@dataclass
class Shift:

    # Obligatory attributes
    day_of_week: str
    start_time: str
    finish_time: str
    start_time_mins: str
    finish_time_mins: str
    break_duration: float
    number_of_staff: int

    # Optional attributes
    location: str = ""
    required_role: str = ""
    importance: str = "Medium"

    # User defined attributes

    def get(self, key: str, default=None):
        return self.custom_attributes.get(key, default)

    def set_custom(self, key: str, value: Any):
        setattr(self, key, value)

    def __repr__(self):
        return f"Shift({self.day_of_week} {self.start_time}-{self.finish_time})"
