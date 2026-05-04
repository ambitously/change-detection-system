<template>
  <div class="page-container">
    <h1>{{ title }}</h1>
    <p>此模块正在开发中...</p>
  </div>
</template>

<script setup lang="ts">
defineProps<{
  title: string
}>()
</script>

<style scoped>
.page-container {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  height: 60vh;
}

.page-container h1 {
  color: #6366f1;
  font-size: 32px;
  margin-bottom: 16px;
}

.page-container p {
  color: #64748b;
}
</style>