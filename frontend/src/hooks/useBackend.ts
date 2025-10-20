import { ref, reactive, computed } from "vue";
import type { MusicList, LSResult, VideoList, ASRList, HttpResponse, Info, WSResponse } from "../types";
import api from "../api";

export const videoList = reactive<VideoList>([])
export const summary = ref("")
export const vlm = ref("")
export const keywordsList = reactive<string[]>([])
export const musicList = reactive<MusicList>([])
export const asrList = reactive<ASRList>([])
export const logs = ref<string[]>([])
export const uploadProgress = ref<number>(0)
export const isServerBusy = ref(false)

export const selectedVideoIndex = ref<number | null>(null)
export const selectedVideoName = computed(() => {
  if (typeof selectedVideoIndex.value === "number"){
    const video = videoList[selectedVideoIndex.value]
    return video? video.name : ""
  }
  else {
    return ""
  }
})

export function clearLogs() {
  logs.value.length = 0;
}

export async function ls() {
  const result: LSResult = await api.ls()
  videoList.splice(0)
  Object.assign(videoList, result.data)
}

export async function delete_file(name: string | null | undefined) {
  if (!name) {
    return
  }
  isServerBusy.value = true
  const result: HttpResponse = await api.delete({name: name})
  if (result.code != 200) {
    alert(result.data)
    return
  }
  alert('删除成功！')
  // 刷新列表
  await ls()
  isServerBusy.value = false
}

export async function info(name:string | null | undefined) {
  if (!name) {
    return
  }
  isServerBusy.value = true
  const result: Info = await api.info({name: name})
  if (result.code != 200){
    alert(result.data)
    return
  }
  const data = result.data
  if (data.asr != null) {
    asrList.splice(0)
    Object.assign(asrList, data.asr.result)
  }
  if (data.summary != null) {
    summary.value = data.summary.summary
    keywordsList.splice(0)
    Object.assign(keywordsList, data.summary.key_words)
  }
  if (data.mr != null) {
    musicList.splice(0)
    Object.assign(musicList, data.mr)
  }
  if (data.vlm != null) {
    vlm.value = data.vlm.description
  }
  isServerBusy.value = false
}

export async function run_summary(name: string | null | undefined, force: boolean) {
  if (!name) {
    return
  }
  isServerBusy.value = true
  const wsUrl = `${api.run()}?name=${name}&force=${force}`
  const socket = new WebSocket(wsUrl)
  await new Promise<void>((resolve, reject) => {
    let opened = false;
    socket.onopen = () => {
      logs.value.push("开始总结...")
    }
    socket.onmessage = (event) => {
      const msg: WSResponse = JSON.parse(event.data)
      logs.value.push(String(msg.data.result))
      if (msg.data.done) {
        resolve()
      }
    }
    socket.onerror = (err) => {
      if (!opened) {
        logs.value.push("Websocket连接失败！")
        reject(new Error("Websocket连接失败！"))
      } else {
        logs.value.push("总结过程中出现错误！")
        reject(err)
      }
    }
    socket.onclose = () => {
      if (!opened) {
        reject(new Error("Websocket连接关闭！"))
      } else {
        logs.value.push("总结完成！")
        resolve()
      }
    }
  })
  await info(name)
  isServerBusy.value = false
}

export async function upload_file(file: File) {
  const wsUrl = api.upload() // 获取 WebSocket URL
  const socket = new WebSocket(wsUrl)
  isServerBusy.value = true
  await new Promise<void>((resolve, reject) => {
    let opened = false

    socket.onopen = () => {
      opened = true
      logs.value.push("WebSocket 已连接，开始上传...")
      socket.send(JSON.stringify({ filename: file.name }))

      const chunkSize = 1024 * 1024 // 每块 1MB
      let offset = 0

      const sendNextChunk = async () => {
        if (offset >= file.size) {
          // 文件发送完成，通知后端
          socket.send(JSON.stringify({ done: true }))
          return
        }

        // 获取当前块
        const chunk = file.slice(offset, offset + chunkSize)
        const arrayBuffer = await chunk.arrayBuffer()

        // 检查缓冲区，避免发送过快
        const sendChunk = () => {
          if (socket.bufferedAmount < 4 * 1024 * 1024) { // 16MB 阈值
            socket.send(arrayBuffer)
            offset += chunkSize
            uploadProgress.value = Math.min(
              100,
              Math.round((offset / file.size) * 100)
            )
            setTimeout(sendNextChunk, 0)
          } else {
            // 缓冲区满了，稍等 400ms 再发送
            setTimeout(sendChunk, 400)
          }
        }

        sendChunk()
      }

      sendNextChunk()
    }

    // 处理服务器返回消息
    socket.onmessage = (event) => {
      try {
        const msg: WSResponse = JSON.parse(event.data)
        logs.value.push(String(msg.data?.result || msg.data || ""))
      } catch (err) {
        console.warn("解析消息失败:", event.data)
      }
    }

    // 错误处理
    socket.onerror = (err) => {
      if (!opened) {
        logs.value.push("WebSocket 连接失败！")
        reject(new Error("WebSocket 连接失败！"))
      } else {
        logs.value.push("上传过程中出现错误！")
        reject(err)
      }
    }

    // 连接关闭
    socket.onclose = () => {
      if (!opened) {
        reject(new Error("WebSocket 提前关闭！"))
      } else {
        logs.value.push("上传完成！")
        resolve()
      }
    }
  })
  await ls()
  isServerBusy.value = false
}
