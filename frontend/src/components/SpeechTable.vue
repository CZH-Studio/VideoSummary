<template>
  <div class="speech-table">
    <h2>语音识别列表</h2>
    <div class="speech-table-wrapper">
      <table v-if="asrList.length > 0">
      <thead>
        <tr>
          <th>开始时间</th>
          <th>结束时间</th>
          <th>文本</th>
        </tr>
      </thead>
      <tbody>
        <tr v-for="(row, i) in asrList" :key="i">
          <td>{{ formatTime(row[0]) }}</td>
          <td>{{ formatTime(row[1]) }}</td>
          <td>{{ row[2] }}</td>
        </tr>
      </tbody>
    </table>
    <span v-else>无语音识别结果</span>
    </div>
  </div>
</template>

<script setup lang="ts">
import { asrList } from '../hooks/useBackend';
import { formatTime } from '../utils/time';
</script>

<style scoped>
.speech-table {
  height: 25%;
  display: flex;
  flex-direction: column; /* 垂直布局：上方标题，下方表格 */
}
.speech-table-wrapper {
  flex: 1 1 auto;         /* 剩余空间交给表格容器 */
  overflow-y: auto;       /* 表格部分滚动 */
  overflow-x: hidden;
}
</style>
