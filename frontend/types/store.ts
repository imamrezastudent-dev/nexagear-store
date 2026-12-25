// These unions mirror the category, role, and status values defined by the API contract.
export type Role = 'user' | 'admin'
export type OrderStatus = 'pending' | 'confirmed' | 'canceled'
export type ProductCategory = 'keyboard' | 'headphone' | 'mouse' | 'accessory'

// Keep API JSON field names so callers do not need an extra model-mapping layer.
export interface User {
  id: number
  name: string
  email: string
  role: Role
}

export interface Product {
  id: number
  title: string
  description: string
  price: number
  category: ProductCategory
  image_url: string
  created_at: string
}

export interface Order {
  id: number
  product_id: number
  product_title: string
  quantity: number
  total_price: number
  status: OrderStatus
  created_at: string
  product_image?: string
  user_name?: string
  user_email?: string
}

// Request payloads include only fields accepted by their corresponding write endpoints.
export interface ProductInput {
  title: string
  description: string
  price: number
  category: ProductCategory
  image_url: string
}

export interface RegisterInput {
  name: string
  email: string
  password: string
}

export interface LoginInput {
  email: string
  password: string
}

export interface LoginResponse {
  access_token: string
  token_type: 'bearer'
  user: User
}
