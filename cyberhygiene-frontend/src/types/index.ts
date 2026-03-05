// ── Користувач ──────────────────────────────────────────────────────────
export type UserRole = 'employee' | 'manager' | 'admin';

export interface User {
  id: number;
  email: string;
  username: string;
  full_name: string | null;
  company_name: string | null;
  role: UserRole;
  is_verified: boolean;
}

export interface AuthTokens {
  access_token: string;
  token_type: string;
  expires_in: number;
}

export interface AuthResponse {
  user: User;
  tokens: AuthTokens;
  message: string;
}

// ── Навчальні модулі ─────────────────────────────────────────────────────
export type Difficulty = 'beginner' | 'intermediate' | 'advanced';
export type ModuleCategory = 'passwords' | 'phishing' | 'network' | 'social' | 'updates';

export interface Module {
  id: number;
  title: string;
  slug: string;
  description: string;
  category: ModuleCategory;
  difficulty: Difficulty;
  duration_min: number;
  icon_name: string;
  is_published: boolean;
  order_index: number;
}

export interface QuestionOption {
  id: string;
  text: string;
}

export interface QuizQuestion {
  id: number;
  question: string;
  question_type: 'single_choice' | 'multiple_choice' | 'true_false';
  options: QuestionOption[];
  order_index: number;
  points: number;
}

export interface ModuleDetail extends Module {
  content: string;
  metadata_json: Record<string, unknown> | null;
  questions: QuizQuestion[];
}

// ── Результати ────────────────────────────────────────────────────────────
export interface AnswerDetail {
  question_id: number;
  selected: string[];
  correct: string[];
  is_correct: boolean;
  explanation: string | null;
}

export interface TestResult {
  id: number;
  module_id: number;
  score: number;
  max_score: number;
  earned_score: number;
  passed: boolean;
  attempt_num: number;
  time_spent_sec: number;
  feedback: string | null;
  answers_detail: AnswerDetail[] | null;
}

export interface UserProgress {
  module_id: number;
  status: 'not_started' | 'in_progress' | 'completed';
  progress_pct: number;
  time_spent_sec: number;
  completed_at: string | null;
}

// ── Аналіз паролів ────────────────────────────────────────────────────────
export type PasswordStrength = 'weak' | 'fair' | 'good' | 'strong' | 'excellent';

export interface PasswordAnalysis {
  score: number;
  strength: PasswordStrength;
  entropy_bits: number;
  length: number;
  checks: {
    has_uppercase: boolean;
    has_lowercase: boolean;
    has_digits: boolean;
    has_special: boolean;
    is_common_password: boolean;
  };
  suggestions: string[];
}