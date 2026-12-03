"""Validated request bodies for accounts, groups, shopping, and expenses."""

from datetime import date
from typing import Literal

from pydantic import BaseModel, Field, StrictInt, field_validator

from .models import today


class Login(BaseModel):
    username: str = Field(min_length=3, max_length=32, pattern=r"^[a-z0-9][a-z0-9._-]*$")
    password: str = Field(min_length=1, max_length=128)

    @field_validator("username", mode="before")
    @classmethod
    def username_valid(cls, value):
        return value.strip().lower() if isinstance(value, str) else value


class Signup(Login):
    name: str = Field(min_length=1, max_length=80)
    password: str = Field(min_length=8, max_length=128)

    @field_validator("name")
    @classmethod
    def name_valid(cls, value):
        if not value.strip():
            raise ValueError("Name cannot be blank")
        return value.strip()


class Named(BaseModel):
    name: str = Field(min_length=1, max_length=100)

    @field_validator("name")
    @classmethod
    def nonblank(cls, v):
        if not v.strip():
            raise ValueError("Name cannot be blank")
        return v.strip()


class ItemInput(Named):
    quantity: str = Field(default="1", min_length=1, max_length=80)


class JoinInput(BaseModel):
    code: str = Field(min_length=6, max_length=6, pattern=r"^[A-HJ-NP-Z2-9]{6}$")

    @field_validator("code", mode="before")
    @classmethod
    def normalize(cls, value):
        return value.strip().upper() if isinstance(value, str) else value


class ExpenseInput(BaseModel):
    title: str = Field(min_length=1, max_length=120)
    amount: StrictInt = Field(gt=0, le=100_000_000)
    payer_id: int
    participants: list[int] = Field(min_length=1, max_length=100)
    occurred_on: date = Field(default_factory=today)
    split_mode: Literal["equal", "percentage", "exact"] = "equal"
    split_values: dict[int, StrictInt] | None = None

    @field_validator("title")
    @classmethod
    def nonblank_title(cls, value):
        if not value.strip():
            raise ValueError("Describe this expense")
        return value.strip()


class PurchaseInput(ExpenseInput):
    item_ids: list[int] = Field(min_length=1, max_length=100)
    request_id: str = Field(min_length=16, max_length=64)


class RepayInput(BaseModel):
    from_id: int
    to_id: int
    amount: StrictInt = Field(gt=0, le=100_000_000)
    occurred_on: date = Field(default_factory=today)
