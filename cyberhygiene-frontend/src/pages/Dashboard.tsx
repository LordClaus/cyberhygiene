import { useState, useEffect, useCallback } from 'react';
import { Shield, TrendingUp, Award, Target, Key, Mail, BookOpen } from 'lucide-react';
import type { User, Module, UserProgress } from '../types';
import { modulesApi } from '../utils/api';
import ModuleCard from '../components/modules/ModuleCard';
import PasswordChecker from '../components/modules/PasswordChecker';
import PhishingSimulator from '../components/modules/PhishingSimulator';

interface Props { user: User; }
type Tool = null | 'password' | 'phishing';

export default function Dashboard({ user }: Props) {
  const [modules, setModules]   = useState<Module[]>([]);
  const [progress, setProgress] = useState<UserProgress[]>([]);
  const [activeTool, setTool]   = useState<Tool>(null);
  const [loading, setLoading]   = useState(true);
  const [error, setError]       = useState('');

  useEffect(() => {
    (async () => {
      try {
        const [mods, prog] = await Promise.all([
          modulesApi.list(),
          modulesApi.getProgress(),
        ]);
        setModules(mods);
        setProgress(prog);
      } catch (e) {
        // Бекенд може бути недоступний — показуємо демо-дані
        setError('Не вдалося завантажити модулі з сервера');
        console.error(e);
      } finally {
        setLoading(false);
      }
    })();
  }, []);

  const getProgress = useCallback(
    (id: number) => progress.find(p => p.module_id === id),
    [progress]
  );

  const completed  = progress.filter(p => p.status === 'completed').length;
  const inProgress = progress.filter(p => p.status === 'in_progress').length;
  const total      = modules.length || 1;
  const overallPct = Math.round((completed / total) * 100);

  const toggleTool = (tool: Tool) => setTool(prev => prev === tool ? null : tool);

  const stats = [
    { icon: Target,     label: 'Пройдено модулів',  value: completed,                              color: 'text-blue-600',   bg: 'bg-blue-50'   },
    { icon: TrendingUp, label: 'Загальний прогрес',  value: `${overallPct}%`,                       color: 'text-green-600',  bg: 'bg-green-50'  },
    { icon: Award,      label: 'В процесі',          value: inProgress,                             color: 'text-orange-600', bg: 'bg-orange-50' },
    { icon: Shield,     label: 'Рівень захисту',     value: overallPct >= 75 ? 'Добрий' : overallPct >= 40 ? 'Базовий' : 'Низький',
                                                                                                      color: 'text-purple-600', bg: 'bg-purple-50' },
  ];

  return (
    <div className="space-y-6 max-w-5xl mx-auto">
      {/* Hero */}
      <div className="bg-gradient-to-r from-blue-600 via-indigo-600 to-purple-700 rounded-2xl p-6 text-white relative overflow-hidden">
        <div className="absolute top-0 right-0 w-64 h-64 bg-white/5 rounded-full -translate-y-1/2 translate-x-1/2 pointer-events-none" />
        <h1 className="text-2xl font-extrabold mb-0.5">
          Вітаємо, {user.full_name?.split(' ')[0] || user.username}! 👋
        </h1>
        <p className="text-blue-200 text-sm mb-4">
          {user.company_name
            ? `Захищаємо ${user.company_name} разом`
            : 'Підвищуйте кібербезпеку вашого бізнесу'}
        </p>
        <div className="flex items-center gap-3">
          <div className="flex-1 h-2.5 bg-white/20 rounded-full overflow-hidden">
            <div
              className="h-full bg-white rounded-full transition-all duration-1000"
              style={{ width: `${overallPct}%` }}
            />
          </div>
          <span className="text-white font-bold text-sm min-w-[3rem] text-right">{overallPct}%</span>
        </div>
        <p className="text-blue-200 text-xs mt-1">
          Завершено {completed} з {modules.length} модулів
        </p>
      </div>

      {/* Stats */}
      <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
        {stats.map(({ icon: Icon, label, value, color, bg }) => (
          <div key={label} className={`${bg} rounded-xl p-4`}>
            <Icon size={20} className={`${color} mb-2`} />
            <p className="text-xs text-gray-500 leading-tight">{label}</p>
            <p className={`font-extrabold text-xl ${color} mt-0.5`}>{value}</p>
          </div>
        ))}
      </div>

      {/* Tools */}
      <div>
        <h2 className="text-base font-bold text-gray-800 mb-3 flex items-center gap-2">
          🛠️ Інтерактивні інструменти
        </h2>
        <div className="grid sm:grid-cols-2 gap-3">
          {/* Password Checker */}
          <button
            onClick={() => toggleTool('password')}
            className={`flex items-center gap-4 p-5 rounded-2xl border-2 transition-all text-left w-full
              ${activeTool === 'password'
                ? 'border-blue-500 bg-blue-50 shadow-md'
                : 'border-gray-200 bg-white hover:border-blue-300 hover:shadow-sm'}`}
          >
            <div className="w-12 h-12 bg-blue-100 rounded-xl flex items-center justify-center flex-shrink-0">
              <Key size={22} className="text-blue-600" />
            </div>
            <div>
              <p className="font-bold text-gray-800">Перевірка паролю</p>
              <p className="text-xs text-gray-500 mt-0.5">Аналіз ентропії та стійкості</p>
            </div>
          </button>

          {/* Phishing Simulator */}
          <button
            onClick={() => toggleTool('phishing')}
            className={`flex items-center gap-4 p-5 rounded-2xl border-2 transition-all text-left w-full
              ${activeTool === 'phishing'
                ? 'border-red-500 bg-red-50 shadow-md'
                : 'border-gray-200 bg-white hover:border-red-300 hover:shadow-sm'}`}
          >
            <div className="w-12 h-12 bg-red-100 rounded-xl flex items-center justify-center flex-shrink-0">
              <Mail size={22} className="text-red-600" />
            </div>
            <div>
              <p className="font-bold text-gray-800">Симулятор фішингу</p>
              <p className="text-xs text-gray-500 mt-0.5">Навчіться розпізнавати атаки</p>
            </div>
          </button>
        </div>
      </div>

      {/* Active tool */}
      {activeTool === 'password'  && <PasswordChecker />}
      {activeTool === 'phishing'  && <PhishingSimulator />}

      {/* Error notice */}
      {error && (
        <div className="bg-amber-50 border border-amber-200 rounded-xl p-4 text-sm text-amber-700">
          ⚠️ {error} — інструменти вище працюють без підключення до сервера.
        </div>
      )}

      {/* Modules */}
      <div>
        <h2 className="text-base font-bold text-gray-800 mb-3 flex items-center gap-2">
          <BookOpen size={18} className="text-gray-600" /> Навчальні модулі
        </h2>

        {loading && (
          <div className="grid sm:grid-cols-2 lg:grid-cols-3 gap-4">
            {[1,2,3].map(i => (
              <div key={i} className="bg-gray-100 rounded-2xl h-48 animate-pulse" />
            ))}
          </div>
        )}

        {!loading && modules.length > 0 && (
          <div className="grid sm:grid-cols-2 lg:grid-cols-3 gap-4">
            {modules.map(m => (
              <ModuleCard
                key={m.id}
                module={m}
                progress={getProgress(m.id)}
                onClick={slug => console.log('Відкрити модуль:', slug)}
              />
            ))}
          </div>
        )}

        {!loading && modules.length === 0 && (
          <div className="text-center py-16 text-gray-400 bg-white rounded-2xl border border-gray-100">
            <Shield size={48} className="mx-auto mb-4 opacity-20" />
            <p className="font-semibold text-gray-500">Модулі ще не завантажені</p>
            <p className="text-sm mt-1">Підключіть бекенд або додайте модулі через адмін-панель</p>
          </div>
        )}
      </div>
    </div>
  );
}