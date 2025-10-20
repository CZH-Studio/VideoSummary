import axios from 'axios'
import config from './api_config.json'

// 构建基础 URL
const BASE_URL = `http://localhost:${config.port}`

// 创建 Axios 实例
const http = axios.create({
  baseURL: BASE_URL,
  timeout: 100000,
})

// 自动构建接口
type ApiMap = Record<string, any>
const api: ApiMap = {}

config.services.forEach((service) => {
  const { name, method } = service

  if (method === 'get') {
    api[name] = async (params?: Record<string, any>) => {
      const res = await http.get(`/${name}`, { params })
      return res.data
    }
  } else if (method === 'post') {
    api[name] = async (data?: Record<string, any>) => {
      const res = await http.post(`/${name}`, data)
      return res.data
    }
  } else if (method === 'ws') {
    api[name] = () => {
      const wsUrl = `ws://localhost:${config.port}/${name}`
      return wsUrl
    }
  }
})

export default api
