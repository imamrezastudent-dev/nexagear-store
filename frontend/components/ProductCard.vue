<script setup lang="ts">
// Reusable product card that links the contract-shaped record to its detail route.
import type { Product } from '~/types/store'
import { categoryLabels } from '~/data/mockData'

defineProps<{ product: Product }>()

// Format toman prices with Persian digits and locale-appropriate grouping.
function formatPrice(price: number): string {
  return new Intl.NumberFormat('fa-IR').format(price)
}
</script>

<template>
  <article class="product-card">
    <!-- Make the card content a single navigation target while retaining an accessible name. -->
    <NuxtLink :to="`/products/${product.id}`" :aria-label="`جزئیات ${product.title}`">
      <ProductArtwork :category="product.category" :label="`تصویرسازی ${product.title}`" />
      <div class="card-body">
        <div class="card-meta">
          <span class="tag">{{ categoryLabels[product.category] }}</span>
          <span class="muted product-number">{{ String(product.id).padStart(2, '0') }}</span>
        </div>
        <h3>{{ product.title }}</h3>
        <p>{{ product.description }}</p>
        <div class="card-bottom">
          <span class="price">{{ formatPrice(product.price) }} <small>تومان</small></span>
          <span class="card-arrow" aria-hidden="true">←</span>
        </div>
      </div>
    </NuxtLink>
  </article>
</template>
