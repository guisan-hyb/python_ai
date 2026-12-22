/**
 * 通用格式化工具
 */
export function formatDate(value) {
  if (!value) return '-'
  return String(value).slice(0, 10)
}

export function formatDateTime(value) {
  if (!value) return '-'
  return String(value).slice(0, 19).replace('T', ' ')
}

export function formatPrice(value) {
  return `¥${Number(value || 0).toFixed(2)}`
}

/** 借阅状态配置 */
export const BORROW_STATUS = {
  borrowed: { label: '借出中', type: 'primary' },
  overdue: { label: '已逾期', type: 'danger' },
  returned: { label: '已归还', type: 'success' },
  returned_late: { label: '逾期归还', type: 'warning' },
}

/** 用户角色配置 */
export const USER_ROLES = {
  admin: { label: '管理员', type: 'danger' },
  librarian: { label: '馆员', type: 'warning' },
  reader: { label: '读者', type: 'primary' },
}

/** 用户状态配置 */
export const USER_STATUS = {
  active: { label: '正常', type: 'success' },
  disabled: { label: '已禁用', type: 'info' },
}
