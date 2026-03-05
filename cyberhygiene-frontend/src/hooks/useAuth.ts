import { useState, useEffect, useCallback } from 'react';
import type { User } from '../types';
import { authApi, tokenManager } from '../utils/api';

interface AuthState {
  user: User | null;
  isLoading: boolean;
  isAuthenticated: boolean;
}

export function useAuth() {
  const [state, setState] = useState<AuthState>({
    user: null,
    isLoading: true,
    isAuthenticated: false,
  });

  useEffect(() => {
    const restoreSession = async () => {
      // sessionStorage: очищається при закритті браузера (безпечніше localStorage)
      const savedToken = sessionStorage.getItem('access_token');
      if (savedToken) {
        tokenManager.set(savedToken);
        try {
          const user = await authApi.getMe();
          setState({ user, isLoading: false, isAuthenticated: true });
          return;
        } catch {
          sessionStorage.removeItem('access_token');
          tokenManager.clear();
        }
      }
      setState(s => ({ ...s, isLoading: false }));
    };

    restoreSession();

    const handleLogout = () => {
      setState({ user: null, isLoading: false, isAuthenticated: false });
    };
    window.addEventListener('auth:logout', handleLogout);
    return () => window.removeEventListener('auth:logout', handleLogout);
  }, []);

  const login = useCallback(async (email: string, password: string) => {
    const response = await authApi.login(email, password);
    tokenManager.set(response.tokens.access_token);
    sessionStorage.setItem('access_token', response.tokens.access_token);
    setState({ user: response.user, isLoading: false, isAuthenticated: true });
    return response;
  }, []);

  const register = useCallback(async (data: Parameters<typeof authApi.register>[0]) => {
    const response = await authApi.register(data);
    tokenManager.set(response.tokens.access_token);
    sessionStorage.setItem('access_token', response.tokens.access_token);
    setState({ user: response.user, isLoading: false, isAuthenticated: true });
    return response;
  }, []);

  const logout = useCallback(async () => {
    try { await authApi.logout(); } catch { /* ігноруємо */ }
    tokenManager.clear();
    sessionStorage.removeItem('access_token');
    setState({ user: null, isLoading: false, isAuthenticated: false });
  }, []);

  return { ...state, login, register, logout };
}