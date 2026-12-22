<template>
  <div class="page-container">
    <div class="page-header">
      <div class="page-title">
        <span class="title-bar"></span>
        <span>分类管理</span>
      </div>
      <el-button type="primary" :icon="Plus" @click="openCreate">新增分类</el-button>
    </div>

    <div class="glass-card">
      <div class="toolbar">
        <el-input
          v-model="keyword"
          placeholder="搜索分类名称"
          clearable
          style="width: 260px"
          :prefix-icon="Search"
          @keyup.enter="loadData"
          @clear="loadData"
        />
        <el-button type="primary" plain :icon="Search" @click="loadData">查询</el-button>
      </div>

      <el-table :data="list" v-loading="loading" stripe>
        <el-table-column prop="id" label="ID" width="80" align="center" />
        <el-table-column label="分类名称" min-width="160">
          <template #default="{ row }">
            <div class="cat-name">
              <el-icon><Collection /></el-icon>
              <span>{{ row.name }}</span>
            </div>
          </template>
        </el-table-column>
        <el-table-column prop="description" label="描述" min-width="260" show-overflow-tooltip>
          <template #default="{ row }">
            <span v-if="row.description" class="cat-desc">{{ row.description }}</span>
            <span v-else class="muted">-</span>
          </template>
        </el-table-column>
        <el-table-column label="图书数量" width="130" align="center">
          <template #default="{ row }">
            <el-tag effect="plain" round>{{ row.book_count }} 本</el-tag>
          </template>
        </el-table-column>
        <el-table-column label="操作" width="180" fixed="right">
          <template #default="{ row }">
            <el-button size="small" type="primary" plain :icon="Edit" @click="openEdit(row)">编辑</el-button>
            <el-button size="small" type="danger" plain :icon="Delete" @click="handleDelete(row)">删除</el-button>
          </template>
        </el-table-column>
      </el-table>
    </div>

    <el-dialog v-model="dialogVisible" :title="editing ? '编辑分类' : '新增分类'" width="440px" destroy-on-close>
      <div class="dialog-title">
        <el-icon><CollectionTag /></el-icon>
        <span>{{ editing ? '编辑分类信息' : '录入新分类' }}</span>
      </div>
      <el-form ref="formRef" :model="form" :rules="rules" label-width="90px" style="margin-top: 18px">
        <el-form-item label="分类名称" prop="name">
          <el-input v-model="form.name" placeholder="分类名称" maxlength="50" />
        </el-form-item>
        <el-form-item label="描述">
          <el-input v-model="form.description" type="textarea" :rows="3" maxlength="200" placeholder="分类说明(选填)" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="dialogVisible = false">取消</el-button>
        <el-button type="primary" :loading="saving" @click="handleSave">保存</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { onMounted, reactive, ref } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { Plus, Edit, Delete, Search, Collection, CollectionTag } from '@element-plus/icons-vue'
import { categoryApi } from '@/api'

const loading = ref(false)
const saving = ref(false)
const list = ref([])
const keyword = ref('')
const dialogVisible = ref(false)
const editing = ref(false)
const editingId = ref(null)
const formRef = ref()

const form = reactive({ name: '', description: '' })
const rules = {
  name: [{ required: true, message: '请输入分类名称', trigger: 'blur' }],
}

async function loadData() {
  loading.value = true
  try {
    const res = await categoryApi.list(keyword.value)
    list.value = res.data
  } finally {
    loading.value = false
  }
}

function openCreate() {
  editing.value = false
  editingId.value = null
  form.name = ''
  form.description = ''
  dialogVisible.value = true
}

function openEdit(row) {
  editing.value = true
  editingId.value = row.id
  form.name = row.name
  form.description = row.description
  dialogVisible.value = true
}

async function handleSave() {
  await formRef.value.validate()
  saving.value = true
  try {
    if (editing.value) {
      await categoryApi.update(editingId.value, { ...form })
      ElMessage.success('分类更新成功')
    } else {
      await categoryApi.create({ ...form })
      ElMessage.success('分类新增成功')
    }
    dialogVisible.value = false
    loadData()
  } finally {
    saving.value = false
  }
}

async function handleDelete(row) {
  await ElMessageBox.confirm(`确定删除分类「${row.name}」吗？`, '删除确认', {
    type: 'warning',
    confirmButtonText: '删除',
    confirmButtonClass: 'el-button--danger',
  })
  await categoryApi.remove(row.id)
  ElMessage.success('删除成功')
  loadData()
}

onMounted(loadData)
</script>

<style scoped>
.cat-name {
  display: flex;
  align-items: center;
  gap: 8px;
  font-weight: 500;
}
.cat-name .el-icon {
  color: var(--brand-primary);
}
.cat-desc {
  color: #5a6b85;
  font-size: 13px;
}
.muted {
  color: #b4bfd0;
}
</style>
