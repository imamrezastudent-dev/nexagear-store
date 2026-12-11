// این پیکربندی زبان سراسری، Sass، تایپ‌چک و تنظیمات قابل‌تعویض محیط را تعریف می‌کند.
export default defineNuxtConfig({
  compatibilityDate: '2025-05-15',
  devtools: { enabled: true },
  css: ['~/assets/styles/main.sass'],
  runtimeConfig: {
    public: {
      // پیش‌فرض Mock است تا پروژه بدون آماده‌بودن بک‌اند قابل اجرا باشد.
      useMock: 'true',
      apiBase: 'http://localhost:8000/api',
    },
  },
  typescript: {
    strict: true,
    typeCheck: false,
  },
  nitro: {
    // مسیرهای نمونهٔ پویا هنگام generate هم HTML مستقل و metadata محصول می‌گیرند.
    prerender: {
      routes: ['/products/1', '/products/2', '/products/3', '/products/4', '/products/5', '/products/6'],
    },
  },
  app: {
    head: {
      htmlAttrs: { lang: 'fa', dir: 'rtl' },
      title: 'NexaGear | فروشگاه تجهیزات دیجیتال',
      meta: [
        { name: 'theme-color', content: '#f7f6f1' },
        { name: 'description', content: 'ویترین و سفارش تکی تجهیزات دیجیتال NexaGear' },
      ],
    },
  },
})
