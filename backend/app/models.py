from sqlalchemy import (
    BigInteger,
    CheckConstraint,
    Column,
    DateTime,
    Enum,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    func,
)
from sqlalchemy.dialects.mysql import BIGINT, INTEGER
from sqlalchemy.orm import relationship

from app.database import Base

UnsignedInt = Integer().with_variant(INTEGER(unsigned=True), "mysql")
UnsignedBigInt = BigInteger().with_variant(BIGINT(unsigned=True), "mysql")

CATEGORIES = ("keyboard", "headphone", "mouse", "accessory")
ORDER_STATUSES = ("pending", "confirmed", "canceled")


class User(Base):
    __tablename__ = "users"

    id = Column(UnsignedInt, primary_key=True, autoincrement=True)
    name = Column(String(100), nullable=False)
    email = Column(String(150), nullable=False, unique=True)
    password_hash = Column(String(255), nullable=False)
    role = Column(Enum("user", "admin"), nullable=False, default="user")
    created_at = Column(DateTime, nullable=False, server_default=func.now())

    orders = relationship("Order", back_populates="user")


class Product(Base):
    __tablename__ = "products"
    __table_args__ = (
        CheckConstraint("price > 0"),
        Index("idx_products_category", "category"),
        Index("idx_products_title", "title"),
    )

    id = Column(UnsignedInt, primary_key=True, autoincrement=True)
    title = Column(String(150), nullable=False)
    description = Column(Text, nullable=False)
    price = Column(UnsignedBigInt, nullable=False)
    category = Column(Enum(*CATEGORIES), nullable=False)
    image_url = Column(String(500), nullable=False)
    created_at = Column(DateTime, nullable=False, server_default=func.now())

    orders = relationship("Order", back_populates="product")


class Order(Base):
    __tablename__ = "orders"
    __table_args__ = (
        CheckConstraint("quantity >= 1"),
        CheckConstraint("total_price > 0"),
        Index("idx_orders_user_id", "user_id"),
        Index("idx_orders_status", "status"),
    )

    id = Column(UnsignedInt, primary_key=True, autoincrement=True)
    user_id = Column(
        UnsignedInt,
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
    )
    product_id = Column(
        UnsignedInt,
        ForeignKey("products.id", ondelete="RESTRICT"),
        nullable=False,
    )
    quantity = Column(UnsignedInt, nullable=False, default=1)
    total_price = Column(UnsignedBigInt, nullable=False)
    status = Column(Enum(*ORDER_STATUSES), nullable=False, default="pending")
    created_at = Column(DateTime, nullable=False, server_default=func.now())

    user = relationship("User", back_populates="orders")
    product = relationship("Product", back_populates="orders")
