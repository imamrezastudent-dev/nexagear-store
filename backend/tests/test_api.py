import os
import subprocess
import sys
from pathlib import Path

os.environ.setdefault("JWT_SECRET", "test-secret-for-nexagear-backend-tests")

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.auth import auth_rate_limiter, hash_password
from app.database import Base, get_db
from app.main import app
from app.models import Product, User
from app.routes.orders import reset_idempotency_keys

engine = create_engine(
    "sqlite://",
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)
TestingSession = sessionmaker(bind=engine, autocommit=False, autoflush=False)


def override_get_db():
    db = TestingSession()
    try:
        yield db
    finally:
        db.close()


app.dependency_overrides[get_db] = override_get_db
client = TestClient(app)


@pytest.fixture(autouse=True)
def setup_db():
    auth_rate_limiter.reset()
    reset_idempotency_keys()
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    db = TestingSession()
    db.add_all(
        [
            User(
                name="مدیر",
                email="admin@nexagear.ir",
                password_hash=hash_password("Admin1234"),
                role="admin",
            ),
            Product(
                title="کیبورد مکانیکال Keychron K2",
                description="کیبورد بی‌سیم با سوییچ قهوه‌ای و نور پس‌زمینه",
                price=6800000,
                category="keyboard",
                image_url="https://example.com/k2.webp",
            ),
            Product(
                title="ماوس گیمینگ",
                description="ماوس سبک با سنسور دقیق برای بازی",
                price=2500000,
                category="mouse",
                image_url="https://example.com/mouse.webp",
            ),
        ]
    )
    db.commit()
    db.close()
    yield


def register(email="ali@test.ir", password="User1234"):
    return client.post(
        "/api/auth/register",
        json={"name": "علی رضایی", "email": email, "password": password},
    )


def login(email, password):
    return client.post("/api/auth/login", json={"email": email, "password": password})


def auth_header(email="ali@test.ir", password="User1234"):
    token = login(email, password).json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


def admin_header():
    return auth_header("admin@nexagear.ir", "Admin1234")


def test_register_login_me():
    response = register()
    assert response.status_code == 201
    assert response.json()["role"] == "user"
    assert set(response.json()) == {"id", "name", "email", "role", "created_at"}

    response = login("ali@test.ir", "User1234")
    assert response.status_code == 200
    assert response.json()["token_type"] == "bearer"
    assert response.json()["user"]["email"] == "ali@test.ir"

    response = client.get("/api/auth/me", headers=auth_header())
    assert response.status_code == 200
    assert response.json()["name"] == "علی رضایی"


def test_register_forces_user_role():
    response = client.post(
        "/api/auth/register",
        json={
            "name": "علی رضایی",
            "email": "ali@test.ir",
            "password": "User1234",
            "role": "admin",
        },
    )
    assert response.status_code == 201
    assert response.json()["role"] == "user"


def test_auth_errors():
    register()
    assert register().status_code == 400
    assert login("ali@test.ir", "Wrong123").status_code == 401
    assert login("nobody@test.ir", "User1234").status_code == 401
    assert client.get("/api/auth/me").status_code == 401
    bad = {"Authorization": "Bearer invalid-token"}
    assert client.get("/api/auth/me", headers=bad).status_code == 401


def test_products_list_search_category():
    response = client.get("/api/products")
    assert response.status_code == 200
    assert len(response.json()) == 2
    assert len(response.json()[0]) == 7

    response = client.get("/api/products", params={"category": "mouse"})
    assert [item["category"] for item in response.json()] == ["mouse"]

    response = client.get("/api/products", params={"search": "keychron"})
    assert len(response.json()) == 1

    response = client.get("/api/products", params={"search": "nothing-here"})
    assert response.status_code == 200
    assert response.json() == []

    assert client.get("/api/products", params={"category": "laptop"}).status_code == 400
    assert client.get("/api/products/1").status_code == 200
    assert client.get("/api/products/999").status_code == 404


def test_admin_product_create_delete():
    payload = {
        "title": "هدفون گیمینگ",
        "description": "هدفون با میکروفون جدا شونده و صدای واضح",
        "price": 4900000,
        "category": "headphone",
        "image_url": "https://example.com/headphone.webp",
    }
    assert client.post("/api/products", json=payload).status_code == 401

    register()
    response = client.post("/api/products", json=payload, headers=auth_header())
    assert response.status_code == 403

    response = client.post("/api/products", json=payload, headers=admin_header())
    assert response.status_code == 201
    product_id = response.json()["id"]

    response = client.delete(f"/api/products/{product_id}", headers=auth_header())
    assert response.status_code == 403

    response = client.delete(f"/api/products/{product_id}", headers=admin_header())
    assert response.status_code == 200
    assert client.get(f"/api/products/{product_id}").status_code == 404
    assert client.delete("/api/products/999", headers=admin_header()).status_code == 404


def test_orders_flow_and_isolation():
    register()
    register("sara@test.ir")

    response = client.post(
        "/api/orders",
        json={"product_id": 1, "quantity": 2},
        headers=auth_header(),
    )
    assert response.status_code == 201
    order = response.json()
    assert len(order) == 9
    assert order["unit_price"] == 6800000
    assert order["total_price"] == 13600000
    assert order["status"] == "pending"

    assert (
        client.post(
            "/api/orders",
            json={"product_id": 999, "quantity": 1},
            headers=auth_header(),
        ).status_code
        == 404
    )
    assert client.post("/api/orders", json={"product_id": 1}).status_code == 401

    mine = client.get("/api/orders/my", headers=auth_header())
    assert len(mine.json()) == 1
    other = client.get("/api/orders/my", headers=auth_header("sara@test.ir"))
    assert other.json() == []

    assert client.get("/api/orders", headers=auth_header()).status_code == 403
    all_orders = client.get("/api/orders", headers=admin_header())
    assert all_orders.status_code == 200
    assert all_orders.json()[0]["user_email"] == "ali@test.ir"
    assert len(all_orders.json()[0]) == 12

    order_id = order["id"]
    response = client.patch(
        f"/api/orders/{order_id}/status",
        json={"status": "confirmed"},
        headers=auth_header(),
    )
    assert response.status_code == 403

    response = client.patch(
        f"/api/orders/{order_id}/status",
        json={"status": "confirmed"},
        headers=admin_header(),
    )
    assert response.status_code == 200
    assert response.json()["status"] == "confirmed"

    assert (
        client.patch(
            "/api/orders/999/status",
            json={"status": "confirmed"},
            headers=admin_header(),
        ).status_code
        == 404
    )
    assert (
        client.patch(
            f"/api/orders/{order_id}/status",
            json={"status": "shipped"},
            headers=admin_header(),
        ).status_code
        == 422
    )


def test_delete_ordered_product_conflict():
    register()
    client.post(
        "/api/orders", json={"product_id": 1, "quantity": 1}, headers=auth_header()
    )
    response = client.delete("/api/products/1", headers=admin_header())
    assert response.status_code == 409


def test_validation_errors():
    response = client.post(
        "/api/auth/register",
        json={"name": "ع", "email": "bad-email", "password": "123"},
    )
    assert response.status_code == 422

    register()
    response = client.post(
        "/api/orders",
        json={"product_id": 1, "quantity": 100},
        headers=auth_header(),
    )
    assert response.status_code == 422


def test_login_rate_limit():
    register()
    for _ in range(10):
        assert login("ali@test.ir", "Wrong123").status_code == 401
    response = login("ali@test.ir", "Wrong123")
    assert response.status_code == 429
    assert "تلاش" in response.json()["detail"]


def test_security_and_cache_headers():
    response = client.get("/api/products")
    assert response.headers["x-content-type-options"] == "nosniff"
    assert response.headers["referrer-policy"] == "no-referrer"
    assert response.headers["x-frame-options"] == "DENY"
    assert response.headers["cache-control"] == (
        "public, max-age=60, stale-while-revalidate=300"
    )

    response = client.get("/api/products/1")
    assert response.headers["cache-control"].startswith("public")

    register()
    response = client.get("/api/auth/me", headers=auth_header())
    assert response.headers["cache-control"] == "no-store"
    response = client.get("/api/orders/my", headers=auth_header())
    assert response.headers["cache-control"] == "no-store"


def test_search_escapes_like_wildcards():
    response = client.get("/api/products", params={"search": "%"})
    assert response.status_code == 200
    assert response.json() == []
    response = client.get("/api/products", params={"search": "_"})
    assert response.json() == []
    response = client.get("/api/products", params={"search": "x" * 101})
    assert response.status_code == 422


def test_product_input_caps():
    payload = {
        "title": "هدفون گیمینگ",
        "description": "هدفون با میکروفون جدا شونده و صدای واضح",
        "price": 10**15 + 1,
        "category": "headphone",
        "image_url": "https://example.com/headphone.webp",
    }
    response = client.post("/api/products", json=payload, headers=admin_header())
    assert response.status_code == 422

    payload["price"] = 4900000
    payload["description"] = "توضیح " * 1000
    response = client.post("/api/products", json=payload, headers=admin_header())
    assert response.status_code == 422

    payload["description"] = "هدفون با میکروفون جدا شونده و صدای واضح"
    payload["title"] = "   ab   "
    response = client.post("/api/products", json=payload, headers=admin_header())
    assert response.status_code == 422


def test_body_size_limit():
    response = client.post(
        "/api/auth/register",
        content=b"x" * (1024 * 1024 + 1),
        headers={"Content-Type": "application/json"},
    )
    assert response.status_code == 413


def run_import(env_extra):
    env = dict(os.environ)
    env.pop("JWT_SECRET", None)
    env.update(env_extra)
    return subprocess.run(
        [sys.executable, "-c", "import app.config"],
        cwd=Path(__file__).resolve().parents[1],
        env=env,
        capture_output=True,
        check=False,
        text=True,
    )


def test_jwt_secret_required():
    assert run_import({}).returncode != 0
    placeholder = {"JWT_SECRET": "change_this_to_a_long_random_secret_key"}
    assert run_import(placeholder).returncode != 0
    assert (
        run_import({"JWT_SECRET": "a-real-test-secret-value-0123456789"}).returncode
        == 0
    )


def test_docs_disabled_in_production():
    env = dict(os.environ)
    env["JWT_SECRET"] = "a-real-test-secret-value-0123456789"
    env["ENVIRONMENT"] = "production"
    result = subprocess.run(
        [
            sys.executable,
            "-c",
            "from app.main import app; print(app.docs_url, app.openapi_url)",
        ],
        cwd=Path(__file__).resolve().parents[1],
        env=env,
        capture_output=True,
        check=False,
        text=True,
    )
    assert result.returncode == 0
    assert result.stdout.strip() == "None None"


def test_persian_password_bcrypt_byte_limit():
    ok_password = "م" * 36
    response = register(password=ok_password)
    assert response.status_code == 201
    assert login("ali@test.ir", ok_password).status_code == 200

    long_password = "م" * 37
    assert register("sara@test.ir", long_password).status_code == 422
    assert login("nobody@test.ir", long_password).status_code == 422
    assert login("ali@test.ir", long_password).status_code == 422


def make_token(payload, secret="test-secret-for-nexagear-backend-tests"):
    import jwt as pyjwt

    return pyjwt.encode(payload, secret, algorithm="HS256")


def test_jwt_validation_strict():
    import time

    register()
    user_id = login("ali@test.ir", "User1234").json()["user"]["id"]
    now = int(time.time())
    bad_tokens = [
        make_token({"sub": str(user_id), "role": "user"}),
        make_token({"sub": str(user_id), "role": "user", "exp": now - 60}),
        make_token({"sub": "abc", "role": "user", "exp": now + 3600}),
        make_token(
            {"sub": str(user_id), "role": "admin", "exp": now + 3600},
            secret="wrong-secret-wrong-secret-wrong-secret",
        ),
    ]
    for token in bad_tokens:
        response = client.get(
            "/api/auth/me", headers={"Authorization": f"Bearer {token}"}
        )
        assert response.status_code == 401

    forged_role = make_token({"sub": str(user_id), "role": "admin", "exp": now + 3600})
    response = client.get(
        "/api/orders", headers={"Authorization": f"Bearer {forged_role}"}
    )
    assert response.status_code == 403


def test_transaction_rollback_on_integrity_error(monkeypatch):
    from sqlalchemy.exc import IntegrityError
    from sqlalchemy.orm import Session

    register()
    real_commit = Session.commit
    state = {"fail": True}

    def failing_commit(self):
        if state["fail"]:
            state["fail"] = False
            raise IntegrityError("INSERT", {}, Exception("forced"))
        return real_commit(self)

    monkeypatch.setattr(Session, "commit", failing_commit)
    payload = {
        "title": "هدفون گیمینگ",
        "description": "هدفون با میکروفون جدا شونده و صدای واضح",
        "price": 4900000,
        "category": "headphone",
        "image_url": "https://example.com/headphone.webp",
    }
    response = client.post("/api/products", json=payload, headers=admin_header())
    assert response.status_code == 400
    assert len(client.get("/api/products").json()) == 2

    state["fail"] = True
    response = client.post(
        "/api/orders",
        json={"product_id": 1, "quantity": 1},
        headers=auth_header(),
    )
    assert response.status_code == 404
    assert client.get("/api/orders/my", headers=auth_header()).json() == []

    order = client.post(
        "/api/orders",
        json={"product_id": 1, "quantity": 1},
        headers=auth_header(),
    ).json()
    state["fail"] = True
    response = client.patch(
        f"/api/orders/{order['id']}/status",
        json={"status": "confirmed"},
        headers=admin_header(),
    )
    assert response.status_code == 409
    mine = client.get("/api/orders/my", headers=auth_header()).json()
    assert mine[0]["status"] == "pending"


def test_mysql_dialect_ddl_and_url():
    from sqlalchemy.dialects import mysql
    from sqlalchemy.schema import CreateTable

    from app.config import DATABASE_URL
    from app.models import Order, Product, User

    assert DATABASE_URL.startswith("mysql+pymysql://")
    assert "charset=utf8mb4" in DATABASE_URL
    users_ddl = str(CreateTable(User.__table__).compile(dialect=mysql.dialect()))
    products_ddl = str(CreateTable(Product.__table__).compile(dialect=mysql.dialect()))
    orders_ddl = str(CreateTable(Order.__table__).compile(dialect=mysql.dialect()))
    assert "ENUM('user','admin')" in users_ddl
    assert "INTEGER UNSIGNED" in users_ddl
    assert "BIGINT UNSIGNED" in products_ddl
    assert "ENUM('keyboard','headphone','mouse','accessory')" in products_ddl
    assert "ENUM('pending','confirmed','canceled')" in orders_ddl
    assert "ON DELETE CASCADE" in orders_ddl
    assert "ON DELETE RESTRICT" in orders_ddl


def test_rate_limit_counts_only_failures_and_is_bounded():
    register()
    for _ in range(15):
        assert login("ali@test.ir", "User1234").status_code == 200
    for _ in range(10):
        assert login("ali@test.ir", "Wrong123").status_code == 401
    assert login("ali@test.ir", "User1234").status_code == 429
    auth_rate_limiter.reset()
    for index in range(10050):
        auth_rate_limiter.record_failure([f"probe:{index}"])
    assert len(auth_rate_limiter.attempts) <= 10000


def test_strict_numeric_types():
    payload = {
        "title": "هدفون گیمینگ",
        "description": "هدفون با میکروفون جدا شونده و صدای واضح",
        "price": True,
        "category": "headphone",
        "image_url": "https://example.com/headphone.webp",
    }
    assert (
        client.post("/api/products", json=payload, headers=admin_header()).status_code
        == 422
    )
    payload["price"] = "4900"
    assert (
        client.post("/api/products", json=payload, headers=admin_header()).status_code
        == 422
    )
    register()
    for body in (
        {"product_id": True, "quantity": 1},
        {"product_id": 1, "quantity": True},
        {"product_id": 1, "quantity": "2"},
        {"product_id": 1, "quantity": 1.0},
    ):
        assert (
            client.post("/api/orders", json=body, headers=auth_header()).status_code
            == 422
        )


def test_search_normalization_and_blank():
    for term in ("كيبورد", "بیسیم", "بی سیم", "   "):
        response = client.get("/api/products", params={"search": term})
        assert response.status_code == 200
        assert len(response.json()) >= 1
    response = client.get("/api/products", params={"search": "كيبورد"})
    assert response.json()[0]["id"] == 1


def test_huge_ids_return_404():
    huge = "9" * 40
    assert client.get(f"/api/products/{huge}").status_code == 404
    register()
    response = client.post(
        "/api/orders",
        json={"product_id": 10**30, "quantity": 1},
        headers=auth_header(),
    )
    assert response.status_code == 404
    assert (
        client.delete(f"/api/products/{huge}", headers=admin_header()).status_code
        == 404
    )
    response = client.patch(
        f"/api/orders/{huge}/status",
        json={"status": "confirmed"},
        headers=admin_header(),
    )
    assert response.status_code == 404


def test_unit_price_is_historical_and_idempotency():
    register()
    headers = {**auth_header(), "Idempotency-Key": "order-key-1"}
    first = client.post(
        "/api/orders", json={"product_id": 1, "quantity": 2}, headers=headers
    )
    second = client.post(
        "/api/orders", json={"product_id": 1, "quantity": 2}, headers=headers
    )
    assert first.status_code == second.status_code == 201
    assert first.json()["id"] == second.json()["id"]
    conflict = client.post(
        "/api/orders", json={"product_id": 1, "quantity": 1}, headers=headers
    )
    assert conflict.status_code == 409
    db = TestingSession()
    product = db.get(Product, 1)
    product.price = 7777
    db.commit()
    db.close()
    mine = client.get("/api/orders/my", headers=auth_header()).json()
    assert len(mine) == 1
    assert mine[0]["unit_price"] == 6800000
    assert mine[0]["total_price"] == 13600000


def test_order_status_transitions():
    register()
    order = client.post(
        "/api/orders", json={"product_id": 1, "quantity": 1}, headers=auth_header()
    ).json()
    url = f"/api/orders/{order['id']}/status"
    assert (
        client.patch(
            url, json={"status": "confirmed"}, headers=admin_header()
        ).status_code
        == 200
    )
    assert (
        client.patch(
            url, json={"status": "pending"}, headers=admin_header()
        ).status_code
        == 400
    )
    assert (
        client.patch(
            url, json={"status": "canceled"}, headers=admin_header()
        ).status_code
        == 200
    )
    assert (
        client.patch(
            url, json={"status": "confirmed"}, headers=admin_header()
        ).status_code
        == 400
    )


def test_persian_errors_head_and_write_cache():
    response = client.get("/api/unknown")
    assert response.status_code == 404
    assert response.json()["detail"] == "مورد درخواستی یافت نشد"
    response = client.put("/api/products")
    assert response.status_code == 405
    assert response.json()["detail"] == "روش درخواست مجاز نیست"
    assert client.head("/api/products").status_code == 200
    payload = {
        "title": "هدفون گیمینگ",
        "description": "هدفون با میکروفون جدا شونده و صدای واضح",
        "price": 4900000,
        "category": "headphone",
        "image_url": "https://example.com/headphone.webp",
    }
    created = client.post("/api/products", json=payload, headers=admin_header())
    assert created.headers["cache-control"] == "no-store"
    deleted = client.delete(
        f"/api/products/{created.json()['id']}", headers=admin_header()
    )
    assert deleted.headers["cache-control"] == "no-store"


def test_image_url_validation():
    payload = {
        "title": "هدفون گیمینگ",
        "description": "هدفون با میکروفون جدا شونده و صدای واضح",
        "price": 4900000,
        "category": "headphone",
        "image_url": "https://",
    }
    for bad in (
        "https://",
        "https://exa mple.com/a.webp",
        "https://example.com/a\nSet-Cookie: x",
    ):
        payload["image_url"] = bad
        assert (
            client.post(
                "/api/products", json=payload, headers=admin_header()
            ).status_code
            == 422
        )
    payload["image_url"] = "HTTPS://example.com/headphone.webp"
    response = client.post("/api/products", json=payload, headers=admin_header())
    assert response.status_code == 201
    assert response.json()["image_url"].startswith("https://")


def test_config_validation():
    secret = {"JWT_SECRET": "a-real-test-secret-value-0123456789"}
    assert run_import({**secret, "JWT_EXPIRE_MINUTES": "abc"}).returncode != 0
    assert run_import({**secret, "JWT_EXPIRE_MINUTES": "999999999"}).returncode != 0
    assert run_import({**secret, "DB_PORT": "99999"}).returncode != 0
    assert run_import({**secret, "CORS_ORIGINS": "*"}).returncode != 0
    assert (
        run_import({**secret, "CORS_ORIGINS": "http://localhost:3000/"}).returncode == 0
    )
    assert run_import({"JWT_SECRET": "a" * 40}).returncode != 0


def test_name_password_email_validation():
    for name in ("\u200b\u200b", "علی\nرضایی", "علی\u202eرضایی"):
        response = client.post(
            "/api/auth/register",
            json={"name": name, "email": "ali@test.ir", "password": "User1234"},
        )
        assert response.status_code == 422
    response = client.post(
        "/api/auth/register",
        json={"name": "علی رضایی", "email": "ali@test.ir", "password": "      "},
    )
    assert response.status_code == 422
    pw_value = "cafe\u0301pass"
    assert register(password=pw_value).status_code == 201
    assert login("ali@test.ir", "cafépass").status_code == 200
    response = client.post(
        "/api/auth/register",
        json={"name": "سارا محمدی", "email": "sara@مثال.ir", "password": "User1234"},
    )
    assert response.status_code == 201
    assert response.json()["email"].endswith("@xn--mgbh0fb.ir")


def test_huge_db_price_and_invalid_role():
    db = TestingSession()
    product = db.get(Product, 1)
    product.price = 10**18
    db.commit()
    db.close()
    register()
    response = client.post(
        "/api/orders", json={"product_id": 1, "quantity": 99}, headers=auth_header()
    )
    assert response.status_code == 400
    headers = auth_header()
    db = TestingSession()
    user = db.query(User).filter(User.email == "ali@test.ir").one()
    user.role = "superuser"
    db.commit()
    db.close()
    assert client.get("/api/auth/me", headers=headers).status_code == 401


def test_jwt_strict_claim_types():
    import time

    register()
    user_id = login("ali@test.ir", "User1234").json()["user"]["id"]
    now = int(time.time())
    for payload in (
        {"sub": str(user_id), "exp": str(now + 3600)},
        {"sub": str(user_id), "exp": now + 3600.5},
        {"sub": "٢", "exp": now + 3600},
        {"sub": "9" * 40, "exp": now + 3600},
    ):
        token = make_token(payload)
        response = client.get(
            "/api/auth/me", headers={"Authorization": f"Bearer {token}"}
        )
        assert response.status_code == 401
