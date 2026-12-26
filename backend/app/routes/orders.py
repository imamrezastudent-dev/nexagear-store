from fastapi import APIRouter, Depends, HTTPException, status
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


def order_to_dict(order: Order) -> dict:
    return {
        "id": order.id,
        "product_id": order.product_id,
        "product_title": order.product.title,
        "product_image": order.product.image_url,
        "unit_price": order.product.price,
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
):
    product = db.get(Product, data.product_id)
    if product is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="محصول مورد نظر یافت نشد",
        )
    order = Order(
        user_id=current_user.id,
        product_id=product.id,
        quantity=data.quantity,
        total_price=product.price * data.quantity,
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
    order = db.scalar(query)
    if order is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="سفارش مورد نظر یافت نشد",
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
