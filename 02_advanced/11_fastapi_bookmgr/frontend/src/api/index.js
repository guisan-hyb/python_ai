/** API 模块聚合导出 */
import request from './request'

// ============ 认证 ============
export const authApi = {
  register: (data) => request.post('/auth/register', data),
  login: (username, password) => {
    // OAuth2 表单登录
    const body = new URLSearchParams()
    body.append('username', username)
    body.append('password', password)
    return request.post('/auth/login', body, {
      headers: { 'Content-Type': 'application/x-www-form-urlencoded' }
    })
  },
  me: () => request.get('/auth/me'),
  changePassword: (data) => request.post('/auth/change-password', data),
}

// ============ 图书 ============
export const bookApi = {
  list: (params) => request.get('/books', { params }),
  detail: (id) => request.get(`/books/${id}`),
  create: (data) => request.post('/books', data),
  update: (id, data) => request.put(`/books/${id}`, data),
  remove: (id) => request.delete(`/books/${id}`),
}

// ============ 分类 ============
export const categoryApi = {
  list: (keyword = '') => request.get('/categories', { params: { keyword } }),
  create: (data) => request.post('/categories', data),
  update: (id, data) => request.put(`/categories/${id}`, data),
  remove: (id) => request.delete(`/categories/${id}`),
}

// ============ 借阅 ============
export const borrowApi = {
  borrow: (bookId) => request.post('/borrows', { book_id: bookId }),
  returnBook: (id) => request.post(`/borrows/${id}/return`),
  renew: (id) => request.post(`/borrows/${id}/renew`),
  list: (params) => request.get('/borrows', { params }),
  myList: (params) => request.get('/borrows/my', { params }),
}

// ============ 用户 ============
export const userApi = {
  list: (params) => request.get('/users', { params }),
  create: (data) => request.post('/users', data),
  update: (id, data) => request.put(`/users/${id}`, data),
  resetPassword: (id, newPassword) => request.post(`/users/${id}/reset-password`, { new_password: newPassword }),
  remove: (id) => request.delete(`/users/${id}`),
}

// ============ 统计 ============
export const statsApi = {
  dashboard: () => request.get('/stats/dashboard'),
}
