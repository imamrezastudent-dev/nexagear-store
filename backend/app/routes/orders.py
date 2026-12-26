import threading
import time
from collections import OrderedDict

from fastapi import APIRouter, Depends, Header, HTTPException, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, joinedload

from app.auth import get_current_user, require_admin
from app.database import get_db
from app.models import Order, Product, User
from app.schemas import (
    AdminOrderResponse,
    OrderCreate,
    OrderResponse,
    OrderStatusUpdate,
)

router = APIRouter(prefix="/api/orders", tags=["orders"])
MAX_ID = 4294967295
MAX_TOTAL_PRICE = 2**64 - 1
ALLOWED_TRANSITIONS = {
    "pending": {"pending", "confirmed", "canceled"},
    "confirmed": {"confirmed", "canceled"},
    "canceled": {"canceled"},
}
_idempotency_keys: OrderedDict[tuple[int, str], tuple[int, int, int, float]] = (
    OrderedDict()
)
_idempotency_lock = threading.Lock()


def reset_idempotency_keys() -> None:
    with _idempotency_lock:
        _idempotency_keys.clear()


def _remember_order(user_id: int, key: str, order: Order) -> None:
    now = time.monotonic()
    with _idempotency_lock:
        expired = [item for item, value in _idempotency_keys.items() if value[3] <= now]
        for item in expired:
            del _idempotency_keys[item]
        _idempotency_keys[(user_id, key)] = (
            order.id,
            order.product_id,
            order.quantity,
            now + 86400,
        )
        _idempotency_keys.move_to_end((user_id, key))
        while len(_idempotency_keys) > 10000:
            _idempotency_keys.popitem(last=False)


def _find_remembered_order(
    user_id: int, key: str, product_id: int, quantity: int, db: Session
):
    now = time.monotonic()
    with _idempotency_lock:
        value = _idempotency_keys.get((user_id, key))
        if value is None or value[3] <= now:
            _idempotency_keys.pop((user_id, key), None)
            return None
        _idempotency_keys.move_to_end((user_id, key))
    order_id, saved_product_id, saved_quantity, _ = value
    if saved_product_id != product_id or saved_quantity != quantity:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="کلید یکتایی سفارش با اطلاعات دیگری استفاده شده است",
        )
    query = (
        select(Order)
        .options(joinedload(Order.product))
        .where(Order.id == order_id, Order.user_id == user_id)
    )
    return db.scalar(query)


def order_to_dict(order: Order) -> dict:
    return {
        "id": order.id,
        "product_id": order.product_id,
        "product_title": order.product.title,
        "product_image": order.product.image_url,
        "unit_price": order.total_price // order.quantity if order.quantity else 0,
        "quantity": order.quantity,
        "total_price": order.total_price,
        "status": order.status,
        "created_at": order.created_at,
    }


def admin_order_to_dict(order: Order) -> dict:
    data = order_to_dict(order)
    data["user_id"] = order.user_id
    data["user_name"] = order.user.name
    data["user_email"] = order.user.email
    return data


@router.post("", response_model=OrderResponse, status_code=status.HTTP_201_CREATED)
def create_order(
    data: OrderCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
    idempotency_key: str | None = Header(default=None, alias="Idempotency-Key"),
):
    if idempotency_key is not None:
        idempotency_key = idempotency_key.strip()
        if (
            not idempotency_key
            or len(idempotency_key) > 128
            or any(ord(char) < 33 or ord(char) > 126 for char in idempotency_key)
        ):
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                detail="اطلاعات واردشده معتبر نیست",
            )
        remembered = _find_remembered_order(
            current_user.id, idempotency_key, data.product_id, data.quantity, db
        )
        if remembered is not None:
            return order_to_dict(remembered)
    product = db.get(Product, data.product_id) if data.product_id <= MAX_ID else None
    if product is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="محصول مورد نظر یافت نشد",
        )
    total_price = product.price * data.quantity
    if product.price <= 0 or product.price > 10**15 or total_price > MAX_TOTAL_PRICE:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="قیمت محصول معتبر نیست",
        )
    order = Order(
        user_id=current_user.id,
        product_id=product.id,
        quantity=data.quantity,
        total_price=total_price,
        status="pending",
    )
    db.add(order)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="محصول مورد نظر یافت نشد",
        )
    db.refresh(order)
    order.product = product
    if idempotency_key is not None:
        _remember_order(current_user.id, idempotency_key, order)
    return order_to_dict(order)


@router.get("/my", response_model=list[OrderResponse])
def my_orders(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    query = (
        select(Order)
        .options(joinedload(Order.product))
        .where(Order.user_id == current_user.id)
        .order_by(Order.created_at.desc(), Order.id.desc())
    )
    orders = db.scalars(query).all()
    return [order_to_dict(order) for order in orders]


@router.get("", response_model=list[AdminOrderResponse])
def all_orders(
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin),
):
    query = (
        select(Order)
        .options(joinedload(Order.product), joinedload(Order.user))
        .order_by(Order.created_at.desc(), Order.id.desc())
    )
    orders = db.scalars(query).all()
    return [admin_order_to_dict(order) for order in orders]


@router.patch("/{order_id}/status", response_model=AdminOrderResponse)
def update_order_status(
    order_id: int,
    data: OrderStatusUpdate,
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin),
):
    query = (
        select(Order)
        .options(joinedload(Order.product), joinedload(Order.user))
        .where(Order.id == order_id)
    )
    order = db.scalar(query) if order_id <= MAX_ID else None
    if order is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="سفارش مورد نظر یافت نشد",
        )
    if data.status not in ALLOWED_TRANSITIONS.get(order.status, set()):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="تغییر وضعیت سفارش از حالت فعلی ممکن نیست",
        )
    order.status = data.status
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="تغییر وضعیت سفارش ممکن نیست",
        )
    db.refresh(order)
    return admin_order_to_dict(order)
