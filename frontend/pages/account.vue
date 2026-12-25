<script setup lang="ts">
// Separate customer order access from administrator catalog and order-management tools.
import type { Order, OrderStatus, Product, ProductCategory, ProductInput, User } from '~/types/store'
import { categoryLabels, productCategories } from '~/data/mockData'

useSeoMeta({ title: 'حساب کاربری — NexaGear', description: 'مدیریت سفارش‌ها و محصولات NexaGear' })

const api = useStoreApi()
const router = useRouter()
const user = useState<User | null>('current-user', () => null)
const orders = ref<Order[]>([])
const products = ref<Product[]>([])
const loading = ref(true)
const productsLoading = ref(false)
const errorMessage = ref('')
const productMessage = ref('')
const activeTab = ref<'orders' | 'products'>('orders')
const selectedStatus = ref<OrderStatus | 'all'>('all')
const pendingOrderId = ref<number | null>(null)
const savingProduct = ref(false)
const productForm = reactive<ProductInput>({
  title: '',
  description: '',
  price: 0,
  category: 'keyboard',
  image_url: '',
})

const statusLabels: Record<OrderStatus, string> = {
  pending: 'در انتظار تأیید',
  confirmed: 'تأییدشده',
  canceled: 'لغوشده',
}

// Filter the already-authorized order list locally; the endpoint still returns all permitted orders.
const visibleOrders = computed(() => selectedStatus.value === 'all'
  ? orders.value
  : orders.value.filter((order) => order.status === selectedStatus.value))

// Use the Persian locale for prices while keeping the numeric API value unchanged.
function formatPrice(price: number): string {
  return new Intl.NumberFormat('fa-IR').format(price)
}

async function loadOrders(): Promise<void> {
  loading.value = true
  errorMessage.value = ''
  try {
    // The API method is selected by the signed-in user's role; the server remains authoritative.
    orders.value = user.value?.role === 'admin' ? await api.allOrders() : await api.myOrders()
  } catch (error) {
    errorMessage.value = error instanceof Error ? error.message : 'دریافت سفارش‌ها ناموفق بود.'
  } finally {
    loading.value = false
  }
}

// Load the complete catalog for the administrator's product-management panel.
async function loadProducts(): Promise<void> {
  productsLoading.value = true
  errorMessage.value = ''
  try {
    products.value = await api.listProducts()
  } catch (error) {
    errorMessage.value = error instanceof Error ? error.message : 'دریافت محصولات ناموفق بود.'
  } finally {
    productsLoading.value = false
  }
}

// Persist a status transition and reload the visible order data after success.
async function changeStatus(order: Order, status: OrderStatus): Promise<void> {
  pendingOrderId.value = order.id
  errorMessage.value = ''
  try {
    await api.setOrderStatus(order.id, status)
    await loadOrders()
  } catch (error) {
    errorMessage.value = error instanceof Error ? error.message : 'تغییر وضعیت سفارش ناموفق بود.'
  } finally {
    pendingOrderId.value = null
  }
}

// Validate client input for usability; the backend must enforce the same constraints.
function validateProduct(): string {
  if (productForm.title.trim().length < 2 || productForm.title.trim().length > 150) {
    return 'عنوان محصول باید بین ۲ تا ۱۵۰ نویسه باشد.'
  }
  if (!productForm.description.trim()) return 'توضیحات محصول را وارد کنید.'
  if (!Number.isSafeInteger(productForm.price) || productForm.price < 1) {
    return 'قیمت باید عدد صحیح مثبت و به تومان باشد.'
  }
  if (!/^https?:\/\/\S+$/i.test(productForm.image_url) || productForm.image_url.length > 500) {
    return 'نشانی تصویر باید URL معتبر با حداکثر ۵۰۰ نویسه باشد.'
  }
  return ''
}

async function addProduct(): Promise<void> {
  productMessage.value = validateProduct()
  if (productMessage.value) return
  savingProduct.value = true
  try {
    await api.createProduct({
      ...productForm,
      title: productForm.title.trim(),
      description: productForm.description.trim(),
    })
    productMessage.value = 'محصول با موفقیت اضافه شد.'
    productForm.title = ''
    productForm.description = ''
    productForm.price = 0
    productForm.image_url = ''
    await loadProducts()
  } catch (error) {
    productMessage.value = error instanceof Error ? error.message : 'افزودن محصول ناموفق بود.'
  } finally {
    savingProduct.value = false
  }
}

// Confirm destructive actions before asking the API to remove a catalog entry.
async function removeProduct(product: Product): Promise<void> {
  if (!window.confirm(`محصول «${product.title}» حذف شود؟`)) return
  productMessage.value = ''
  try {
    await api.deleteProduct(product.id)
    productMessage.value = 'محصول با موفقیت حذف شد.'
    await loadProducts()
  } catch (error) {
    productMessage.value = error instanceof Error ? error.message : 'حذف محصول ناموفق بود.'
  }
}

// Clear both the API session and shared user state before returning to authentication.
async function signOut(): Promise<void> {
  api.clearSession()
  user.value = null
  await router.push('/auth')
}

onMounted(async () => {
  try {
    // Resolve the session before choosing endpoints or showing role-specific controls.
    user.value = await api.currentUser()
    if (!user.value) {
      await router.replace('/auth?redirect=%2Faccount')
      return
    }
    await loadOrders()
    if (user.value.role === 'admin') await loadProducts()
  } catch (error) {
    errorMessage.value = error instanceof Error ? error.message : 'بررسی نشست کاربری ناموفق بود.'
    loading.value = false
  }
})
</script>

<template>
  <section class="account-page">
    <!-- Show account identity and the role-specific page context above all panels. -->
    <div class="admin-top">
      <div>
        <span class="eyebrow"><span class="eyebrow-dot"></span> فضای شخصی / {{ user?.role === 'admin' ? 'مدیریت' : 'حساب' }}</span>
        <h1>سلام، {{ user?.name || 'دوست NexaGear' }}</h1>
        <p>{{ user?.role === 'admin' ? 'مدیریت کاتالوگ و سفارش‌های مشتریان.' : 'سفارش‌های خود را بررسی و پیگیری کنید.' }}</p>
      </div>
      <div v-if="user" class="admin-user">
        <span class="avatar">{{ user.name.slice(0, 1) }}</span>
        <span><strong>{{ user.name }}</strong><small>{{ user.email }} · {{ user.role }}</small></span>
        <button class="text-link" @click="signOut">خروج</button>
      </div>
    </div>

    <p v-if="errorMessage" class="form-error" role="alert">{{ errorMessage }}</p>

    <template v-if="user?.role === 'admin'">
      <!-- Admin tabs switch between product maintenance and order operations. -->
      <div class="account-tabs" role="tablist" aria-label="بخش مدیریت">
        <button :class="{ active: activeTab === 'orders' }" @click="activeTab = 'orders'">سفارش‌ها</button>
        <button :class="{ active: activeTab === 'products' }" @click="activeTab = 'products'">کاتالوگ محصولات</button>
      </div>

      <div v-if="activeTab === 'products'" class="admin-grid">
        <!-- Product writes are submitted through the shared API composable. -->
        <aside class="panel add-product">
          <div class="card-heading"><h2>افزودن محصول</h2><span class="tag">ادمین</span></div>
          <form class="product-form" @submit.prevent="addProduct">
            <div class="form-field"><label for="title">عنوان محصول</label><input id="title" v-model="productForm.title" maxlength="150" required /></div>
            <div class="form-field"><label for="price">قیمت (تومان)</label><input id="price" v-model.number="productForm.price" type="number" min="1" step="1" required /></div>
            <div class="form-field">
              <label for="category">دسته‌بندی</label>
              <select id="category" v-model="productForm.category">
                <option v-for="item in productCategories" :key="item" :value="item">{{ item }} · {{ categoryLabels[item] }}</option>
              </select>
            </div>
            <div class="form-field"><label for="image-url">آدرس تصویر</label><input id="image-url" v-model="productForm.image_url" type="url" maxlength="500" required /></div>
            <div class="form-field full-field"><label for="description">توضیحات</label><textarea id="description" v-model="productForm.description" required rows="4"></textarea></div>
            <p v-if="productMessage" class="form-help" role="status">{{ productMessage }}</p>
            <button class="button-primary" type="submit" :disabled="savingProduct">
              {{ savingProduct ? 'در حال ذخیره…' : 'افزودن به کاتالوگ' }}
            </button>
          </form>
          <div class="admin-footer-note"><span class="method post">POST</span> <code>/api/products</code> · فقط ادمین</div>
        </aside>

        <!-- The product table and feedback states mirror the catalog's current API result. -->
        <section class="panel data-panel" aria-labelledby="products-heading">
          <div class="card-heading"><div><h2 id="products-heading">کاتالوگ محصولات</h2><p>{{ products.length }} محصول در فهرست</p></div></div>
          <FeedbackState v-if="productsLoading" kind="loading" title="در حال دریافت محصولات" />
          <FeedbackState v-else-if="!products.length" kind="empty" title="محصولی وجود ندارد" message="محصول تازه‌ای به کاتالوگ اضافه کنید." />
          <div v-else class="table-wrap">
            <table class="products-table">
              <thead><tr><th>شناسه / عنوان</th><th>دسته</th><th>قیمت (تومان)</th><th>عملیات</th></tr></thead>
              <tbody>
                <tr v-for="product in products" :key="product.id">
                  <td><strong>{{ product.id }} · {{ product.title }}</strong></td>
                  <td>{{ categoryLabels[product.category] }}</td>
                  <td>{{ formatPrice(product.price) }}</td>
                  <td><button class="action delete" @click="removeProduct(product)">حذف</button></td>
                </tr>
              </tbody>
            </table>
          </div>
          <p class="admin-footer-note">حذف محصول سفارش‌دار به دلیل قید ON DELETE RESTRICT رد می‌شود.</p>
        </section>
      </div>

      <!-- Admin order controls operate only on the list returned by the admin endpoint. -->
      <section v-else class="panel data-panel" aria-labelledby="orders-heading">
        <div class="card-heading order-heading">
          <div><h2 id="orders-heading">سفارش‌های ثبت‌شده</h2><p>مبلغ نهایی به تومان · وضعیت توسط ادمین قابل‌تغییر است</p></div>
          <label class="status-filter">فیلتر وضعیت
            <select v-model="selectedStatus">
              <option value="all">همه</option>
              <option value="pending">در انتظار</option>
              <option value="confirmed">تأییدشده</option>
              <option value="canceled">لغوشده</option>
            </select>
          </label>
        </div>
        <FeedbackState v-if="loading" kind="loading" title="در حال دریافت سفارش‌ها" />
        <FeedbackState v-else-if="!visibleOrders.length" kind="empty" title="سفارشی برای نمایش نیست" message="سفارش‌ها یا فیلتر وضعیت را بررسی کنید." />
        <div v-else class="table-wrap">
          <table>
            <thead>
              <tr><th>سفارش</th><th>کاربر</th><th>محصول</th><th>تعداد</th><th>مبلغ کل</th><th>وضعیت</th><th>زمان ثبت</th><th>عملیات</th></tr>
            </thead>
            <tbody>
              <tr v-for="order in visibleOrders" :key="order.id">
                <td>#{{ order.id }}</td>
                <td class="user-cell"><strong>{{ order.user_name || 'کاربر' }}</strong><small>{{ order.user_email || '—' }}</small></td>
                <td>{{ order.product_title }}</td><td>{{ order.quantity }}</td>
                <td>{{ formatPrice(order.total_price) }}</td>
                <td><span class="status" :class="order.status">{{ statusLabels[order.status] }}</span></td>
                <td><bdi dir="ltr">{{ new Date(order.created_at).toLocaleString('fa-IR') }}</bdi></td>
                <td>
                  <div class="row-actions">
                    <button class="action confirm" :disabled="pendingOrderId === order.id" @click="changeStatus(order, 'confirmed')">تأیید</button>
                    <button class="action cancel" :disabled="pendingOrderId === order.id" @click="changeStatus(order, 'canceled')">لغو</button>
                  </div>
                </td>
              </tr>
            </tbody>
          </table>
        </div>
      </section>
    </template>

    <section v-else-if="user" class="panel data-panel user-orders" aria-labelledby="my-orders-heading">
      <!-- Customer views contain only the current account's orders returned by the API. -->
      <div class="card-heading"><div><h2 id="my-orders-heading">سفارش‌های من</h2><p>فقط سفارش‌های همین حساب نمایش داده می‌شوند.</p></div></div>
      <FeedbackState v-if="loading" kind="loading" title="در حال دریافت سفارش‌ها" />
      <FeedbackState v-else-if="!orders.length" kind="empty" title="هنوز سفارشی ثبت نکرده‌اید" message="از ویترین محصولی انتخاب کنید تا اولین سفارش خود را ثبت کنید.">
        <NuxtLink class="button-primary" to="/">رفتن به ویترین</NuxtLink>
      </FeedbackState>
      <div v-else class="table-wrap">
        <table>
          <thead><tr><th>شناسهٔ پیگیری</th><th>محصول</th><th>تعداد</th><th>مبلغ کل</th><th>وضعیت</th><th></th></tr></thead>
          <tbody>
            <tr v-for="order in orders" :key="order.id">
              <td>#{{ order.id }}</td><td>{{ order.product_title }}</td><td>{{ order.quantity }}</td>
              <td>{{ formatPrice(order.total_price) }}</td>
              <td><span class="status" :class="order.status">{{ statusLabels[order.status] }}</span></td>
              <td><NuxtLink :to="`/tracking?order=${order.id}`">پیگیری ←</NuxtLink></td>
            </tr>
          </tbody>
        </table>
      </div>
    </section>
  </section>
</template>
