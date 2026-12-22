<template>
  <div class="page-container">
    <div class="page-header">
      <div class="page-title">
        <span class="title-bar"></span>
        <span>个人中心</span>
      </div>
    </div>

    <div class="profile-grid">
      <!-- 个人信息卡 -->
      <div class="glass-card profile-card">
        <div class="profile-cover"></div>
        <div class="profile-body">
          <el-avatar :size="84" class="profile-avatar">{{ store.displayName.slice(0, 1) }}</el-avatar>
          <h3 class="profile-name">{{ store.userInfo?.real_name }}</h3>
          <div class="profile-tags">
            <el-tag :type="USER_ROLES[store.role]?.type" effect="dark" round>{{ USER_ROLES[store.role]?.label }}</el-tag>
            <el-tag v-if="store.userInfo?.status === 'active'" type="success" effect="plain" round>账号正常</el-tag>
          </div>

          <el-descriptions :column="1" class="profile-info">
            <el-descriptions-item label="用户名">{{ store.userInfo?.username }}</el-descriptions-item>
            <el-descriptions-item label="邮箱">{{ store.userInfo?.email }}</el-descriptions-item>
            <el-descriptions-item label="手机号">{{ store.userInfo?.phone || '-' }}</el-descriptions-item>
            <el-descriptions-item label="注册时间">{{ formatDateTime(store.userInfo?.created_at) }}</el-descriptions-item>
            <el-descriptions-item label="最近登录">{{ formatDateTime(store.userInfo?.last_login_at) }}</el-descriptions-item>
          </el-descriptions>
        </div>
      </div>

      <!-- 修改密码卡 -->
      <div class="glass-card pwd-card">
        <div class="dialog-title">
          <el-icon><Key /></el-icon>
          <span>修改密码</span>
        </div>
        <el-form ref="pwdFormRef" :model="pwdForm" :rules="pwdRules" label-width="90px" style="margin-top: 22px">
          <el-form-item label="原密码" prop="old_password">
            <el-input v-model="pwdForm.old_password" type="password" show-password placeholder="请输入原密码" />
          </el-form-item>
          <el-form-item label="新密码" prop="new_password">
            <el-input v-model="pwdForm.new_password" type="password" show-password placeholder="至少6位" />
          </el-form-item>
          <el-form-item label="确认密码" prop="confirm_password">
            <el-input v-model="pwdForm.confirm_password" type="password" show-password placeholder="再次输入新密码" />
          </el-form-item>
          <el-form-item>
            <el-button type="primary" :loading="saving" @click="handleChangePwd">确认修改</el-button>
          </el-form-item>
        </el-form>

        <div class="pwd-tip">
          <el-icon><InfoFilled /></el-icon>
          <span>为保证账号安全，建议定期更换密码，并避免与其他网站使用相同密码。</span>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { reactive, ref } from 'vue'
import { ElMessage } from 'element-plus'
import { Key } from '@element-plus/icons-vue'
import { authApi } from '@/api'
import { useUserStore } from '@/stores/user'
import { USER_ROLES, formatDateTime } from '@/utils/format'

const store = useUserStore()
const pwdFormRef = ref()
const saving = ref(false)

const pwdForm = reactive({
  old_password: '',
  new_password: '',
  confirm_password: '',
})

const pwdRules = {
  old_password: [{ required: true, message: '请输入原密码', trigger: 'blur' }],
  new_password: [
    { required: true, message: '请输入新密码', trigger: 'blur' },
    { min: 6, max: 64, message: '密码长度为6-64位', trigger: 'blur' },
  ],
  confirm_password: [
    { required: true, message: '请再次输入新密码', trigger: 'blur' },
    {
      validator: (rule, value, callback) => {
        if (value !== pwdForm.new_password) callback(new Error('两次输入的密码不一致'))
        else callback()
      },
      trigger: 'blur',
    },
  ],
}

async function handleChangePwd() {
  await pwdFormRef.value.validate()
  saving.value = true
  try {
    await authApi.changePassword({
      old_password: pwdForm.old_password,
      new_password: pwdForm.new_password,
    })
    ElMessage.success('密码修改成功，请重新登录')
    store.logout()
    location.href = '/login'
  } finally {
    saving.value = false
  }
}
</script>

<style scoped>
.profile-grid {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 20px;
}
.profile-card {
  overflow: hidden;
  position: relative;
}
.profile-cover {
  height: 120px;
  background: linear-gradient(120deg, #12315f 0%, #1d4ed8 60%, #2563eb 100%);
}
.profile-body {
  padding: 0 28px 28px;
  margin-top: -46px;
  text-align: center;
}
.profile-avatar {
  background: linear-gradient(135deg, #f5c542, #d4a11e);
  color: #1e293b;
  font-size: 32px;
  font-weight: 700;
  border: 4px solid #fff;
  box-shadow: 0 8px 24px rgba(23, 43, 77, 0.18);
}
.profile-name {
  margin: 14px 0 8px;
  font-size: 22px;
  color: #16233c;
}
.profile-tags {
  display: flex;
  gap: 8px;
  justify-content: center;
  margin-bottom: 22px;
}
.profile-info {
  text-align: left;
}
.pwd-card {
  padding: 24px 28px;
}
.pwd-tip {
  display: flex;
  gap: 8px;
  padding: 12px 14px;
  background: #f0f6ff;
  border-radius: 8px;
  color: #4a76c9;
  font-size: 12px;
  line-height: 1.6;
}
.pwd-tip .el-icon {
  margin-top: 2px;
  flex-shrink: 0;
}
</style>
