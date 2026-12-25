<script setup lang="ts">
// Render loading, empty, and error feedback as escaped Vue text rather than raw HTML.
withDefaults(defineProps<{
  kind: 'loading' | 'empty' | 'error'
  title: string
  message?: string
}>(), { message: '' })
</script>

<template>
  <!-- The kind controls both the visual state class and the feedback icon below. -->
  <section class="feedback-state" :class="`is-${kind}`" role="status">
    <span v-if="kind === 'loading'" class="loader" aria-hidden="true"></span>
    <span v-else class="feedback-icon" aria-hidden="true">{{ kind === 'error' ? '!' : '↗' }}</span>
    <h2>{{ title }}</h2>
    <p v-if="message">{{ message }}</p>
    <!-- Callers can supply a context-specific action, such as retrying a request. -->
    <slot />
  </section>
</template>
