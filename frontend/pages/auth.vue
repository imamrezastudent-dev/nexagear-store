<script setup lang="ts">
// Send only contract-approved fields; the client never chooses a role during registration.
import type { LoginInput, RegisterInput, User } from '~/types/store'

useSeoMeta({ title: 'ورود و ثبت‌نام — NexaGear', description: 'ورود به حساب یا ثبت‌نام در فروشگاه NexaGear' })

const api = useStoreApi()
const route = useRoute()
const router = useRouter()
const user = useState<User | null>('current-user', () => null)
const mode = ref<'login' | 'register'>('login')
const busy = ref(false)
const errorMessage = ref('')
const successMessage = ref('')
const loginForm = reactive<LoginInput>({ email: '', password: '' })
const registerForm = reactive<RegisterInput>({ name: '', email: '', password: '' })

// Use a small client-side format check before submitting; server validation is still required.
function isEmail(value: string): boolean {
  return /^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(value)
}

// Align client feedback with contract field limits and the registration form's password minimum.
function validateForm(): string {
  if (mode.value === 'login') {
    if (!isEmail(loginForm.email) || loginForm.email.length > 150 || !loginForm.password) {
      return 'ایمیل معتبر و گذرواژه را وارد کنید.'
    }
    return ''
  }
  if (registerForm.name.trim().length < 2 || registerForm.name.trim().length > 100) {
    return 'نام باید بین ۲ تا ۱۰۰ نویسه باشد.'
  }
  if (!isEmail(registerForm.email) || registerForm.email.length > 150) {
    return 'ایمیل معتبر با حداکثر ۱۵۰ نویسه وارد کنید.'
  }
  if (registerForm.password.length < 8) return 'گذرواژه باید حداقل ۸ نویسه باشد.'
  return ''
}

async function submit(): Promise<void> {
  errorMessage.value = validateForm()
  successMessage.value = ''
  if (errorMessage.value) return
  busy.value = true
  try {
    if (mode.value === 'register') {
      // Registration does not sign in implicitly; ask the user to authenticate afterward.
      await api.register({
        name: registerForm.name.trim(),
        email: registerForm.email.trim(),
        password: registerForm.password,
      })
      successMessage.value = 'حساب ساخته شد؛ اکنون با همان ایمیل وارد شوید.'
      loginForm.email = registerForm.email
      mode.value = 'login'
      return
    }
    const result = await api.login({ email: loginForm.email.trim(), password: loginForm.password })
    user.value = result.user
    // Use a slash-prefixed redirect value; fall back to the account page for other query shapes.
    const requestedPath = typeof route.query.redirect === 'string' ? route.query.redirect : '/account'
    await router.push(requestedPath.startsWith('/') ? requestedPath : '/account')
  } catch (error) {
    errorMessage.value = error instanceof Error ? error.message : 'عملیات ورود یا ثبت‌نام ناموفق بود.'
  } finally {
    busy.value = false
  }
}

onMounted(async () => {
  // Populate the shared header/account state when a valid session already exists.
  user.value = await api.currentUser()
})
</script>

<template>
  <section class="auth-page">
    <div class="auth-intro">
      <span class="eyebrow"><span class="eyebrow-dot"></span> حساب NexaGear</span>
      <h1>خوش برگشتی،<br /><span>انتخاب‌گر.</span></h1>
      <p>وارد شو تا وضعیت سفارش‌هایت را ببینی یا برای خودت حساب تازه بسازی.</p>
      <!-- Demo credentials are intentionally hidden when the real API is enabled. -->
      <div v-if="api.mockEnabled" class="demo-hint">
        <strong>حساب‌های آزمایشی Mock</strong>
        <span>مدیر: admin@nexagear.ir / admin123</span>
        <span>کاربر: user@nexagear.ir / user12345</span>
      </div>
    </div>

    <form class="panel auth-card" @submit.prevent="submit">
      <!-- Switching modes reuses the same card while keeping separate typed form models. -->
      <div class="auth-switch" role="tablist" aria-label="انتخاب ورود یا ثبت‌نام">
        <button type="button" :class="{ active: mode === 'login' }" @click="mode = 'login'; errorMessage = ''; successMessage = ''">ورود</button>
        <button type="button" :class="{ active: mode === 'register' }" @click="mode = 'register'; errorMessage = ''; successMessage = ''">ثبت‌نام</button>
      </div>
      <h2>{{ mode === 'login' ? 'ورود به حساب' : 'ایجاد حساب کاربری' }}</h2>
      <p>اطلاعات خود را مطابق فیلدهای سرویس وارد کنید.</p>
      <div class="auth-form">
        <div v-if="mode === 'register'" class="form-field">
          <label for="register-name">نام کامل</label>
          <input id="register-name" v-model="registerForm.name" name="name" autocomplete="name" maxlength="100" required />
        </div>
        <div class="form-field">
          <label for="email">ایمیل</label>
          <input
            v-if="mode === 'login'"
            id="email"
            v-model="loginForm.email"
            name="email"
            type="email"
            autocomplete="email"
            maxlength="150"
            required
          />
          <input
            v-else
            id="email"
            v-model="registerForm.email"
            name="email"
            type="email"
            autocomplete="email"
            maxlength="150"
            required
          />
        </div>
        <div class="form-field">
          <label for="password">گذرواژه</label>
          <input
            v-if="mode === 'login'"
            id="password"
            v-model="loginForm.password"
            name="password"
            type="password"
            autocomplete="current-password"
            required
          />
          <input
            v-else
            id="password"
            v-model="registerForm.password"
            name="password"
            type="password"
            autocomplete="new-password"
            minlength="8"
            required
          />
        </div>
        <p v-if="errorMessage" class="form-error" role="alert">{{ errorMessage }}</p>
        <p v-if="successMessage" class="success-box" role="status">{{ successMessage }}</p>
        <button class="button-primary auth-submit" type="submit" :disabled="busy">
          {{ busy ? 'در حال انجام…' : mode === 'login' ? 'ورود و مشاهده سفارش‌ها' : 'ایجاد حساب کاربری' }}
        </button>
      </div>
      <div class="auth-endpoints" aria-label="اندپوینت‌های احراز هویت">
        <span>POST /api/auth/login</span>
        <span>POST /api/auth/register</span>
        <span>GET /api/auth/me</span>
      </div>
    </form>
  </section>
</template>
