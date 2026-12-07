from pydantic import BaseModel, EmailStr, Field, ConfigDict
from datetime import datetime
from typing import Optional, List


class UserBase(BaseModel):
    email: EmailStr


class UserCreate(UserBase):
    password: str = Field(..., min_length=6)


class UserOut(UserBase):
    id: int
    role: str
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class Token(BaseModel):
    access_token: str
    token_type: str


class TokenData(BaseModel):
    email: Optional[str] = None
    role: Optional[str] = None


class VacancyBase(BaseModel):
    title: str = Field(..., min_length=1, max_length=255)
    description: str = Field(..., min_length=1)


class VacancyCreate(VacancyBase):
    pass


class VacancyUpdate(VacancyBase):
    pass


class VacancyOut(VacancyBase):
    id: int
    hr_id: int
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class ApplicationBase(BaseModel):
    status: str = "pending"


class ApplicationCreate(BaseModel):
    vacancy_id: int


class ApplicationStatusUpdate(BaseModel):
    status: str = Field(..., pattern="^(pending|reviewed|accepted|rejected)$")


class ApplicationOut(BaseModel):
    id: int
    vacancy_id: int
    candidate_id: int
    status: str
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class ApplicationWithDetails(ApplicationOut):
    vacancy_title: Optional[str] = None
    candidate_email: Optional[str] = None
