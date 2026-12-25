import type { Product, ProductCategory } from '~/types/store'

// Keep Persian display labels beside their API slugs so filter labels stay consistent.
export const categoryLabels: Record<ProductCategory | 'all', string> = {
  all: 'همه محصولات',
  keyboard: 'کیبورد',
  headphone: 'هدفون',
  mouse: 'ماوس',
  accessory: 'لوازم جانبی',
}

// Seed records match the GET /api/products response shape for local development and prerendering.
export const initialProducts: Product[] = [
  {
    id: 1,
    title: 'کیبورد مکانیکال Keychron K2',
    description: 'بی‌سیم، سوییچ قهوه‌ای و نور پس‌زمینه RGB؛ جمع‌وجور برای میزهای مینیمال.',
    price: 6800000,
    category: 'keyboard',
    image_url: 'https://images.unsplash.com/photo-1587829741301-dc798b83add3?auto=format&fit=crop&w=1000&q=85',
    created_at: '2026-11-28T10:00:00',
  },
  {
    id: 2,
    title: 'هدفون Sony WH-1000XM5',
    description: 'حذف نویز هوشمند، صدای شفاف و راحتی برای ساعت‌های طولانی.',
    price: 15400000,
    category: 'headphone',
    image_url: 'https://images.unsplash.com/photo-1546435770-a3e426bf472b?auto=format&fit=crop&w=1000&q=85',
    created_at: '2026-11-28T10:05:00',
  },
  {
    id: 3,
    title: 'ماوس Logitech MX Master 3S',
    description: 'اسکرول دقیق، کلیک کم‌صدا و اتصال هم‌زمان به چند دستگاه.',
    price: 6900000,
    category: 'mouse',
    image_url: 'https://images.unsplash.com/photo-1527814050087-3793815479db?auto=format&fit=crop&w=1000&q=85',
    created_at: '2026-11-28T10:10:00',
  },
  {
    id: 4,
    title: 'ماوس گیمینگ Razer DeathAdder V3',
    description: 'بدنهٔ سبک، حسگر اپتیکال دقیق و فرم راحت برای بازی رقابتی.',
    price: 3200000,
    category: 'mouse',
    image_url: 'https://images.unsplash.com/photo-1615663245857-ac93bb7c39e7?auto=format&fit=crop&w=1000&q=85',
    created_at: '2026-11-28T10:15:00',
  },
  {
    id: 5,
    title: 'پد موس چرمی Nexa Desk Mat',
    description: 'سطح نرم و دوخت تمیز برای یک میز کار مرتب و راحت.',
    price: 1250000,
    category: 'accessory',
    image_url: 'https://images.unsplash.com/photo-1527864550417-7fd91fc51a46?auto=format&fit=crop&w=1000&q=85',
    created_at: '2026-11-28T10:20:00',
  },
  {
    id: 6,
    title: 'کیبورد مکانیکال Keychron K2 سفید',
    description: 'چیدمان ۷۵٪ با سوییچ لمسی، سازگار با مک و ویندوز.',
    price: 7100000,
    category: 'keyboard',
    image_url: 'https://images.unsplash.com/photo-1595225476474-87563907a212?auto=format&fit=crop&w=1000&q=85',
    created_at: '2026-11-28T10:25:00',
  },
]

// Filter order follows the category values accepted by the API and database.
export const productCategories: ProductCategory[] = [
  'keyboard',
  'headphone',
  'mouse',
  'accessory',
]
