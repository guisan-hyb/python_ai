/**
 * axios 统一封装
 * - 自动携带 JWT
 * - 统一处理业务码与 HTTP 错误
 * - 401 自动跳转登录
 */
import axios from 'axios'
import { ElMessage } from 'element-plus'
import router from '@/router'

const request = axios.create({
  baseURL: '/api',
  timeout: 15000,
})

// 请求拦截：注入令牌
request.interceptors.request.use((config) => {
  const token = localStorage.getItem('access_token')
  if (token) {
    config.headers.Authorization = `Bearer ${token}`
  }
  return config
})

// 响应拦截：统一错误处理
request.interceptors.response.use(
  (response) => {
    const res = response.data
    // 文件下载等非标准响应直接返回
    if (response.config.responseType === 'blob') return response

    if (res.code === 200) {
      return res
    }
    // 业务错误
    ElMessage.error(res.msg || '请求失败')
    return Promise.reject(new Error(res.msg || '请求失败'))
  },
  (error) => {
    const status = error.response?.status
    const msg = error.response?.data?.msg

    if (status === 401) {
      localStorage.removeItem('access_token')
      localStorage.removeItem('refresh_token')
      localStorage.removeItem('user_info')
      if (router.currentRoute.value.path !== '/login') {
        ElMessage.error('登录已过期，请重新登录')
        router.push('/login')
      }
    } else if (status === 403) {
      ElMessage.error(msg || '没有权限执行该操作')
    } else if (status === 429) {
      ElMessage.error(msg || '请求过于频繁，请稍后再试')
    } else {
      ElMessage.error(msg || (error.message && error.message.includes('timeout') ? '请求超时，请重试' : '网络异常，请重试'))
    }
    return Promise.reject(error)
  }
)

export default request
