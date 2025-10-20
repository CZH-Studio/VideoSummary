<template>
  <div class="summary-text">
    <h2>视频总结信息</h2>
    <textarea v-model="summary" readonly></textarea>
  </div>
</template>
<script setup lang="ts">
import { summary } from '../hooks/useBackend';
</script>
<style scoped>
.summary-text {
  height: 15%;
}
</style>