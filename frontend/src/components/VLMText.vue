<template>
  <div class="vlm-text">
    <h2>视觉识别信息</h2>
    <textarea v-model="vlm" readonly></textarea>
  </div>
</template>
<script setup lang="ts">
import { vlm } from '../hooks/useBackend';
</script>
<style scoped>
.vlm-text {
  height: 15%;
}
</style>