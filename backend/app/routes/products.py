from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.auth import require_admin
from app.database import get_db
from app.models import CATEGORIES, Order, Product, User
from app.schemas import MessageResponse, ProductCreate, ProductResponse

router = APIRouter(prefix="/api/products", tags=["products"])


@router.get("", response_model=list[ProductResponse])
def list_products(
    search: str | None = Query(default=None),
    category: str | None = Query(default=None),
    db: Session = Depends(get_db),
):
    if category is not None and category not in CATEGORIES:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="دسته‌بندی انتخاب‌شده معتبر نیست",
        )
    query = select(Product)
    if category is not None:
        query = query.where(Product.category == category)
    if search:
        pattern = f"%{search.strip().lower()}%"
        query = query.where(
            or_(
                func.lower(Product.title).like(pattern),
                func.lower(Product.description).like(pattern),
            )
        )
    query = query.order_by(Product.created_at.desc(), Product.id.desc())
    return db.scalars(query).all()


@router.get("/{product_id}", response_model=ProductResponse)
def get_product(product_id: int, db: Session = Depends(get_db)):
    product = db.get(Product, product_id)
    if product is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="محصول مورد نظر یافت نشد",
        )
    return product


@router.post("", response_model=ProductResponse, status_code=status.HTTP_201_CREATED)
def create_product(
    data: ProductCreate,
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin),
):
    product = Product(**data.model_dump())
    db.add(product)
    db.commit()
    db.refresh(product)
    return product


@router.delete("/{product_id}", response_model=MessageResponse)
def delete_product(
    product_id: int,
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin),
):
    product = db.get(Product, product_id)
    if product is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="محصول مورد نظر یافت نشد",
        )
    has_order = db.scalar(
        select(Order.id).where(Order.product_id == product_id).limit(1)
    )
    if has_order is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="این محصول دارای سفارش ثبت‌شده است و قابل حذف نیست",
        )
    db.delete(product)
    db.commit()
    return {"message": "محصول با موفقیت حذف شد"}
