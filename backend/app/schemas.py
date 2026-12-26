import unicodedata
from datetime import datetime
from typing import Literal
from urllib.parse import urlsplit

from pydantic import BaseModel, ConfigDict, EmailStr, Field, StrictInt, field_validator

Category = Literal["keyboard", "headphone", "mouse", "accessory"]
OrderStatus = Literal["pending", "confirmed", "canceled"]
Role = Literal["user", "admin"]


def check_password_bytes(value: str) -> str:
    value = unicodedata.normalize("NFC", value)
    if not value.strip():
        raise ValueError("رمز عبور نمی‌تواند فقط فاصله باشد")
    if len(value.encode("utf-8")) > 72:
        raise ValueError("رمز عبور بیش از حد طولانی است")
    return value


def clean_name_value(value):
    if not isinstance(value, str):
        return value
    value = unicodedata.normalize("NFC", value).strip()
    for char in value:
        if char == "\u200c":
            continue
        if unicodedata.category(char) in ("Cc", "Cf"):
            raise ValueError("نام معتبر نیست")
    visible = value.replace("\u200c", "").replace(" ", "")
    if len(visible) < 2:
        raise ValueError("نام معتبر نیست")
    return value


def clean_email_value(value):
    if not isinstance(value, str):
        return value
    value = value.strip().lower()
    if "@" in value:
        local, domain = value.rsplit("@", 1)
        try:
            domain = domain.encode("idna").decode("ascii")
        except UnicodeError:
            raise ValueError("ایمیل معتبر نیست") from None
        value = f"{local}@{domain}"
    return value


class RegisterRequest(BaseModel):
    name: str = Field(min_length=2, max_length=100)
    email: EmailStr = Field(max_length=150)
    password: str = Field(min_length=6, max_length=72)

    @field_validator("name", mode="before")
    @classmethod
    def clean_name(cls, value):
        return clean_name_value(value)

    @field_validator("email", mode="after")
    @classmethod
    def clean_email(cls, value):
        return clean_email_value(str(value))

    @field_validator("password")
    @classmethod
    def check_password(cls, value: str) -> str:
        return check_password_bytes(value)


class LoginRequest(BaseModel):
    email: EmailStr = Field(max_length=150)
    password: str = Field(min_length=1, max_length=72)

    @field_validator("email", mode="after")
    @classmethod
    def clean_email(cls, value):
        return clean_email_value(str(value))

    @field_validator("password")
    @classmethod
    def check_password(cls, value: str) -> str:
        return check_password_bytes(value)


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
    description: str = Field(min_length=10, max_length=5000)
    price: StrictInt = Field(gt=0, le=10**15)
    category: Category
    image_url: str = Field(max_length=500)

    @field_validator("title", "description", mode="before")
    @classmethod
    def clean_text(cls, value):
        return value.strip() if isinstance(value, str) else value

    @field_validator("image_url", mode="before")
    @classmethod
    def clean_image_url(cls, value):
        return value.strip() if isinstance(value, str) else value

    @field_validator("image_url")
    @classmethod
    def check_image_url(cls, value: str) -> str:
        if any(char.isspace() or unicodedata.category(char) == "Cc" for char in value):
            raise ValueError("لینک عکس معتبر نیست")
        parts = urlsplit(value)
        try:
            port = parts.port
        except ValueError:
            raise ValueError("لینک عکس معتبر نیست") from None
        if (
            parts.scheme.lower() not in ("http", "https")
            or not parts.hostname
            or parts.username
            or parts.password
            or (port is not None and not 1 <= port <= 65535)
        ):
            raise ValueError("لینک عکس باید با http یا https شروع شود")
        return parts._replace(scheme=parts.scheme.lower()).geturl()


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
    product_id: StrictInt = Field(gt=0)
    quantity: StrictInt = Field(default=1, ge=1, le=99)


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
