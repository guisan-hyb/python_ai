<template>
  <div class="page-container">
    <div class="page-header">
      <div class="page-title">
        <span class="title-bar"></span>
        <span>图书管理</span>
        <el-tag size="small" effect="plain">{{ total }} 种</el-tag>
      </div>
      <div v-if="store.canManage" class="header-actions">
        <el-button type="primary" :icon="Plus" @click="openCreate">新增图书</el-button>
      </div>
    </div>

    <div class="glass-card">
      <div class="toolbar">
        <el-input
          v-model="query.keyword"
          placeholder="搜索书名 / 作者 / ISBN"
          clearable
          style="width: 280px"
          :prefix-icon="Search"
          @keyup.enter="handleSearch"
          @clear="handleSearch"
        />
        <el-select v-model="query.category_id" placeholder="全部分类" clearable style="width: 180px" @change="handleSearch">
          <el-option v-for="c in categories" :key="c.id" :label="c.name" :value="c.id" />
        </el-select>
        <el-button type="primary" plain :icon="Search" @click="handleSearch">查询</el-button>
        <el-button :icon="Refresh" @click="handleReset">重置</el-button>
      </div>

      <el-table :data="list" v-loading="loading" stripe>
        <el-table-column prop="id" label="ID" width="70" align="center" />
        <el-table-column prop="isbn" label="ISBN" width="150">
          <template #default="{ row }">
            <span class="isbn-text">{{ row.isbn }}</span>
          </template>
        </el-table-column>
        <el-table-column prop="name" label="书名" min-width="170" show-overflow-tooltip>
          <template #default="{ row }">
            <div class="book-name">
              <span class="book-dot"></span>
              {{ row.name }}
            </div>
          </template>
        </el-table-column>
        <el-table-column prop="author" label="作者" min-width="110" show-overflow-tooltip />
        <el-table-column prop="publisher" label="出版社" min-width="120" show-overflow-tooltip />
        <el-table-column label="分类" width="100" align="center">
          <template #default="{ row }">
            <el-tag v-if="row.category_name" size="small" effect="plain">{{ row.category_name }}</el-tag>
            <span v-else class="muted">-</span>
          </template>
        </el-table-column>
        <el-table-column label="价格" width="90" align="right">
          <template #default="{ row }">
            <span class="price">{{ formatPrice(row.price) }}</span>
          </template>
        </el-table-column>
        <el-table-column label="库存" width="140">
          <template #default="{ row }">
            <div class="stock-cell">
              <el-progress
                :percentage="stockPercent(row)"
                :stroke-width="8"
                :color="row.available_stock > 0 ? '#2563eb' : '#f43f5e'"
              />
              <span class="stock-text">{{ row.available_stock }}/{{ row.total_stock }}</span>
            </div>
          </template>
        </el-table-column>
        <el-table-column label="操作" width="230" fixed="right">
          <template #default="{ row }">
            <el-button
              v-if="!store.canManage && row.available_stock > 0"
              size="small"
              type="primary"
              plain
              :icon="Tickets"
              @click="handleBorrow(row)"
            >
              借书
            </el-button>
            <el-button
              v-if="store.canManage"
              size="small"
              type="primary"
              plain
              :icon="Edit"
              @click="openEdit(row)"
            >
              编辑
            </el-button>
            <el-button
              v-if="store.canManage"
              size="small"
              type="danger"
              plain
              :icon="Delete"
              @click="handleDelete(row)"
            >
              删除
            </el-button>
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

    <!-- 新增/编辑弹窗 -->
    <el-dialog
      v-model="dialogVisible"
      :title="editing ? '编辑图书' : '新增图书'"
      width="620px"
      destroy-on-close
    >
      <div class="dialog-title">
        <el-icon><Notebook /></el-icon>
        <span>{{ editing ? '编辑图书信息' : '录入新图书信息' }}</span>
      </div>
      <el-form ref="formRef" :model="form" :rules="formRules" label-width="90px" style="margin-top: 18px">
        <div class="form-grid">
          <el-form-item label="ISBN" prop="isbn">
            <el-input v-model="form.isbn" placeholder="10-20位" maxlength="20" />
          </el-form-item>
          <el-form-item label="书名" prop="name">
            <el-input v-model="form.name" placeholder="书名" maxlength="100" />
          </el-form-item>
          <el-form-item label="作者" prop="author">
            <el-input v-model="form.author" placeholder="作者" maxlength="100" />
          </el-form-item>
          <el-form-item label="出版社">
            <el-input v-model="form.publisher" placeholder="出版社" maxlength="100" />
          </el-form-item>
          <el-form-item label="分类">
            <el-select v-model="form.category_id" placeholder="选择分类" clearable style="width: 100%">
              <el-option v-for="c in categories" :key="c.id" :label="c.name" :value="c.id" />
            </el-select>
          </el-form-item>
          <el-form-item label="出版日期">
            <el-date-picker v-model="form.publish_date" type="date" placeholder="选择日期" value-format="YYYY-MM-DD" style="width: 100%" />
          </el-form-item>
          <el-form-item label="价格(元)" prop="price">
            <el-input-number v-model="form.price" :min="0.01" :precision="2" :step="1" style="width: 100%" />
          </el-form-item>
          <el-form-item label="馆藏总量" prop="total_stock">
            <el-input-number v-model="form.total_stock" :min="1" :max="9999" style="width: 100%" />
          </el-form-item>
        </div>
        <el-form-item label="封面URL">
          <el-input v-model="form.cover_url" placeholder="图书封面图片地址(选填)" />
        </el-form-item>
        <el-form-item label="简介">
          <el-input v-model="form.description" type="textarea" :rows="3" maxlength="2000" show-word-limit placeholder="图书内容简介" />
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
import { Plus, Edit, Delete, Search, Refresh, Tickets, Notebook } from '@element-plus/icons-vue'
import { bookApi, categoryApi, borrowApi } from '@/api'
import { useUserStore } from '@/stores/user'
import { formatPrice } from '@/utils/format'

const store = useUserStore()
const loading = ref(false)
const saving = ref(false)
const list = ref([])
const total = ref(0)
const categories = ref([])

const query = reactive({ page: 1, page_size: 10, keyword: '', category_id: null })

const dialogVisible = ref(false)
const editing = ref(false)
const editingId = ref(null)
const formRef = ref()

const emptyForm = () => ({
  isbn: '',
  name: '',
  author: '',
  publisher: '',
  publish_date: null,
  price: 0,
  category_id: null,
  total_stock: 1,
  cover_url: '',
  description: '',
})
const form = reactive(emptyForm())

const formRules = {
  isbn: [
    { required: true, message: '请输入ISBN', trigger: 'blur' },
    { min: 10, max: 20, message: 'ISBN长度为10-20位', trigger: 'blur' },
  ],
  name: [{ required: true, message: '请输入书名', trigger: 'blur' }],
  author: [{ required: true, message: '请输入作者', trigger: 'blur' }],
  price: [{ required: true, message: '请输入价格', trigger: 'blur' }],
}

function stockPercent(row) {
  return row.total_stock ? Math.round((row.available_stock / row.total_stock) * 100) : 0
}

async function loadData() {
  loading.value = true
  try {
    const res = await bookApi.list({ ...query })
    list.value = res.data.list
    total.value = res.data.total
  } finally {
    loading.value = false
  }
}

async function loadCategories() {
  const res = await categoryApi.list()
  categories.value = res.data
}

function handleSearch() {
  query.page = 1
  loadData()
}
function handleReset() {
  query.keyword = ''
  query.category_id = null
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
    isbn: row.isbn,
    name: row.name,
    author: row.author,
    publisher: row.publisher,
    publish_date: row.publish_date,
    price: row.price,
    category_id: row.category_id,
    total_stock: row.total_stock,
    cover_url: row.cover_url,
    description: row.description,
  })
  dialogVisible.value = true
}

async function handleSave() {
  await formRef.value.validate()
  saving.value = true
  try {
    const payload = { ...form }
    if (editing.value) {
      await bookApi.update(editingId.value, payload)
      ElMessage.success('图书更新成功')
    } else {
      await bookApi.create(payload)
      ElMessage.success('图书新增成功')
    }
    dialogVisible.value = false
    loadData()
  } finally {
    saving.value = false
  }
}

async function handleBorrow(row) {
  await ElMessageBox.confirm(`确定借阅《${row.name}》吗？借期最长30天。`, '借书确认', {
    type: 'info',
    confirmButtonText: '确认借阅',
  })
  const res = await borrowApi.borrow(row.id)
  ElMessage.success(`借阅成功，应还日期 ${res.data.due_date}`)
  loadData()
}

async function handleDelete(row) {
  await ElMessageBox.confirm(`确定删除图书《${row.name}》吗？此操作不可恢复。`, '删除确认', {
    type: 'warning',
    confirmButtonText: '删除',
    confirmButtonClass: 'el-button--danger',
  })
  await bookApi.remove(row.id)
  ElMessage.success('删除成功')
  if (list.value.length === 1 && query.page > 1) query.page -= 1
  loadData()
}

onMounted(() => {
  loadData()
  loadCategories()
})
</script>

<style scoped>
.header-actions {
  display: flex;
  gap: 10px;
}
.isbn-text {
  font-family: Consolas, monospace;
  color: #5a6b85;
  font-size: 13px;
}
.book-name {
  display: flex;
  align-items: center;
  gap: 8px;
  font-weight: 500;
}
.book-dot {
  width: 8px;
  height: 8px;
  border-radius: 50%;
  background: linear-gradient(135deg, #2563eb, #60a5fa);
  flex-shrink: 0;
}
.price {
  color: #d97706;
  font-weight: 600;
}
.stock-cell {
  display: flex;
  align-items: center;
  gap: 8px;
}
.stock-cell .el-progress {
  flex: 1;
}
.stock-text {
  font-size: 12px;
  color: #5a6b85;
  white-space: nowrap;
}
.muted {
  color: #b4bfd0;
}
.form-grid {
  display: grid;
  grid-template-columns: 1fr 1fr;
  column-gap: 16px;
}
</style>
