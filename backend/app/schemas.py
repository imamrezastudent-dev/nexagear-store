from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator

Category = Literal["keyboard", "headphone", "mouse", "accessory"]
OrderStatus = Literal["pending", "confirmed", "canceled"]
Role = Literal["user", "admin"]


class RegisterRequest(BaseModel):
    name: str = Field(min_length=2, max_length=100)
    email: EmailStr
    password: str = Field(min_length=6, max_length=72)

    @field_validator("name")
    @classmethod
    def clean_name(cls, value: str) -> str:
        value = value.strip()
        if len(value) < 2:
            raise ValueError("نام باید حداقل ۲ کاراکتر باشد")
        return value

    @field_validator("email")
    @classmethod
    def clean_email(cls, value: str) -> str:
        return value.strip().lower()


class LoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=72)

    @field_validator("email")
    @classmethod
    def clean_email(cls, value: str) -> str:
        return value.strip().lower()


class UserResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    email: str
    role: Role
    created_at: datetime


class UserShort(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    email: str
    role: Role


class LoginResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserShort


class ProductCreate(BaseModel):
    title: str = Field(min_length=3, max_length=150)
    description: str = Field(min_length=10)
    price: int = Field(gt=0)
    category: Category
    image_url: str = Field(max_length=500)

    @field_validator("title", "description")
    @classmethod
    def clean_text(cls, value: str) -> str:
        return value.strip()

    @field_validator("image_url")
    @classmethod
    def check_image_url(cls, value: str) -> str:
        value = value.strip()
        if not value.startswith(("http://", "https://")):
            raise ValueError("لینک عکس باید با http یا https شروع شود")
        return value


class ProductResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str
    description: str
    price: int
    category: Category
    image_url: str
    created_at: datetime


class OrderCreate(BaseModel):
    product_id: int = Field(gt=0)
    quantity: int = Field(default=1, ge=1, le=99)


class OrderResponse(BaseModel):
    id: int
    product_id: int
    product_title: str
    product_image: str
    unit_price: int
    quantity: int
    total_price: int
    status: OrderStatus
    created_at: datetime


class AdminOrderResponse(OrderResponse):
    user_id: int
    user_name: str
    user_email: str


class OrderStatusUpdate(BaseModel):
    status: OrderStatus


class MessageResponse(BaseModel):
    message: str
