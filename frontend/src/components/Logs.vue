<template>
  <div class="logs">
    <h2>
      日志信息
      <button @click="clearLogs()">清除日志</button>
    </h2>
    <textarea ref="logBox" readonly class="log-box" :value="logsText"></textarea>
  </div>
</template>
<script setup lang="ts">
import { computed, onUpdated, ref } from 'vue';
import { clearLogs, logs } from '../hooks/useBackend';
const logBox = ref<HTMLTextAreaElement | null>(null)
const logsText = computed(() => logs.value.join('\n'))
onUpdated(() => {
  if (logBox.value) {
    logBox.value.scrollTop = logBox.value.scrollHeight
  }
})
</script>
<style scoped>
</style>