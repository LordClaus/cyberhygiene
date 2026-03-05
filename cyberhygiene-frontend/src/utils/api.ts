import type { AuthResponse, Module, ModuleDetail, TestResult, PasswordAnalysis, UserProgress } from '../types';

const API_BASE = import.meta.env.VITE_API_URL || 'http://localhost:8000/api/v1';

// БЕЗПЕКА: Зберігаємо access token у пам'яті (не localStorage!)
// localStorage вразливий до XSS атак
let accessToken: string | null = null;

export const tokenManager = {
  set: (token: string) => { accessToken = token; },
  get: () => accessToken,
  clear: () => { accessToken = null; },
};

async function request<T>(endpoint: string, options: RequestInit = {}): Promise<T> {
  const headers: Record<string, string> = {
    'Content-Type': 'application/json',
    'X-Requested-With': 'XMLHttpRequest',
    ...(options.headers as Record<string, string>),
  };

  if (accessToken) {
    headers['Authorization'] = `Bearer ${accessToken}`;
  }

  const response = await fetch(`${API_BASE}${endpoint}`, {
    ...options,
    headers,
    credentials: 'include', // Для httpOnly cookies (refresh token)
  });

  if (response.status === 401) {
    tokenManager.clear();
    window.dispatchEvent(new CustomEvent('auth:logout'));
    throw new Error('Сесія завершена. Будь ласка, увійдіть знову.');
  }

  if (!response.ok) {
    const error = await response.json().catch(() => ({ detail: 'Помилка мережі' }));
    throw new Error(error.detail || `HTTP ${response.status}`);
  }

  if (response.status === 204) return {} as T;
  return response.json();
}

export const authApi = {
  register: (data: {
    email: string;
    username: string;
    full_name: string;
    company_name?: string;
    password: string;
    password_confirm: string;
  }): Promise<AuthResponse> =>
    request('/auth/register', { method: 'POST', body: JSON.stringify(data) }),

  login: (email: string, password: string): Promise<AuthResponse> =>
    request('/auth/login', { method: 'POST', body: JSON.stringify({ email, password }) }),

  logout: (): Promise<void> =>
    request('/auth/logout', { method: 'POST' }),

  getMe: (): Promise<AuthResponse['user']> =>
    request('/auth/me'),
};

export const modulesApi = {
  list: (category?: string): Promise<Module[]> =>
    request(`/modules${category ? `?category=${category}` : ''}`),

  getBySlug: (slug: string): Promise<ModuleDetail> =>
    request(`/modules/${slug}`),

  submitTest: (data: {
    module_id: number;
    answers: { question_id: number; selected: string[] }[];
    time_spent_sec: number;
  }): Promise<TestResult> =>
    request('/modules/test/submit', { method: 'POST', body: JSON.stringify(data) }),

  // БЕЗПЕКА: пароль аналізується, але НЕ зберігається на сервері
  checkPassword: (password: string): Promise<PasswordAnalysis> =>
    request('/modules/tools/password-check', {
      method: 'POST',
      body: JSON.stringify({ password }),
    }),

  getProgress: (): Promise<UserProgress[]> =>
    request('/modules/progress/all'),
};