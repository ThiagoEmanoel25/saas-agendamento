from pydantic import BaseModel, EmailStr, field_validator
from typing import Optional, Literal
from datetime import datetime, time


class AppointmentDateModel(BaseModel):
    @field_validator('appointment_date', check_fields=False)
    @classmethod
    def calendar_date(cls, value):
        if value is not None:
            return value.replace(hour=0, minute=0, second=0, microsecond=0, tzinfo=None)
        return value


class AppointmentCreate(AppointmentDateModel):
    doctor_id: int
    appointment_date: datetime
    start_time: time
    end_time: time
    tenant_id: Optional[int] = 1
    status: Literal['pending', 'confirmed', 'canceled'] = 'pending'


class AppointmentUpdate(AppointmentDateModel):
    doctor_id: Optional[int] = None
    appointment_date: Optional[datetime] = None
    start_time: Optional[time] = None
    end_time: Optional[time] = None
    status: Optional[Literal['pending', 'confirmed', 'canceled']] = None
    tenant_id: Optional[int] = None


class AppointmentOut(BaseModel):
    id: int
    doctor_id: int
    patient_id: int
    appointment_date: datetime
    start_time: time
    end_time: time
    status: str
    created_at: datetime

    class Config:
        from_attributes = True


class UserRegister(BaseModel):
    email: EmailStr
    password: str
    name: str
    tenant_id: Optional[int] = 1

    @field_validator('password')
    @classmethod
    def password_strength(cls, v):
        if len(v) < 6:
            raise ValueError('Password must be at least 6 characters')
        return v


class UserLogin(BaseModel):
    email: EmailStr
    password: str


class UserOut(BaseModel):
    id: int
    email: EmailStr
    name: str
    role: str
    tenant_id: int

    class Config:
        from_attributes = True
