<template>
  <div class="actions">
    <div v-if="!isServerBusy">
      <button :disabled="selectedVideoIndex == null || isServerBusy" @click="delete_file(selectedVideoName)" class="button-delete">删除</button>
      <button :disabled="selectedVideoIndex == null || isServerBusy" @click="run_summary(selectedVideoName, false)" class="button-summary">总结</button>
      <button :disabled="selectedVideoIndex == null || isServerBusy" @click="run_summary(selectedVideoName, true)" class="button-resummary">重新总结</button>
    </div>
    <div v-else class="loading-container">
      <img :src="loadingGif" alt="加载中" />
    </div>
  </div>
</template>

<script setup lang="ts">
import { selectedVideoIndex, selectedVideoName, delete_file, run_summary, isServerBusy, } from '../hooks/useBackend';
import loadingGif from "../assets/loading.gif"
</script>

<style>
.actions {
  border-top : 1px solid #ccc;
  padding: 10px;
  height: 60px;
}
.button-delete {
  width: 20%;
}
.button-summary{
  width: 20%;
}
.button-resummary{
  width: 45%;
}
.loading-container {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  margin-top: 20px;
}

.loading-container img {
  width: 20px;
  height: 20px;
}
</style>
