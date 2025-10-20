<template>
  <div class="music-table">
    <h2>歌曲识别列表</h2>
    <div class="music-table-wrapper">
      <table v-if="musicList.length > 0">
      <thead>
        <tr>
          <th>歌曲名称</th>
          <th>艺术家</th>
          <th>专辑</th>
          <th>出现时间</th>
        </tr>
      </thead>
      <tbody>
        <tr v-for="(row, i) in musicList" :key="i">
          <td>{{ row[1] }}</td>
          <td>{{ row[2] }}</td>
          <td>{{ row[3] }}</td>
          <td>{{ row[4] }}</td>
        </tr>
      </tbody>
    </table>
    <span v-else>无歌曲识别结果</span>
    </div>
  </div>
</template>

<script setup lang="ts">
import { musicList } from '../hooks/useBackend';
</script>

<style scoped>
.music-table {
  height: 17%;
  display: flex;
  flex-direction: column; /* 垂直布局：上方标题，下方表格 */
}
.music-table-wrapper {
  flex: 1 1 auto;         /* 剩余空间交给表格容器 */
  overflow-y: auto;       /* 表格部分滚动 */
  overflow-x: hidden;
}
</style>
