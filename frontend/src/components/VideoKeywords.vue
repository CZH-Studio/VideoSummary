<template>
  <div class="keywords-tags">
    <h2>关键词标签</h2>
    <div class="keywords" v-if="keywordsList.length > 0">
      <span v-for="(k, i) in keywordsList" :key="i" class="tag">{{ k }}</span>
    </div>
    <div v-else>
      <p>无关键词</p>
    </div>
  </div>
</template>

<script setup lang="ts">
import { keywordsList } from '../hooks/useBackend';
</script>

<style scoped>
.keywords-tags {
  height: 10%;
}
.tag {
  display: inline-block;
  background: #007bff;
  color: white;
  padding: 4px 8px;
  margin: 4px;
  border-radius: 12px;
  font-size: 13px;
}
</style>
