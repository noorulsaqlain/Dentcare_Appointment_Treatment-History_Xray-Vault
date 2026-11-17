import pytest
from pydantic import ValidationError

from app.domain.clinical_rules import (
    are_valid_tooth_numbers,
    calculate_end_time,
    can_transition_appointment,
    can_transition_treatment,
    is_valid_time_range,
)
from app.schemas.ai import SymptomAnalysisRequest
from app.schemas.patient import PatientCreateSchema


@pytest.mark.parametrize(
    ("start", "duration", "expected"),
    [("09:00", 30, "09:30"), ("23:45", 30, "00:15"), ("invalid", 30, "invalid")],
)
def test_calculate_end_time(start, duration, expected):
    assert calculate_end_time(start, duration) == expected


@pytest.mark.parametrize(
    ("current", "target", "expected"),
    [("scheduled", "confirmed", True), ("confirmed", "completed", True), ("completed", "scheduled", False), ("unknown", "cancelled", False)],
)
def test_appointment_status_transitions(current, target, expected):
    assert can_transition_appointment(current, target) is expected


@pytest.mark.parametrize(
    ("current", "target", "expected"),
    [("planned", "in-progress", True), ("in-progress", "completed", True), ("completed", "planned", False), ("planned", "completed", False)],
)
def test_treatment_status_transitions(current, target, expected):
    assert can_transition_treatment(current, target) is expected


@pytest.mark.parametrize(
    ("numbers", "expected"),
    [([], True), ([1, 16, 32], True), ([0], False), ([33], False), ([True], False)],
)
def test_tooth_number_validation(numbers, expected):
    assert are_valid_tooth_numbers(numbers) is expected


@pytest.mark.parametrize(
    ("start", "end", "expected"),
    [("09:00", "09:30", True), ("09:30", "09:00", False), ("09:00", "09:00", False), ("9am", "10am", False)],
)
def test_appointment_time_range_validation(start, end, expected):
    assert is_valid_time_range(start, end) is expected


def test_request_text_is_trimmed_and_control_characters_are_removed():
    patient = PatientCreateSchema(
        name="  A\x00my Patient  ",
        phone=" 555-0100 ",
        dateOfBirth="2000-01-01",
        gender="female",
        medicalHistory={"notes": "  clinical\x00 note  "},
    )
    assert patient.name == "Amy Patient"
    assert patient.phone == "555-0100"
    assert patient.medicalHistory.notes == "clinical note"


def test_ai_request_rejects_oversized_untrusted_text():
    with pytest.raises(ValidationError):
        SymptomAnalysisRequest(symptoms="x" * 4001)
