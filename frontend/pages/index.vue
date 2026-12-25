<script setup lang="ts">
// The home page owns catalog search and filters while delegating data access to the shared API layer.
import type { Product, ProductCategory } from '~/types/store'
import { categoryLabels, productCategories } from '~/data/mockData'

useSeoMeta({
  title: 'NexaGear — ابزارهای خوش‌ساخت برای هر روز',
  description: 'گجت‌های منتخب برای میز کار، بازی و لحظه‌های بین این دو؛ سفارش تکی و مستقیم.',
  ogLocale: 'fa_IR',
})

const api = useStoreApi()
const search = ref('')
const category = ref<ProductCategory | ''>('')
// Fetch the initial catalog during SSR so generated HTML contains useful product content.
const { data: initialProducts, error: initialError } = await useAsyncData(
  'initial-catalog',
  () => api.listProducts(),
)
const products = ref<Product[]>(initialProducts.value ?? [])
const loading = ref(false)
const errorMessage = ref(initialError.value?.message ?? '')
let searchTimer: ReturnType<typeof setTimeout> | undefined

// Replace the current result set and clear stale errors whenever a new query is loaded.
async function loadProducts(): Promise<void> {
  loading.value = true
  errorMessage.value = ''
  try {
    products.value = await api.listProducts({
      search: search.value,
      ...(category.value ? { category: category.value } : {}),
    })
  } catch (error) {
    errorMessage.value = error instanceof Error ? error.message : 'دریافت محصولات ناموفق بود.'
  } finally {
    loading.value = false
  }
}

// Debounce text searches to avoid issuing a request for every keystroke.
watch([search, category], () => {
  if (searchTimer) clearTimeout(searchTimer)
  searchTimer = setTimeout(loadProducts, search.value ? 180 : 0)
})

onMounted(loadProducts)
onBeforeUnmount(() => {
  // Cancel pending work when navigating away from the catalog.
  if (searchTimer) clearTimeout(searchTimer)
})
</script>

<template>
  <!-- Hero content links directly to the product catalog and account-safe tracking flow. -->
  <section class="home-hero" aria-labelledby="hero-title">
    <div class="hero-copy">
      <span class="eyebrow"><span class="eyebrow-dot"></span> انتخاب‌های کوچک، تجربه‌های بهتر</span>
      <h1 id="hero-title">ابزارهای خوش‌ساخت<br /><span>برای هر روز.</span></h1>
      <p>از یک کلیک دقیق تا یک میز کار مرتب؛ گجت‌هایی را پیدا کنید که هر روز از داشتنشان خوشحال می‌شوید.</p>
      <div class="hero-actions">
        <a class="button-primary" href="#catalog">دیدن محصولات <span aria-hidden="true">←</span></a>
        <NuxtLink class="button-secondary" to="/tracking">پیگیری سفارش</NuxtLink>
      </div>
    </div>
    <div class="hero-visual" role="img" aria-label="تصویر تزئینی یک کیبورد مکانیکال">
      <div class="hero-keyboard" aria-hidden="true"><i v-for="key in 40" :key="key"></i></div>
      <span class="hero-sticker">کیبورد منتخب این هفته</span>
    </div>
  </section>

  <section id="catalog" class="catalog" aria-labelledby="catalog-title">
    <div class="section-heading">
      <div>
        <h2 id="catalog-title">چیزهای خوب، بی‌حاشیه</h2>
        <p>ابزارهایی برای میز کار، بازی و لحظه‌های بین این دو.</p>
      </div>
      <span class="muted">{{ new Intl.NumberFormat('fa-IR').format(products.length) }} محصول</span>
    </div>

    <div class="catalog-tools">
      <label class="search-box">
        <span aria-hidden="true">⌕</span>
        <!-- <span class="sr-only">Product search</span> -->
        <input v-model="search" type="search" placeholder="دنبال چه چیزی می‌گردید؟" />
      </label>
      <nav class="filters" aria-label="فیلتر دسته‌بندی">
        <button class="filter" :class="{ active: !category }" @click="category = ''">همه محصولات</button>
        <button
          v-for="item in productCategories"
          :key="item"
          class="filter"
          :class="{ active: category === item }"
          @click="category = item"
        >{{ categoryLabels[item] }}</button>
      </nav>
    </div>

    <!-- Present loading, error, empty, or populated catalog states mutually exclusively. -->
    <FeedbackState v-if="loading && !products.length" kind="loading" title="در حال دریافت محصولات" />
    <FeedbackState v-else-if="errorMessage" kind="error" title="بارگذاری محصولات ناموفق بود" :message="errorMessage">
      <button class="text-link" @click="loadProducts">تلاش دوباره</button>
    </FeedbackState>
    <FeedbackState v-else-if="!products.length" kind="empty" title="محصولی پیدا نشد" message="عبارت جست‌وجو یا دسته‌بندی دیگری را امتحان کنید." />
    <div v-else class="product-grid">
      <ProductCard v-for="product in products" :key="product.id" :product="product" />
    </div>

    <div class="trust-row" aria-label="مزیت‌های فروشگاه">
      <div class="trust-item"><span class="trust-icon" aria-hidden="true">↗</span><span><strong>سفارش تکی و سریع</strong><small>بدون سبد خرید، مستقیم سراغ انتخابتان بروید</small></span></div>
      <div class="trust-item"><span class="trust-icon" aria-hidden="true">✓</span><span><strong>انتخاب‌های بررسی‌شده</strong><small>کیفیت ساخت، قبل از هر چیز</small></span></div>
      <div class="trust-item"><span class="trust-icon" aria-hidden="true">⌁</span><span><strong>همراهی تا تحویل</strong><small>وضعیت سفارش را هر زمان ببینید</small></span></div>
    </div>
  </section>
</template>
