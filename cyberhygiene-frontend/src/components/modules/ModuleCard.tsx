import { Clock, ChevronRight, CheckCircle, PlayCircle, BookOpen } from 'lucide-react';
import type { Module, UserProgress } from '../../types';

interface Props {
  module: Module;
  progress?: UserProgress;
  onClick: (slug: string) => void;
}

const GRADIENTS: Record<string, string> = {
  passwords: 'from-blue-500 to-indigo-600',
  phishing:  'from-red-500 to-orange-600',
  network:   'from-green-500 to-teal-600',
  social:    'from-purple-500 to-pink-600',
  updates:   'from-yellow-500 to-orange-500',
};

const DIFFICULTY: Record<string, { label: string; cls: string }> = {
  beginner:     { label: 'Початковий', cls: 'bg-green-50 text-green-700'  },
  intermediate: { label: 'Середній',   cls: 'bg-yellow-50 text-yellow-700' },
  advanced:     { label: 'Просунутий', cls: 'bg-red-50 text-red-700'      },
};

export default function ModuleCard({ module, progress, onClick }: Props) {
  const gradient = GRADIENTS[module.category] || 'from-gray-500 to-gray-700';
  const status = progress?.status || 'not_started';
  const pct = progress?.progress_pct || 0;
  const diff = DIFFICULTY[module.difficulty] || DIFFICULTY.beginner;

  return (
    <div
      onClick={() => onClick(module.slug)}
      className="bg-white rounded-2xl shadow-sm border border-gray-100 overflow-hidden
                 cursor-pointer hover:shadow-md hover:-translate-y-0.5 transition-all duration-200 group"
    >
      <div className={`h-1.5 bg-gradient-to-r ${gradient}`} />
      <div className="p-5">
        {/* Top row */}
        <div className="flex items-center justify-between mb-3">
          <span className={`px-2 py-0.5 rounded-md text-xs font-semibold ${diff.cls}`}>
            {diff.label}
          </span>
          {status === 'completed'   && <CheckCircle size={17} className="text-green-500" />}
          {status === 'in_progress' && <PlayCircle size={17} className="text-blue-500" />}
          {status === 'not_started' && <BookOpen size={17} className="text-gray-300" />}
        </div>

        <h3 className="font-bold text-gray-800 mb-1.5 group-hover:text-blue-600 transition-colors line-clamp-2">
          {module.title}
        </h3>
        <p className="text-gray-500 text-sm leading-relaxed line-clamp-2 mb-4">
          {module.description}
        </p>

        {/* Progress bar */}
        {status !== 'not_started' && (
          <div className="mb-4">
            <div className="flex justify-between text-xs text-gray-400 mb-1">
              <span>Прогрес</span>
              <span>{Math.round(pct)}%</span>
            </div>
            <div className="h-1.5 bg-gray-100 rounded-full overflow-hidden">
              <div
                className={`h-full bg-gradient-to-r ${gradient} rounded-full transition-all`}
                style={{ width: `${pct}%` }}
              />
            </div>
          </div>
        )}

        <div className="flex items-center justify-between">
          <div className="flex items-center gap-1 text-gray-400 text-xs">
            <Clock size={12} />
            <span>{module.duration_min} хв</span>
          </div>
          <ChevronRight
            size={15}
            className="text-gray-300 group-hover:text-blue-500 group-hover:translate-x-1 transition-all"
          />
        </div>
      </div>
    </div>
  );
}