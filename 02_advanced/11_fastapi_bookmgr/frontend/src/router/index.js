/**
 * 路由配置：带 RBAC 守卫
 */
import { createRouter, createWebHistory } from 'vue-router'
import { useUserStore } from '@/stores/user'

const routes = [
  {
    path: '/login',
    name: 'Login',
    component: () => import('@/views/Login.vue'),
    meta: { title: '登录', public: true },
  },
  {
    path: '/register',
    name: 'Register',
    component: () => import('@/views/Register.vue'),
    meta: { title: '注册', public: true },
  },
  {
    path: '/',
    component: () => import('@/layouts/MainLayout.vue'),
    redirect: '/dashboard',
    children: [
      {
        path: 'dashboard',
        name: 'Dashboard',
        component: () => import('@/views/Dashboard.vue'),
        meta: { title: '仪表盘', roles: ['admin', 'librarian', 'reader'] },
      },
      {
        path: 'books',
        name: 'Books',
        component: () => import('@/views/books/BookList.vue'),
        meta: { title: '图书管理', roles: ['admin', 'librarian', 'reader'] },
      },
      {
        path: 'categories',
        name: 'Categories',
        component: () => import('@/views/categories/CategoryList.vue'),
        meta: { title: '分类管理', roles: ['admin', 'librarian'] },
      },
      {
        path: 'borrows',
        name: 'Borrows',
        component: () => import('@/views/borrows/BorrowList.vue'),
        meta: { title: '借阅管理', roles: ['admin', 'librarian'] },
      },
      {
        path: 'my-borrows',
        name: 'MyBorrows',
        component: () => import('@/views/borrows/MyBorrows.vue'),
        meta: { title: '我的借阅', roles: ['admin', 'librarian', 'reader'] },
      },
      {
        path: 'users',
        name: 'Users',
        component: () => import('@/views/users/UserList.vue'),
        meta: { title: '用户管理', roles: ['admin'] },
      },
      {
        path: 'profile',
        name: 'Profile',
        component: () => import('@/views/Profile.vue'),
        meta: { title: '个人中心', roles: ['admin', 'librarian', 'reader'] },
      },
    ],
  },
  {
    path: '/:pathMatch(.*)*',
    redirect: '/dashboard',
  },
]

const router = createRouter({
  history: createWebHistory(),
  routes,
})

// 全局前置守卫
router.beforeEach(async (to) => {
  document.title = to.meta.title ? `${to.meta.title} · 企业级图书馆管理系统` : '企业级图书馆管理系统'

  const userStore = useUserStore()

  // 公开页面
  if (to.meta.public) {
    if (userStore.isLoggedIn && to.path === '/login') return '/dashboard'
    return true
  }

  // 未登录 → 登录页
  if (!userStore.isLoggedIn) {
    return { path: '/login', query: { redirect: to.fullPath } }
  }

  // 已登录但无用户信息 → 拉取
  if (!userStore.userInfo) {
    try {
      await userStore.fetchMe()
    } catch (e) {
      userStore.logout()
      return '/login'
    }
  }

  // 角色校验
  const roles = to.meta.roles
  if (roles && !roles.includes(userStore.role)) {
    return '/dashboard'
  }
  return true
})

export default router
