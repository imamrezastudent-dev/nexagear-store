<script setup lang="ts">
// The API contract has no public tracking token, so lookup is limited to accessible order IDs.
import type { Order, OrderStatus, User } from '~/types/store'

useSeoMeta({ title: 'پیگیری سفارش — NexaGear', description: 'مشاهدهٔ وضعیت سفارش‌های حساب NexaGear' })

const route = useRoute()
const api = useStoreApi()
const user = useState<User | null>('current-user', () => null)
const orderCode = ref(typeof route.query.order === 'string' ? route.query.order : '')
const order = ref<Order | null>(null)
const loading = ref(false)
const errorMessage = ref('')

const statusLabels: Record<OrderStatus, string> = {
  pending: 'در انتظار تأیید',
  confirmed: 'تأییدشده',
  canceled: 'لغوشده',
}

// Customers search only their own orders; knowing or guessing an ID grants no access.
async function findOrder(): Promise<void> {
  order.value = null
  errorMessage.value = ''
  if (!user.value) {
    errorMessage.value = 'برای مشاهدهٔ سفارش باید ابتدا وارد حساب خود شوید.'
    return
  }
  const id = Number(orderCode.value.trim().replace(/^#/, ''))
  if (!Number.isSafeInteger(id) || id < 1) {
    errorMessage.value = 'شناسهٔ سفارش باید عدد صحیح مثبت باشد.'
    return
  }
  loading.value = true
  try {
    const accessibleOrders = user.value.role === 'admin' ? await api.allOrders() : await api.myOrders()
    order.value = accessibleOrders.find((item) => item.id === id) ?? null
    if (!order.value) errorMessage.value = 'این سفارش در فهرست سفارش‌های قابل‌دسترسی شما وجود ندارد.'
  } catch (error) {
    errorMessage.value = error instanceof Error ? error.message : 'پیگیری سفارش ناموفق بود.'
  } finally {
    loading.value = false
  }
}

onMounted(async () => {
  try {
    // Load the session before attempting an optional order lookup from the URL query.
    user.value = await api.currentUser()
    if (orderCode.value && user.value) await findOrder()
  } catch (error) {
    errorMessage.value = error instanceof Error ? error.message : 'بررسی نشست کاربری ناموفق بود.'
  }
})
</script>

<template>
  <section class="tracking-page">
    <!-- Explain the authenticated lookup model before presenting the search form. -->
    <div class="track-intro">
      <div>
        <span class="eyebrow"><span class="eyebrow-dot"></span> همراه سفارش شما</span>
        <h1>سفارش‌تان کجاست؟</h1>
        <p>شناسهٔ سفارش را وارد کنید تا آخرین وضعیت آن را ببینید.</p>
      </div>
      <span class="tracking-code">مشاهده فقط برای مالک سفارش</span>
    </div>

    <div class="track-layout">
      <form class="panel tracking-form" @submit.prevent="findOrder">
        <h2>پیگیری امن سفارش</h2>
        <p>وارد حساب شوید؛ شناسه به‌تنهایی دسترسی به سفارش دیگران نمی‌دهد.</p>
        <label class="form-field" for="order-code">شناسهٔ سفارش
          <input id="order-code" v-model="orderCode" inputmode="numeric" placeholder="مثلاً 12" />
        </label>
        <button v-if="user" class="button-primary" type="submit" :disabled="loading">
          {{ loading ? 'در حال بررسی…' : 'نمایش وضعیت سفارش' }}
        </button>
        <NuxtLink v-else class="button-primary" to="/auth?redirect=%2Ftracking">ورود به حساب</NuxtLink>
        <p v-if="errorMessage" class="form-error" role="alert">{{ errorMessage }}</p>
        <div class="auth-endpoints"><span>GET /api/orders/my</span><span>GET /api/auth/me</span></div>
      </form>

      <section aria-label="وضعیت سفارش">
        <!-- Do not reveal order details unless the lookup returned an accessible record. -->
        <FeedbackState v-if="loading" kind="loading" title="در حال بررسی سفارش" />
        <FeedbackState v-else-if="!order" kind="empty" title="سفارشی برای نمایش انتخاب نشده" message="شناسهٔ سفارش خود را وارد کنید." />
        <article v-else class="panel order-card">
          <div class="account-chip">
            <span class="avatar">{{ user?.name.slice(0, 1) }}</span>
            <span><strong>{{ user?.name }}</strong><small>{{ user?.email }}</small></span>
            <span class="me-route">GET /api/auth/me</span>
          </div>
          <div class="order-card-head">
            <div><h2>سفارش #{{ order.id }}</h2><p>ثبت‌شده در <bdi dir="ltr">{{ new Date(order.created_at).toLocaleString('fa-IR') }}</bdi></p></div>
            <span class="status" :class="order.status">{{ statusLabels[order.status] }}</span>
          </div>
          <div class="order-summary">
            <div class="order-art keyboard">
              <img v-if="order.product_image" :src="order.product_image" :alt="order.product_title" />
              <span v-else aria-hidden="true">▦</span>
            </div>
            <div><h3>{{ order.product_title }}</h3><p>شناسه محصول {{ order.product_id }} · تعداد: {{ order.quantity }}</p></div>
            <div class="order-total"><strong>{{ new Intl.NumberFormat('fa-IR').format(order.total_price) }} تومان</strong><small>مبلغ کل سفارش</small></div>
          </div>
          <div class="timeline" aria-label="وضعیت جاری سفارش">
            <div class="timeline-step complete"><span class="timeline-dot">✓</span><span>ثبت سفارش</span></div>
            <div class="timeline-step" :class="order.status === 'pending' ? 'current' : order.status === 'confirmed' ? 'complete' : ''">
              <span class="timeline-dot">2</span><span>{{ order.status === 'pending' ? 'در انتظار تأیید' : order.status === 'confirmed' ? 'تأیید شده' : 'لغو شده' }}</span>
            </div>
            <div class="timeline-step" :class="{ complete: order.status === 'confirmed' }"><span class="timeline-dot">3</span><span>آماده‌سازی</span></div>
          </div>
          <div class="order-data">
            <div><span>order id</span><strong>{{ order.id }}</strong></div>
            <div><span>product_id</span><strong>{{ order.product_id }}</strong></div>
            <div><span>quantity</span><strong>{{ order.quantity }}</strong></div>
            <div><span>status</span><strong>{{ order.status }}</strong></div>
          </div>
        </article>
      </section>
    </div>
  </section>
</template>
