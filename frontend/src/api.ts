export type Account = {
  id: string
  username: string
  email: string
  role: 'learner' | 'admin' | string
  is_active: boolean
  created_at: string
}

type QuizQuestion = {
  id: number
  prompt: string
  position: number
  options: Array<{ id: number; text: string; position: number }>
}

type QuizSummary = {
  id: number
  slug: string
}

export type QuizAnswerSelection = {
  question: string
  selectedOption: string
}

export type RemoteLessonProgress = {
  completed: Array<{ lesson_id: number; slug: string; completed_at: string }>
  completed_count: number
  available_count: number
}

export type DashboardData = {
  lessons_completed: number
  lessons_available: number
  lesson_percent: number
  quiz_attempts: number
  quiz_average_percent: number
  recent_activity: Array<{ event_type: string; details: Record<string, unknown>; created_at: string }>
  recommended_lessons: Array<{ id: number; slug: string; title: string; summary: string }>
}

export type TrainingScenario = {
  id: number
  slug: string
  title: string
  category: string
  scenario_text: string
  options: Array<{ id: number; text: string }>
}

export type LeaderboardEntry = {
  rank: number
  username: string
  learning_points: number
  completed_lessons: number
  quiz_attempts: number
  quiz_average_percent: number
  training_attempts: number
  achievements: number
  is_current_user: boolean
}

export type EmailAnalysis = {
  risk_score: number
  classification: 'legitimate' | 'suspicious' | 'phishing'
  warning_signs: string[]
  explanation: string
  recommended_actions: string[]
  analysis_source: 'local-rule-engine' | 'configured-ai-provider'
}

export type AssistantAnswer = {
  answer: string
  topics: string[]
  response_source: 'local-safe-fallback' | 'configured-ai-provider'
}

export type Certificate = {
  id: string
  verification_id: string
  course_name: string
  issued_at: string
}

const apiBaseUrl = (import.meta.env.VITE_API_BASE_URL || '/api').replace(/\/$/, '')
let csrfToken: string | null = null

export class ApiError extends Error {
  readonly status: number

  constructor(message: string, status: number) {
    super(message)
    this.name = 'ApiError'
    this.status = status
  }
}

async function loadCsrfToken(): Promise<string> {
  const response = await fetch(`${apiBaseUrl}/auth/csrf`, { credentials: 'include' })
  if (!response.ok) throw new ApiError('Could not start a secure account session.', response.status)
  const data = await response.json() as { csrf_token?: unknown }
  if (typeof data.csrf_token !== 'string') throw new ApiError('The API returned an invalid security token.', response.status)
  csrfToken = data.csrf_token
  return csrfToken
}

async function apiRequest<T>(path: string, init: RequestInit = {}): Promise<T> {
  const method = (init.method || 'GET').toUpperCase()
  const headers = new Headers(init.headers)
  headers.set('Accept', 'application/json')
  if (init.body) headers.set('Content-Type', 'application/json')
  if (!['GET', 'HEAD', 'OPTIONS'].includes(method)) {
    headers.set('X-CSRF-Token', csrfToken || await loadCsrfToken())
  }
  const response = await fetch(`${apiBaseUrl}${path}`, {
    ...init,
    method,
    headers,
    credentials: 'include',
  })
  if (response.status === 204) return undefined as T
  const data: unknown = await response.json().catch(() => null)
  if (!response.ok) {
    const detail = typeof data === 'object' && data !== null && 'detail' in data
      ? (data as { detail: unknown }).detail
      : null
    const message = typeof detail === 'string'
      ? detail
      : Array.isArray(detail) && detail[0] && typeof detail[0] === 'object' && 'msg' in detail[0]
        ? String((detail[0] as { msg: unknown }).msg)
        : 'The request could not be completed.'
    throw new ApiError(message, response.status)
  }
  return data as T
}

export function getCurrentUser(): Promise<Account | null> {
  return apiRequest<Account>('/auth/me').catch((error: unknown) => {
    if (error instanceof ApiError && error.status === 401) return null
    throw error
  })
}

export function login(email: string, password: string): Promise<Account> {
  return apiRequest<Account>('/auth/login', {
    method: 'POST',
    body: JSON.stringify({ email, password }),
  })
}

export function register(username: string, email: string, password: string): Promise<Account> {
  return apiRequest<Account>('/auth/register', {
    method: 'POST',
    body: JSON.stringify({ username, email, password }),
  })
}

export function logout(): Promise<void> {
  return apiRequest<void>('/auth/logout', { method: 'POST' })
}

export function requestPasswordReset(email: string): Promise<{ message: string; development_reset_token?: string }> {
  return apiRequest('/auth/forgot-password', {
    method: 'POST',
    body: JSON.stringify({ email }),
  })
}

export function confirmPasswordReset(token: string, newPassword: string): Promise<{ message: string }> {
  return apiRequest('/auth/reset-password', {
    method: 'POST',
    body: JSON.stringify({ token, new_password: newPassword }),
  })
}

export function completeLesson(slug: string): Promise<{ completed: boolean }> {
  return apiRequest<{ completed: boolean }>(`/lessons/${encodeURIComponent(slug)}/complete`, { method: 'POST' })
}

export function getLessonProgress(): Promise<RemoteLessonProgress> {
  return apiRequest<RemoteLessonProgress>('/progress/lessons')
}

export function getDashboard(): Promise<DashboardData> {
  return apiRequest<DashboardData>('/dashboard')
}

export function getTrainingScenarios(): Promise<TrainingScenario[]> {
  return apiRequest<TrainingScenario[]>('/training/scenarios')
}

export function submitTrainingAnswer(scenarioId: number, optionId: number): Promise<{ attempt_id: string; correct: boolean; explanation: string }> {
  return apiRequest(`/training/scenarios/${scenarioId}/submit`, {
    method: 'POST',
    body: JSON.stringify({ option_id: optionId }),
  })
}

export function getLeaderboard(): Promise<LeaderboardEntry[]> {
  return apiRequest<LeaderboardEntry[]>('/leaderboard')
}

export function analyzeEmail(sender: string, subject: string, body: string): Promise<EmailAnalysis> {
  return apiRequest('/ai/analyze-email', {
    method: 'POST',
    body: JSON.stringify({ sender, subject, body }),
  })
}

export function askAssistant(question: string): Promise<AssistantAnswer> {
  return apiRequest('/ai/assistant', {
    method: 'POST',
    body: JSON.stringify({ question }),
  })
}

export function issueCertificate(): Promise<Certificate> {
  return apiRequest('/certificates/issue', { method: 'POST' })
}

export function getCertificates(): Promise<Certificate[]> {
  return apiRequest<Certificate[]>('/certificates')
}

export function downloadCertificate(certificateId: string): Promise<void> {
  window.location.assign(`${apiBaseUrl}/certificates/${encodeURIComponent(certificateId)}/download`)
  return Promise.resolve()
}

function normalizeText(value: string): string {
  return value
    .replace(/[’‘]/g, "'")
    .replace(/[“”]/g, '"')
    .replace(/\s+/g, ' ')
    .trim()
    .toLowerCase()
}

export async function submitQuizAnswers(selections: QuizAnswerSelection[]): Promise<{ score: number; total_questions: number }> {
  const quizzes = await apiRequest<QuizSummary[]>('/quizzes')
  const quiz = quizzes.find((item) => item.slug === 'phishing-awareness-check')
  if (!quiz) throw new ApiError('The awareness quiz is not available on the server yet.', 404)

  const questions = await apiRequest<QuizQuestion[]>(`/quizzes/${quiz.id}/questions`)
  const answers = selections.map((selection) => {
    const question = questions.find((item) => normalizeText(item.prompt) === normalizeText(selection.question))
    const option = question?.options.find((item) => normalizeText(item.text) === normalizeText(selection.selectedOption))
    if (!question || !option) throw new ApiError('Quiz content changed; reload the quiz before submitting.', 409)
    return { question_id: question.id, option_id: option.id }
  })
  return apiRequest(`/quizzes/${quiz.id}/submit`, {
    method: 'POST',
    body: JSON.stringify({ answers }),
  })
}
