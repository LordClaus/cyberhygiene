import { useState, useCallback } from 'react';
import { Mail, AlertTriangle, CheckCircle, Eye, RefreshCw } from 'lucide-react';

interface BodyPart {
  id: string;
  text: string;
  suspicious: boolean;
  reason?: string;
}

interface Scenario {
  id: string;
  title: string;
  difficulty: 'beginner' | 'intermediate';
  email: {
    from_display: string;
    from_address: string;
    to: string;
    date: string;
    subject: string;
    body_parts: BodyPart[];
  };
  suspicious_count: number;
  tips: string[];
}

const SCENARIOS: Scenario[] = [
  {
    id: 's1',
    title: 'Сценарій 1: Підроблений лист від банку',
    difficulty: 'beginner',
    email: {
      from_display: 'ПриватБанк — Служба підтримки',
      from_address: 'support@privat24-secure-login.com',
      to: 'you@yourcompany.ua',
      date: '15 Жовтня 2024, 09:23',
      subject: '⚠️ ТЕРМІНОВО: Ваш рахунок буде заблоковано через 24 години!',
      body_parts: [
        { id: 'p1', text: 'Шановний клієнте,', suspicious: false },
        {
          id: 'p2',
          text: 'Ваш рахунок буде НЕГАЙНО ЗАБЛОКОВАНО через підозрілу активність. Вам необхідно підтвердити особисті дані протягом 24 годин, щоб уникнути блокування.',
          suspicious: true,
          reason: '🕐 Штучна терміновість — класична тактика фішингу. Мета — змусити вас діяти без роздумів.',
        },
        { id: 'p3', text: 'Для підтвердження натисніть:', suspicious: false },
        {
          id: 'p4',
          text: '👉 https://privat24-secure-verification.net/confirm?id=8472&token=abc',
          suspicious: true,
          reason: '🔗 Фальшиве посилання! Офіційні домени ПриватБанку: privatbank.ua та privat24.ua — а не privat24-secure-verification.net',
        },
        {
          id: 'p5',
          text: 'Вам знадобиться: ваш PIN-код, номер картки та CVV-код для підтвердження.',
          suspicious: true,
          reason: '🚫 Справжній банк НІКОЛИ не просить PIN або CVV через email або телефон!',
        },
        { id: 'p6', text: 'З повагою, Служба безпеки ПриватБанку.', suspicious: false },
      ],
    },
    suspicious_count: 3,
    tips: [
      '🔍 Перевіряйте домен відправника — офіційний ПриватБанк: privatbank.ua',
      '⏰ Будьте обережні з "терміновими" повідомленнями — це маніпуляція',
      '🔗 Наводьте курсор на посилання перед кліком (перевіряйте URL у статус-барі)',
      '🚫 Банки ніколи не просять PIN або CVV в електронному листі',
    ],
  },
  {
    id: 's2',
    title: 'Сценарій 2: Фейковий IT-відділ',
    difficulty: 'intermediate',
    email: {
      from_display: 'IT підтримка компанії',
      from_address: 'it-support@yourcompany-helpdesk.net',
      to: 'you@yourcompany.ua',
      date: '16 Жовтня 2024, 14:07',
      subject: 'Оновлення системи безпеки — потрібна ваша дія',
      body_parts: [
        { id: 'q1', text: 'Привіт,', suspicious: false },
        { id: 'q2', text: 'Наш IT-відділ проводить планове оновлення системи безпеки.', suspicious: false },
        {
          id: 'q3',
          text: 'Зверніть увагу: цей лист надіслано з нашого нового захищеного сервера helpdesk-tickets@yourcompany-helpdesk.net для захисту від спаму.',
          suspicious: true,
          reason: '📧 Справжній IT-відділ надсилає листи з корпоративного домену @yourcompany.ua, а не зовнішнього .net',
        },
        { id: 'q4', text: 'Будь ласка, натисніть посилання нижче та введіть корпоративні облікові дані для верифікації:', suspicious: false },
        {
          id: 'q5',
          text: '🔐 Верифікувати обліковий запис → http://bit.ly/3xK9mNp',
          suspicious: true,
          reason: '🔗 Скорочені URL (bit.ly, tinyurl) приховують справжній сайт. Ніколи не вводьте паролі за скороченими посиланнями!',
        },
        {
          id: 'q6',
          text: 'Якщо ви не пройдете верифікацію до кінця дня, доступ до корпоративних систем буде призупинено.',
          suspicious: true,
          reason: '😨 Погроза + штучний дедлайн = соціальна інженерія. Перевірте запит безпосередньо в IT-відділі.',
        },
      ],
    },
    suspicious_count: 3,
    tips: [
      '📧 IT-відділ завжди використовує корпоративний email домен',
      '🔗 Ніколи не переходьте за скороченими посиланнями у підозрілих листах',
      '📞 При сумнівах — зателефонуйте в IT-відділ безпосередньо (не відповідайте на цей лист)',
      '🏢 Корпоративні системи не вимагають верифікації через зовнішні сервіси',
    ],
  },
];

export default function PhishingSimulator() {
  const [scenarioIdx, setScenarioIdx] = useState(0);
  const [found, setFound]       = useState<Set<string>>(new Set());
  const [revealed, setRevealed] = useState<string | null>(null);
  const [gameOver, setGameOver] = useState(false);

  const scenario = SCENARIOS[scenarioIdx];

  const handlePartClick = useCallback((partId: string, isSuspicious: boolean) => {
    if (gameOver) return;
    setRevealed(partId);
    if (isSuspicious) {
      setFound(prev => {
        const next = new Set(prev).add(partId);
        if (next.size >= scenario.suspicious_count) setGameOver(true);
        return next;
      });
    }
  }, [gameOver, scenario.suspicious_count]);

  const reset = useCallback(() => {
    setFound(new Set());
    setRevealed(null);
    setGameOver(false);
  }, []);

  const nextScenario = useCallback(() => {
    setScenarioIdx(i => (i + 1) % SCENARIOS.length);
    reset();
  }, [reset]);

  return (
    <div className="max-w-2xl mx-auto space-y-4">
      {/* Header */}
      <div className="bg-gradient-to-r from-red-500 to-orange-500 rounded-2xl p-5 text-white">
        <div className="flex items-center gap-3 mb-1">
          <Mail size={26} />
          <h2 className="text-xl font-bold">Симулятор фішингу</h2>
        </div>
        <p className="text-red-100 text-sm mb-3">
          Натискайте на підозрілі елементи листа. Знайдено:{' '}
          <strong>{found.size}/{scenario.suspicious_count}</strong>
        </p>
        <div className="h-2 bg-white/30 rounded-full overflow-hidden">
          <div
            className="h-full bg-white rounded-full transition-all duration-500"
            style={{ width: `${(found.size / scenario.suspicious_count) * 100}%` }}
          />
        </div>
      </div>

      {/* Scenario info */}
      <div className="flex items-center justify-between">
        <h3 className="font-semibold text-gray-700 text-sm">{scenario.title}</h3>
        <span className={`px-2 py-1 rounded text-xs font-semibold
          ${scenario.difficulty === 'beginner' ? 'bg-green-100 text-green-700' : 'bg-orange-100 text-orange-700'}`}>
          {scenario.difficulty === 'beginner' ? 'Початковий' : 'Середній'}
        </span>
      </div>

      {/* Email mockup */}
      <div className="bg-white border-2 border-gray-200 rounded-2xl overflow-hidden shadow-sm">
        {/* Email header */}
        <div className="bg-gray-50 border-b border-gray-200 p-4 space-y-2 text-sm">
          <div className="flex items-start gap-2">
            <span className="text-gray-400 w-12 flex-shrink-0 pt-0.5 text-xs">Від:</span>
            <button
              onClick={() => handlePartClick('from_addr', true)}
              className={`text-left rounded-lg px-2 py-0.5 transition-all
                ${found.has('from_addr')
                  ? 'bg-red-100 text-red-800 ring-2 ring-red-300'
                  : 'hover:bg-yellow-50'}`}
            >
              <span className="font-semibold text-gray-800">{scenario.email.from_display}</span>
              <span className="text-gray-500 ml-1 font-mono text-xs">
                &lt;{scenario.email.from_address}&gt;
              </span>
            </button>
          </div>
          <div className="flex gap-2">
            <span className="text-gray-400 w-12 flex-shrink-0 text-xs">Кому:</span>
            <span className="text-gray-600">{scenario.email.to}</span>
          </div>
          <div className="flex gap-2">
            <span className="text-gray-400 w-12 flex-shrink-0 text-xs">Тема:</span>
            <span className="font-semibold text-gray-800">{scenario.email.subject}</span>
          </div>
          <div className="text-xs text-gray-400">{scenario.email.date}</div>
        </div>

        {/* Email body */}
        <div className="p-5 space-y-2">
          {scenario.email.body_parts.map(part => (
            <div key={part.id}>
              <button
                onClick={() => handlePartClick(part.id, part.suspicious)}
                className={`w-full text-left rounded-xl px-3 py-2 text-sm leading-relaxed transition-all
                  ${found.has(part.id)
                    ? 'bg-red-100 ring-2 ring-red-400 text-red-900 font-medium'
                    : revealed === part.id && part.suspicious
                    ? 'bg-orange-50 ring-2 ring-orange-300'
                    : part.suspicious
                    ? 'hover:bg-yellow-50 hover:ring-1 hover:ring-yellow-300 cursor-pointer'
                    : 'hover:bg-gray-50 cursor-default'}`}
              >
                {part.text}
              </button>
              {(found.has(part.id) || revealed === part.id) && part.suspicious && part.reason && (
                <div className="flex gap-2 bg-amber-50 border border-amber-200 rounded-lg px-3 py-2 mt-1 text-xs text-amber-800">
                  <AlertTriangle size={14} className="flex-shrink-0 mt-0.5 text-amber-500" />
                  <span>{part.reason}</span>
                </div>
              )}
            </div>
          ))}
        </div>
      </div>

      {/* Completion */}
      {gameOver && (
        <div className="bg-green-50 border-2 border-green-200 rounded-2xl p-5">
          <div className="flex items-center gap-3 mb-4">
            <CheckCircle className="text-green-500 flex-shrink-0" size={28} />
            <div>
              <h3 className="font-bold text-green-800">Чудово! Всі загрози знайдено 🎉</h3>
              <p className="text-green-600 text-sm">Ви виявили {scenario.suspicious_count} підозрілих елементи</p>
            </div>
          </div>
          <div className="space-y-2 mb-4">
            <p className="font-semibold text-gray-700 text-sm">🛡️ Ключові правила:</p>
            {scenario.tips.map((tip, i) => (
              <div key={i} className="flex items-start gap-2 text-sm text-gray-600">
                <span className="text-green-500 flex-shrink-0">✓</span>
                {tip}
              </div>
            ))}
          </div>
          <div className="flex gap-3">
            <button
              onClick={reset}
              className="flex-1 flex items-center justify-center gap-2 py-2.5 bg-white
                         border-2 border-green-300 text-green-700 rounded-xl font-semibold
                         hover:bg-green-50 transition-colors text-sm"
            >
              <RefreshCw size={15} /> Повторити
            </button>
            <button
              onClick={nextScenario}
              className="flex-1 py-2.5 bg-green-500 text-white rounded-xl font-semibold
                         hover:bg-green-600 transition-colors text-sm"
            >
              Наступний →
            </button>
          </div>
        </div>
      )}

      {!gameOver && (
        <p className="text-center text-xs text-gray-400 flex items-center justify-center gap-1">
          <Eye size={13} />
          Натискайте на будь-який елемент — безпечний чи підозрілий
        </p>
      )}
    </div>
  );
}