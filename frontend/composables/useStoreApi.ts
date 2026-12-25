import type {
  LoginInput,
  LoginResponse,
  Order,
  OrderStatus,
  Product,
  ProductCategory,
  ProductInput,
  RegisterInput,
  User,
} from '~/types/store'
import { initialProducts } from '~/data/mockData'

// Keep the mock-only password digest internal so it never reaches UI-facing user objects.
interface MockUser extends User {
  password_digest: string
}

// Persist one local state snapshot for mock accounts, catalog, orders, and generated IDs.
interface MockState {
  users: MockUser[]
  products: Product[]
  orders: Array<Order & { owner_id: number }>
  nextProductId: number
  nextOrderId: number
}

const dataKey = 'nexagear.mock.v2'
const tokenKey = 'nexagear.access-token'
const userKey = 'nexagear.user'

// Preserve the HTTP status so callers can distinguish an expired session from network errors.
class ApiRequestError extends Error {
  constructor(message: string, readonly statusCode: number | undefined) {
    super(message)
    this.name = 'ApiRequestError'
  }
}

// Seed local demo accounts and clone fixtures so edits do not mutate the exported constants.
function makeInitialState(): MockState {
  return {
    users: [
      { id: 1, name: 'مدیر فروشگاه', email: 'admin@nexagear.ir', role: 'admin', password_digest: '240be518fabd2724ddb6f04eeb1da5967448d7e831c08c8fa822809f74c720a9' },
      { id: 2, name: 'کاربر نمونه', email: 'user@nexagear.ir', role: 'user', password_digest: 'd785d63511a645a24875a109e0ef1da6560dd94d149b6734949a96556cb3449f' },
    ],
    products: initialProducts.map((product) => ({ ...product })),
    orders: [],
    nextProductId: 7,
    nextOrderId: 1,
  }
}

// This browser-side digest is only for the local mock; it is not production password storage.
async function passwordDigest(password: string): Promise<string> {
  if (!globalThis.crypto?.subtle) return reject('قابلیت رمزنگاری مرورگر برای حالت Mock در دسترس نیست.')
  const bytes = new TextEncoder().encode(password)
  const digest = await globalThis.crypto.subtle.digest('SHA-256', bytes)
  return Array.from(new Uint8Array(digest), (byte) => byte.toString(16).padStart(2, '0')).join('')
}

// Avoid localStorage during SSR and validate persisted JSON before trusting its top-level shape.
function readState(): MockState {
  if (!import.meta.client) return makeInitialState()
  const saved = localStorage.getItem(dataKey)
  if (!saved) return makeInitialState()
  try {
    const parsed: unknown = JSON.parse(saved)
    if (
      typeof parsed === 'object'
      && parsed !== null
      && 'users' in parsed
      && Array.isArray(parsed.users)
      && 'products' in parsed
      && Array.isArray(parsed.products)
      && 'orders' in parsed
      && Array.isArray(parsed.orders)
    ) return parsed as MockState
  } catch (error) {
    console.error('دادهٔ Mock ذخیره‌شده قابل‌خواندن نیست.', error)
  }
  return makeInitialState()
}

// Surface storage failures instead of letting the UI report a change that was not persisted.
function writeState(state: MockState): void {
  if (!import.meta.client) return
  try {
    localStorage.setItem(dataKey, JSON.stringify(state))
  } catch (error) {
    console.error('ذخیرهٔ محلی داده‌های Mock شکست خورد.', error)
    throw new Error('ذخیره‌سازی مرورگر در دسترس نیست.')
  }
}

// Keep mock validation failures explicit rather than returning success-shaped fallback values.
function reject(message: string): never {
  throw new Error(message)
}

function toPublicUser(user: MockUser): User {
  // Remove the private digest before returning the account through the public API shape.
  const { password_digest: _passwordDigest, ...safeUser } = user
  return safeUser
}

// URLSearchParams handles escaping and omits empty filters from the request URL.
function makeQuery(filters: { search?: string; category?: ProductCategory }): string {
  const query = new URLSearchParams()
  if (filters.search?.trim()) query.set('search', filters.search.trim())
  if (filters.category) query.set('category', filters.category)
  const value = query.toString()
  return value ? `?${value}` : ''
}

export function useStoreApi() {
  const config = useRuntimeConfig()
  // Runtime config selects either the local browser mock or the real HTTP service.
  const mockEnabled = String(config.public.useMock).toLowerCase() === 'true'
  const baseUrl = String(config.public.apiBase).replace(/\/+$/, '')

  // Route real requests through one helper so auth headers and API error messages stay consistent.
  async function request<T>(
    path: string,
    options: { method?: 'POST' | 'DELETE' | 'PATCH'; body?: Record<string, string | number> } = {},
  ): Promise<T> {
    const token = import.meta.client ? localStorage.getItem(tokenKey) : null
    try {
      return await $fetch<T>(`${baseUrl}${path}`, {
        method: options.method,
        body: options.body,
        headers: {
          ...(token ? { Authorization: `Bearer ${token}` } : {}),
        },
      })
    } catch (error: unknown) {
      const failure = error as {
        data?: { detail?: string }
        statusMessage?: string
        statusCode?: number
      }
      throw new ApiRequestError(
        failure.data?.detail ?? failure.statusMessage ?? 'ارتباط با سرویس برقرار نشد.',
        failure.statusCode,
      )
    }
  }

  // Read browser-only session state without accessing localStorage during server rendering.
  function signedInMockUser(): MockUser | undefined {
    if (!import.meta.client) return undefined
    const id = localStorage.getItem(userKey)
    return readState().users.find((user) => String(user.id) === id)
  }

  // Mock role checks only shape the demo UI; a real backend must enforce authorization itself.
  function requireMockUser(requiredRole?: User['role']): MockUser {
    const user = signedInMockUser()
    if (!user) return reject('برای ادامه ابتدا وارد حساب خود شوید.')
    if (requiredRole && user.role !== requiredRole) return reject('شما اجازهٔ انجام این عملیات را ندارید.')
    return user
  }

  function saveSession(token: string, user: User): void {
    if (!import.meta.client) return
    localStorage.setItem(tokenKey, token)
    localStorage.setItem(userKey, String(user.id))
  }

  function clearSession(): void {
    if (!import.meta.client) return
    localStorage.removeItem(tokenKey)
    localStorage.removeItem(userKey)
  }

  // Registration uses the server contract in production and stores a local demo account in Mock.
  async function register(input: RegisterInput): Promise<User> {
    if (!mockEnabled) {
      return request<User>('/auth/register', {
        method: 'POST',
        body: { name: input.name, email: input.email, password: input.password },
      })
    }
    const state = readState()
    if (state.users.some((user) => user.email.toLowerCase() === input.email.toLowerCase())) {
      return reject('این ایمیل قبلاً ثبت شده است.')
    }
    const user: MockUser = {
      id: Math.max(0, ...state.users.map((item) => item.id)) + 1,
      name: input.name.trim(),
      email: input.email.trim().toLowerCase(),
      role: 'user',
      password_digest: await passwordDigest(input.password),
    }
    state.users.push(user)
    writeState(state)
    return toPublicUser(user)
  }

  // Login returns the same response shape in both modes and persists the resulting session.
  async function login(input: LoginInput): Promise<LoginResponse> {
    if (!mockEnabled) {
      const result = await request<LoginResponse>('/auth/login', {
        method: 'POST',
        body: { email: input.email, password: input.password },
      })
      saveSession(result.access_token, result.user)
      return result
    }
    const submittedDigest = await passwordDigest(input.password)
    const user = readState().users.find((item) =>
      item.email.toLowerCase() === input.email.trim().toLowerCase()
      && item.password_digest === submittedDigest)
    if (!user) return reject('ایمیل یا گذرواژه درست نیست.')
    const result: LoginResponse = {
      access_token: `mock-${user.id}-${Date.now()}`,
      token_type: 'bearer',
      user: toPublicUser(user),
    }
    saveSession(result.access_token, result.user)
    return result
  }

  // Resolve the authenticated account; only an HTTP 401 invalidates a real API session.
  async function currentUser(): Promise<User | null> {
    if (!import.meta.client) return null
    if (!mockEnabled) {
      try {
        return await request<User>('/auth/me')
      } catch (error) {
        if (error instanceof ApiRequestError && error.statusCode === 401) {
          clearSession()
          return null
        }
        throw error
      }
    }
    const user = signedInMockUser()
    return user ? toPublicUser(user) : null
  }

  // Apply identical optional filters to either the HTTP endpoint or the local fixture list.
  async function listProducts(filters: { search?: string; category?: ProductCategory } = {}): Promise<Product[]> {
    if (!mockEnabled) return request<Product[]>(`/products${makeQuery(filters)}`)
    const search = filters.search?.trim().toLocaleLowerCase('fa')
    return readState().products.filter((product) => {
      const categoryMatches = !filters.category || product.category === filters.category
      const textMatches = !search
        || `${product.title} ${product.description}`.toLocaleLowerCase('fa').includes(search)
      return categoryMatches && textMatches
    })
  }

  // Fetch one product by ID, preserving the API's not-found behavior in Mock mode.
  async function getProduct(id: number): Promise<Product> {
    if (!mockEnabled) return request<Product>(`/products/${id}`)
    const product = readState().products.find((item) => item.id === id)
    return product ?? reject('محصول موردنظر پیدا نشد.')
  }

  // Keep the outbound payload limited to fields accepted by the product creation endpoint.
  async function createProduct(input: ProductInput): Promise<Product> {
    if (!mockEnabled) {
      return request<Product>('/products', {
        method: 'POST',
        body: {
          title: input.title,
          description: input.description,
          price: input.price,
          category: input.category,
          image_url: input.image_url,
        },
      })
    }
    requireMockUser('admin')
    const state = readState()
    const product: Product = {
      ...input,
      id: state.nextProductId++,
      created_at: new Date().toISOString(),
    }
    state.products.unshift(product)
    writeState(state)
    return product
  }

  // Mirror the backend restriction that prevents deleting products referenced by orders.
  async function deleteProduct(id: number): Promise<{ message: string }> {
    if (!mockEnabled) return request<{ message: string }>(`/products/${id}`, { method: 'DELETE' })
    requireMockUser('admin')
    const state = readState()
    if (state.orders.some((order) => order.product_id === id)) {
      return reject('این محصول سفارش ثبت‌شده دارد و قابل حذف نیست.')
    }
    const remaining = state.products.filter((product) => product.id !== id)
    if (remaining.length === state.products.length) return reject('محصول موردنظر پیدا نشد.')
    state.products = remaining
    writeState(state)
    return { message: 'محصول با موفقیت حذف شد' }
  }

  // Derive totals and ownership from trusted mock state rather than from a client payload.
  async function createOrder(productId: number, quantity: number): Promise<Order> {
    if (!mockEnabled) {
      return request<Order>('/orders', { method: 'POST', body: { product_id: productId, quantity } })
    }
    const user = requireMockUser()
    if (!Number.isInteger(quantity) || quantity < 1) return reject('تعداد باید عدد صحیح بزرگ‌تر از صفر باشد.')
    const state = readState()
    const product = state.products.find((item) => item.id === productId)
    if (!product) return reject('محصول موردنظر پیدا نشد.')
    const order: Order & { owner_id: number } = {
      id: state.nextOrderId++,
      product_id: product.id,
      product_title: product.title,
      product_image: product.image_url,
      quantity,
      total_price: product.price * quantity,
      status: 'pending',
      created_at: new Date().toISOString(),
      user_name: user.name,
      user_email: user.email,
      owner_id: user.id,
    }
    state.orders.unshift(order)
    writeState(state)
    return order
  }

  // Return only the current user's orders and omit the mock-only owner field.
  async function myOrders(): Promise<Order[]> {
    if (!mockEnabled) return request<Order[]>('/orders/my')
    const user = requireMockUser()
    return readState().orders
      .filter((order) => order.owner_id === user.id)
      .map(({ owner_id: _ownerId, ...order }) => order)
  }

  // Restrict the complete order list to the mock administrator.
  async function allOrders(): Promise<Order[]> {
    if (!mockEnabled) return request<Order[]>('/orders')
    requireMockUser('admin')
    return readState().orders.map(({ owner_id: _ownerId, ...order }) => order)
  }

  // Update status through the shared endpoint contract and keep owner_id private in Mock mode.
  async function setOrderStatus(id: number, status: OrderStatus): Promise<Order> {
    if (!mockEnabled) {
      return request<Order>(`/orders/${id}/status`, { method: 'PATCH', body: { status } })
    }
    requireMockUser('admin')
    const state = readState()
    const order = state.orders.find((item) => item.id === id)
    if (!order) return reject('سفارش موردنظر پیدا نشد.')
    order.status = status
    writeState(state)
    const { owner_id: _ownerId, ...publicOrder } = order
    return publicOrder
  }

  return {
    mockEnabled,
    register,
    login,
    currentUser,
    clearSession,
    listProducts,
    getProduct,
    createProduct,
    deleteProduct,
    createOrder,
    myOrders,
    allOrders,
    setOrderStatus,
  }
}
