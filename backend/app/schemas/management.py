from typing import Optional
from pydantic import BaseModel, Field, field_validator


class ServiceInput(BaseModel):
    name: str = Field(min_length=2, max_length=120)
    description: str = Field(default="", max_length=2000)
    durationMinutes: int = Field(default=30, ge=5, le=480)
    isActive: bool = True


class ClinicHoursInput(BaseModel):
    weeklyHours: dict[str, dict[str, object]]
    holidays: list[dict[str, str]] = Field(default_factory=list, max_length=100)

    @field_validator("weeklyHours")
    @classmethod
    def validate_weekly_hours(cls, value):
        days = {"monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday"}
        if set(value) != days:
            raise ValueError("Provide hours for every weekday")
        for day, hours in value.items():
            if not isinstance(hours.get("closed", False), bool):
                raise ValueError(f"{day} closed must be true or false")
            if not hours.get("closed"):
                for key in ("open", "close"):
                    clock = hours.get(key)
                    if not isinstance(clock, str) or len(clock) != 5 or clock[2] != ":":
                        raise ValueError(f"{day} {key} must use HH:mm")
                    try:
                        from datetime import datetime
                        datetime.strptime(clock, "%H:%M")
                    except ValueError:
                        raise ValueError(f"{day} {key} must use HH:mm") from None
                if hours["close"] <= hours["open"]:
                    raise ValueError(f"{day} close must be after open")
            breaks = hours.get("breaks", [])
            if not isinstance(breaks, list) or len(breaks) > 12:
                raise ValueError(f"{day} breaks must be a list of up to 12 intervals")
            intervals = []
            for pause in breaks:
                if not isinstance(pause, dict):
                    raise ValueError(f"{day} invalid break")
                start, end = pause.get("start"), pause.get("end")
                try:
                    from datetime import datetime
                    for clock in (start, end):
                        if not isinstance(clock, str) or len(clock) != 5:
                            raise ValueError()
                        datetime.strptime(clock, "%H:%M")
                except (ValueError, TypeError):
                    raise ValueError(f"{day} break times must use HH:mm") from None
                if hours.get("closed") or not hours["open"] <= start < end <= hours["close"]:
                    raise ValueError(f"{day} breaks must fall within opening hours")
                intervals.append((start, end))
            intervals.sort()
            if any(left[1] > right[0] for left, right in zip(intervals, intervals[1:])):
                raise ValueError(f"{day} breaks cannot overlap")
        return value

    @field_validator("holidays")
    @classmethod
    def validate_holidays(cls, value):
        from datetime import date
        seen = set()
        for holiday in value:
            holiday_date = holiday.get("date", "")
            if not holiday.get("name", "").strip() or len(holiday["name"]) > 120:
                raise ValueError("Each holiday requires a name up to 120 characters")
            try:
                date.fromisoformat(holiday_date)
            except (TypeError, ValueError):
                raise ValueError("Holiday dates must use YYYY-MM-DD") from None
            if holiday_date in seen:
                raise ValueError("Holiday dates must be unique")
            seen.add(holiday_date)
        return value


class ClinicSettingsInput(ClinicHoursInput):
    name: Optional[str] = Field(None, min_length=2, max_length=120)
    address: Optional[str] = Field(None, max_length=500)
    phone: Optional[str] = Field(None, max_length=40)
    slotDurationMinutes: Optional[int] = Field(None, ge=5, le=480)


class DoctorScheduleInput(BaseModel):
    availability: dict[str, dict[str, object]]
    leaveDates: list[str] = Field(default_factory=list, max_length=365)

    @field_validator("availability")
    @classmethod
    def validate_availability(cls, value):
        return ClinicHoursInput(weeklyHours=value).weeklyHours

    @field_validator("leaveDates")
    @classmethod
    def validate_leave(cls, value):
        from datetime import date
        for item in value:
            try:
                if date.fromisoformat(item).isoformat() != item:
                    raise ValueError()
            except ValueError:
                raise ValueError("Leave dates must use YYYY-MM-DD") from None
        if len(set(value)) != len(value):
            raise ValueError("Leave dates must be unique")
        return sorted(value)


class StaffProfileInput(BaseModel):
    name: Optional[str] = Field(None, min_length=2, max_length=120)
    phone: Optional[str] = Field(None, max_length=40)
    specialization: Optional[str] = Field(None, max_length=120)
    degree: Optional[str] = Field(None, max_length=80)
    experienceYears: Optional[int] = Field(None, ge=0, le=70)
    bio: Optional[str] = Field(None, max_length=2000)


class RescheduleInput(BaseModel):
    dentistId: Optional[str] = Field(None, max_length=64)
    date: str = Field(min_length=8, max_length=32)
    startTime: str = Field(pattern=r"^\d{2}:\d{2}$")
    duration: int = Field(default=30, ge=5, le=480)


class WeeklyAvailabilityInput(BaseModel):
    availability: dict[str, dict[str, object]]


class CheckInInput(BaseModel):
    status: str = Field(pattern=r"^(checked-in|not-arrived)$")
