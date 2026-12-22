<template>
  <div class="main-layout">
    <!-- 侧边栏 -->
    <aside class="sidebar" :class="{ collapsed }">
      <div class="logo">
        <div class="logo-icon">
          <el-icon :size="22"><Reading /></el-icon>
        </div>
        <transition name="fade">
          <div v-if="!collapsed" class="logo-text">
            <span class="logo-title">智慧图书馆</span>
            <span class="logo-sub">Library Manager</span>
          </div>
        </transition>
      </div>

      <el-scrollbar class="menu-scroll">
        <el-menu
          :default-active="activeMenu"
          :collapse="collapsed"
          :collapse-transition="false"
          background-color="transparent"
          text-color="#a7b8d4"
          active-text-color="#ffffff"
          router
          class="side-menu"
        >
          <el-menu-item v-for="item in visibleMenus" :key="item.path" :index="item.path">
            <el-icon><component :is="item.icon" /></el-icon>
            <template #title>{{ item.title }}</template>
          </el-menu-item>
        </el-menu>
      </el-scrollbar>

      <div class="sidebar-footer">
        <div class="user-mini" v-if="!collapsed">
          <el-avatar :size="34" class="mini-avatar">{{ store.displayName.slice(0, 1) }}</el-avatar>
          <div class="mini-info">
            <span class="mini-name">{{ store.displayName }}</span>
            <span class="mini-role">{{ roleLabel }}</span>
          </div>
        </div>
      </div>
    </aside>

    <!-- 主区域 -->
    <div class="main-area">
      <header class="topbar">
        <div class="topbar-left">
          <el-icon class="collapse-btn" :size="20" @click="collapsed = !collapsed">
            <Expand v-if="collapsed" />
            <Fold v-else />
          </el-icon>
          <el-breadcrumb separator="/">
            <el-breadcrumb-item :to="{ path: '/dashboard' }">首页</el-breadcrumb-item>
            <el-breadcrumb-item>{{ currentTitle }}</el-breadcrumb-item>
          </el-breadcrumb>
        </div>

        <div class="topbar-right">
          <el-tag v-if="store.isAdmin" effect="dark" type="danger" round class="role-tag">管理员</el-tag>
          <el-tag v-else-if="store.isLibrarian" effect="dark" type="warning" round class="role-tag">馆员</el-tag>
          <el-dropdown trigger="click" @command="onCommand">
            <div class="user-entry">
              <el-avatar :size="32" class="head-avatar">{{ store.displayName.slice(0, 1) }}</el-avatar>
              <span class="user-name">{{ store.displayName }}</span>
              <el-icon><ArrowDown /></el-icon>
            </div>
            <template #dropdown>
              <el-dropdown-menu>
                <el-dropdown-item command="profile">
                  <el-icon><User /></el-icon>个人中心
                </el-dropdown-item>
                <el-dropdown-item command="logout" divided>
                  <el-icon><SwitchButton /></el-icon>退出登录
                </el-dropdown-item>
              </el-dropdown-menu>
            </template>
          </el-dropdown>
        </div>
      </header>

      <main class="content">
        <router-view v-slot="{ Component }">
          <transition name="fade-slide" mode="out-in">
            <component :is="Component" />
          </transition>
        </router-view>
      </main>
    </div>
  </div>
</template>

<script setup>
import { computed, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessageBox } from 'element-plus'
import { useUserStore } from '@/stores/user'
import { USER_ROLES } from '@/utils/format'

const route = useRoute()
const router = useRouter()
const store = useUserStore()
const collapsed = ref(false)

const MENUS = [
  { path: '/dashboard', title: '仪表盘', icon: 'Odometer', roles: ['admin', 'librarian', 'reader'] },
  { path: '/books', title: '图书管理', icon: 'Notebook', roles: ['admin', 'librarian', 'reader'] },
  { path: '/categories', title: '分类管理', icon: 'Collection', roles: ['admin', 'librarian'] },
  { path: '/borrows', title: '借阅管理', icon: 'Tickets', roles: ['admin', 'librarian'] },
  { path: '/my-borrows', title: '我的借阅', icon: 'Reading', roles: ['admin', 'librarian', 'reader'] },
  { path: '/users', title: '用户管理', icon: 'UserFilled', roles: ['admin'] },
  { path: '/profile', title: '个人中心', icon: 'Setting', roles: ['admin', 'librarian', 'reader'] },
]

const visibleMenus = computed(() => MENUS.filter((m) => m.roles.includes(store.role)))
const activeMenu = computed(() => route.path)
const currentTitle = computed(() => route.meta.title || '')
const roleLabel = computed(() => USER_ROLES[store.role]?.label || '')

async function onCommand(cmd) {
  if (cmd === 'profile') {
    router.push('/profile')
  } else if (cmd === 'logout') {
    await ElMessageBox.confirm('确定要退出登录吗？', '提示', { type: 'warning' })
    store.logout()
    router.push('/login')
  }
}
</script>

<style scoped>
.main-layout {
  display: flex;
  height: 100vh;
  overflow: hidden;
}

/* ---------- 侧边栏 ---------- */
.sidebar {
  width: var(--sidebar-width);
  background: var(--sidebar-bg);
  display: flex;
  flex-direction: column;
  transition: width 0.25s ease;
  flex-shrink: 0;
}
.sidebar.collapsed {
  width: 64px;
}

.logo {
  height: 64px;
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 0 18px;
  border-bottom: 1px solid rgba(255, 255, 255, 0.08);
  overflow: hidden;
  white-space: nowrap;
}
.logo-icon {
  width: 36px;
  height: 36px;
  border-radius: 10px;
  background: linear-gradient(135deg, #2563eb, #1d4ed8);
  display: flex;
  align-items: center;
  justify-content: center;
  color: #fff;
  box-shadow: 0 4px 12px rgba(37, 99, 235, 0.45);
  flex-shrink: 0;
}
.logo-text {
  display: flex;
  flex-direction: column;
  line-height: 1.2;
}
.logo-title {
  color: #fff;
  font-size: 16px;
  font-weight: 700;
  letter-spacing: 1px;
}
.logo-sub {
  color: #6d82a8;
  font-size: 11px;
  letter-spacing: 2px;
}

.menu-scroll {
  flex: 1;
  margin-top: 8px;
}
.side-menu {
  border-right: none;
  padding: 0 10px;
}
.side-menu :deep(.el-menu-item) {
  height: 46px;
  margin-bottom: 4px;
  border-radius: 10px;
  font-size: 14px;
}
.side-menu :deep(.el-menu-item:hover) {
  background: var(--sidebar-item-hover);
  color: #fff;
}
.side-menu :deep(.el-menu-item.is-active) {
  background: linear-gradient(90deg, rgba(37, 99, 235, 0.95), rgba(37, 99, 235, 0.55));
  box-shadow: 0 4px 14px rgba(37, 99, 235, 0.35);
  font-weight: 600;
}

.sidebar-footer {
  padding: 14px 16px;
  border-top: 1px solid rgba(255, 255, 255, 0.08);
}
.user-mini {
  display: flex;
  align-items: center;
  gap: 10px;
}
.mini-avatar {
  background: linear-gradient(135deg, #f5c542, #d4a11e);
  color: #1e293b;
  font-weight: 700;
  flex-shrink: 0;
}
.mini-info {
  display: flex;
  flex-direction: column;
  line-height: 1.25;
  overflow: hidden;
}
.mini-name {
  color: #e6ecf7;
  font-size: 13px;
  font-weight: 600;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}
.mini-role {
  color: #7e92b8;
  font-size: 11px;
}

/* ---------- 主区域 ---------- */
.main-area {
  flex: 1;
  display: flex;
  flex-direction: column;
  min-width: 0;
  background: var(--content-bg);
}

.topbar {
  height: 64px;
  background: #ffffff;
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 0 24px;
  box-shadow: 0 1px 4px rgba(23, 43, 77, 0.06);
  position: relative;
  z-index: 10;
}
.topbar-left {
  display: flex;
  align-items: center;
  gap: 16px;
}
.collapse-btn {
  cursor: pointer;
  color: #5a6b85;
  transition: color 0.2s;
}
.collapse-btn:hover {
  color: var(--brand-primary);
}
.role-tag {
  margin-right: 6px;
}
.topbar-right {
  display: flex;
  align-items: center;
}
.user-entry {
  display: flex;
  align-items: center;
  gap: 8px;
  cursor: pointer;
  padding: 4px 10px;
  border-radius: 20px;
  transition: background 0.2s;
  color: #44546f;
  outline: none;
}
.user-entry:hover {
  background: #f2f6fc;
}
.head-avatar {
  background: linear-gradient(135deg, #2563eb, #1e40af);
  color: #fff;
  font-weight: 700;
}
.user-name {
  font-size: 14px;
  font-weight: 500;
}

.content {
  flex: 1;
  overflow-y: auto;
  padding-bottom: 24px;
}
</style>
