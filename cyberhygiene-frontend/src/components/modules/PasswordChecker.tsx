import { useState, useMemo, useCallback } from 'react';
import { Eye, EyeOff, Shield, ShieldCheck, ShieldAlert, ShieldX, Info, Copy, Check } from 'lucide-react';
import type { PasswordStrength } from '../../types';

// ── Локальний аналіз (без відправки на сервер) ────────────────────────────
function analyzePasswordLocally(password: string) {
  if (!password) return null;

  const checks = {
    length8:    password.length >= 8,
    length12:   password.length >= 12,
    length16:   password.length >= 16,
    hasUpper:   /[A-Z]/.test(password),
    hasLower:   /[a-z]/.test(password),
    hasDigit:   /\d/.test(password),
    hasSpecial: /[!@#$%^&*(),.?":{}|<>_\-+=[\]\\;'`~/]/.test(password),
  };

  const commonPasswords = new Set([
    'password', '123456', 'password1', '12345678', 'qwerty',
    'abc123', 'iloveyou', 'admin', 'letmein', 'welcome',
    'monkey', 'dragon', 'master', 'sunshine', 'trustno1',
  ]);
  const isCommon = commonPasswords.has(password.toLowerCase());

  let charsetSize = 0;
  if (checks.hasLower)   charsetSize += 26;
  if (checks.hasUpper)   charsetSize += 26;
  if (checks.hasDigit)   charsetSize += 10;
  if (checks.hasSpecial) charsetSize += 32;
  const entropy = charsetSize > 0
    ? Math.round(password.length * Math.log2(charsetSize) * 10) / 10
    : 0;

  let score = 0;
  if (checks.length8)    score += 10;
  if (checks.length12)   score += 15;
  if (checks.length16)   score += 10;
  if (checks.hasUpper)   score += 10;
  if (checks.hasLower)   score += 10;
  if (checks.hasDigit)   score += 10;
  if (checks.hasSpecial) score += 20;
  if (entropy >= 50)     score += 15;
  if (entropy >= 70)     score += 10;
  if (isCommon)          score = Math.min(score, 15);

  let strength: PasswordStrength;
  if (score < 20 || isCommon) strength = 'weak';
  else if (score < 40)        strength = 'fair';
  else if (score < 60)        strength = 'good';
  else if (score < 80)        strength = 'strong';
  else                        strength = 'excellent';

  const suggestions: string[] = [];
  if (!checks.length8)    suggestions.push('Мінімум 8 символів');
  if (!checks.length12)   suggestions.push('Рекомендовано 12+ символів');
  if (!checks.hasUpper)   suggestions.push('Додайте великі літери (A–Z)');
  if (!checks.hasLower)   suggestions.push('Додайте малі літери (a–z)');
  if (!checks.hasDigit)   suggestions.push('Додайте цифри (0–9)');
  if (!checks.hasSpecial) suggestions.push('Додайте спецсимволи (!@#$%...)');
  if (isCommon)           suggestions.push('⚠️ Цей пароль є в топ-10000 найпоширеніших!');

  return { checks, score, strength, entropy, isCommon, suggestions, length: password.length };
}

// ── Генератор паролів ─────────────────────────────────────────────────────
function generateStrongPassword(): string {
  const upper   = 'ABCDEFGHIJKLMNOPQRSTUVWXYZ';
  const lower   = 'abcdefghijklmnopqrstuvwxyz';
  const digits  = '0123456789';
  const special = '!@#$%^&*()-_=+[]{}|;:,.<>?';
  const all = upper + lower + digits + special;

  const rand = (str: string) => str[Math.floor(Math.random() * str.length)];
  const password = [
    rand(upper), rand(upper),
    rand(lower), rand(lower),
    rand(digits), rand(digits),
    rand(special),
    ...Array.from({ length: 9 }, () => rand(all)),
  ];

  // Перемішуємо масив (Fisher-Yates)
  for (let i = password.length - 1; i > 0; i--) {
    const j = Math.floor(Math.random() * (i + 1));
    [password[i], password[j]] = [password[j], password[i]];
  }
  return password.join('');
}

// ── Конфігурація відображення ─────────────────────────────────────────────
type StrengthConfig = {
  label: string;
  color: string;
  bgColor: string;
  barColor: string;
  widthClass: string;
  icon: React.ComponentType<{ size?: number; className?: string }>;
};

const STRENGTH_CONFIG: Record<PasswordStrength, StrengthConfig> = {
  weak:      { label: 'Слабкий',    color: 'text-red-600',     bgColor: 'bg-red-50',     barColor: 'bg-red-500',     widthClass: 'w-1/5',   icon: ShieldX      },
  fair:      { label: 'Прийнятний', color: 'text-orange-500',  bgColor: 'bg-orange-50',  barColor: 'bg-orange-400',  widthClass: 'w-2/5',   icon: ShieldAlert  },
  good:      { label: 'Хороший',    color: 'text-yellow-600',  bgColor: 'bg-yellow-50',  barColor: 'bg-yellow-400',  widthClass: 'w-3/5',   icon: Shield       },
  strong:    { label: 'Сильний',    color: 'text-green-500',   bgColor: 'bg-green-50',   barColor: 'bg-green-500',   widthClass: 'w-4/5',   icon: ShieldCheck  },
  excellent: { label: 'Відмінний',  color: 'text-emerald-600', bgColor: 'bg-emerald-50', barColor: 'bg-emerald-500', widthClass: 'w-full',  icon: ShieldCheck  },
};

// ── Головний компонент ─────────────────────────────────────────────────────
export default function PasswordChecker() {
  const [password, setPassword]       = useState('');
  const [showPassword, setShowPassword] = useState(false);
  const [copied, setCopied]           = useState(false);

  const analysis = useMemo(() => analyzePasswordLocally(password), [password]);
  const strengthConfig = analysis ? STRENGTH_CONFIG[analysis.strength] : null;
  const StrengthIcon = strengthConfig?.icon;

  const handleChange = useCallback((e: React.ChangeEvent<HTMLInputElement>) => {
    setPassword(e.target.value);
  }, []);

  const handleGenerate = useCallback(() => {
    setPassword(generateStrongPassword());
    setShowPassword(true);
  }, []);

  const handleCopy = useCallback(async () => {
    if (!password) return;
    await navigator.clipboard.writeText(password);
    setCopied(true);
    setTimeout(() => setCopied(false), 2000);
  }, [password]);

  const checkItems = analysis ? [
    { ok: analysis.checks.length8,    label: '8+ символів'   },
    { ok: analysis.checks.length12,   label: '12+ символів'  },
    { ok: analysis.checks.hasUpper,   label: 'Великі літери' },
    { ok: analysis.checks.hasLower,   label: 'Малі літери'   },
    { ok: analysis.checks.hasDigit,   label: 'Цифри'         },
    { ok: analysis.checks.hasSpecial, label: 'Спецсимволи'   },
  ] : [];

  return (
    <div className="max-w-lg mx-auto bg-white rounded-2xl shadow-lg overflow-hidden">
      {/* Header */}
      <div className="bg-gradient-to-r from-blue-600 to-indigo-700 px-6 py-5">
        <div className="flex items-center gap-3">
          <Shield className="text-white flex-shrink-0" size={28} />
          <div>
            <h2 className="text-xl font-bold text-white">Перевірка паролю</h2>
            <p className="text-blue-100 text-sm">Аналіз відбувається локально — пароль не надсилається</p>
          </div>
        </div>
      </div>

      <div className="p-6 space-y-5">
        {/* Input */}
        <div>
          <label className="block text-sm font-semibold text-gray-700 mb-2">
            Введіть пароль для перевірки
          </label>
          <div className="relative">
            <input
              type={showPassword ? 'text' : 'password'}
              value={password}
              onChange={handleChange}
              placeholder="Введіть пароль..."
              autoComplete="new-password"
              className="w-full px-4 py-3 pr-24 border-2 border-gray-200 rounded-xl
                         focus:border-blue-500 focus:outline-none transition-colors font-mono text-lg"
            />
            <div className="absolute right-2 top-1/2 -translate-y-1/2 flex gap-1">
              <button
                type="button"
                onClick={handleCopy}
                disabled={!password}
                className="p-2 text-gray-400 hover:text-gray-600 transition-colors disabled:opacity-30"
                title="Скопіювати"
              >
                {copied ? <Check size={18} className="text-green-500" /> : <Copy size={18} />}
              </button>
              <button
                type="button"
                onClick={() => setShowPassword(v => !v)}
                className="p-2 text-gray-400 hover:text-gray-600 transition-colors"
                aria-label={showPassword ? 'Приховати пароль' : 'Показати пароль'}
              >
                {showPassword ? <EyeOff size={18} /> : <Eye size={18} />}
              </button>
            </div>
          </div>

          {/* Generate button */}
          <button
            type="button"
            onClick={handleGenerate}
            className="mt-2 text-sm text-blue-600 hover:text-blue-800 font-medium transition-colors"
          >
            ✨ Згенерувати надійний пароль
          </button>
        </div>

        {/* Analysis */}
        {analysis && strengthConfig && StrengthIcon && (
          <>
            {/* Strength indicator */}
            <div className={`rounded-xl p-4 ${strengthConfig.bgColor}`}>
              <div className="flex items-center justify-between mb-3">
                <div className="flex items-center gap-2">
                  <StrengthIcon size={22} className={strengthConfig.color} />
                  <span className={`font-bold text-lg ${strengthConfig.color}`}>
                    {strengthConfig.label}
                  </span>
                </div>
                <div className="text-right">
                  <span className="text-xs text-gray-500 block">Ентропія</span>
                  <span className="text-sm font-bold text-gray-700">{analysis.entropy} біт</span>
                </div>
              </div>

              {/* Bar */}
              <div className="h-3 bg-white/60 rounded-full overflow-hidden">
                <div
                  className={`h-full rounded-full transition-all duration-500 ${strengthConfig.barColor} ${strengthConfig.widthClass}`}
                />
              </div>
              <div className="flex justify-between text-xs text-gray-400 mt-1">
                <span>Слабкий</span><span>Відмінний</span>
              </div>
            </div>

            {/* Checklist */}
            <div className="grid grid-cols-2 gap-2">
              {checkItems.map(({ ok, label }) => (
                <div
                  key={label}
                  className={`flex items-center gap-2 px-3 py-2 rounded-lg text-sm font-medium
                    ${ok ? 'bg-green-50 text-green-700' : 'bg-gray-50 text-gray-400'}`}
                >
                  <span className={`w-5 h-5 rounded-full flex items-center justify-center text-xs flex-shrink-0
                    ${ok ? 'bg-green-500 text-white' : 'bg-gray-200 text-gray-400'}`}>
                    {ok ? '✓' : '○'}
                  </span>
                  {label}
                </div>
              ))}
            </div>

            {/* Common password warning */}
            {analysis.isCommon && (
              <div className="flex gap-3 bg-red-50 border border-red-200 rounded-xl p-4">
                <ShieldX className="text-red-500 flex-shrink-0 mt-0.5" size={20} />
                <div>
                  <p className="font-semibold text-red-700">Небезпечний пароль!</p>
                  <p className="text-red-600 text-sm mt-0.5">
                    Цей пароль є у базі зламаних. Хакери перевіряють його першим.
                  </p>
                </div>
              </div>
            )}

            {/* Suggestions */}
            {analysis.suggestions.length > 0 && (
              <div className="space-y-2">
                <p className="text-sm font-semibold text-gray-600 flex items-center gap-1">
                  <Info size={15} /> Поради для покращення:
                </p>
                <ul className="space-y-1">
                  {analysis.suggestions.map((tip, i) => (
                    <li key={i} className="flex items-start gap-2 text-sm text-gray-600">
                      <span className="text-blue-400 mt-0.5 flex-shrink-0">→</span>
                      {tip}
                    </li>
                  ))}
                </ul>
              </div>
            )}

            {/* Tip */}
            <div className="bg-blue-50 border border-blue-100 rounded-xl p-4 text-sm text-blue-700">
              <strong>💡 Порада:</strong> Парольна фраза з 4+ випадкових слів
              (напр. «сонце-риба-замок-хмара») — легко запам'ятати, важко зламати.
            </div>
          </>
        )}
      </div>
    </div>
  );
}