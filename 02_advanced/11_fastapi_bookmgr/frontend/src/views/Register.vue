<template>
  <div class="register-page">
    <div class="register-card">
      <div class="card-head">
        <div class="head-logo">
          <el-icon :size="22"><Reading /></el-icon>
        </div>
        <h2>创建读者账号</h2>
        <p>加入智慧图书馆，开启阅读之旅</p>
      </div>

      <el-form ref="formRef" :model="form" :rules="rules" size="large" label-position="top">
        <el-form-item label="用户名" prop="username">
          <el-input v-model="form.username" placeholder="3-50位字符" :prefix-icon="User" clearable />
        </el-form-item>
        <el-form-item label="真实姓名" prop="real_name">
          <el-input v-model="form.real_name" placeholder="请输入真实姓名" :prefix-icon="Postcard" clearable />
        </el-form-item>
        <el-form-item label="邮箱" prop="email">
          <el-input v-model="form.email" placeholder="example@mail.com" :prefix-icon="Message" clearable />
        </el-form-item>
        <div class="row-2">
          <el-form-item label="密码" prop="password">
            <el-input v-model="form.password" type="password" placeholder="至少6位" :prefix-icon="Lock" show-password />
          </el-form-item>
          <el-form-item label="手机号" prop="phone">
            <el-input v-model="form.phone" placeholder="选填" :prefix-icon="Iphone" clearable />
          </el-form-item>
        </div>

        <el-button type="primary" class="submit-btn" :loading="loading" @click="onSubmit">
          {{ loading ? '注册中…' : '注 册' }}
        </el-button>
        <div class="back-login">
          已有账号？<span @click="router.push('/login')">返回登录</span>
        </div>
      </el-form>
    </div>
  </div>
</template>

<script setup>
import { reactive, ref } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { User, Lock, Message, Postcard, Iphone } from '@element-plus/icons-vue'
import { authApi } from '@/api'

const router = useRouter()
const formRef = ref()
const loading = ref(false)

const form = reactive({
  username: '',
  password: '',
  real_name: '',
  email: '',
  phone: '',
})

const rules = {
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
    { required: true, message: '请输入密码', trigger: 'blur' },
    { min: 6, max: 64, message: '密码长度为6-64位', trigger: 'blur' },
  ],
}

async function onSubmit() {
  await formRef.value.validate()
  loading.value = true
  try {
    await authApi.register({ ...form })
    ElMessage.success('注册成功，请登录')
    router.push('/login')
  } catch (e) {
    // 拦截器已提示
  } finally {
    loading.value = false
  }
}
</script>

<style scoped>
.register-page {
  min-height: 100vh;
  display: flex;
  align-items: center;
  justify-content: center;
  background: linear-gradient(160deg, #0a1730 0%, #0f1f42 50%, #18336b 100%);
  padding: 40px 16px;
}
.register-card {
  width: 460px;
  background: #fff;
  border-radius: 16px;
  padding: 36px 40px 28px;
  box-shadow: 0 24px 80px rgba(0, 0, 0, 0.35);
}
.card-head {
  text-align: center;
  margin-bottom: 26px;
}
.head-logo {
  width: 52px;
  height: 52px;
  margin: 0 auto 12px;
  border-radius: 14px;
  background: linear-gradient(135deg, #2563eb, #1d4ed8);
  color: #fff;
  display: flex;
  align-items: center;
  justify-content: center;
  box-shadow: 0 8px 20px rgba(37, 99, 235, 0.4);
}
.card-head h2 {
  margin: 0 0 4px;
  font-size: 22px;
  color: #16233c;
}
.card-head p {
  margin: 0;
  color: #8a97ad;
  font-size: 13px;
}
.row-2 {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 14px;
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
  margin-top: 6px;
}
.back-login {
  margin-top: 18px;
  text-align: center;
  color: #8a97ad;
  font-size: 13px;
}
.back-login span {
  color: var(--brand-primary);
  cursor: pointer;
  font-weight: 500;
}
</style>
