## ۱. ساختار دقیق پروژه، محیط اجرا و قوانین گیت

### ساختار پوشه‌های ریپازیتوری (`nexagear-store`):
```text
nexagear-store/
├── .gitignore
├── SPEC.md
├── database/                      # فقط برنچ db (شیبان)
│   ├── schema.sql
│   └── seed.sql
├── backend/                       # فقط برنچ backend (پارسا)
│   ├── .env.example
│   ├── requirements.txt
│   └── app/
│       ├── main.py                # نقطه ورود الزامی: uvicorn app.main:app --port 8000 --reload
│       ├── config.py
│       ├── database.py
│       ├── models.py
│       ├── schemas.py
│       ├── auth.py
│       └── routes/
│           ├── auth.py
│           ├── products.py
│           └── orders.py
└── frontend/                      # فقط برنچ frontend (مرتضی)
    ├── .env.example
    ├── nuxt.config.ts
    ├── assets/styles/             # فقط سینتکس .sass خالص (بدون آکولاد و سمی‌کالن)
    ├── data/mockData.ts
    └── pages/
        ├── index.vue
        ├── auth.vue
        ├── account.vue
        └── products/[id].vue
```

### قانون `.gitignore` (الزامی — هیچ‌کس این فایل‌ها را کامیت نمی‌کند):
- فایل‌های `.env` (فقط `.env.example` کامیت می‌شود)
- پایتون: `.venv/`، `__pycache__/`، `*.pyc`
- فرانت: `node_modules/`، `.nuxt/`، `.output/`
- سیستم: `.DS_Store`، `Thumbs.db`

### استاندارد پیام کامیت:
- شیبان: `db: توضیح کوتاه`
- پارسا: `backend: توضیح کوتاه`
- مرتضی: `frontend: توضیح کوتاه`

---

## ۲. قرارداد فوق‌دقیق دیتابیس — کارِ شیبان (`database/`)

### تنظیمات سراسری (الزامی در ابتدای `schema.sql`):
- **نام دیتابیس:** `nexagear_db`
- **موتور:** `ENGINE=InnoDB`
- **انکودینگ:** `DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci`
- فایل `schema.sql` باید با `CREATE DATABASE IF NOT EXISTS nexagear_db ...; USE nexagear_db;` شروع شود و بدون هیچ خطایی روی یک MySQL خام اجرا شود.

### جدول ۱: `users`
| ستون | نوع دقیق MySQL | قیدها و قوانین |
|---|---|---|
| `id` | `INT UNSIGNED AUTO_INCREMENT` | `PRIMARY KEY` |
| `name` | `VARCHAR(100)` | `NOT NULL` |
| `email` | `VARCHAR(150)` | `NOT NULL`, `UNIQUE KEY uq_users_email (email)` |
| `password_hash` | `VARCHAR(255)` | `NOT NULL` (فقط هش Bcrypt) |
| `role` | `ENUM('user', 'admin')` | `NOT NULL DEFAULT 'user'` |
| `created_at` | `TIMESTAMP` | `NOT NULL DEFAULT CURRENT_TIMESTAMP` |

### جدول ۲: `products`
| ستون | نوع دقیق MySQL | قیدها و قوانین |
|---|---|---|
| `id` | `INT UNSIGNED AUTO_INCREMENT` | `PRIMARY KEY` |
| `title` | `VARCHAR(150)` | `NOT NULL` |
| `description` | `TEXT` | `NOT NULL` |
| `price` | `BIGINT UNSIGNED` | `NOT NULL`, `CHECK (price > 0)` (بر حسب تومان) |
| `category` | `ENUM('keyboard', 'headphone', 'mouse', 'accessory')` | `NOT NULL` (مقادیر فقط انگلیسی و ثابت!) |
| `image_url` | `VARCHAR(500)` | `NOT NULL` |
| `created_at` | `TIMESTAMP` | `NOT NULL DEFAULT CURRENT_TIMESTAMP` |

- **ایندکس‌های الزامی:** `INDEX idx_products_category (category)` و `INDEX idx_products_title (title)`

### جدول ۳: `orders`
| ستون | نوع دقیق MySQL | قیدها و قوانین |
|---|---|---|
| `id` | `INT UNSIGNED AUTO_INCREMENT` | `PRIMARY KEY` |
| `user_id` | `INT UNSIGNED` | `NOT NULL`, `CONSTRAINT fk_orders_user FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE` |
| `product_id` | `INT UNSIGNED` | `NOT NULL`, `CONSTRAINT fk_orders_product FOREIGN KEY (product_id) REFERENCES products(id) ON DELETE RESTRICT` |
| `quantity` | `INT UNSIGNED` | `NOT NULL DEFAULT 1`, `CHECK (quantity >= 1)` |
| `total_price` | `BIGINT UNSIGNED` | `NOT NULL`, `CHECK (total_price > 0)` |
| `status` | `ENUM('pending', 'confirmed', 'canceled')` | `NOT NULL DEFAULT 'pending'` |
| `created_at` | `TIMESTAMP` | `NOT NULL DEFAULT CURRENT_TIMESTAMP` |

- **ایندکس‌های الزامی:** `INDEX idx_orders_user_id (user_id)` و `INDEX idx_orders_status (status)`

### قرارداد دقیق `database/seed.sql`:
1. **کاربر ادمین (ID=1):** ایمیل `admin@nexagear.ir` | رمز خام `Admin1234` (هش Bcrypt واقعی در فایل ذخیره شود) | نقش `admin`
2. **کاربر عادی (ID=2):** ایمیل `user@nexagear.ir` | رمز خام `User1234` (هش Bcrypt واقعی در فایل ذخیره شود) | نقش `user`
3. **۶ محصول نمونه:** حداقل ۱ محصول در هر دسته (`keyboard`, `headphone`, `mouse`, `accessory`) با قیمت‌های واقعی به تومان (مثلاً `6800000`) و لینک عکس معتبر `https://...`.

---

## ۳. قرارداد فوق‌دقیق بک‌اند و API — کارِ پارسا (`backend/`)

### متغیرهای محیطی الزامی (`backend/.env.example`):
```env
DB_HOST=127.0.0.1
DB_PORT=3306
DB_USER=root
DB_PASSWORD=
DB_NAME=nexagear_db
JWT_SECRET=change_this_to_a_long_random_secret_key
JWT_ALGORITHM=HS256
JWT_EXPIRE_MINUTES=1440
CORS_ORIGINS=http://localhost:3000
```

### قوانین سراسری بک‌اند:
- **دستور اجرای استاندارد:** `uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload`
- **تنظیم CORS:** خوانده‌شده از `CORS_ORIGINS` با اجازه به تمام متدها (`GET, POST, PATCH, DELETE, OPTIONS`) و هدرها (`Authorization, Content-Type`).
- **ساختار توکن JWT:** الگوریتم `HS256`، اعتبار ۲۴ ساعت (`1440` دقیقه)، Payload شامل: `{"sub": "<user_id_as_string>", "role": "user|admin", "exp": <timestamp>}`.
- **فرمت تاریخ‌ها:** استاندارد ISO-8601 (مثلاً `"2026-11-29T18:30:00"`).
- **مقادیر `category` و `status`:** در دیتابیس و API **فقط انگلیسی** هستند (`keyboard`, `pending`, ...). ترجمه فارسی آن‌ها **فقط وظیفه فرانت‌اند** است.
- **قانون لیست خالی:** اگر جستجو یا لیست سفارش‌ها خالی بود، همیشه کد `200 OK` و آرایه خالی `[]` برگردد (هرگز `404` ندهد!).
- **قانون کدهای خطا (الزامی):**
  - `400 Bad Request`: خطای منطقی (مثل ایمیل تکراری، نامعتبر بودن دسته یا وضعیت)
  - `401 Unauthorized`: نبود توکن، منقضی شدن توکن، یا ایمیل/رمز اشتباه
  - `403 Forbidden`: کاربر عادی بخواهد کار ادمین انجام دهد
  - `404 Not Found`: محصول یا سفارش با آن ID وجود ندارد
  - `409 Conflict`: تلاش برای حذف محصولی که در جدول `orders` سفارش ثبت‌شده دارد
  - `422 Unprocessable Entity`: خطای خودکار Pydantic در نوع/طول فیلدهای ورودی
  - **فرمت همه خطاها:** `{"detail": "پیام خطای واضح فارسی"}`

### قوانین دقیق اعتبارسنجی ورودی‌ها (Pydantic Validation):
- `name`: رشته، `strip` شده، طول `2` تا `100` کاراکتر
- `email`: فرمت معتبر ایمیل، تبدیل به حروف کوچک (`lowercase`)
- `password`: حداقل `6` کاراکتر، حداکثر `72` کاراکتر
- `title`: طول `3` تا `150` کاراکتر
- `description`: حداقل `10` کاراکتر
- `price`: عدد صحیح `> 0`
- `category`: فقط یکی از `keyboard | headphone | mouse | accessory`
- `image_url`: شروع با `http://` یا `https://`، حداکثر `500` کاراکتر
- `quantity`: عدد صحیح بین `1` تا `99`
- `status`: فقط یکی از `pending | confirmed | canceled`

---

### جزئیات دقیق تمام ۱۱ اندپوینت (پایه: `http://localhost:8000/api`)

#### ۱. `POST /api/auth/register` (عمومی)
- **ورودی:** `{"name": "علی رضایی", "email": "ali@test.ir", "password": "User1234"}`
- **موفق (`201`):** `{"id": 3, "name": "علی رضایی", "email": "ali@test.ir", "role": "user", "created_at": "2026-11-29T18:00:00"}`
- **خطا:** ایمیل تکراری ← `400` با `{"detail": "این ایمیل قبلاً ثبت شده است"}`
- **قانون امنیتی:** نقش همیشه به اجبار `'user'` ثبت شود حتی اگر کاربر در ورودی `role: "admin"` بفرستد.

#### ۲. `POST /api/auth/login` (عمومی)
- **ورودی:** `{"email": "ali@test.ir", "password": "User1234"}`
- **موفق (`200`):**
  ```json
  {
    "access_token": "eyJhbGciOi...",
    "token_type": "bearer",
    "user": { "id": 3, "name": "علی رضایی", "email": "ali@test.ir", "role": "user" }
  }
  ```
- **خطا:** ایمیل یا رمز اشتباه ← `401` با `{"detail": "ایمیل یا رمز عبور اشتباه است"}`

#### ۳. `GET /api/auth/me` (نیازمند توکن JWT)
- **موفق (`200`):** `{"id": 3, "name": "علی رضایی", "email": "ali@test.ir", "role": "user", "created_at": "2026-11-29T18:00:00"}`
- **خطا:** توکن نامعتبر/ندارد ← `401`

#### ۴. `GET /api/products` (عمومی)
- **پارامترهای اختیاری Query:**
  - `search`: جستجوی غیرحساس به حروف در `title` و `description` (با `LIKE %search%`)
  - `category`: فیلتر دقیق روی `category` (اگر مقدار خارج از ۴ دسته بود ← `400`)
- **مرتب‌سازی الزامی:** `ORDER BY created_at DESC, id DESC` (جدیدترین اول)
- **موفق (`200`):** آرایه‌ای از آبجکت محصول (یا `[]` اگر خالی بود):
  ```json
  [
    {
      "id": 1,
      "title": "کیبورد مکانیکال Keychron K2",
      "description": "کیبورد بی‌سیم با سوییچ قهوه‌ای و نور پس‌زمینه RGB",
      "price": 6800000,
      "category": "keyboard",
      "image_url": "https://example.com/k2.webp",
      "created_at": "2026-11-29T10:00:00"
    }
  ]
  ```

#### ۵. `GET /api/products/{id}` (عمومی)
- **موفق (`200`):** یک آبجکت محصول با دقیقاً ۷ کلید بالا.
- **خطا:** موجود نبودن ← `404` با `{"detail": "محصول مورد نظر یافت نشد"}`

#### ۶. `POST /api/products` (فقط `admin`)
- **ورودی:** `{"title": "...", "description": "...", "price": 4900000, "category": "mouse", "image_url": "https://..."}`
- **موفق (`201`):** آبجکت محصول ساخته‌شده (با ۷ کلید استاندارد).
- **خطا:** نبود توکن `401` | کاربر عادی `403` با `{"detail": "دسترسی فقط برای مدیر مجاز است"}`.

#### ۷. `DELETE /api/products/{id}` (فقط `admin`)
- **موفق (`200`):** `{"message": "محصول با موفقیت حذف شد"}`
- **خطا:** نبود محصول `404` | کاربر عادی `403` | اگر سفارش ثبت‌شده برای این محصول وجود دارد ← `409` با `{"detail": "این محصول دارای سفارش ثبت‌شده است و قابل حذف نیست"}`.

#### ۸. `POST /api/orders` (نیازمند توکن JWT)
- **ورودی:** `{"product_id": 1, "quantity": 2}`
- **منطق الزامی سمت سرور:**
  1. `user_id` فقط از توکن JWT خوانده شود.
  2. محصول از جدول `products` خوانده شود (نبود ← `404`).
  3. `total_price = product.price * quantity` در سرور محاسبه شود.
  4. وضعیت اولیه همیشه `'pending'` ثبت شود.
- **موفق (`201`):**
  ```json
  {
    "id": 10,
    "product_id": 1,
    "product_title": "کیبورد مکانیکال Keychron K2",
    "product_image": "https://example.com/k2.webp",
    "unit_price": 6800000,
    "quantity": 2,
    "total_price": 13600000,
    "status": "pending",
    "created_at": "2026-11-29T12:30:00"
  }
  ```

#### ۹. `GET /api/orders/my` (نیازمند توکن JWT)
- **قانون امنیتی (ضد IDOR):** کوئری حتماً دارای `WHERE orders.user_id = :current_user_id` باشد.
- **مرتب‌سازی:** `ORDER BY orders.created_at DESC, orders.id DESC`
- **موفق (`200`):** آرایه‌ای از سفارش‌ها با دقیقاً همان ۹ کلید اندپوینت ۸ (یا `[]`).

#### ۱۰. `GET /api/orders` (فقط `admin`)
- **مرتب‌سازی:** `ORDER BY orders.created_at DESC, orders.id DESC`
- **موفق (`200`):** آرایه‌ای از تمام سفارش‌های همه کاربران شامل کلیدهای اندپوینت ۸ به اضافه `user_id`، `user_name` و `user_email`:
  ```json
  [
    {
      "id": 10,
      "user_id": 2,
      "user_name": "کاربر تستی",
      "user_email": "user@nexagear.ir",
      "product_id": 1,
      "product_title": "کیبورد مکانیکال Keychron K2",
      "product_image": "https://example.com/k2.webp",
      "unit_price": 6800000,
      "quantity": 2,
      "total_price": 13600000,
      "status": "pending",
      "created_at": "2026-11-29T12:30:00"
    }
  ]
  ```
- **خطا:** کاربر عادی ← `403`.

#### ۱۱. `PATCH /api/orders/{id}/status` (فقط `admin`)
- **ورودی:** `{"status": "confirmed"}` (فقط `pending`, `confirmed`, `canceled`)
- **موفق (`200`):** آبجکت کامل سفارش به‌روزرسانی‌شده (دقیقاً با ساختار اندپوینت ۱۰).
- **خطا:** سفارش موجود نیست ← `404` | وضعیت غیرمجاز ← `400`/`422` | کاربر عادی ← `403`.

---

## ۴. قرارداد دقیق فرانت‌اند — کارِ مرتضی (`frontend/`)

### متغیرهای محیطی (`frontend/.env.example`):
```env
NUXT_PUBLIC_API_BASE=http://localhost:8000/api
NUXT_PUBLIC_USE_MOCK=true
```
*(در فاز توسعه موازی `USE_MOCK=true` و در روز اتصال `USE_MOCK=false` تنظیم می‌شود).*

### نگاشت برچسب‌های فارسی (فقط در فرانت):
- دسته‌بندی‌ها: `keyboard` ← `کیبورد` | `headphone` ← `هدفون` | `mouse` ← `ماوس` | `accessory` ← `اکسسوری`
- وضعیت سفارش: `pending` ← `در انتظار تأیید` (زرد) | `confirmed` ← `تأییدشده` (سبز) | `canceled` ← `لغوشده` (قرمز)

### قوانین مدیریت نشست و خطا در فرانت:
- کلید ذخیره توکن در مرورگر: `nexagear_token`
- اگر هر درخواست API کد `401` برگرداند، توکن پاک شده و کاربر به `/auth` هدایت می‌شود.
- نمایش قیمت‌ها همیشه با جداکننده سه‌رقمی فارسی + کلمه «تومان» (مثلاً `۶,۸۰۰,۰۰۰ تومان`).
- تمامی فرم‌ها و لیست‌ها باید دارای ۳ وضعیت واضح باشند: `Loading`، `Empty` و `Error` (نمایش پیام `detail` برگشتی از بک‌اند).

---

## ۵. زمان‌بندی و ایستگاه‌های تحویل (۱۰ روزه)

- **ایستگاه ۱ (تا شنبه شب — ۷۲ ساعت بعد از چهارشنبه):**
  - شیبان (`db`): تحویل `schema.sql` و `seed.sql` تست‌شده روی MySQL ← PR به `main`.
  - پارسا (`backend`): ساختار پوشه `backend/` + `.env.example` + `requirements.txt` + ۳ اندپوینت Auth (`/register`, `/login`, `/me`) + CORS روی برنچ `backend`.
  - مرتضی (`frontend`): ساختار Nuxt 3 + `.sass` خالص + `mockData.ts` + صفحه اصلی فروشگاه (`/`) روی برنچ `frontend`.
- **ایستگاه ۲ (تا سه‌شنبه شب):**
  - پارسا: تکمیل هر ۱۱ اندپوینت وصل به دیتابیس شیبان + تست کامل در `/docs` ← PR به `main`.
  - مرتضی: تکمیل صفحات `/products/[id]`، `/auth` و `/account` با `mockData`.
- **ایستگاه ۳ (چهارشنبه تا جمعه — روز اتصال و QA):**
  - `git pull origin main`، تغییر `NUXT_PUBLIC_USE_MOCK=false`، تست امنیتی (RBAC/IDOR/قیمت سرور/حذف `409`) و تحویل نسخه `v1.0`.

---

## ۶. نقشهٔ شماتیک جریان سیستم

```mermaid
flowchart LR
    subgraph FE["فرانت‌اند — Nuxt 3 + Sass (مرتضی)"]
        P1["ویترین فروشگاه (/)"]
        P2["جزئیات و سفارش (/products/id)"]
        P3["ورود و ثبت‌نام (/auth)"]
        P4["پنل کاربر / ادمین (/account)"]
    end

    subgraph BE["بک‌اند — FastAPI (پارسا)"]
        A1["GET /products & /products/{id}"]
        A2["POST /auth/register & /login & GET /me"]
        A3["POST /orders & GET /orders/my"]
        A4["Admin: POST/DELETE /products, GET /orders, PATCH /status"]
    end

    subgraph DB["دیتابیس — MySQL nexagear_db (شیبان)"]
        T1[("products")]
        T2[("users")]
        T3[("orders")]
    end

    P1 --> A1
    P2 --> A1
    P3 --> A2
    P2 --> A3
    P4 --> A3
    P4 --> A4

    A1 <--> T1
    A2 <--> T2
    A3 <--> T1
    A3 <--> T3
    A4 <--> T1
    A4 <--> T3
```
