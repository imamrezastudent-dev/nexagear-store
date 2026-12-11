<script setup lang="ts">
// تصویرسازی CSS پیش‌نمایش از اینترنت مستقل است و برای هر دسته شکل مشخص دارد.
import type { ProductCategory } from '~/types/store'

defineProps<{ category: ProductCategory; label?: string }>()
</script>

<template>
  <div class="product-art" :class="category" role="img" :aria-label="label || 'تصویرسازی محصول'">
    <div v-if="category === 'keyboard'" class="device keyboard-device" aria-hidden="true">
      <i v-for="key in 36" :key="key"></i>
    </div>
    <div v-else-if="category === 'headphone'" class="device headset-device" aria-hidden="true"></div>
    <div v-else-if="category === 'mouse'" class="device mouse-device" aria-hidden="true"></div>
    <div v-else class="device pad-device" aria-hidden="true"></div>
  </div>
</template>
