<script setup lang="ts">
// Read the product ID from the dynamic route and submit orders for that product only.
import type { Product, User } from '~/types/store'
import { categoryLabels } from '~/data/mockData'

const route = useRoute()
const api = useStoreApi()
const user = useState<User | null>('current-user', () => null)
const productId = computed(() => Number(route.params.id))

// Fetch during SSR so prerendered product routes include their content and product-specific metadata.
const { data: initialProduct, error: initialProductError } = await useAsyncData(
  `product-${productId.value}`,
  () => {
    if (!Number.isSafeInteger(productId.value) || productId.value < 1) {
      throw new Error('شناسهٔ محصول معتبر نیست.')
    }
    return api.getProduct(productId.value)
  },
)
const product = ref<Product | null>(initialProduct.value ?? null)
const loading = ref(false)
const loadError = ref(initialProductError.value?.message ?? '')
const orderError = ref('')
const quantity = ref(1)
const submitting = ref(false)
const createdOrderId = ref<number | null>(null)

// Reactive metadata updates the document title after product data becomes available.
useSeoMeta({
  title: () => product.value ? `${product.value.title} — NexaGear` : 'جزئیات محصول — NexaGear',
  description: () => product.value?.description ?? 'جزئیات محصول و ثبت سفارش تکی در NexaGear',
})

async function loadProduct(showLoading = true): Promise<void> {
  if (showLoading) loading.value = true
  loadError.value = ''
  try {
    if (!Number.isSafeInteger(productId.value) || productId.value < 1) {
      throw new Error('شناسهٔ محصول معتبر نیست.')
    }
    product.value = await api.getProduct(productId.value)
  } catch (error) {
    loadError.value = error instanceof Error ? error.message : 'دریافت محصول ناموفق بود.'
  } finally {
    if (showLoading) loading.value = false
  }
}

// Create one order for this product; redirect unauthenticated users back to this route.
// Browser validation improves feedback; the API must independently enforce these order rules.
async function placeOrder(): Promise<void> {
  orderError.value = ''
  createdOrderId.value = null
  if (!Number.isSafeInteger(quantity.value) || quantity.value < 1) {
    orderError.value = 'تعداد باید عدد صحیح و حداقل یک باشد.'
    return
  }
  if (!user.value) {
    await navigateTo(`/auth?redirect=${encodeURIComponent(route.fullPath)}`)
    return
  }
  submitting.value = true
  try {
    const order = await api.createOrder(productId.value, quantity.value)
    createdOrderId.value = order.id
  } catch (error) {
    orderError.value = error instanceof Error ? error.message : 'ثبت سفارش انجام نشد.'
  } finally {
    submitting.value = false
  }
}

onMounted(async () => {
  try {
    user.value = await api.currentUser()
    // After hydration, browser mock data may be newer than the static-generation snapshot.
    await loadProduct(false)
  } catch (error) {
    orderError.value = error instanceof Error ? error.message : 'بررسی نشست کاربری ناموفق بود.'
  }
})
</script>

<template>
  <!-- Breadcrumbs keep the dynamic detail route connected to the catalog hierarchy. -->
  <nav class="breadcrumb" aria-label="مسیر صفحه">
    <NuxtLink to="/">فروشگاه</NuxtLink><span aria-hidden="true">/</span>
    <NuxtLink to="/#catalog">محصولات</NuxtLink><span aria-hidden="true">/</span>
    <span>{{ product?.title || 'جزئیات محصول' }}</span>
  </nav>

  <FeedbackState v-if="loading" kind="loading" title="در حال دریافت محصول" />
  <FeedbackState v-else-if="loadError || !product" kind="error" title="محصول پیدا نشد" :message="loadError">
    <button class="text-link" @click="loadProduct()">تلاش دوباره</button>
  </FeedbackState>
  <div v-else class="product-layout">
    <!-- The detail view keeps the product image separate from its purchase controls. -->
    <section aria-label="تصویر محصول">
      <div class="gallery-main">
        <img :src="product.image_url" :alt="product.title" />
        <span class="gallery-label"><span class="eyebrow-dot"></span> شناسهٔ محصول {{ product.id }}</span>
      </div>
    </section>
    <section class="product-info" aria-labelledby="product-title">
      <span class="eyebrow"><span class="eyebrow-dot"></span> {{ categoryLabels[product.category] }} · انتخاب NexaGear</span>
      <h1 id="product-title">{{ product.title }}</h1>
      <p class="product-subtitle">محصول منتخب برای میز کار و استفادهٔ روزمره</p>
      <div class="product-price">{{ new Intl.NumberFormat('fa-IR').format(product.price) }} <small>تومان</small></div>
      <p class="description">{{ product.description }}</p>
      <div class="detail-meta" aria-label="اطلاعات محصول">
        <div><span>category</span><strong>{{ product.category }}</strong></div>
        <div><span>price</span><strong>{{ product.price }}</strong></div>
        <div><span>created_at</span><strong>{{ product.created_at }}</strong></div>
      </div>

      <form class="order-box" @submit.prevent="placeOrder">
        <div class="order-box-title"><span>ثبت سفارش تکی</span><span class="tag">بدون سبد خرید</span></div>
        <div class="order-controls">
          <div class="form-field">
            <label for="quantity">تعداد</label>
            <div class="quantity-control">
              <button type="button" aria-label="افزایش تعداد" @click="quantity++">+</button>
              <input id="quantity" v-model.number="quantity" name="quantity" type="number" min="1" step="1" />
              <button type="button" aria-label="کاهش تعداد" :disabled="quantity <= 1" @click="quantity = Math.max(1, quantity - 1)">−</button>
            </div>
          </div>
          <button class="button-primary submit-order" type="submit" :disabled="submitting">
            {{ submitting ? 'در حال ثبت…' : 'ثبت سفارش فوری' }}
          </button>
        </div>
        <div class="order-total"><span>مبلغ کل · محاسبه سمت سرور</span><strong>{{ new Intl.NumberFormat('fa-IR').format(product.price * quantity) }} تومان</strong></div>
        <p v-if="orderError" class="form-error" role="alert">{{ orderError }}</p>
        <div v-if="createdOrderId" class="success-box" role="status">
          <strong>سفارش با موفقیت ثبت شد.</strong>
          <span>شناسهٔ پیگیری: #{{ createdOrderId }}</span>
          <NuxtLink :to="`/tracking?order=${createdOrderId}`">پیگیری وضعیت سفارش ←</NuxtLink>
        </div>
        <p class="order-hint"><span aria-hidden="true">ⓘ</span><span>برای ثبت سفارش وارد شوید. مالکیت سفارش و مبلغ نهایی در سرور تعیین می‌شود.</span></p>
      </form>

      <div class="api-note details-api">
        <span class="method">GET</span><code>/api/products/{{ product.id }}</code>
        <span class="method post">POST</span><code>/api/orders</code>
      </div>
    </section>
  </div>
</template>
