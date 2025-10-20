<template>
  <div class="video-uploader">
    <div v-if="uploading">
      <p>正在上传 {{ fileName }}</p>
    </div>
    <div v-else>
      <div class="file-name">
        <span>{{ fileName || '请选择文件' }}</span>
      </div>
      <div class="button-row">
        <button id="fileButton" @click="triggerFileSelect">选择文件</button>
        <button @click="uploadFile" :disabled="file == null || isServerBusy">开始上传</button>
      </div>
      <input type="file" accept=".mp4,.avi,.mov,.mkv" ref="fileInput" @change="onFileChange" style="display: none;"/>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref } from 'vue'
import { isServerBusy, upload_file } from '../hooks/useBackend'

const fileInput = ref<HTMLInputElement | null>(null)
const fileName = ref('')
const uploading = ref(false)
let file: File | null = null

const triggerFileSelect = () => {
  (fileInput.value as HTMLInputElement).click()
}
const onFileChange = (event: Event) => {
  const target = event.target as HTMLInputElement
  const files = target.files
  if (files && files.length > 0) {
    file = files[0] ? files[0] : null
    fileName.value = file ? file.name : ""
  } else {
    file = null
    fileName.value = ""
  }
}

const uploadFile = async () => {
  if (!file) {
    return
  }
  uploading.value = true
  await upload_file(file)
  uploading.value = false
}
</script>

<style scoped>
.video-uploader {
  height: 100px;
  padding: 20px;
  border-bottom: 1px solid #ccc;
}
.file-name {
  margin-bottom: 10px;
  font-size: 14px;
  color: #333;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}
.button-row {
  display: flex;
  justify-content: space-between; /* 左右分散 */
}
</style>
