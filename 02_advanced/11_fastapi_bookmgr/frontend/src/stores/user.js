/**
 * 用户状态管理(Pinia)
 * 令牌持久化于 localStorage，用户信息内存缓存
 */
import { defineStore } from 'pinia'
import { authApi } from '@/api'

export const useUserStore = defineStore('user', {
  state: () => ({
    token: localStorage.getItem('access_token') || '',
    refreshToken: localStorage.getItem('refresh_token') || '',
    userInfo: JSON.parse(localStorage.getItem('user_info') || 'null'),
  }),

  getters: {
    isLoggedIn: (state) => !!state.token,
    role: (state) => state.userInfo?.role || '',
    isAdmin: (state) => state.userInfo?.role === 'admin',
    isLibrarian: (state) => state.userInfo?.role === 'librarian',
    canManage: (state) => ['admin', 'librarian'].includes(state.userInfo?.role),
    displayName: (state) => state.userInfo?.real_name || state.userInfo?.username || '用户',
  },

  actions: {
    setAuth(token, refreshToken) {
      this.token = token
      this.refreshToken = refreshToken
      localStorage.setItem('access_token', token)
      localStorage.setItem('refresh_token', refreshToken)
    },
    setUser(info) {
      this.userInfo = info
      localStorage.setItem('user_info', JSON.stringify(info))
    },
    async login(username, password) {
      const res = await authApi.login(username, password)
      this.setAuth(res.data.access_token, res.data.refresh_token)
      await this.fetchMe()
      return res
    },
    async fetchMe() {
      const res = await authApi.me()
      this.setUser(res.data)
      return res.data
    },
    logout() {
      this.token = ''
      this.refreshToken = ''
      this.userInfo = null
      localStorage.removeItem('access_token')
      localStorage.removeItem('refresh_token')
      localStorage.removeItem('user_info')
    },
  },
})
