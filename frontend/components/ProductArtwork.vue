<script setup lang="ts">
// Draw category-specific product artwork with CSS so cards do not depend on remote images.
import type { ProductCategory } from '~/types/store'

// The optional label names the single accessible image exposed by the template.
defineProps<{ category: ProductCategory; label?: string }>()
</script>

<template>
  <!-- Apply the category as a CSS hook and expose decorative child shapes as one image. -->
  <div class="product-art" :class="category" role="img" :aria-label="label || 'تصویرسازی محصول'">
    <div v-if="category === 'keyboard'" class="device keyboard-device" aria-hidden="true">
      <i v-for="key in 36" :key="key"></i>
    </div>
    <div v-else-if="category === 'headphone'" class="device headset-device" aria-hidden="true"></div>
    <div v-else-if="category === 'mouse'" class="device mouse-device" aria-hidden="true"></div>
    <!-- Accessory (and any future category without dedicated artwork) uses the pad shape. -->
    <div v-else class="device pad-device" aria-hidden="true"></div>
  </div>
</template>
