<script setup lang="ts">
// کاربر جاری از endpoint me یا نشست Mock بارگیری می‌شود؛ نقش به‌تنهایی مجوز سرور نیست.
import type { User } from '~/types/store'

const api = useStoreApi()
const user = useState<User | null>('current-user', () => null)

onMounted(async () => {
  try {
    user.value = await api.currentUser()
  } catch (error) {
    console.error('خواندن نشست کاربر در سربرگ ناموفق بود.', error)
  }
})
</script>

<template>
  <!-- پیوندهای اصلی ثابت‌اند و عمل سبد خرید عمداً در طراحی وجود ندارد. -->
  <header class="topbar shell">
    <NuxtLink class="brand" to="/" aria-label="NexaGear، صفحهٔ اصلی">
      <span class="brand-mark">N</span>
      <span>NexaGear<small>TOOLS FOR EVERYDAY</small></span>
    </NuxtLink>
    <nav class="nav-links" aria-label="ناوبری اصلی">
      <NuxtLink to="/">فروشگاه</NuxtLink>
      <NuxtLink class="optional" to="/#catalog">محصولات</NuxtLink>
      <NuxtLink class="optional" to="/tracking">پیگیری سفارش</NuxtLink>
      <NuxtLink class="nav-cta" :to="user ? '/account' : '/auth'">
        {{ user ? 'حساب من' : 'ورود / ثبت‌نام' }} <span aria-hidden="true">←</span>
      </NuxtLink>
    </nav>
  </header>
</template>
