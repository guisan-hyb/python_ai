<template>
  <div class="page-container">
    <div class="page-header">
      <div class="page-title">
        <span class="title-bar"></span>
        <span>用户管理</span>
        <el-tag size="small" effect="plain">{{ total }} 人</el-tag>
      </div>
      <el-button type="primary" :icon="Plus" @click="openCreate">新建用户</el-button>
    </div>

    <div class="glass-card">
      <div class="toolbar">
        <el-input
          v-model="query.keyword"
          placeholder="搜索用户名 / 姓名 / 邮箱"
          clearable
          style="width: 280px"
          :prefix-icon="Search"
          @keyup.enter="handleSearch"
          @clear="handleSearch"
        />
        <el-button type="primary" plain :icon="Search" @click="handleSearch">查询</el-button>
        <el-button :icon="Refresh" @click="handleReset">重置</el-button>
      </div>

      <el-table :data="list" v-loading="loading" stripe>
        <el-table-column prop="id" label="ID" width="70" align="center" />
        <el-table-column label="用户" min-width="150">
          <template #default="{ row }">
            <div class="user-cell">
              <el-avatar :size="30" class="cell-avatar">{{ row.real_name.slice(0, 1) || '?' }}</el-avatar>
              <div class="user-info">
                <span class="user-name">{{ row.real_name }}</span>
                <span class="user-username">@{{ row.username }}</span>
              </div>
            </div>
          </template>
        </el-table-column>
        <el-table-column prop="email" label="邮箱" min-width="170" show-overflow-tooltip />
        <el-table-column prop="phone" label="手机号" width="130">
          <template #default="{ row }">{{ row.phone || '-' }}</template>
        </el-table-column>
        <el-table-column label="角色" width="100" align="center">
          <template #default="{ row }">
            <el-tag :type="USER_ROLES[row.role]?.type" size="small">{{ USER_ROLES[row.role]?.label || row.role }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column label="状态" width="90" align="center">
          <template #default="{ row }">
            <el-tag :type="USER_STATUS[row.status]?.type" size="small" effect="plain">
              {{ USER_STATUS[row.status]?.label || row.status }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column label="最近登录" width="160" align="center">
          <template #default="{ row }">{{ formatDateTime(row.last_login_at) }}</template>
        </el-table-column>
        <el-table-column label="操作" width="260" fixed="right">
          <template #default="{ row }">
            <el-button size="small" type="primary" plain :icon="Edit" @click="openEdit(row)">编辑</el-button>
            <el-button size="small" type="warning" plain :icon="Key" @click="openReset(row)">重置密码</el-button>
            <el-button size="small" type="danger" plain :icon="Delete" @click="handleDelete(row)">删除</el-button>
          </template>
        </el-table-column>
      </el-table>

      <div class="table-pagination">
        <el-pagination
          v-model:current-page="query.page"
          v-model:page-size="query.page_size"
          :total="total"
          :page-sizes="[10, 20, 50]"
          layout="total, sizes, prev, pager, next, jumper"
          background
          @change="loadData"
        />
      </div>
    </div>

    <!-- 新建/编辑 -->
    <el-dialog v-model="dialogVisible" :title="editing ? '编辑用户' : '新建用户'" width="520px" destroy-on-close>
      <div class="dialog-title">
        <el-icon><UserFilled /></el-icon>
        <span>{{ editing ? '编辑用户信息' : '创建系统账号' }}</span>
      </div>
      <el-form ref="formRef" :model="form" :rules="formRules" label-width="90px" style="margin-top: 18px">
        <div class="form-grid">
          <el-form-item label="用户名" prop="username">
            <el-input v-model="form.username" :disabled="editing" maxlength="50" />
          </el-form-item>
          <el-form-item label="真实姓名" prop="real_name">
            <el-input v-model="form.real_name" maxlength="50" />
          </el-form-item>
          <el-form-item label="邮箱" prop="email">
            <el-input v-model="form.email" maxlength="120" />
          </el-form-item>
          <el-form-item label="手机号">
            <el-input v-model="form.phone" maxlength="20" />
          </el-form-item>
          <el-form-item v-if="!editing" label="初始密码" prop="password">
            <el-input v-model="form.password" type="password" show-password maxlength="64" />
          </el-form-item>
          <el-form-item label="角色" prop="role">
            <el-select v-model="form.role" style="width: 100%">
              <el-option label="管理员" value="admin" />
              <el-option label="馆员" value="librarian" />
              <el-option label="读者" value="reader" />
            </el-select>
          </el-form-item>
          <el-form-item v-if="editing" label="状态" prop="status">
            <el-select v-model="form.status" style="width: 100%">
              <el-option label="正常" value="active" />
              <el-option label="禁用" value="disabled" />
            </el-select>
          </el-form-item>
        </div>
      </el-form>
      <template #footer>
        <el-button @click="dialogVisible = false">取消</el-button>
        <el-button type="primary" :loading="saving" @click="handleSave">保存</el-button>
      </template>
    </el-dialog>

    <!-- 重置密码 -->
    <el-dialog v-model="resetVisible" title="重置密码" width="420px" destroy-on-close>
      <div class="dialog-title">
        <el-icon><Key /></el-icon>
        <span>为「{{ resetTarget?.username }}」重置密码</span>
      </div>
      <el-form ref="resetFormRef" :model="resetForm" :rules="resetRules" label-width="90px" style="margin-top: 18px">
        <el-form-item label="新密码" prop="new_password">
          <el-input v-model="resetForm.new_password" type="password" show-password placeholder="至少6位" maxlength="64" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="resetVisible = false">取消</el-button>
        <el-button type="warning" :loading="saving" @click="handleResetPassword">确认重置</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { onMounted, reactive, ref } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { Plus, Edit, Delete, Search, Refresh, Key, UserFilled } from '@element-plus/icons-vue'
import { userApi } from '@/api'
import { USER_ROLES, USER_STATUS, formatDateTime } from '@/utils/format'

const loading = ref(false)
const saving = ref(false)
const list = ref([])
const total = ref(0)
const query = reactive({ page: 1, page_size: 10, keyword: '' })

const dialogVisible = ref(false)
const editing = ref(false)
const editingId = ref(null)
const formRef = ref()

const resetVisible = ref(false)
const resetTarget = ref(null)
const resetFormRef = ref()
const resetForm = reactive({ new_password: '' })

const emptyForm = () => ({
  username: '',
  password: '',
  real_name: '',
  email: '',
  phone: '',
  role: 'reader',
  status: 'active',
})
const form = reactive(emptyForm())

const formRules = {
  username: [
    { required: true, message: '请输入用户名', trigger: 'blur' },
    { min: 3, max: 50, message: '用户名长度为3-50位', trigger: 'blur' },
  ],
  real_name: [{ required: true, message: '请输入真实姓名', trigger: 'blur' }],
  email: [
    { required: true, message: '请输入邮箱', trigger: 'blur' },
    { type: 'email', message: '邮箱格式不正确', trigger: 'blur' },
  ],
  password: [
    { required: true, message: '请输入初始密码', trigger: 'blur' },
    { min: 6, max: 64, message: '密码长度为6-64位', trigger: 'blur' },
  ],
  role: [{ required: true, message: '请选择角色', trigger: 'change' }],
}

const resetRules = {
  new_password: [
    { required: true, message: '请输入新密码', trigger: 'blur' },
    { min: 6, max: 64, message: '密码长度为6-64位', trigger: 'blur' },
  ],
}

async function loadData() {
  loading.value = true
  try {
    const res = await userApi.list({ ...query })
    list.value = res.data.list
    total.value = res.data.total
  } finally {
    loading.value = false
  }
}

function handleSearch() {
  query.page = 1
  loadData()
}
function handleReset() {
  query.keyword = ''
  query.page = 1
  loadData()
}

function openCreate() {
  editing.value = false
  editingId.value = null
  Object.assign(form, emptyForm())
  dialogVisible.value = true
}

function openEdit(row) {
  editing.value = true
  editingId.value = row.id
  Object.assign(form, {
    username: row.username,
    password: '',
    real_name: row.real_name,
    email: row.email,
    phone: row.phone,
    role: row.role,
    status: row.status,
  })
  dialogVisible.value = true
}

async function handleSave() {
  await formRef.value.validate()
  saving.value = true
  try {
    if (editing.value) {
      const payload = { real_name: form.real_name, email: form.email, phone: form.phone, role: form.role, status: form.status }
      await userApi.update(editingId.value, payload)
      ElMessage.success('用户更新成功')
    } else {
      const { status, ...payload } = form
      await userApi.create(payload)
      ElMessage.success('用户创建成功')
    }
    dialogVisible.value = false
    loadData()
  } finally {
    saving.value = false
  }
}

function openReset(row) {
  resetTarget.value = row
  resetForm.new_password = ''
  resetVisible.value = true
}

async function handleResetPassword() {
  await resetFormRef.value.validate()
  saving.value = true
  try {
    await userApi.resetPassword(resetTarget.value.id, resetForm.new_password)
    ElMessage.success('密码已重置')
    resetVisible.value = false
  } finally {
    saving.value = false
  }
}

async function handleDelete(row) {
  await ElMessageBox.confirm(`确定删除用户「${row.username}」吗？其借阅记录将一并删除。`, '删除确认', {
    type: 'warning',
    confirmButtonText: '删除',
    confirmButtonClass: 'el-button--danger',
  })
  await userApi.remove(row.id)
  ElMessage.success('删除成功')
  if (list.value.length === 1 && query.page > 1) query.page -= 1
  loadData()
}

onMounted(loadData)
</script>

<style scoped>
.user-cell {
  display: flex;
  align-items: center;
  gap: 10px;
}
.cell-avatar {
  background: linear-gradient(135deg, #2563eb, #1e40af);
  color: #fff;
  font-weight: 700;
  flex-shrink: 0;
}
.user-info {
  display: flex;
  flex-direction: column;
  line-height: 1.35;
}
.user-name {
  font-weight: 500;
}
.user-username {
  font-size: 12px;
  color: #8a97ad;
}
.form-grid {
  display: grid;
  grid-template-columns: 1fr 1fr;
  column-gap: 16px;
}
</style>
