<template>
  <!-- Provide the shared page frame so navigation and footer stay consistent. -->
  <div class="site-shell">
    <SiteHeader />
    <!-- Nuxt injects each matched page into this main-content landmark. -->
    <main id="main-content" class="shell">
      <slot />
    </main>
    <!-- Keep global navigation and store information available on every route. -->
    <footer class="page-footer shell">
      <NuxtLink class="brand" to="/" aria-label="بازگشت به صفحهٔ اصلی NexaGear">
        <span class="brand-mark">N</span>
        <span>NexaGear<small>TOOLS FOR EVERYDAY</small></span>
      </NuxtLink>
      <span>ابزار خوب، روز خوب. · سفارش مستقیم و تکی</span>
      <NuxtLink class="text-link" to="/tracking">پیگیری سفارش ←</NuxtLink>
    </footer>
  </div>
</template>
