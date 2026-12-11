<script setup lang="ts">
// مؤلفه بدون HTML خام، وضعیت بارگذاری، نبود نتیجه یا خطا را با متن امن نمایش می‌دهد.
withDefaults(defineProps<{
  kind: 'loading' | 'empty' | 'error'
  title: string
  message?: string
}>(), { message: '' })
</script>

<template>
  <section class="feedback-state" :class="`is-${kind}`" role="status">
    <span v-if="kind === 'loading'" class="loader" aria-hidden="true"></span>
    <span v-else class="feedback-icon" aria-hidden="true">{{ kind === 'error' ? '!' : '↗' }}</span>
    <h2>{{ title }}</h2>
    <p v-if="message">{{ message }}</p>
    <slot />
  </section>
</template>
