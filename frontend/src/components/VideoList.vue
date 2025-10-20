<script setup lang="ts">
import { onMounted } from 'vue'
import { videoList, selectedVideoIndex, ls } from '../hooks/useBackend'

/**
 * 选中或取消选中视频
 */
function toggleSelect(index: number) {
  if (selectedVideoIndex.value === index) {
    selectedVideoIndex.value = null
  } else {
    selectedVideoIndex.value = index
  }
}

/**
 * 判断视频是否选中（用于动态样式）
 */
function isSelected(index: number) {
  return selectedVideoIndex.value === index
}
onMounted(async () => {
  await ls()
})
</script>

<template>
  <div class="video-list">
    <!-- 视频列表 -->
    <div class="video-scroll">
      <div
        v-for="(video, index) in videoList"
        :key="video.name"
        class="video-item"
        :class="{ selected: isSelected(index) }"
        @click="toggleSelect(index)"
      >
        <img :src="`data:image/jpeg;base64,${video.cover}`" class="cover" />
        <p class="title">{{ video.name }}</p>
      </div>
    </div>
  </div>
</template>

<style scoped>
.video-list {
  display: flex;
  flex-direction: column;
  height: 100%;
  overflow: hidden;
}

.video-scroll {
  flex: 1;
  overflow-y: auto;
  padding: 0.5rem;
}

/* 视频条目 */
.video-item {
  display: flex;
  align-items: center;
  gap: 0.5rem;
  padding: 0.4rem;
  margin-bottom: 0.4rem;
  border-radius: 0.5rem;
  cursor: pointer;
  transition: background-color 0.2s, transform 0.1s;
}

.video-item:hover {
  background-color: #f5f5f5;
  transform: scale(1.01);
}

.video-item.selected {
  background-color: #e0f7fa;
  border: 1px solid #00acc1;
}

.cover {
  width: 80px;
  height: 60px;
  object-fit: cover;
  border-radius: 0.25rem;
}

.title {
  font-size: 0.9rem;
  color: #333;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
</style>
