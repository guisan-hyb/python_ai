<template>
  <div class="page-container">
    <div class="page-header">
      <div class="page-title">
        <span class="title-bar"></span>
        <span>借阅管理</span>
        <el-tag size="small" effect="plain">{{ total }} 条</el-tag>
      </div>
    </div>

    <div class="glass-card">
      <div class="toolbar">
        <el-input
          v-model="query.keyword"
          placeholder="搜索书名 / 用户名 / ISBN"
          clearable
          style="width: 280px"
          :prefix-icon="Search"
          @keyup.enter="handleSearch"
          @clear="handleSearch"
        />
        <el-select v-model="query.status" placeholder="全部状态" clearable style="width: 140px" @change="handleSearch">
          <el-option v-for="(cfg, key) in BORROW_STATUS" :key="key" :label="cfg.label" :value="key" />
        </el-select>
        <el-button type="primary" plain :icon="Search" @click="handleSearch">查询</el-button>
        <el-button :icon="Refresh" @click="handleReset">重置</el-button>
      </div>

      <el-table :data="list" v-loading="loading" stripe>
        <el-table-column prop="id" label="ID" width="70" align="center" />
        <el-table-column label="读者" width="130">
          <template #default="{ row }">
            <div class="user-cell">
              <el-avatar :size="24" class="cell-avatar">{{ (row.username || '?').slice(0, 1).toUpperCase() }}</el-avatar>
              <span>{{ row.username }}</span>
            </div>
          </template>
        </el-table-column>
        <el-table-column label="图书" min-width="170" show-overflow-tooltip>
          <template #default="{ row }">
            <div class="book-cell">
              <span class="book-name">{{ row.book_name }}</span>
              <span class="isbn-text">{{ row.isbn }}</span>
            </div>
          </template>
        </el-table-column>
        <el-table-column label="借出日期" width="115" align="center">
          <template #default="{ row }">{{ row.borrow_date }}</template>
        </el-table-column>
        <el-table-column label="应还日期" width="115" align="center">
          <template #default="{ row }">
            <span :class="{ 'due-overdue': isOverdue(row) }">{{ row.due_date }}</span>
          </template>
        </el-table-column>
        <el-table-column label="归还日期" width="115" align="center">
          <template #default="{ row }">{{ row.return_date || '-' }}</template>
        </el-table-column>
        <el-table-column label="状态" width="100" align="center">
          <template #default="{ row }">
            <el-tag :type="BORROW_STATUS[row.status]?.type" size="small" effect="light">
              {{ BORROW_STATUS[row.status]?.label || row.status }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column label="罚款" width="90" align="right">
          <template #default="{ row }">
            <span v-if="row.fine_amount > 0" class="fine">¥{{ row.fine_amount.toFixed(2) }}</span>
            <span v-else class="muted">-</span>
          </template>
        </el-table-column>
        <el-table-column label="操作" width="170" fixed="right">
          <template #default="{ row }">
            <el-button
              v-if="['borrowed', 'overdue'].includes(row.status)"
              size="small"
              type="success"
              plain
              @click="handleReturn(row)"
            >
              还书
            </el-button>
            <el-button
              v-if="row.status === 'borrowed'"
              size="small"
              type="primary"
              plain
              :icon="RefreshRight"
              @click="handleRenew(row)"
            >
              续借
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
  </div>
</template>

<script setup>
import { onMounted, reactive, ref } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { Search, Refresh, RefreshRight } from '@element-plus/icons-vue'
import { borrowApi } from '@/api'
import { BORROW_STATUS } from '@/utils/format'

const loading = ref(false)
const list = ref([])
const total = ref(0)
const query = reactive({ page: 1, page_size: 10, keyword: '', status: '' })

function isOverdue(row) {
  return row.status === 'overdue' || (row.status === 'borrowed' && row.due_date < new Date().toISOString().slice(0, 10))
}

async function loadData() {
  loading.value = true
  try {
    const res = await borrowApi.list({ ...query })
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
  query.status = ''
  query.page = 1
  loadData()
}

async function handleReturn(row) {
  await ElMessageBox.confirm(`确认归还《${row.book_name}》(${row.username})？`, '还书确认', {
    type: 'info',
    confirmButtonText: '确认归还',
  })
  const res = await borrowApi.returnBook(row.id)
  const tip = res.data.fine_amount > 0 ? `归还成功，逾期罚款 ¥${res.data.fine_amount.toFixed(2)}` : '归还成功'
  ElMessage[res.data.fine_amount > 0 ? 'warning' : 'success'](tip)
  loadData()
}

async function handleRenew(row) {
  const res = await borrowApi.renew(row.id)
  ElMessage.success(`续借成功，应还日期 ${res.data.due_date}`)
  loadData()
}

onMounted(loadData)
</script>

<style scoped>
.user-cell {
  display: flex;
  align-items: center;
  gap: 8px;
}
.cell-avatar {
  background: linear-gradient(135deg, #2563eb, #1e40af);
  color: #fff;
  font-size: 12px;
  flex-shrink: 0;
}
.book-cell {
  display: flex;
  flex-direction: column;
  line-height: 1.4;
}
.book-name {
  font-weight: 500;
}
.isbn-text {
  font-family: Consolas, monospace;
  font-size: 12px;
  color: #8a97ad;
}
.due-overdue {
  color: #f43f5e;
  font-weight: 600;
}
.fine {
  color: #d97706;
  font-weight: 600;
}
.muted {
  color: #b4bfd0;
}
</style>
