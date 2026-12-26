from datetime import datetime, timedelta


APPOINTMENT_TRANSITIONS = {
    "scheduled": {"confirmed", "cancelled", "no-show"},
    "confirmed": {"completed", "cancelled", "no-show"},
}

TREATMENT_TRANSITIONS = {
    "planned": {"in-progress"},
    "in-progress": {"completed"},
    "completed": set(),
}


def calculate_end_time(start_time: str, duration_minutes: int = 30) -> str:
    """Calculate an appointment end time in 24-hour HH:mm format."""
    try:
        start = datetime.strptime(start_time, "%H:%M")
    except (TypeError, ValueError):
        return start_time
    return (start + timedelta(minutes=duration_minutes)).strftime("%H:%M")


def can_transition_appointment(current: str, target: str) -> bool:
    """Return whether an appointment status transition is allowed."""
    return target in APPOINTMENT_TRANSITIONS.get(current, set())


def can_transition_treatment(current: str, target: str) -> bool:
    """Return whether a treatment status transition is allowed."""
    return target in TREATMENT_TRANSITIONS.get(current, set())


def are_valid_tooth_numbers(tooth_numbers: list[int]) -> bool:
    """Validate the supported permanent-tooth number range."""
    return all(isinstance(number, int) and not isinstance(number, bool) and 1 <= number <= 32 for number in tooth_numbers)


def is_valid_time_range(start_time: str, end_time: str) -> bool:
    """Return whether two HH:mm values form a positive appointment interval."""
    try:
        start = datetime.strptime(start_time, "%H:%M")
        end = datetime.strptime(end_time, "%H:%M")
    except (TypeError, ValueError):
        return False
    return end > start
