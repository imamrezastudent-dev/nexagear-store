# 🛍️ SPEC — مینی‌فروشگاه بوتیک تک‌سفارشی (NexaGear)

این فایل **قرارداد رسمی و منبع حقیقت واحد (Single Source of Truth)** بین اعضای تیم است.
تمام کدهای دیتابیس، بک‌اند و فرانت‌اند (چه دستی و چه با کمک AI/Copilot) **باید ۱۰۰٪ مطابق نام جدول‌ها، ستون‌ها، آدرس‌ها و کلیدهای JSON زیر** نوشته شوند.

---

## ۱. پشته فنی و ساختار پوشه‌ها (Tech Stack & Structure)

- **دیتابیس (شیبان — برنچ `db`):** MySQL 8.0 / MariaDB (Charset: `utf8mb4_unicode_ci`)
- **بک‌اند (پارسا — برنچ `backend`):** Python 3.11+ + FastAPI + Pydantic v2 + SQLAlchemy (یا PyMySQL) + JWT Auth + Bcrypt
- **فرانت‌اند (مرتضی — برنچ `frontend`):** Nuxt 3 (Vue 3) + **Sass (Indented Syntax `.sass` — بدون آکولاد و سمی‌کالن، نه `.scss`)** + راست‌به‌چپ (RTL فارسی)

### ساختار ریپازیتوری روی گیت‌هاب:
```text
nexagear-store/
├── SPEC.md
├── database/
│   ├── schema.sql        # ساختار ۳ جدول (کار شیبان)
│   └── seed.sql          # داده‌های تستی اولیه (کار شیبان)
├── backend/              # پروژه FastAPI (کار پارسا)
└── frontend/             # پروژه Nuxt 3 + Sass (کار مرتضی)
```

### قوانین گیت:
- هیچ‌کس مستقیم روی `main` کامیت نمی‌زند.
- هر نفر فقط در پوشه و برنچ خودش کار می‌کند و پس از اتمام، Pull Request (PR) به `main` می‌زند.

---

## ۲. قرارداد دیتابیس — کارِ شیبان (`database/`)

دیتابیس شامل دقیقاً **۳ جدول** است. تمامی قیمت‌ها `BIGINT UNSIGNED` (بر حسب تومان) باشند تا از سرریز جلوگیری شود.

### جدول ۱: `users`
| ستون | نوع | توضیحات / قیدها |
|---|---|---|
| `id` | `INT AUTO_INCREMENT` | `PRIMARY KEY` |
| `name` | `VARCHAR(100)` | `NOT NULL` |
| `email` | `VARCHAR(150)` | `NOT NULL UNIQUE` |
| `password_hash` | `VARCHAR(255)` | `NOT NULL` (هش Bcrypt) |
| `role` | `ENUM('user', 'admin')` | `NOT NULL DEFAULT 'user'` |
| `created_at` | `TIMESTAMP` | `DEFAULT CURRENT_TIMESTAMP` |

### جدول ۲: `products`
| ستون | نوع | توضیحات / قیدها |
|---|---|---|
| `id` | `INT AUTO_INCREMENT` | `PRIMARY KEY` |
| `title` | `VARCHAR(150)` | `NOT NULL` |
| `description` | `TEXT` | `NOT NULL` |
| `price` | `BIGINT UNSIGNED` | `NOT NULL` (تومان) |
| `category` | `VARCHAR(50)` | `NOT NULL` (مقادیر: `keyboard`, `headphone`, `mouse`, `accessory`) |
| `image_url` | `VARCHAR(500)` | `NOT NULL` |
| `created_at` | `TIMESTAMP` | `DEFAULT CURRENT_TIMESTAMP` |

*(پیشنهاد ایندکس: ایندکس روی ستون‌های `category` و `title` برای سرعت جستجو)*

### جدول ۳: `orders`
| ستون | نوع | توضیحات / قیدها |
|---|---|---|
| `id` | `INT AUTO_INCREMENT` | `PRIMARY KEY` |
| `user_id` | `INT` | `NOT NULL`, `FOREIGN KEY REFERENCES users(id) ON DELETE CASCADE` |
| `product_id` | `INT` | `NOT NULL`, `FOREIGN KEY REFERENCES products(id) ON DELETE RESTRICT` |
| `quantity` | `INT UNSIGNED` | `NOT NULL DEFAULT 1` |
| `total_price` | `BIGINT UNSIGNED` | `NOT NULL` (محاسبه‌شده در سرور: `price * quantity`) |
| `status` | `ENUM('pending', 'confirmed', 'canceled')` | `NOT NULL DEFAULT 'pending'` |
| `created_at` | `TIMESTAMP` | `DEFAULT CURRENT_TIMESTAMP` |

### محتوای `database/seed.sql`:
- ۱ کاربر ادمین (`admin@nexagear.ir`) و ۱ کاربر عادی (`user@nexagear.ir`) با پسورد هش‌شده (Bcrypt).
- ۶ محصول نمونه در دسته‌های `keyboard`, `headphone`, `mouse`, `accessory` با لینک تصویر معتبر و قیمت واقعی به تومان.

---

## ۳. قرارداد API — کارِ پارسا (`backend/`)

- **آدرس پایه محلی:** `http://localhost:8000/api`
- **تنظیم CORS (الزامی):** اجازه دسترسی به `http://localhost:3000` با تمام متدها و هدر `Authorization`.
- **احراز هویت:** هدر `Authorization: Bearer <access_token>` (توکن JWT).
- **فرمت استاندارد خطا:** `{"detail": "پیام خطای فارسی واضح"}` با کدهای وضعیت `400`, `401`, `403`, `404`.

### فهرست اندپوینت‌ها:

#### الف) احراز هویت (Auth)
1. **`POST /api/auth/register`** (عمومی)
   - ورودی JSON: `{"name": "علی رضایی", "email": "ali@test.ir", "password": "secret123"}`
   - خروجی (`201`): `{"id": 2, "name": "علی رضایی", "email": "ali@test.ir", "role": "user"}`
   - قانون: چک تکراری نبودن ایمیل (`400`) + هش رمز با `bcrypt` + نقش همیشه به اجبار `'user'` ثبت شود.

2. **`POST /api/auth/login`** (عمومی)
   - ورودی JSON: `{"email": "ali@test.ir", "password": "secret123"}`
   - خروجی (`200`):
     ```json
     {
       "access_token": "eyJhbGciOi...",
       "token_type": "bearer",
       "user": { "id": 2, "name": "علی رضایی", "email": "ali@test.ir", "role": "user" }
     }
     ```

3. **`GET /api/auth/me`** (نیازمند توکن)
   - خروجی (`200`): `{"id": 2, "name": "علی رضایی", "email": "ali@test.ir", "role": "user"}`

#### ب) محصولات (Products)
4. **`GET /api/products`** (عمومی)
   - پارامترهای اختیاری Query: `?search=کیبورد&category=keyboard`
   - خروجی (`200`): آرایه‌ای از محصولات:
     ```json
     [
       {
         "id": 1,
         "title": "کیبورد مکانیکال Keychron K2",
         "description": "کیبورد بی‌سیم با سوییچ قهوه‌ای و نور پس‌زمینه RGB...",
         "price": 6800000,
         "category": "keyboard",
         "image_url": "https://...",
         "created_at": "2026-11-28T10:00:00"
       }
     ]
     ```

5. **`GET /api/products/{id}`** (عمومی)
   - خروجی (`200`): آبجکت تکی محصول (در صورت نبودن: `404`).

6. **`POST /api/products`** (**فقط ادمین — کاربر عادی `403`**)
   - ورودی JSON: `{"title": "...", "description": "...", "price": 4500000, "category": "mouse", "image_url": "https://..."}`
   - خروجی (`201`): آبجکت محصول ساخته‌شده.

7. **`DELETE /api/products/{id}`** (**فقط ادمین — کاربر عادی `403`**)
   - خروجی (`200`): `{"message": "محصول با موفقیت حذف شد"}`
   - نکته: اگر محصول دارای سفارش فعال باشد (`ON DELETE RESTRICT`)، پیام خطای `400` مناسب برگردد.

#### ج) سفارش‌ها (Orders — مدل تک‌سفارشی بدون سبد خرید)
8. **`POST /api/orders`** (نیازمند توکن)
   - ورودی JSON: `{"product_id": 1, "quantity": 2}`
   - قوانین امنیتی و منطقی (الزامی):
     - `quantity` باید عدد صحیح `>= 1` باشد.
     - `user_id` فقط از توکن JWT خوانده شود (نه از ورودی!).
     - قیمت واقعی محصول از جدول `products` خوانده شده و `total_price = product.price * quantity` در سرور محاسبه شود.
   - خروجی (`201`):
     ```json
     {
       "id": 10,
       "product_id": 1,
       "product_title": "کیبورد مکانیکال Keychron K2",
       "quantity": 2,
       "total_price": 13600000,
       "status": "pending",
       "created_at": "2026-11-28T12:30:00"
     }
     ```

9. **`GET /api/orders/my`** (نیازمند توکن)
   - خروجی (`200`): لیست سفارش‌های **فقط همین کاربر لاگین‌شده** (جلوگیری از IDOR) شامل `product_title` و `product_image` (از طریق JOIN با `products`).

10. **`GET /api/orders`** (**فقط ادمین**)
    - خروجی (`200`): لیست تمام سفارش‌های همه کاربران شامل `user_name`, `user_email`, `product_title`.

11. **`PATCH /api/orders/{id}/status`** (**فقط ادمین**)
    - ورودی JSON: `{"status": "confirmed"}` (مقادیر مجاز: `pending`, `confirmed`, `canceled`)
    - خروجی (`200`): آبجکت سفارش به‌روزرسانی‌شده.

---

## ۴. قرارداد فرانت‌اند — کارِ مرتضی (`frontend/` — Nuxt 3 + `.sass`)

- **توسعه موازی:** تا قبل از آماده شدن برنچ `backend`، فرانت با فایل `data/mockData.ts` (دقیقاً با فرمت JSONهای بخش ۳) توسعه داده می‌شود و پس از Merge بک‌اند، فقط آدرس `baseURL` به `http://localhost:8000/api` متصل می‌شود.
- **صفحات پروژه:**
  1. `/` — صفحه اصلی و ویترین فروشگاه (هدر + بنر مینیمال + جستجو و فیلتر دسته + گرید کارت محصولات)
  2. `/products/[id]` — صفحه جزئیات محصول + انتخاب تعداد + دکمه «ثبت سفارش فوری»
  3. `/auth` — فرم ورود و ثبت‌نام (ذخیره توکن JWT و اطلاعات کاربر)
  4. `/account` — صفحه محافظت‌شده (Auth Guard):
     - اگر `role === 'user'`: جدول «سفارش‌های من» با بج وضعیت رنگی
     - اگر `role === 'admin'`: دو تب (۱. افزودن/حذف محصول، ۲. لیست سفارش‌ها + تغییر وضعیت به تأیید/لغو)

---

## ۵. زمان‌بندی تحویل تیمی (۱۰ روزه)

- **روز ۱ تا ۳ (شیبان):** تحویل `database/schema.sql` و `database/seed.sql` روی برنچ `db` ← PR به `main`.
- **روز ۴ تا ۶ (پارسا):** پیاده‌سازی ۱۱ اندپوینت در FastAPI، تست کامل در Swagger (`/docs`) ← PR به `main`.
- **روز ۱ تا ۷ (مرتضی):** طراحی و پیاده‌سازی کامل صفحات در Nuxt 3 + `.sass` با `mockData`.
- **روز ۸ تا ۱۰ (کل تیم):** `git pull origin main`، اتصال فرانت به بک‌اند واقعی، تست امنیتی (RBAC/IDOR) و تحویل نسخه `v1.0`.

---

## ۶. نقشهٔ شماتیک ارتباط سیستم

```mermaid
flowchart LR
    subgraph FE["فرانت‌اند — Nuxt 3 + Sass (مرتضی)"]
        P1["صفحه ۱: ویترین فروشگاه (/)<br/>جستجو + فیلتر دسته + کارت‌ها"]
        P2["صفحه ۲: جزئیات محصول (/products/id)<br/>انتخاب تعداد + دکمه ثبت سفارش"]
        P3["صفحه ۳: ورود و ثبت‌نام (/auth)"]
        P4["صفحه ۴: پنل کاربر / ادمین (/account)<br/>سفارش‌های من | مدیریت محصولات و سفارش‌ها"]
    end

    subgraph BE["بک‌اند — FastAPI Python (پارسا)"]
        A1["GET /api/products<br/>GET /api/products/{id}"]
        A2["POST /api/auth/register<br/>POST /api/auth/login<br/>GET /api/auth/me"]
        A3["POST /api/orders<br/>GET /api/orders/my"]
        A4["POST/DELETE /api/products<br/>GET /api/orders<br/>PATCH /api/orders/{id}/status"]
    end

    subgraph DB["دیتابیس — MySQL (شیبان)"]
        T1[("جدول products")]
        T2[("جدول users")]
        T3[("جدول orders")]
    end

    P1 -->|"لیست و فیلتر"| A1
    P2 -->|"اطلاعات تکی"| A1
    P3 -->|"دریافت JWT"| A2
    P2 -->|"ثبت سفارش (JWT)"| A3
    P4 -->|"سفارش‌های کاربر (JWT)"| A3
    P4 -->|"عملیات ادمین (Admin JWT)"| A4

    A1 <--> T1
    A2 <--> T2
    A3 <-->|"خواندن قیمت واقعی"| T1
    A3 <-->|"ثبت و خواندن سفارش"| T3
    A4 <--> T1
    A4 <--> T3
```
