<template>
  <!-- layout قاب مشترک صفحه‌هاست تا سربرگ و پابرگ در همه‌جا یکسان بمانند. -->
  <div class="site-shell">
    <SiteHeader />
    <main id="main-content" class="shell">
      <slot />
    </main>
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
