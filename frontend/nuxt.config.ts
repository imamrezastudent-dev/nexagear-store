// Centralize app-wide metadata, styling, type settings, and environment-dependent API options.
export default defineNuxtConfig({
  // Pin Nuxt/Nitro defaults to the project's chosen compatibility baseline.
  compatibilityDate: '2025-05-15',
  devtools: { enabled: true },
  // Load the shared design system once for every route.
  css: ['~/assets/styles/main.sass'],
  runtimeConfig: {
    public: {
      // Public runtime values can be overridden with NUXT_PUBLIC_* environment variables.
      // Keep Mock enabled by default so the UI runs without a backend.
      useMock: 'true',
      apiBase: 'http://localhost:8000/api',
    },
  },
  typescript: {
    strict: true,
    // The package script invokes Nuxt's type checker explicitly.
    typeCheck: false,
  },
  nitro: {
    // Prerender known product details so static output includes their route HTML and metadata.
    prerender: {
      routes: ['/products/1', '/products/2', '/products/3', '/products/4', '/products/5', '/products/6'],
    },
  },
  app: {
    head: {
      // Declare the document language and direction for the Persian RTL interface.
      htmlAttrs: { lang: 'fa', dir: 'rtl' },
      title: 'NexaGear | فروشگاه تجهیزات دیجیتال',
      meta: [
        { name: 'theme-color', content: '#f7f6f1' },
        { name: 'description', content: 'ویترین و سفارش تکی تجهیزات دیجیتال NexaGear' },
      ],
    },
  },
})
