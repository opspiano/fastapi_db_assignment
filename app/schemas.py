from datetime import datetime
from enum import Enum
from typing import Optional
from pydantic import BaseModel, EmailStr, ConfigDict, model_validator


class UserBase(BaseModel):
    """Shared user attributes."""

    email: EmailStr


class UserCreate(UserBase):
    """Schema for new user registration."""

    username: Optional[str] = None
    password: str


class UserUpdate(BaseModel):
    """Schema for updating user profile fields."""

    username: Optional[str] = None
    email: Optional[EmailStr] = None


class PasswordChange(BaseModel):
    """Schema for changing an authenticated user's password."""

    current_password: str
    new_password: str


class UserRead(UserBase):
    """Public user response schema."""

    id: int
    username: str
    model_config = ConfigDict(from_attributes=True)


class UserAuthResponse(UserRead):
    """Authentication response containing a signed JWT access token."""

    access_token: str
    token_type: str = "bearer"


class UserLogin(BaseModel):
    """Schema for user login credentials."""

    email: Optional[str] = None
    username: Optional[str] = None
    password: str


class CalculationType(str, Enum):
    """Supported calculation operation types."""

    ADD = "Add"
    SUB = "Sub"
    MULTIPLY = "Multiply"
    DIVIDE = "Divide"
    POWER = "Power"
    MODULUS = "Modulus"


class CalculationBase(BaseModel):
    """Core calculation operand and operation fields."""

    a: float
    b: float
    type: CalculationType


class CalculationCreate(CalculationBase):
    """Schema for creating a new calculation with zero-divisor validation."""

    user_id: Optional[int] = None

    @model_validator(mode="after")
    def check_zero_divisor_and_exponent(self):
        if self.type == CalculationType.DIVIDE and self.b == 0:
            raise ValueError("Division by zero is not allowed")
        if self.type == CalculationType.MODULUS and self.b == 0:
            raise ValueError("Modulus by zero is not allowed")
        if self.type == CalculationType.POWER and abs(self.b) > 1000:
            raise ValueError("Exponent is too large")
        return self


class CalculationUpdate(BaseModel):
    """Schema for partially or fully updating an existing calculation."""

    a: Optional[float] = None
    b: Optional[float] = None
    type: Optional[CalculationType] = None


class CalculationRead(CalculationBase):
    """Serialized calculation record returned by the API."""

    id: int
    result: float
    user_id: Optional[int] = None
    created_at: Optional[datetime] = None

    model_config = ConfigDict(from_attributes=True)


class CalculationStats(BaseModel):
    """Aggregated calculation usage statistics for the authenticated user."""

    total_calculations: int
    average_a: float
    average_b: float
    average_result: float
    most_used_operation: Optional[str] = None
