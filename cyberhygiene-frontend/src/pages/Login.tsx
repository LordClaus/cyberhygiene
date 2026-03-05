import { useState } from 'react';
import { Shield, Eye, EyeOff, AlertCircle, Lock, Mail, User, Building2 } from 'lucide-react';
import type { AuthResponse } from '../types';

interface Props {
  onLogin:    (email: string, password: string) => Promise<AuthResponse>;
  onRegister: (data: {
    email: string; username: string; full_name: string;
    company_name?: string; password: string; password_confirm: string;
  }) => Promise<AuthResponse>;
}

type Mode = 'login' | 'register';

export default function LoginPage({ onLogin, onRegister }: Props) {
  const [mode, setMode]       = useState<Mode>('login');
  const [error, setError]     = useState('');
  const [loading, setLoading] = useState(false);
  const [showPass, setShowPass] = useState(false);

  const [loginData, setLoginData] = useState({ email: '', password: '' });
  const [regData, setRegData] = useState({
    email: '', username: '', full_name: '', company_name: '',
    password: '', password_confirm: '',
  });

  const handleLogin = async (e: React.FormEvent) => {
    e.preventDefault();
    setError('');
    setLoading(true);
    try {
      await onLogin(loginData.email, loginData.password);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Помилка входу');
    } finally {
      setLoading(false);
    }
  };

  const handleRegister = async (e: React.FormEvent) => {
    e.preventDefault();
    setError('');
    if (regData.password !== regData.password_confirm) {
      setError('Паролі не збігаються');
      return;
    }
    setLoading(true);
    try {
      await onRegister({
        email: regData.email,
        username: regData.username,
        full_name: regData.full_name,
        company_name: regData.company_name || undefined,
        password: regData.password,
        password_confirm: regData.password_confirm,
      });
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Помилка реєстрації');
    } finally {
      setLoading(false);
    }
  };

  const inputCls = `w-full pl-10 pr-4 py-3 border-2 border-gray-200 rounded-xl
    focus:border-blue-500 focus:outline-none transition-colors text-sm`;

  return (
    <div className="min-h-screen bg-gradient-to-br from-blue-700 via-indigo-700 to-purple-800
                    flex items-center justify-center p-4">
      {/* Decorative blobs */}
      <div className="absolute top-20 left-10 w-64 h-64 bg-white/5 rounded-full blur-3xl pointer-events-none" />
      <div className="absolute bottom-20 right-10 w-80 h-80 bg-white/5 rounded-full blur-3xl pointer-events-none" />

      <div className="w-full max-w-md relative">
        {/* Logo */}
        <div className="text-center mb-8">
          <div className="inline-flex items-center justify-center w-16 h-16
                          bg-white/15 backdrop-blur border border-white/20
                          rounded-2xl mb-4 shadow-xl">
            <Shield size={32} className="text-white" />
          </div>
          <h1 className="text-3xl font-extrabold text-white tracking-tight">КіберГігієна UA</h1>
          <p className="text-indigo-200 mt-2 text-sm">Захистіть свій бізнес від кіберзагроз</p>
        </div>

        {/* Card */}
        <div className="bg-white rounded-2xl shadow-2xl overflow-hidden">
          {/* Tabs */}
          <div className="flex bg-gray-50 border-b border-gray-100">
            {(['login', 'register'] as Mode[]).map(tab => (
              <button
                key={tab}
                onClick={() => { setMode(tab); setError(''); }}
                className={`flex-1 py-4 text-sm font-semibold transition-all
                  ${mode === tab
                    ? 'bg-white text-blue-700 border-b-2 border-blue-600'
                    : 'text-gray-500 hover:text-gray-700'}`}
              >
                {tab === 'login' ? '🔑 Увійти' : '✨ Реєстрація'}
              </button>
            ))}
          </div>

          <div className="p-8">
            {/* Error */}
            {error && (
              <div className="flex items-center gap-2.5 bg-red-50 border border-red-200
                              rounded-xl px-4 py-3 mb-5 text-red-700 text-sm">
                <AlertCircle size={16} className="flex-shrink-0" />
                <span>{error}</span>
              </div>
            )}

            {/* ── LOGIN ── */}
            {mode === 'login' && (
              <form onSubmit={handleLogin} className="space-y-4">
                <div className="relative">
                  <Mail size={16} className="absolute left-3 top-1/2 -translate-y-1/2 text-gray-400" />
                  <input
                    type="email" required placeholder="Email" value={loginData.email}
                    onChange={e => setLoginData(d => ({ ...d, email: e.target.value }))}
                    className={inputCls}
                  />
                </div>
                <div className="relative">
                  <Lock size={16} className="absolute left-3 top-1/2 -translate-y-1/2 text-gray-400" />
                  <input
                    type={showPass ? 'text' : 'password'} required
                    placeholder="Пароль" value={loginData.password}
                    onChange={e => setLoginData(d => ({ ...d, password: e.target.value }))}
                    className={`${inputCls} pr-12`}
                  />
                  <button
                    type="button" onClick={() => setShowPass(v => !v)}
                    className="absolute right-3 top-1/2 -translate-y-1/2 text-gray-400 hover:text-gray-600 p-1"
                  >
                    {showPass ? <EyeOff size={16} /> : <Eye size={16} />}
                  </button>
                </div>
                <button
                  type="submit" disabled={loading}
                  className="w-full py-3 bg-gradient-to-r from-blue-600 to-indigo-700 text-white
                             font-bold rounded-xl hover:opacity-90 transition-opacity
                             disabled:opacity-50 shadow-lg shadow-blue-200 mt-2"
                >
                  {loading ? '⏳ Вхід...' : 'Увійти'}
                </button>
              </form>
            )}

            {/* ── REGISTER ── */}
            {mode === 'register' && (
              <form onSubmit={handleRegister} className="space-y-3">
                {/* Full name */}
                <div className="relative">
                  <User size={16} className="absolute left-3 top-1/2 -translate-y-1/2 text-gray-400" />
                  <input
                    type="text" required placeholder="Повне ім'я *"
                    value={regData.full_name}
                    onChange={e => setRegData(d => ({ ...d, full_name: e.target.value }))}
                    className={inputCls}
                  />
                </div>
                {/* Email */}
                <div className="relative">
                  <Mail size={16} className="absolute left-3 top-1/2 -translate-y-1/2 text-gray-400" />
                  <input
                    type="email" required placeholder="Email *"
                    value={regData.email}
                    onChange={e => setRegData(d => ({ ...d, email: e.target.value }))}
                    className={inputCls}
                  />
                </div>
                {/* Username */}
                <div className="relative">
                  <span className="absolute left-3 top-1/2 -translate-y-1/2 text-gray-400 text-sm font-mono">@</span>
                  <input
                    type="text" required placeholder="Логін (латиниця) *"
                    value={regData.username}
                    pattern="[a-zA-Z0-9_-]+"
                    title="Лише букви, цифри, _ та -"
                    onChange={e => setRegData(d => ({ ...d, username: e.target.value }))}
                    className={inputCls}
                  />
                </div>
                {/* Company */}
                <div className="relative">
                  <Building2 size={16} className="absolute left-3 top-1/2 -translate-y-1/2 text-gray-400" />
                  <input
                    type="text" placeholder="Назва компанії"
                    value={regData.company_name}
                    onChange={e => setRegData(d => ({ ...d, company_name: e.target.value }))}
                    className={inputCls}
                  />
                </div>
                {/* Password */}
                <div className="relative">
                  <Lock size={16} className="absolute left-3 top-1/2 -translate-y-1/2 text-gray-400" />
                  <input
                    type={showPass ? 'text' : 'password'} required
                    placeholder="Пароль (мін. 8 символів) *" minLength={8}
                    value={regData.password}
                    onChange={e => setRegData(d => ({ ...d, password: e.target.value }))}
                    className={`${inputCls} pr-12`}
                  />
                  <button
                    type="button" onClick={() => setShowPass(v => !v)}
                    className="absolute right-3 top-1/2 -translate-y-1/2 text-gray-400 hover:text-gray-600 p-1"
                  >
                    {showPass ? <EyeOff size={16} /> : <Eye size={16} />}
                  </button>
                </div>
                {/* Confirm */}
                <div className="relative">
                  <Lock size={16} className="absolute left-3 top-1/2 -translate-y-1/2 text-gray-400" />
                  <input
                    type="password" required placeholder="Підтвердження паролю *"
                    value={regData.password_confirm}
                    onChange={e => setRegData(d => ({ ...d, password_confirm: e.target.value }))}
                    className={inputCls}
                  />
                </div>
                <button
                  type="submit" disabled={loading}
                  className="w-full py-3 bg-gradient-to-r from-blue-600 to-indigo-700 text-white
                             font-bold rounded-xl hover:opacity-90 transition-opacity disabled:opacity-50 mt-1"
                >
                  {loading ? '⏳ Реєстрація...' : 'Зареєструватись'}
                </button>
              </form>
            )}
          </div>
        </div>

        <p className="text-center text-indigo-300 text-xs mt-6">
          🔒 Ваші дані захищені шифруванням Argon2id + JWT
        </p>
      </div>
    </div>
  );
}