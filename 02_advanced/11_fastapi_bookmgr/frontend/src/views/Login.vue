<template>
  <div class="login-page">
    <!-- 左侧品牌区 -->
    <div class="brand-panel">
      <div class="deco deco-1"></div>
      <div class="deco deco-2"></div>
      <div class="deco deco-3"></div>

      <div class="brand-content">
        <div class="brand-logo">
          <el-icon :size="30"><Reading /></el-icon>
          <span>智慧图书馆</span>
        </div>
        <h1 class="brand-title">企业级图书馆<br />管理系统</h1>
        <p class="brand-desc">
          覆盖图书采编、借阅流通、逾期罚款、<br />
          读者与馆员协同的全流程数字化管理平台
        </p>
        <ul class="feature-list">
          <li><el-icon><CircleCheckFilled /></el-icon> 图书全生命周期管理</li>
          <li><el-icon><CircleCheckFilled /></el-icon> 借阅 · 续借 · 归还 · 逾期自动计费</li>
          <li><el-icon><CircleCheckFilled /></el-icon> 多角色权限与数据看板</li>
        </ul>
      </div>
      <div class="brand-footer">© 2025 Library Manager · 企业级解决方案</div>
    </div>

    <!-- 右侧表单区 -->
    <div class="form-panel">
      <div class="form-card">
        <h2 class="form-title">欢迎回来</h2>
        <p class="form-sub">登录您的图书馆管理账号</p>

        <el-form ref="formRef" :model="form" :rules="rules" size="large" @keyup.enter="onSubmit">
          <el-form-item prop="username">
            <el-input v-model="form.username" placeholder="用户名" :prefix-icon="User" clearable />
          </el-form-item>
          <el-form-item prop="password">
            <el-input
              v-model="form.password"
              type="password"
              placeholder="密码"
              :prefix-icon="Lock"
              show-password
            />
          </el-form-item>

          <div class="form-options">
            <el-checkbox v-model="remember">记住我</el-checkbox>
            <span class="forgot-link">忘记密码？请联系管理员</span>
          </div>

          <el-button type="primary" class="submit-btn" :loading="loading" @click="onSubmit">
            {{ loading ? '登录中…' : '登 录' }}
          </el-button>
        </el-form>

        <div class="divider"><span>还没有账号？</span></div>
        <el-button class="register-btn" plain @click="router.push('/register')">
          注册新账号
        </el-button>

        <div class="demo-tip">
          <el-icon><InfoFilled /></el-icon>
          <span>演示账号：admin / admin123456</span>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { reactive, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { User, Lock } from '@element-plus/icons-vue'
import { useUserStore } from '@/stores/user'

const router = useRouter()
const route = useRoute()
const store = useUserStore()

const formRef = ref()
const loading = ref(false)
const remember = ref(true)

const form = reactive({
  username: '',
  password: '',
})

const rules = {
  username: [{ required: true, message: '请输入用户名', trigger: 'blur' }],
  password: [{ required: true, message: '请输入密码', trigger: 'blur' }],
}

async function onSubmit() {
  await formRef.value.validate()
  loading.value = true
  try {
    await store.login(form.username, form.password)
    ElMessage.success(`欢迎回来，${store.displayName}`)
    const redirect = route.query.redirect
    router.push(typeof redirect === 'string' ? redirect : '/dashboard')
  } catch (e) {
    // 错误提示由拦截器统一处理
  } finally {
    loading.value = false
  }
}
</script>

<style scoped>
.login-page {
  display: flex;
  height: 100vh;
  width: 100%;
}

/* ---------- 左侧品牌区 ---------- */
.brand-panel {
  position: relative;
  flex: 1.25;
  background: linear-gradient(160deg, #0a1730 0%, #0f1f42 45%, #18336b 100%);
  color: #fff;
  overflow: hidden;
  display: flex;
  flex-direction: column;
  justify-content: center;
  padding: 0 8%;
}
.deco {
  position: absolute;
  border-radius: 50%;
  background: radial-gradient(circle, rgba(37, 99, 235, 0.35), transparent 70%);
  filter: blur(2px);
}
.deco-1 {
  width: 480px;
  height: 480px;
  top: -140px;
  right: -120px;
}
.deco-2 {
  width: 360px;
  height: 360px;
  bottom: -100px;
  left: -100px;
  background: radial-gradient(circle, rgba(245, 197, 66, 0.18), transparent 70%);
}
.deco-3 {
  width: 220px;
  height: 220px;
  bottom: 18%;
  right: 12%;
  background: radial-gradient(circle, rgba(255, 255, 255, 0.08), transparent 70%);
}

.brand-logo {
  display: flex;
  align-items: center;
  gap: 10px;
  font-size: 20px;
  font-weight: 700;
  letter-spacing: 1px;
  margin-bottom: 48px;
  position: relative;
  z-index: 2;
}
.brand-logo .el-icon {
  color: #f5c542;
}
.brand-title {
  font-size: 42px;
  line-height: 1.35;
  margin: 0 0 18px;
  font-weight: 700;
  position: relative;
  z-index: 2;
  letter-spacing: 2px;
}
.brand-desc {
  color: #9db2d8;
  font-size: 15px;
  line-height: 1.9;
  margin: 0 0 32px;
  position: relative;
  z-index: 2;
}
.feature-list {
  list-style: none;
  padding: 0;
  margin: 0;
  position: relative;
  z-index: 2;
}
.feature-list li {
  display: flex;
  align-items: center;
  gap: 10px;
  color: #c7d4ee;
  font-size: 14px;
  margin-bottom: 14px;
}
.feature-list .el-icon {
  color: #f5c542;
}
.brand-footer {
  position: absolute;
  bottom: 28px;
  left: 8%;
  color: #5f74a0;
  font-size: 12px;
  z-index: 2;
}

/* ---------- 右侧表单区 ---------- */
.form-panel {
  flex: 1;
  display: flex;
  align-items: center;
  justify-content: center;
  background: #f4f7fc;
  position: relative;
}
.form-card {
  width: 380px;
  background: #fff;
  border-radius: 16px;
  padding: 42px 38px 32px;
  box-shadow: 0 20px 60px rgba(23, 43, 77, 0.12);
}
.form-title {
  margin: 0 0 6px;
  font-size: 26px;
  font-weight: 700;
  color: #16233c;
}
.form-sub {
  margin: 0 0 28px;
  color: #8a97ad;
  font-size: 14px;
}
.form-options {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 20px;
}
.forgot-link {
  color: #8a97ad;
  font-size: 12px;
  cursor: pointer;
}
.forgot-link:hover {
  color: var(--brand-primary);
}
.submit-btn {
  width: 100%;
  height: 44px;
  font-size: 15px;
  letter-spacing: 6px;
  font-weight: 600;
  border-radius: 10px;
  background: linear-gradient(90deg, #2563eb, #1d4ed8);
  border: none;
  box-shadow: 0 6px 18px rgba(37, 99, 235, 0.35);
}
.submit-btn:hover {
  opacity: 0.92;
}
.divider {
  display: flex;
  align-items: center;
  gap: 12px;
  margin: 24px 0 16px;
  color: #b4bfd0;
  font-size: 12px;
}
.divider::before,
.divider::after {
  content: '';
  flex: 1;
  height: 1px;
  background: #e9eef6;
}
.register-btn {
  width: 100%;
  border-radius: 10px;
}
.demo-tip {
  margin-top: 22px;
  padding: 10px 12px;
  background: #f0f6ff;
  border-radius: 8px;
  color: #4a76c9;
  font-size: 12px;
  display: flex;
  align-items: center;
  gap: 6px;
}
</style>
