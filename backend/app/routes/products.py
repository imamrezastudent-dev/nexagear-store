from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy import func, or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.auth import require_admin
from app.database import get_db
from app.models import CATEGORIES, Order, Product, User
from app.schemas import MessageResponse, ProductCreate, ProductResponse

router = APIRouter(prefix="/api/products", tags=["products"])
MAX_ID = 4294967295


def normalize_search(value: str) -> str:
    return (
        value.strip()
        .lower()
        .replace("ي", "ی")
        .replace("ك", "ک")
        .replace("ى", "ی")
        .replace("ة", "ه")
        .replace("\u200c", "")
        .replace(" ", "")
    )


def normalized_column(column):
    return func.replace(
        func.replace(
            func.replace(
                func.replace(
                    func.replace(func.lower(column), "ي", "ی"),
                    "ك",
                    "ک",
                ),
                "ى",
                "ی",
            ),
            "ة",
            "ه",
        ),
        "\u200c",
        "",
    )


def compact_column(column):
    return func.replace(normalized_column(column), " ", "")


@router.get("", response_model=list[ProductResponse])
def list_products(
    search: str | None = Query(default=None, max_length=100),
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
    term = normalize_search(search) if search else ""
    if term:
        term = term.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
        pattern = f"%{term}%"
        query = query.where(
            or_(
                compact_column(Product.title).like(pattern, escape="\\"),
                compact_column(Product.description).like(pattern, escape="\\"),
            )
        )
    query = query.order_by(Product.created_at.desc(), Product.id.desc())
    return db.scalars(query).all()


@router.head("")
def head_products():
    return Response(status_code=200)


@router.get("/{product_id}", response_model=ProductResponse)
def get_product(product_id: int, db: Session = Depends(get_db)):
    product = db.get(Product, product_id) if 1 <= product_id <= MAX_ID else None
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
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="اطلاعات محصول معتبر نیست",
        )
    db.refresh(product)
    return product


@router.delete("/{product_id}", response_model=MessageResponse)
def delete_product(
    product_id: int,
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin),
):
    product = db.get(Product, product_id) if 1 <= product_id <= MAX_ID else None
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
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="این محصول دارای سفارش ثبت‌شده است و قابل حذف نیست",
        )
    return {"message": "محصول با موفقیت حذف شد"}
