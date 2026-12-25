<script setup lang="ts">
// Resolve the current session for navigation; a client-side role is not server authorization.
import type { User } from '~/types/store'

const api = useStoreApi()
const user = useState<User | null>('current-user', () => null)

// localStorage-backed sessions are only available after the browser has mounted.
onMounted(async () => {
  try {
    user.value = await api.currentUser()
  } catch (error) {
    console.error('خواندن نشست کاربر در سربرگ ناموفق بود.', error)
  }
})
</script>

<template>
  <!-- Keep primary navigation stable; this store intentionally has no shopping cart. -->
  <header class="topbar shell">
    <NuxtLink class="brand" to="/" aria-label="NexaGear، صفحهٔ اصلی">
      <span class="brand-mark">N</span>
      <span>NexaGear<small>TOOLS FOR EVERYDAY</small></span>
    </NuxtLink>
    <nav class="nav-links" aria-label="ناوبری اصلی">
      <!-- Optional links are hidden at narrow widths by the responsive stylesheet. -->
      <NuxtLink to="/">فروشگاه</NuxtLink>
      <NuxtLink class="optional" to="/#catalog">محصولات</NuxtLink>
      <NuxtLink class="optional" to="/tracking">پیگیری سفارش</NuxtLink>
      <NuxtLink class="nav-cta" :to="user ? '/account' : '/auth'">
        {{ user ? 'حساب من' : 'ورود / ثبت‌نام' }} <span aria-hidden="true">←</span>
      </NuxtLink>
    </nav>
  </header>
</template>
