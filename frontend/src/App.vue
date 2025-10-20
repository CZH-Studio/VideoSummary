<template>
  <div class="app-container">
    <!-- 左侧栏 -->
    <div class="sidebar">
      <!-- 文件上传 -->
      <VideoUploader />
      <!-- 视频列表 -->
      <VideoList />
      <!-- 操作按钮 -->
      <Actions />
    </div>

    <!-- 右侧主要内容 -->
    <div class="main-content">
      <SummaryText />
      <VLMText />
      <VideoKeywords/>
      <SpeechTable/>
      <MusicTable/>
      <Logs/>
    </div>
  </div>
</template>

<script setup lang="ts">
import VideoUploader from './components/VideoUploader.vue'
import VideoList from './components/VideoList.vue'
import VideoKeywords from './components/VideoKeywords.vue'
import SpeechTable from './components/SpeechTable.vue'
import MusicTable from './components/MusicTable.vue'
import Actions from './components/Actions.vue'
import SummaryText from './components/SummaryText.vue'
import VLMText from './components/VLMText.vue'
import Logs from './components/Logs.vue'
</script>

<style scoped>
.app-container {
  display: flex;
  height: 100vh;
  background-color: #fafafa;
}

.sidebar {
  width: 260px;
  border-right: 1px solid #ddd;
  display: flex;
  flex-direction: column;
}

.main-content {
  flex: 1;
  height: 100%;
  padding: 0 20px 0 20px;
  overflow-y: auto;
}
</style>
