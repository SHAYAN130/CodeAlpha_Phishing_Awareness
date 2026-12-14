import { useCallback, useEffect, useMemo, useRef, useState } from 'react'
import type { FormEvent } from 'react'
import {
  Activity,
  ArrowRight,
  BadgeCheck,
  BookOpen,
  CheckCircle2,
  ChevronRight,
  ClipboardCheck,
  Clock3,
  Globe2,
  LayoutDashboard,
  LockKeyhole,
  Mail,
  Menu,
  MessageSquareText,
  Search,
  ShieldAlert,
  ShieldCheck,
  Smartphone,
  Target,
  Trophy,
  X,
} from 'lucide-react'
import {
  Area,
  AreaChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts'
import {
  BrowserRouter,
  Link,
  NavLink,
  Route,
  Routes,
  useNavigate,
  useParams,
} from 'react-router-dom'
import {
  analyzeEmail,
  ApiError,
  completeLesson as completeLessonApi,
  confirmPasswordReset,
  askAssistant,
  getCertificates,
  getCurrentUser,
  getDashboard,
  getLessonProgress,
  getLeaderboard,
  getTrainingScenarios,
  downloadCertificate,
  issueCertificate,
  login as loginApi,
  logout as logoutApi,
  register as registerApi,
  requestPasswordReset,
  submitQuizAnswers,
  submitTrainingAnswer,
} from './api'
import type {
  Account,
  Certificate,
  DashboardData,
  EmailAnalysis,
  LeaderboardEntry,
  QuizAnswerSelection,
  TrainingScenario,
} from './api'
import './App.css'

type Lesson = {
  id: string
  title: string
  category: string
  duration: string
  summary: string
  keyPoints: string[]
}

type QuizAttempt = {
  score: number
  total: number
  completedAt: string
}

type ProgressData = {
  completedLessonIds: string[]
  quizAttempts: QuizAttempt[]
  activityByDate: Record<string, number>
}

type StoredState = {
  progress: ProgressData
  error: string | null
}

const storageKey = 'phishaware.learning.v1'
const emptyProgress: ProgressData = {
  completedLessonIds: [],
  quizAttempts: [],
  activityByDate: {},
}

const lessons: Lesson[] = [
  {
    id: 'phishing-basics',
    title: 'Phishing: the essentials',
    category: 'Fundamentals',
    duration: '5 min',
    summary: 'Learn what phishing is and why deceptive messages can feel convincing.',
    keyPoints: [
      'Phishing uses impersonation and social pressure to prompt an unsafe action.',
      'Attack attempts can arrive by email, text, voice call, or a fake website.',
      'Pause and verify unexpected requests through a separate trusted channel.',
    ],
  },
  {
    id: 'email-signals',
    title: 'Reading suspicious emails',
    category: 'Email safety',
    duration: '6 min',
    summary: 'Review sender details, unexpected requests, and pressure tactics.',
    keyPoints: [
      'Check the full sender address, not only the display name.',
      'Be careful with unexpected attachments and requests for passwords or codes.',
      'Use a known bookmark or official app instead of an unexpected message link.',
    ],
  },
  {
    id: 'sms-smishing',
    title: 'Smishing: phishing by text',
    category: 'Mobile safety',
    duration: '4 min',
    summary: 'Spot suspicious delivery, account, and payment messages on your phone.',
    keyPoints: [
      'Smishing is phishing delivered through SMS or a messaging app.',
      'Do not reply with private details or one-time verification codes.',
      'Check claims in the service’s official app or a contact method you already trust.',
    ],
  },
  {
    id: 'fake-websites',
    title: 'Recognizing fake websites',
    category: 'Web safety',
    duration: '5 min',
    summary: 'Learn how look-alike pages and domains can imitate familiar services.',
    keyPoints: [
      'Read the complete domain carefully; small spelling changes can be meaningful.',
      'A logo or encrypted connection does not prove a site is genuine.',
      'Reach important services from a saved bookmark or by typing a known address.',
    ],
  },
  {
    id: 'social-engineering',
    title: 'Social engineering and urgency',
    category: 'People and process',
    duration: '5 min',
    summary: 'Understand how urgency, authority, and familiarity can influence decisions.',
    keyPoints: [
      'A familiar name or personal detail does not prove a request is authentic.',
      'Unexpected payment, access, or secrecy requests deserve independent verification.',
      'Taking time to check is a security habit, not an inconvenience.',
    ],
  },
  {
    id: 'account-defense',
    title: 'Protecting your accounts',
    category: 'Account security',
    duration: '4 min',
    summary: 'Build safer habits with unique passwords and multi-factor authentication.',
    keyPoints: [
      'Use a unique password for each important account.',
      'Enable multi-factor authentication where available.',
      'Report suspected credential exposure promptly and follow support guidance.',
    ],
  },
]

const threats = [
  { title: 'Email phishing', channel: 'Email', detail: 'A deceptive email impersonates a trusted organization and asks you to act.', icon: Mail },
  { title: 'Smishing', channel: 'Text message', detail: 'A suspicious text uses delivery, account, or payment claims to create urgency.', icon: Smartphone },
  { title: 'Website impersonation', channel: 'Web', detail: 'A look-alike website imitates a familiar service to mislead visitors.', icon: Globe2 },
  { title: 'Vishing', channel: 'Voice call', detail: 'A caller or voicemail pressures someone to share information or follow instructions.', icon: MessageSquareText },
  { title: 'Spear phishing', channel: 'Targeted message', detail: 'A tailored message uses personal or workplace context to appear credible.', icon: Target },
]

const questions = [
  {
    question: 'An unexpected email says your account will close in 10 minutes. What is the safest first step?',
    options: ['Click its button immediately', 'Check through the service’s known app or website', 'Reply and ask if it is real', 'Forward it to a friend to check'],
    answer: 1,
    explanation: 'Urgency is a common pressure tactic. Use a known app, bookmark, or contact method to check independently.',
  },
  {
    question: 'A message asks you to reply with your password and a one-time code. What should you do?',
    options: ['Send only the code', 'Send the password if there is a company logo', 'Do not share either; report the request through a trusted channel', 'Ask the sender to promise it is safe'],
    answer: 2,
    explanation: 'Passwords and verification codes should not be shared in response to a message.',
  },
  {
    question: 'What best describes spear phishing?',
    options: ['A random message sent to many people', 'A targeted message tailored to a person or group', 'A phone call from a recorded menu', 'A normal software update'],
    answer: 1,
    explanation: 'Spear phishing is targeted and may use personal or workplace details. Verify unusual requests independently.',
  },
  {
    question: 'You receive a text about a delivery you were not expecting. What is the safer response?',
    options: ['Use the message link', 'Reply with your address', 'Check the company’s official app or a saved bookmark', 'Forward the text to friends'],
    answer: 2,
    explanation: 'Smishing uses text messages to prompt unsafe action. Check delivery information using a trusted app or site.',
  },
  {
    question: 'A caller claiming to be tech support asks you to install a tool and read out a code. What should you do?',
    options: ['Follow the steps because they called', 'End the call and contact support using a known number', 'Share the code but not your password', 'Search for a number while staying on the call'],
    answer: 1,
    explanation: 'End unexpected calls and contact the organization using a trusted number.',
  },
  {
    question: 'Which clue can suggest a website is fake?',
    options: ['It uses familiar colors', 'It asks for more sensitive information than the task needs', 'It loads quickly', 'It has a sign-in form'],
    answer: 1,
    explanation: 'Unexpected or excessive requests for sensitive information are a warning sign. A familiar design proves little.',
  },
  {
    question: 'An email that appears to be from your manager urgently asks for gift cards. What should you do?',
    options: ['Buy them and send the codes', 'Reply to confirm', 'Verify through a separate, known contact method', 'Ask another employee to buy them'],
    answer: 2,
    explanation: 'Verify unexpected payment requests using a contact method you already know, not by replying.',
  },
  {
    question: 'What does a padlock icon in a browser tell you?',
    options: ['The website is operated by the real company', 'The page is guaranteed to be safe', 'The connection is encrypted, but the site may still be untrustworthy', 'The website cannot collect information'],
    answer: 2,
    explanation: 'Encryption protects the connection, but does not prove the site itself is trustworthy.',
  },
  {
    question: 'You opened a suspicious link but did not enter information. What is a sensible next step?',
    options: ['Ignore it in every case', 'Close the page and report it through the proper process', 'Share the link so others can test it', 'Reply to the original message'],
    answer: 1,
    explanation: 'Close the page and report the incident. Tell IT or security if anything was downloaded or the device behaves unusually.',
  },
  {
    question: 'Which habit can reduce the impact of a compromised password?',
    options: ['Reuse one easy password', 'Use unique passwords and enable multi-factor authentication', 'Write it in an email draft', 'Share it with a coworker'],
    answer: 1,
    explanation: 'Unique passwords limit reuse across accounts, and multi-factor authentication adds protection.',
  },
]

function isProgressData(value: unknown): value is ProgressData {
  if (typeof value !== 'object' || value === null) return false
  const candidate = value as Record<string, unknown>
  return Array.isArray(candidate.completedLessonIds)
    && candidate.completedLessonIds.every((id) => typeof id === 'string')
    && Array.isArray(candidate.quizAttempts)
    && candidate.quizAttempts.every((attempt) => (
      typeof attempt === 'object'
      && attempt !== null
      && typeof (attempt as Record<string, unknown>).score === 'number'
      && typeof (attempt as Record<string, unknown>).total === 'number'
      && typeof (attempt as Record<string, unknown>).completedAt === 'string'
    ))
    && typeof candidate.activityByDate === 'object'
    && candidate.activityByDate !== null
    && !Array.isArray(candidate.activityByDate)
}

function readStoredState(): StoredState {
  try {
    const raw = localStorage.getItem(storageKey)
    if (!raw) return { progress: emptyProgress, error: null }
    const parsed: unknown = JSON.parse(raw)
    if (!isProgressData(parsed)) throw new Error('Stored progress has an unexpected format.')
    return { progress: parsed, error: null }
  } catch (error) {
    console.error('Could not read saved PhishAware progress.', error)
    return {
      progress: emptyProgress,
      error: 'Saved progress could not be read. New progress will remain available for this visit only.',
    }
  }
}

function localDateKey(date = new Date()): string {
  const year = date.getFullYear()
  const month = String(date.getMonth() + 1).padStart(2, '0')
  const day = String(date.getDate()).padStart(2, '0')
  return `${year}-${month}-${day}`
}

function makeLastSevenDays(activityByDate: Record<string, number>) {
  return Array.from({ length: 7 }, (_, index) => {
    const date = new Date()
    date.setDate(date.getDate() - (6 - index))
    return {
      day: date.toLocaleDateString(undefined, { weekday: 'short' }),
      lessons: activityByDate[localDateKey(date)] ?? 0,
    }
  })
}

function App() {
  return (
    <BrowserRouter>
      <AppShell />
    </BrowserRouter>
  )
}

function AppShell() {
  const [stored, setStored] = useState<StoredState>(readStoredState)
  const initialGuestLessonIds = useRef(stored.progress.completedLessonIds)
  const [mobileNavOpen, setMobileNavOpen] = useState(false)
  const [account, setAccount] = useState<Account | null>(null)
  const [apiNotice, setApiNotice] = useState('')

  const mergeAccountProgress = useCallback((guestLessonIds: string[], isActive: () => boolean = () => true) => {
    void getLessonProgress()
      .then((remote) => {
        if (!isActive()) return
        const remoteIds = remote.completed.map((item) => item.slug)
        const mergedIds = [...new Set([...guestLessonIds, ...remoteIds])]
        for (const slug of guestLessonIds) {
          if (!remoteIds.includes(slug)) {
            void completeLessonApi(slug).catch(() => {
              if (isActive()) setApiNotice('Some guest lesson progress could not sync to your account.')
            })
          }
        }
        setStored((current) => ({
          ...current,
          progress: { ...current.progress, completedLessonIds: mergedIds },
        }))
      })
      .catch(() => {
        if (isActive()) setApiNotice('Account progress could not be loaded.')
      })
  }, [])

  useEffect(() => {
    let active = true
    void getCurrentUser()
      .then((user) => {
        if (active) setAccount(user)
        if (user) mergeAccountProgress(initialGuestLessonIds.current, () => active)
      })
      .catch(() => {
        if (active) setApiNotice('Account services are unavailable. Guest learning is still available.')
      })
    return () => { active = false }
  }, [mergeAccountProgress])

  function updateProgress(update: (progress: ProgressData) => ProgressData) {
    const progress = update(stored.progress)
    let error: string | null = null
    try {
      localStorage.setItem(storageKey, JSON.stringify(progress))
    } catch (caught) {
      console.error('Could not save PhishAware progress.', caught)
      error = 'Progress could not be saved in this browser. You can continue this session.'
    }
    setStored({ progress, error })
  }

  function completeLesson(lessonId: string) {
    if (stored.progress.completedLessonIds.includes(lessonId)) return
    const date = localDateKey()
    updateProgress((progress) => ({
      ...progress,
      completedLessonIds: [...progress.completedLessonIds, lessonId],
      activityByDate: {
        ...progress.activityByDate,
        [date]: (progress.activityByDate[date] ?? 0) + 1,
      }
    }))
    if (account) {
      void completeLessonApi(lessonId).catch((error: unknown) => {
        setApiNotice(error instanceof ApiError ? error.message : 'Lesson progress could not sync with your account.')
      })
    }
  }

  function saveQuizAttempt(score: number, total: number, selections: QuizAnswerSelection[]) {
    const date = localDateKey()
    updateProgress((progress) => ({
      ...progress,
      quizAttempts: [
        { score, total, completedAt: new Date().toISOString() },
        ...progress.quizAttempts,
      ],
      activityByDate: {
        ...progress.activityByDate,
        [date]: (progress.activityByDate[date] ?? 0) + 1,
      },
    }))
    if (account) {
      void submitQuizAnswers(selections)
        .then(() => setApiNotice('Quiz result saved to your account.'))
        .catch((error: unknown) => {
          setApiNotice(error instanceof ApiError ? error.message : 'Quiz result could not sync with your account.')
        })
    }
  }

  const navItems = [
    { to: '/', label: 'Dashboard', icon: LayoutDashboard, end: true },
    { to: '/academy', label: 'Learning academy', icon: BookOpen },
    { to: '/threats', label: 'Threat library', icon: ShieldAlert },
    { to: '/quiz', label: 'Knowledge check', icon: ClipboardCheck },
    { to: '/training', label: 'Phishing simulations', icon: Target },
    { to: '/leaderboard', label: 'Leaderboard', icon: Trophy },
    { to: '/security', label: 'Security center', icon: LockKeyhole },
  ]

  return (
    <div className="app-shell min-h-screen">
      {mobileNavOpen && (
        <button
          className="mobile-backdrop"
          aria-label="Close navigation"
          onClick={() => setMobileNavOpen(false)}
        />
      )}
      <aside className={`sidebar ${mobileNavOpen ? 'sidebar-open' : ''}`}>
        <Link className="brand" to="/" onClick={() => setMobileNavOpen(false)}>
          <span className="brand-icon"><ShieldCheck size={20} /></span>
          <span>Phish<span>Aware</span></span>
        </Link>
        <p className="sidebar-caption">AWARENESS PLATFORM</p>
        <nav className="sidebar-nav" aria-label="Main navigation">
          {navItems.map(({ to, label, icon: Icon, end }) => (
            <NavLink
              key={to}
              to={to}
              end={end}
              className={({ isActive }) => `nav-link ${isActive ? 'nav-link-active' : ''}`}
              onClick={() => setMobileNavOpen(false)}
            >
              <Icon size={17} aria-hidden="true" />
              <span>{label}</span>
              {label === 'Knowledge check' && <span className="nav-count">10</span>}
            </NavLink>
          ))}
        </nav>
        <div className="sidebar-bottom">
          <div className="sidebar-status"><span /> Learning mode</div>
          <p>Guest progress is stored locally and can sync after signing in.</p>
        </div>
      </aside>

      <main className="main-area">
        <header className="topbar">
          <button
            className="menu-button"
            type="button"
            aria-label={mobileNavOpen ? 'Close navigation' : 'Open navigation'}
            aria-expanded={mobileNavOpen}
            onClick={() => setMobileNavOpen((open) => !open)}
          >
            {mobileNavOpen ? <X size={20} /> : <Menu size={20} />}
          </button>
          <div className="topbar-title">
            <span className="topbar-kicker">PHISHING AWARENESS</span>
            <strong>Learn to spot the signals</strong>
          </div>
          <div className="topbar-profile">
            <span>{account ? account.username.slice(0, 2).toUpperCase() : 'PL'}</span>
            <div><strong>{account?.username ?? 'Learning mode'}</strong><small>{account?.email ?? 'Guest profile'}</small></div>
          </div>
          <AccountControl
            account={account}
            onAuthenticated={(user) => {
              setAccount(user)
              setApiNotice(`Signed in as ${user.username}.`)
              mergeAccountProgress(stored.progress.completedLessonIds)
            }}
            onLogout={() => { setAccount(null); setApiNotice('You have signed out.') }}
          />
        </header>

        {stored.error && <div className="storage-warning" role="status">{stored.error}</div>}
        {apiNotice && <div className="api-notice" role="status">{apiNotice}</div>}

        <div className="page-content">
          <Routes>
            <Route
              path="/"
              element={<Dashboard progress={stored.progress} />}
            />
            <Route
              path="/academy"
              element={<Academy progress={stored.progress} />}
            />
            <Route
              path="/academy/:lessonId"
              element={<LessonDetail progress={stored.progress} onComplete={completeLesson} />}
            />
            <Route path="/threats" element={<ThreatLibrary />} />
            <Route
              path="/quiz"
              element={<Quiz onComplete={saveQuizAttempt} />}
            />
            <Route path="/training" element={<TrainingSimulator />} />
            <Route path="/leaderboard" element={<Leaderboard />} />
            <Route path="/security" element={<SecurityCenter />} />
            <Route path="*" element={<NotFound />} />
          </Routes>
        </div>
      </main>
    </div>
  )
}

function AccountControl({
  account,
  onAuthenticated,
  onLogout,
}: {
  account: Account | null
  onAuthenticated: (account: Account) => void
  onLogout: () => void
}) {
  const [open, setOpen] = useState(false)
  const [mode, setMode] = useState<'login' | 'register' | 'reset-request' | 'reset-confirm'>('login')
  const [username, setUsername] = useState('')
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [resetToken, setResetToken] = useState('')
  const [message, setMessage] = useState('')
  const [busy, setBusy] = useState(false)

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    setBusy(true)
    setMessage('')
    try {
      if (mode === 'reset-request') {
        const result = await requestPasswordReset(email)
        setMessage(result.message)
        setMode('reset-confirm')
      } else if (mode === 'reset-confirm') {
        const result = await confirmPasswordReset(resetToken, password)
        setMessage(result.message)
        setResetToken('')
        setPassword('')
        setMode('login')
      } else {
        const user = mode === 'login'
          ? await loginApi(email, password)
          : await registerApi(username, email, password)
        setPassword('')
        setOpen(false)
        onAuthenticated(user)
      }
    } catch (error) {
      setMessage(error instanceof ApiError ? error.message : 'Account request failed. Please try again.')
    } finally {
      setBusy(false)
    }
  }

  async function signOut() {
    setBusy(true)
    setMessage('')
    try {
      await logoutApi()
      onLogout()
      setOpen(false)
    } catch (error) {
      setMessage(error instanceof ApiError ? error.message : 'Could not sign out. Please try again.')
    } finally {
      setBusy(false)
    }
  }

  return (
    <div className="account-control">
      <button
        className="account-toggle"
        type="button"
        aria-expanded={open}
        onClick={() => { setOpen((value) => !value); setMessage('') }}
      >
        {account ? 'Account' : 'Sign in'}
      </button>
      {open && (
        <section className="account-panel" aria-label="Account">
          {account ? (
            <>
              <strong>{account.username}</strong>
              <span>{account.email}</span>
              <button className="button button-secondary" type="button" disabled={busy} onClick={() => void signOut()}>
                {busy ? 'Signing out…' : 'Sign out'}
              </button>
            </>
          ) : (
            <>
              <div className="account-mode">
                <button type="button" aria-pressed={mode === 'login'} onClick={() => { setMode('login'); setMessage('') }}>Sign in</button>
                <button type="button" aria-pressed={mode === 'register'} onClick={() => { setMode('register'); setMessage('') }}>Create account</button>
                <button type="button" aria-pressed={mode === 'reset-request'} onClick={() => { setMode('reset-request'); setMessage('') }}>Reset password</button>
              </div>
              <form onSubmit={(event) => void submit(event)}>
                {mode === 'register' && (
                  <label>
                    Username
                    <input required minLength={3} maxLength={40} autoComplete="username" value={username} onChange={(event) => setUsername(event.target.value)} />
                  </label>
                )}
                {mode !== 'reset-confirm' && (
                  <label>
                    Email
                    <input required type="email" autoComplete="email" value={email} onChange={(event) => setEmail(event.target.value)} />
                  </label>
                )}
                {mode === 'reset-confirm' && (
                  <label>
                    Reset token
                    <input required minLength={32} maxLength={256} value={resetToken} onChange={(event) => setResetToken(event.target.value)} />
                  </label>
                )}
                {mode !== 'reset-request' && (
                  <label>
                    {mode === 'reset-confirm' ? 'New password' : 'Password'}
                    <input required type="password" minLength={12} maxLength={128} autoComplete={mode === 'login' ? 'current-password' : 'new-password'} value={password} onChange={(event) => setPassword(event.target.value)} />
                  </label>
                )}
                <button className="button button-primary" type="submit" disabled={busy}>
                  {busy ? 'Please wait…' : mode === 'login' ? 'Sign in' : mode === 'register' ? 'Create account' : mode === 'reset-request' ? 'Request reset' : 'Set new password'}
                </button>
              </form>
            </>
          )}
          {message && <p className="account-message" role="alert">{message}</p>}
        </section>
      )}
    </div>
  )
}

function Dashboard({ progress }: { progress: ProgressData }) {
  const [remote, setRemote] = useState<DashboardData | null>(null)
  useEffect(() => {
    let active = true
    void getDashboard()
      .then((data) => { if (active) setRemote(data) })
      .catch(() => { if (active) setRemote(null) })
    return () => { active = false }
  }, [])
  const completed = remote?.lessons_completed ?? progress.completedLessonIds.length
  const lessonCount = remote?.lessons_available ?? lessons.length
  const percentage = remote?.lesson_percent ?? Math.round((completed / lessonCount) * 100)
  const quizAttempts = remote?.quiz_attempts ?? progress.quizAttempts.length
  const averageScore = remote?.quiz_average_percent
  const latestAttempt = progress.quizAttempts[0]
  const weekData = useMemo(() => makeLastSevenDays(progress.activityByDate), [progress.activityByDate])
  const hasActivity = weekData.some((day) => day.lessons > 0)

  return (
    <>
      <div className="welcome-row">
        <div><p className="eyebrow">YOUR LEARNING OVERVIEW</p><h1>Good to see you.</h1><p className="subheading">Build practical habits to recognize and respond to phishing.</p></div>
        <Link className="button button-primary" to="/academy">Continue learning <ArrowRight size={16} /></Link>
      </div>
      <section className="stat-grid" aria-label="Learning statistics">
        <StatCard label="Learning progress" value={`${percentage}%`} detail={`${completed} of ${lessons.length} lessons completed`} icon={Activity} tone="green" />
        <StatCard label="Lessons available" value={String(lessons.length)} detail="Short, practical modules" icon={BookOpen} tone="teal" />
        <StatCard label="Quiz attempts" value={String(quizAttempts)} detail="Completed knowledge checks" icon={ClipboardCheck} tone="blue" />
        <StatCard label="Average quiz score" value={averageScore !== undefined ? `${averageScore}%` : latestAttempt ? `${Math.round((latestAttempt.score / latestAttempt.total) * 100)}%` : '--'} detail={averageScore !== undefined ? 'Calculated from account attempts' : latestAttempt ? `${latestAttempt.score} correct out of ${latestAttempt.total}` : 'Take the quiz to get started'} icon={Target} tone="purple" />
      </section>

      <section className="dashboard-grid">
        <article className="panel activity-panel">
          <div className="panel-header"><div><p className="eyebrow">YOUR ACTIVITY</p><h2>Learning this week</h2></div><span className="panel-chip">Last 7 days</span></div>
          {hasActivity ? (
            <div className="chart-wrap" role="img" aria-label="Weekly lesson completion activity chart">
              <ResponsiveContainer width="100%" height={230}>
                <AreaChart data={weekData} margin={{ top: 10, right: 6, left: -22, bottom: 0 }}>
                  <defs><linearGradient id="activityFill" x1="0" y1="0" x2="0" y2="1"><stop offset="0%" stopColor="#39d6a8" stopOpacity={0.28} /><stop offset="95%" stopColor="#39d6a8" stopOpacity={0} /></linearGradient></defs>
                  <CartesianGrid stroke="#203943" strokeDasharray="3 5" vertical={false} />
                  <XAxis dataKey="day" axisLine={false} tickLine={false} tick={{ fill: '#89a2a3', fontSize: 11 }} />
                  <YAxis allowDecimals={false} axisLine={false} tickLine={false} tick={{ fill: '#89a2a3', fontSize: 10 }} />
                  <Tooltip contentStyle={{ background: '#102a35', border: '1px solid #31525a', borderRadius: 8, color: '#eaf5f3' }} />
                  <Area type="monotone" dataKey="lessons" name="Learning activities" stroke="#39d6a8" strokeWidth={2} fill="url(#activityFill)" />
                </AreaChart>
              </ResponsiveContainer>
            </div>
          ) : (
            <div className="empty-chart"><Activity size={24} /><strong>Your activity will appear here</strong><span>Complete a lesson or quiz to begin your weekly view.</span><Link to="/academy">Browse lessons <ChevronRight size={14} /></Link></div>
          )}
        </article>
        <article className="panel recommended-panel">
          <div className="panel-header"><div><p className="eyebrow">RECOMMENDED NEXT</p><h2>Start with the essentials</h2></div><span className="recommend-icon"><BookOpen size={18} /></span></div>
          <p className="recommend-copy">Learn how common phishing attempts work, then practice spotting warning signs.</p>
          {(remote?.recommended_lessons ?? []).slice(0, 3).length > 0
            ? remote!.recommended_lessons.slice(0, 3).map((lesson, index) => (
                <Link className="recommend-item" to={`/academy/${lesson.slug}`} key={lesson.id}>
                  <span className="recommend-number">0{index + 1}</span><span><strong>{lesson.title}</strong><small>{lesson.summary}</small></span><ChevronRight size={15} />
                </Link>
              ))
            : lessons.slice(0, 3).map((lesson, index) => (
                <Link className="recommend-item" to={`/academy/${lesson.id}`} key={lesson.id}>
                  <span className="recommend-number">0{index + 1}</span><span><strong>{lesson.title}</strong><small>{lesson.duration} · {lesson.category}</small></span><ChevronRight size={15} />
                </Link>
              ))}
          <Link className="text-link" to="/academy">View learning academy <ArrowRight size={14} /></Link>
        </article>
      </section>

      <section className="bottom-grid">
        <article className="panel progress-panel">
          <div className="panel-header"><div><p className="eyebrow">COURSE PROGRESS</p><h2>Phishing awareness essentials</h2></div><BadgeCheck size={20} className="accent-icon" /></div>
          <div className="progress-summary"><strong>{percentage}%</strong><span>{completed} / {lessons.length} lessons complete</span></div>
          <div className="progress-bar" role="progressbar" aria-label="Course progress" aria-valuenow={percentage} aria-valuemin={0} aria-valuemax={100}><span style={{ width: `${percentage}%` }} /></div>
          <Link className="text-link" to="/academy">Open your lessons <ArrowRight size={14} /></Link>
        </article>
        <article className="panel safe-note">
          <span className="safe-note-icon"><ShieldCheck size={20} /></span>
          <div><p className="eyebrow">A GOOD SECURITY HABIT</p><h2>Pause, then verify.</h2><p>When a request is unexpected, confirm it through a separate channel you already trust.</p></div>
        </article>
      </section>
    </>
  )
}

function StatCard({ label, value, detail, icon: Icon, tone }: {
  label: string
  value: string
  detail: string
  icon: typeof Activity
  tone: string
}) {
  return <article className="stat-card"><span className={`stat-icon ${tone}`}><Icon size={18} /></span><span className="stat-label">{label}</span><strong className="stat-value">{value}</strong><small>{detail}</small></article>
}

function Academy({ progress }: { progress: ProgressData }) {
  return (
    <>
      <PageHeading eyebrow="PHISHAWARE ACADEMY" title="Learn at your pace" description="Short lessons explain common phishing tactics and the habits that help you respond safely." />
      <div className="lesson-grid">
        {lessons.map((lesson) => {
          const complete = progress.completedLessonIds.includes(lesson.id)
          return (
            <article className="lesson-card" key={lesson.id}>
              <div className="lesson-card-top"><span className="lesson-icon"><BookOpen size={18} /></span>{complete && <span className="complete-tag"><CheckCircle2 size={13} /> Complete</span>}</div>
              <p className="lesson-category">{lesson.category}</p>
              <h2>{lesson.title}</h2>
              <p className="lesson-summary">{lesson.summary}</p>
              <div className="lesson-card-footer"><span><Clock3 size={14} /> {lesson.duration}</span><Link to={`/academy/${lesson.id}`}>{complete ? 'Review lesson' : 'Open lesson'} <ArrowRight size={14} /></Link></div>
            </article>
          )
        })}
      </div>
    </>
  )
}

function LessonDetail({ progress, onComplete }: {
  progress: ProgressData
  onComplete: (lessonId: string) => void
}) {
  const { lessonId } = useParams()
  const navigate = useNavigate()
  const lesson = lessons.find((item) => item.id === lessonId)

  if (!lesson) return <NotFound />

  const complete = progress.completedLessonIds.includes(lesson.id)
  return (
    <article className="lesson-detail panel">
      <Link to="/academy" className="back-link">&larr; Learning academy</Link>
      <p className="eyebrow">{lesson.category} · {lesson.duration}</p>
      <h1>{lesson.title}</h1>
      <p className="lesson-lede">{lesson.summary}</p>
      <div className="lesson-content">
        <h2>Key learning points</h2>
        <ul>{lesson.keyPoints.map((point) => <li key={point}><CheckCircle2 size={17} /> <span>{point}</span></li>)}</ul>
        <aside className="fictional-example"><strong>Safe practice reminder</strong><p>All examples in this platform are fictional. Never enter real passwords or verification codes into a training exercise.</p></aside>
      </div>
      <div className="lesson-actions">
        <button className="button button-primary" type="button" disabled={complete} onClick={() => onComplete(lesson.id)}>{complete ? 'Lesson completed' : 'Mark lesson complete'} <CheckCircle2 size={16} /></button>
        {complete && <button className="button button-secondary" type="button" onClick={() => navigate('/academy')}>Back to lessons</button>}
      </div>
    </article>
  )
}

function TrainingSimulator() {
  const [scenarios, setScenarios] = useState<TrainingScenario[]>([])
  const [index, setIndex] = useState(0)
  const [selected, setSelected] = useState<number | null>(null)
  const [feedback, setFeedback] = useState<{ correct: boolean; explanation: string } | null>(null)
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    let active = true
    void getTrainingScenarios()
      .then((items) => { if (active) setScenarios(items) })
      .catch((caught) => { if (active) setError(caught instanceof ApiError ? caught.message : 'Training scenarios could not be loaded.') })
      .finally(() => { if (active) setLoading(false) })
    return () => { active = false }
  }, [])

  async function submit() {
    if (selected === null || !scenarios[index]) return
    setError('')
    try {
      setFeedback(await submitTrainingAnswer(scenarios[index].id, selected))
    } catch (caught) {
      setError(caught instanceof ApiError ? caught.message : 'The training answer could not be saved.')
    }
  }

  function next() {
    setIndex((current) => Math.min(current + 1, scenarios.length - 1))
    setSelected(null)
    setFeedback(null)
  }

  if (loading) return <div className="empty-state panel"><Clock3 size={22} /><strong>Loading simulations…</strong></div>
  if (error && scenarios.length === 0) return <div className="empty-state panel"><ShieldAlert size={22} /><strong>Training unavailable</strong><span>{error}</span></div>
  if (scenarios.length === 0) return <div className="empty-state panel"><ShieldAlert size={22} /><strong>No simulations are available</strong></div>

  const scenario = scenarios[index]
  return (
    <>
      <PageHeading eyebrow="SAFE TRAINING SIMULATION" title="Choose the safest response" description="These fictional scenarios run entirely inside the platform and never collect credentials." />
      <section className="quiz-panel panel">
        <div className="quiz-panel-head"><span>{scenario.category.replaceAll('-', ' ')}</span><span>Scenario {index + 1} of {scenarios.length}</span></div>
        <h2>{scenario.title}</h2>
        <p className="lesson-lede">{scenario.scenario_text}</p>
        <div className="quiz-options" role="group" aria-label="Scenario choices">
          {scenario.options.map((option) => (
            <button
              className={`quiz-option ${selected === option.id ? 'selected' : ''} ${feedback ? option.id === selected ? feedback.correct ? 'correct' : 'incorrect' : '' : ''}`}
              key={option.id}
              type="button"
              disabled={feedback !== null}
              aria-pressed={selected === option.id}
              onClick={() => setSelected(option.id)}
            >
              <span>{String.fromCharCode(65 + option.id)}</span>{option.text}
            </button>
          ))}
        </div>
        {feedback && <div className="quiz-explanation" role="status"><strong>{feedback.correct ? 'Correct response!' : 'Review this response.'}</strong><span>{feedback.explanation}</span></div>}
        {error && <p className="account-message" role="alert">{error}</p>}
        <div className="quiz-actions">
          {feedback
            ? <button className="button button-primary" type="button" disabled={index === scenarios.length - 1} onClick={next}>{index === scenarios.length - 1 ? 'Scenario complete' : 'Next scenario'} <ArrowRight size={15} /></button>
            : <button className="button button-primary" type="button" disabled={selected === null} onClick={() => void submit()}>Submit response <ArrowRight size={15} /></button>}
        </div>
      </section>
    </>
  )
}

function Leaderboard() {
  const [rows, setRows] = useState<LeaderboardEntry[]>([])
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    let active = true
    void getLeaderboard()
      .then((items) => { if (active) setRows(items) })
      .catch((caught) => { if (active) setError(caught instanceof ApiError ? caught.message : 'Leaderboard could not be loaded.') })
      .finally(() => { if (active) setLoading(false) })
    return () => { active = false }
  }, [])

  if (loading) return <div className="empty-state panel"><Clock3 size={22} /><strong>Loading rankings…</strong></div>
  if (error) return <div className="empty-state panel"><ShieldAlert size={22} /><strong>Sign in to view rankings</strong><span>{error}</span></div>

  return (
    <>
      <PageHeading eyebrow="COMMUNITY LEARNING" title="PhishAware leaderboard" description="Ranks use real lesson, quiz, simulation, and achievement progress. Private email addresses are never displayed." />
      <div className="leaderboard-list panel">
        {rows.map((row) => (
          <article className={`leaderboard-row ${row.is_current_user ? 'leaderboard-current' : ''}`} key={row.username}>
            <strong className="leaderboard-rank">#{row.rank}</strong>
            <div><strong>{row.username}{row.is_current_user ? ' (you)' : ''}</strong><small>{row.completed_lessons} lessons · {row.quiz_attempts} quiz attempts · {row.training_attempts} simulations</small></div>
            <strong className="leaderboard-points">{row.learning_points} pts</strong>
          </article>
        ))}
      </div>
    </>
  )
}

function ThreatLibrary() {
  const [query, setQuery] = useState('')
  const visibleThreats = threats.filter((threat) => (
    `${threat.title} ${threat.channel} ${threat.detail}`.toLowerCase().includes(query.trim().toLowerCase())
  ))

  return (
    <>
      <PageHeading eyebrow="THREAT LIBRARY" title="Recognize common tactics" description="Search these fictional, educational summaries. They contain no active phishing links or credential forms." />
      <label className="search-field"><Search size={17} /><span className="sr-only">Search threat types</span><input value={query} onChange={(event) => setQuery(event.target.value)} placeholder="Search by type, channel, or signal" /></label>
      {visibleThreats.length ? (
        <div className="threat-grid">{visibleThreats.map((threat) => {
          const Icon = threat.icon
          return <article className="threat-card panel" key={threat.title}><span className="threat-card-icon"><Icon size={19} /></span><span className="threat-channel">{threat.channel}</span><h2>{threat.title}</h2><p>{threat.detail}</p></article>
        })}</div>
      ) : <div className="empty-state panel"><Search size={22} /><strong>No matching threats</strong><span>Try a different search term.</span></div>}
      <div className="safety-callout"><ShieldAlert size={18} /><p><strong>Reminder:</strong> verify unusual requests using contact information you already trust.</p></div>
    </>
  )
}

function Quiz({ onComplete }: { onComplete: (score: number, total: number, selections: QuizAnswerSelection[]) => void }) {
  const [questionIndex, setQuestionIndex] = useState(0)
  const [selected, setSelected] = useState<number | null>(null)
  const [checked, setChecked] = useState(false)
  const [score, setScore] = useState(0)
  const [finished, setFinished] = useState(false)
  const [recorded, setRecorded] = useState(false)
  const [selections, setSelections] = useState<QuizAnswerSelection[]>([])
  const question = questions[questionIndex]

  function advance() {
    if (selected === null) return
    if (!checked) {
      const correct = selected === question.answer
      if (correct) setScore((current) => current + 1)
      setSelections((current) => [
        ...current.filter((item) => item.question !== question.question),
        { question: question.question, selectedOption: question.options[selected] },
      ])
      setChecked(true)
      return
    }
    if (questionIndex === questions.length - 1) {
      setFinished(true)
      if (!recorded) {
        onComplete(score, questions.length, selections)
        setRecorded(true)
      }
      return
    }
    setQuestionIndex((current) => current + 1)
    setSelected(null)
    setChecked(false)
  }

  function restart() {
    setQuestionIndex(0)
    setSelected(null)
    setChecked(false)
    setScore(0)
    setFinished(false)
    setRecorded(false)
    setSelections([])
  }

  if (finished) {
    return (
      <>
        <PageHeading eyebrow="KNOWLEDGE CHECK" title="Quiz results" description="Review your score, then retry to strengthen your awareness." />
        <section className="quiz-result-panel panel">
          <div className="result-ring"><strong>{score}/{questions.length}</strong><span>{Math.round((score / questions.length) * 100)}% correct</span></div>
          <h2>{score === questions.length ? 'Excellent awareness!' : score >= 7 ? 'Strong work. Keep it up!' : 'Good start. Keep practicing!'}</h2>
          <p>Your result is saved locally in this browser for this learning phase.</p>
          <button className="button button-primary" type="button" onClick={restart}>Retake quiz <ArrowRight size={15} /></button>
        </section>
      </>
    )
  }

  return (
    <>
      <PageHeading eyebrow="KNOWLEDGE CHECK" title="Can you spot the red flags?" description="Choose one answer. You will get feedback and an explanation after each question." />
      <section className="quiz-panel panel">
        <div className="quiz-panel-head"><span>Question {questionIndex + 1} of {questions.length}</span><span>{score} correct so far</span></div>
        <div className="progress-bar" role="progressbar" aria-label="Quiz progress" aria-valuenow={questionIndex + 1} aria-valuemin={0} aria-valuemax={questions.length}><span style={{ width: `${((questionIndex + 1) / questions.length) * 100}%` }} /></div>
        <h2>{question.question}</h2>
        <div className="quiz-options" role="group" aria-label="Answer choices">
          {question.options.map((option, index) => {
            const correct = checked && index === question.answer
            const wrong = checked && index === selected && index !== question.answer
            return <button className={`quiz-option ${selected === index ? 'selected' : ''} ${correct ? 'correct' : ''} ${wrong ? 'incorrect' : ''}`} key={option} type="button" disabled={checked} aria-pressed={selected === index} onClick={() => setSelected(index)}><span>{String.fromCharCode(65 + index)}</span>{option}</button>
          })}
        </div>
        {checked && <div className="quiz-explanation" role="status"><strong>{selected === question.answer ? 'Correct!' : 'Not quite.'}</strong><span>{question.explanation}</span></div>}
        <div className="quiz-actions"><button className="button button-primary" type="button" disabled={selected === null} onClick={advance}>{checked ? questionIndex === questions.length - 1 ? 'View results' : 'Next question' : 'Check answer'} <ArrowRight size={15} /></button></div>
      </section>
    </>
  )
}

function SecurityCenter() {
  const [sender, setSender] = useState('')
  const [subject, setSubject] = useState('')
  const [emailBody, setEmailBody] = useState('')
  const [emailResult, setEmailResult] = useState<EmailAnalysis | null>(null)
  const [question, setQuestion] = useState('')
  const [answer, setAnswer] = useState('')
  const [assistantSource, setAssistantSource] = useState('')
  const [certificates, setCertificates] = useState<Certificate[]>([])
  const [certificateMessage, setCertificateMessage] = useState('')
  const [busy, setBusy] = useState(false)

  const tips = [
    ['Use unique passwords', 'A unique password for each account limits the impact if one password is exposed.'],
    ['Enable multi-factor authentication', 'Use an additional verification factor on important accounts where available.'],
    ['Verify unexpected requests', 'Contact the person or organization through a trusted, separate channel.'],
    ['Report quickly', 'If you clicked or shared information, tell your IT or security team promptly.'],
  ]

  useEffect(() => {
    let active = true
    void getCertificates()
      .then((items) => { if (active) setCertificates(items) })
      .catch(() => { if (active) setCertificates([]) })
    return () => { active = false }
  }, [])

  async function analyze() {
    setBusy(true)
    setEmailResult(null)
    try {
      setEmailResult(await analyzeEmail(sender, subject, emailBody))
    } catch (caught) {
      setCertificateMessage(caught instanceof ApiError ? caught.message : 'Email analysis failed.')
    } finally {
      setBusy(false)
    }
  }

  async function ask() {
    setBusy(true)
    setAnswer('')
    try {
      const result = await askAssistant(question)
      setAnswer(result.answer)
      setAssistantSource(result.response_source === 'local-safe-fallback' ? 'Local safe fallback' : 'Configured AI provider')
    } catch (caught) {
      setAnswer(caught instanceof ApiError ? caught.message : 'The assistant could not respond.')
    } finally {
      setBusy(false)
    }
  }

  async function issue() {
    setBusy(true)
    setCertificateMessage('')
    try {
      const certificate = await issueCertificate()
      setCertificates((current) => [certificate, ...current.filter((item) => item.id !== certificate.id)])
      setCertificateMessage(`Certificate issued. Verification ID: ${certificate.verification_id}`)
    } catch (caught) {
      setCertificateMessage(caught instanceof ApiError ? caught.message : 'Certificate eligibility could not be checked.')
    } finally {
      setBusy(false)
    }
  }

  return (
    <>
      <PageHeading eyebrow="SECURITY CENTER" title="Everyday account protection" description="Practical steps for reducing risk and responding when something feels wrong." />
      <div className="security-grid">{tips.map(([title, detail], index) => <article className="security-tip panel" key={title}><span className="security-tip-number">0{index + 1}</span><span className="security-tip-icon">{index === 0 ? <LockKeyhole /> : index === 1 ? <ShieldCheck /> : index === 2 ? <Target /> : <Trophy />}</span><h2>{title}</h2><p>{detail}</p></article>)}</div>
      <aside className="safety-callout"><ShieldAlert size={18} /><p><strong>Suspect an account is affected?</strong> Use a trusted device, contact your organization’s security team, and follow its incident-reporting instructions.</p></aside>

      <section className="panel ai-panel">
        <div className="panel-header"><div><p className="eyebrow">LOCAL RULE-BASED TOOL</p><h2>Email warning-sign analyzer</h2></div></div>
        <div className="ai-form">
          <label>Sender<input value={sender} onChange={(event) => setSender(event.target.value)} placeholder="Example: alerts@example.test" /></label>
          <label>Subject<input value={subject} onChange={(event) => setSubject(event.target.value)} placeholder="Unexpected account notice" /></label>
          <label>Message<textarea value={emailBody} onChange={(event) => setEmailBody(event.target.value)} placeholder="Paste a suspicious message for analysis. Do not include real secrets." /></label>
          <button className="button button-primary" type="button" disabled={busy || emailBody.trim().length === 0} onClick={() => void analyze()}>Analyze safely</button>
        </div>
        {emailResult && (
          <div className={`analysis-result analysis-${emailResult.classification}`} role="status">
            <strong>{emailResult.classification.toUpperCase()} · Risk {emailResult.risk_score}/100</strong>
            <p>{emailResult.explanation}</p>
            <ul>{emailResult.warning_signs.map((item) => <li key={item}>{item}</li>)}</ul>
            <p><strong>Protective actions:</strong> {emailResult.recommended_actions.join(' ')}</p>
          </div>
        )}
      </section>

      <section className="panel ai-panel">
        <div className="panel-header"><div><p className="eyebrow">CYBERSECURITY ASSISTANT</p><h2>Ask a safety question</h2></div></div>
        <div className="assistant-form">
          <textarea value={question} onChange={(event) => setQuestion(event.target.value)} placeholder="For example: What should I do if I clicked a suspicious link?" />
          <button className="button button-secondary" type="button" disabled={busy || question.trim().length === 0} onClick={() => void ask()}>Ask assistant</button>
        </div>
        {answer && <div className="assistant-answer" role="status"><small>{assistantSource}</small><p>{answer}</p></div>}
      </section>

      <section className="panel certificate-panel">
        <div className="panel-header"><div><p className="eyebrow">CERTIFICATE</p><h2>Completion credential</h2></div></div>
        <p>Certificates are issued only after every published lesson is complete and a published quiz is passed.</p>
        <button className="button button-primary" type="button" disabled={busy} onClick={() => void issue()}>Check eligibility and issue</button>
        {certificateMessage && <p className="account-message" role="status">{certificateMessage}</p>}
        {certificates.map((certificate) => (
          <article className="certificate-row" key={certificate.id}>
            <div><strong>{certificate.course_name}</strong><small>Verification ID: {certificate.verification_id}</small></div>
            <button className="button button-secondary" type="button" onClick={() => downloadCertificate(certificate.id)}>Download</button>
          </article>
        ))}
      </section>
    </>
  )
}

function PageHeading({ eyebrow, title, description }: { eyebrow: string; title: string; description: string }) {
  return <div className="page-heading"><p className="eyebrow">{eyebrow}</p><h1>{title}</h1><p>{description}</p></div>
}

function NotFound() {
  return <div className="empty-state panel"><ShieldAlert size={23} /><strong>Page not found</strong><Link to="/">Return to dashboard <ArrowRight size={14} /></Link></div>
}

export default App
