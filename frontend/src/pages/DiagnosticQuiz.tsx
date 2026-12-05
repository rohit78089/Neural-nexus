import { useEffect, useState } from 'react'
import { motion } from 'framer-motion'
import {
  ArrowRight,
  BookOpen,
  CheckCircle2,
  ChevronDown,
  ExternalLink,
  GitBranch,
  Library,
  Loader2,
  Play,
  RotateCcw,
  Search,
  Sparkles,
  XCircle,
} from 'lucide-react'
import { api } from '../api'
import type { Ctx } from '../ctx'
import type { Course } from '../types'
import TopicChart from '../components/TopicChart'

const LETTERS = ['A', 'B', 'C', 'D']
const PAGE_SIZE = 9
const COVERAGE_LINE = 'Covers 60+ free courses across 10 categories, plus any custom topic.'

function levelClass(level: Course['level']) {
  if (level === 'advanced') return 'border-violet-500/30 bg-violet-500/10 text-violet-200'
  if (level === 'intermediate') return 'border-amber-500/30 bg-amber-500/10 text-amber-200'
  return 'border-emerald-500/30 bg-emerald-500/10 text-emerald-200'
}

export default function DiagnosticQuiz({ ctx }: { ctx: Ctx }) {
  const [topic, setTopic] = useState('')
  const [docId, setDocId] = useState('')
  const [difficulty, setDifficulty] = useState('intermediate')
  const [numQ, setNumQ] = useState(8)
  const [answers, setAnswers] = useState<Record<string, number>>({})
  const [submitting, setSubmitting] = useState(false)
  const [generatingPlan, setGeneratingPlan] = useState(false)
  const [showReview, setShowReview] = useState(false)

  const [catalogQuery, setCatalogQuery] = useState('')
  const [category, setCategory] = useState('All')
  const [catalog, setCatalog] = useState<Course[]>([])
  const [categories, setCategories] = useState<string[]>([])
  const [catalogTotal, setCatalogTotal] = useState(0)
  const [visibleCourses, setVisibleCourses] = useState(PAGE_SIZE)
  const [catalogLoading, setCatalogLoading] = useState(true)

  const notify = ctx.notify

  useEffect(() => {
    setAnswers({})
    setShowReview(false)
  }, [ctx.activeQuiz?.id])

  useEffect(() => {
    let active = true
    const timer = window.setTimeout(() => {
      setCatalogLoading(true)
      api
        .catalog({ q: catalogQuery.trim() || undefined, category: category === 'All' ? undefined : category })
        .then((res) => {
          if (!active) return
          setCatalog(res.courses)
          setCategories(res.categories)
          setCatalogTotal(res.catalog_total)
          setVisibleCourses(PAGE_SIZE)
        })
        .catch((e) => {
          if (active) notify((e as Error).message, 'err')
        })
        .finally(() => {
          if (active) setCatalogLoading(false)
        })
    }, 250)
    return () => {
      active = false
      window.clearTimeout(timer)
    }
  }, [catalogQuery, category, notify])

  const startCustom = async () => {
    await ctx.launchQuiz({
      topic: topic.trim() || undefined,
      document_id: docId || undefined,
      difficulty,
      num_questions: numQ,
    })
  }

  const startCourse = async (course: Course) => {
    await ctx.launchQuiz({
      course_id: course.id,
      difficulty,
      num_questions: Math.max(8, numQ),
    })
  }

  const submit = async () => {
    if (!ctx.activeQuiz) return
    setSubmitting(true)
    const res = await ctx.run(() => api.submitQuiz(ctx.activeQuiz!.id, answers), 'Diagnostic scored')
    setSubmitting(false)
    if (res) {
      ctx.setActiveQuiz(null)
      ctx.setActiveAttempt(res)
    }
  }

  const buildPlan = async (attemptId: string) => {
    setGeneratingPlan(true)
    const plan = await ctx.run(() => api.generateStudyPlan(attemptId), 'Focused study plan ready')
    setGeneratingPlan(false)
    if (plan) ctx.go('study-plan')
  }

  const openAttempt = async (id: string) => {
    const full = await ctx.run(() => api.attempt(id))
    if (full) {
      ctx.setActiveQuiz(null)
      ctx.setActiveAttempt(full)
    }
  }

  const requizWeakTopics = (attempt: typeof ctx.activeAttempt) => {
    if (!attempt) return
    ctx.launchQuiz({
      course_id: attempt.course_id ?? undefined,
      topic: attempt.course_id ? undefined : attempt.subject,
      focus_topics: attempt.weak_topics,
      num_questions: 6,
    })
  }

  // View 1: Active Quiz Runner
  if (ctx.activeQuiz) {
    const q = ctx.activeQuiz
    const answeredCount = Object.keys(answers).length
    return (
      <div className="space-y-5">
        <div className="card flex flex-wrap items-center justify-between gap-3 p-4">
          <div>
            <div className="text-xs uppercase tracking-wider text-blue-400">
              {q.difficulty} diagnostic · {q.questions.length} questions
            </div>
            <h2 className="text-lg font-semibold text-white">{q.title}</h2>
            <div className="mt-1 flex flex-wrap gap-1.5">
              {q.topics.map((t) => (
                <span key={t} className="rounded bg-white/5 px-2 py-0.5 text-xs text-slate-300">{t}</span>
              ))}
            </div>
            {q.course && (
              <a
                className="mt-2 inline-flex items-center gap-1 text-xs text-blue-300 hover:underline"
                href={q.course.source_url}
                target="_blank"
                rel="noreferrer"
              >
                <BookOpen size={12} />{q.course.source} · {q.course.title}<ExternalLink size={11} />
              </a>
            )}
          </div>
          <div className="flex items-center gap-3">
            <span className="text-sm text-slate-300">
              {answeredCount} / {q.questions.length} answered
            </span>
            <button className="btn-ghost" onClick={() => ctx.setActiveQuiz(null)}>Exit</button>
          </div>
        </div>

        {q.generation_note && (
          <p className="rounded-lg border border-amber-500/30 bg-amber-500/10 p-3 text-xs text-amber-200">
            {q.generation_note}
          </p>
        )}

        <div className="space-y-4">
          {q.questions.map((item, idx) => (
            <div key={item.id} className="card p-4">
              <div className="mb-2 flex items-center justify-between gap-2">
                <span className="text-xs font-medium text-slate-400">Question {idx + 1}</span>
                <span className="rounded-full border border-blue-500/30 bg-blue-500/10 px-2.5 py-0.5 text-xs text-blue-300">
                  {item.topic}
                </span>
              </div>
              <p className="mb-3 font-medium text-white">{item.question}</p>
              <div className="grid gap-2 sm:grid-cols-2">
                {item.options.map((opt, oi) => {
                  const selected = answers[item.id] === oi
                  return (
                    <button
                      key={oi}
                      onClick={() => setAnswers((prev) => ({ ...prev, [item.id]: oi }))}
                      className={`flex items-start gap-2.5 rounded-lg border px-3 py-2.5 text-left text-sm transition ${
                        selected
                          ? 'border-blue-400 bg-blue-500/20 text-white'
                          : 'border-white/10 bg-navy-900/70 text-slate-300 hover:border-white/25 hover:bg-white/5'
                      }`}
                    >
                      <span className={`mt-0.5 flex h-5 w-5 shrink-0 items-center justify-center rounded text-xs font-semibold ${selected ? 'bg-blue-500 text-white' : 'bg-white/10 text-slate-400'}`}>
                        {LETTERS[oi]}
                      </span>
                      <span>{opt}</span>
                    </button>
                  )
                })}
              </div>
            </div>
          ))}
        </div>

        <div className="flex items-center justify-between border-t border-white/10 pt-4">
          <span className="text-xs text-slate-400">
            {answeredCount < q.questions.length
              ? `${q.questions.length - answeredCount} unanswered question(s) will count as incorrect.`
              : 'All questions answered. Ready to diagnose.'}
          </span>
          <button className="btn-primary" disabled={submitting || answeredCount === 0} onClick={submit}>
            {submitting && <Loader2 size={14} className="animate-spin" />}
            Submit &amp; Diagnose Weak Topics
          </button>
        </div>
      </div>
    )
  }

  // View 2: Diagnostic Score Report
  if (ctx.activeAttempt) {
    const a = ctx.activeAttempt
    const existingPlan = ctx.studyPlans.find((p) => p.attempt_id === a.id)
    const riskCls =
      a.risk_level === 'High Risk'
        ? 'border-red-500/40 bg-red-500/15 text-red-200'
        : a.risk_level === 'Medium Risk'
          ? 'border-amber-500/40 bg-amber-500/15 text-amber-200'
          : 'border-emerald-500/40 bg-emerald-500/15 text-emerald-200'
    return (
      <div className="space-y-5">
        <div className="card flex flex-wrap items-center justify-between gap-4 p-5">
          <div>
            <div className="flex flex-wrap items-center gap-2">
              <span className="text-xs uppercase tracking-wider text-violet-300">Diagnostic Summary</span>
              <span className={`rounded-full border px-2.5 py-0.5 text-xs font-medium ${riskCls}`}>
                {a.risk_level} · {a.risk_score}/100
              </span>
            </div>
            <h2 className="mt-1 text-xl font-semibold text-white">{a.subject}</h2>
            <p className="mt-1 text-sm text-slate-300">{a.diagnostic_summary}</p>
          </div>
          <div className="flex items-center gap-4">
            <div className="text-right">
              <div className="text-3xl font-bold text-white">{a.overall_score}%</div>
              <div className="text-xs text-slate-400">{a.correct_count} / {a.total_count} correct</div>
            </div>
            <button className="btn-ghost" onClick={() => ctx.setActiveAttempt(null)}>New diagnostic</button>
          </div>
        </div>

        {a.course && (
          <div className="card flex flex-wrap items-center justify-between gap-3 p-4">
            <div className="flex min-w-0 flex-wrap items-center gap-2 text-sm">
              <BookOpen size={16} className="shrink-0 text-blue-300" />
              <span className="text-slate-400">Your free course:</span>
              <span className="font-medium text-white">{a.course.title}</span>
              <span className="rounded border border-white/10 bg-white/5 px-2 py-0.5 text-[11px] text-slate-300">
                {a.course.source}
              </span>
              <span className="rounded border border-white/10 bg-white/5 px-2 py-0.5 text-[11px] capitalize text-slate-300">
                {a.course.level}
              </span>
            </div>
            <a className="btn-ghost text-xs" href={a.course.source_url} target="_blank" rel="noreferrer">
              Open course source <ExternalLink size={13} />
            </a>
          </div>
        )}

        <div className="grid gap-4 lg:grid-cols-3">
          <div className="card p-4 lg:col-span-2">
            <h3 className="mb-3 text-sm font-semibold text-white">Topic-wise score breakdown</h3>
            <TopicChart topics={a.topic_scores} height={220} />
          </div>

          <div className="card flex flex-col justify-between p-4">
            <div>
              <h3 className="mb-3 text-sm font-semibold text-white">Topic level &amp; risk</h3>
              <ul className="space-y-2 text-sm">
                {a.topic_scores.map((t) => (
                  <li key={t.topic} className="flex items-center justify-between gap-2 rounded-lg border border-white/10 bg-white/5 px-3 py-2">
                    <div className="min-w-0">
                      <div className="truncate text-slate-200">{t.topic}</div>
                      <div className="text-[11px] text-slate-400">{t.risk_level}</div>
                    </div>
                    <span
                      className={`shrink-0 rounded-full px-2 py-0.5 text-xs font-medium ${
                        t.status === 'Strong'
                          ? 'bg-emerald-500/15 text-emerald-300'
                          : t.status === 'Medium'
                            ? 'bg-amber-500/15 text-amber-300'
                            : 'bg-red-500/15 text-red-300'
                      }`}
                    >
                      {t.percentage}% · {t.status}
                    </span>
                  </li>
                ))}
              </ul>
            </div>

            <div className="mt-4 space-y-2">
              {existingPlan ? (
                <button className="btn-primary w-full justify-center" onClick={() => ctx.go('study-plan')}>
                  <ArrowRight size={14} />Open 3–5 Step Study Plan ({existingPlan.progress}%)
                </button>
              ) : (
                <button className="btn-primary w-full justify-center" disabled={generatingPlan} onClick={() => buildPlan(a.id)}>
                  {generatingPlan ? <Loader2 size={14} className="animate-spin" /> : <GitBranch size={14} />}
                  Generate 3–5 Step Study Plan
                </button>
              )}
              {a.weak_topics.length > 0 && (
                <button className="btn-ghost w-full justify-center" onClick={() => requizWeakTopics(a)}>
                  <RotateCcw size={14} />Re-quiz weak topics ({a.weak_topics.length})
                </button>
              )}
            </div>
          </div>
        </div>

        {a.items && a.items.length > 0 && (
          <div className="card p-4">
            <button
              className="flex w-full items-center justify-between text-sm font-semibold text-white"
              onClick={() => setShowReview(!showReview)}
            >
              <span>Question-by-question review ({a.items.length})</span>
              <ChevronDown size={16} className={showReview ? 'rotate-180 transition' : 'transition'} />
            </button>
            {showReview && (
              <div className="mt-4 space-y-3 border-t border-white/10 pt-4">
                {a.items.map((it, i) => (
                  <div key={it.question_id} className="rounded-lg border border-white/10 bg-navy-900/60 p-3 text-sm">
                    <div className="mb-1 flex items-center justify-between gap-2">
                      <span className="flex items-center gap-1.5 font-medium text-white">
                        {it.is_correct
                          ? <CheckCircle2 size={15} className="text-emerald-400" />
                          : <XCircle size={15} className="text-red-400" />}
                        {i + 1}. {it.question}
                      </span>
                      <span className="shrink-0 text-xs text-slate-400">{it.topic}</span>
                    </div>
                    <div className="text-xs text-slate-400">
                      Your answer:{' '}
                      <span className={it.is_correct ? 'text-emerald-300' : 'text-red-300'}>
                        {it.selected_index >= 0 ? it.options[it.selected_index] : 'Skipped'}
                      </span>
                      {!it.is_correct && (
                        <>
                          {' '}· Correct: <span className="text-emerald-300">{it.options[it.correct_index]}</span>
                        </>
                      )}
                    </div>
                    {it.explanation && <p className="mt-1.5 text-xs text-slate-300">{it.explanation}</p>}
                  </div>
                ))}
              </div>
            )}
          </div>
        )}
      </div>
    )
  }

  // View 3: Setup & Launch
  const qLower = ctx.query.toLowerCase()
  const filteredAttempts = ctx.attempts.filter(
    (a) => !qLower || a.subject.toLowerCase().includes(qLower) || a.weak_topics.some((w) => w.toLowerCase().includes(qLower)),
  )
  const shownCourses = catalog.slice(0, visibleCourses)

  return (
    <div className="space-y-6">
      <div className="card space-y-3 p-4">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div>
            <h2 className="text-sm font-semibold text-white">Custom topic or uploaded study notes</h2>
            <p className="mt-0.5 text-xs text-slate-400">{COVERAGE_LINE}</p>
          </div>
          <button className="btn-ghost text-xs" onClick={() => ctx.go('documents')}>
            <BookOpen size={13} />Upload PDF / notes
          </button>
        </div>
        <div className="grid gap-3 md:grid-cols-4">
          <input
            className="input md:col-span-2"
            placeholder="Enter any subject (e.g. Linear Algebra, Docker, SQL Joins)"
            value={topic}
            onChange={(e) => setTopic(e.target.value)}
          />
          <select className="input" value={docId} onChange={(e) => setDocId(e.target.value)}>
            <option value="">No study document (topic only)</option>
            {ctx.docs.map((d) => (
              <option key={d.id} value={d.id}>Notes: {d.filename}</option>
            ))}
          </select>
          <div className="flex gap-2">
            <select className="input" value={difficulty} onChange={(e) => setDifficulty(e.target.value)}>
              <option value="beginner">Beginner</option>
              <option value="intermediate">Intermediate</option>
              <option value="advanced">Advanced</option>
            </select>
            <select className="input w-24" value={numQ} onChange={(e) => setNumQ(Number(e.target.value))}>
              <option value={6}>6 Qs</option>
              <option value={8}>8 Qs</option>
              <option value={10}>10 Qs</option>
            </select>
          </div>
        </div>
        <button
          className="btn-primary"
          disabled={ctx.busy || (!topic.trim() && !docId)}
          onClick={startCustom}
        >
          {ctx.busy ? <Loader2 size={14} className="animate-spin" /> : <Sparkles size={14} />}
          Generate diagnostic quiz
        </button>
      </div>

      <div>
        <div className="mb-3 flex flex-wrap items-end justify-between gap-3">
          <div>
            <h2 className="flex items-center gap-2 text-sm font-semibold text-white">
              <Library size={16} className="text-blue-300" />Free course catalog
            </h2>
            <p className="mt-0.5 text-xs text-slate-400">{COVERAGE_LINE}</p>
          </div>
          <span className="text-xs text-slate-400">
            {catalog.length} of {catalogTotal || '60+'} courses shown
          </span>
        </div>

        <div className="card space-y-3 p-4">
          <div className="relative">
            <Search size={16} className="pointer-events-none absolute left-3 top-1/2 -translate-y-1/2 text-slate-500" />
            <input
              className="input pl-9"
              placeholder="Search courses, topics, or sources (e.g. Python, SQL, Genetics, SAT, French)"
              value={catalogQuery}
              onChange={(e) => setCatalogQuery(e.target.value)}
            />
          </div>
          <div className="flex flex-wrap gap-2">
            {['All', ...categories].map((cat) => (
              <button
                key={cat}
                onClick={() => setCategory(cat)}
                className={`rounded-full border px-3 py-1 text-xs font-medium transition ${
                  category === cat
                    ? 'border-blue-400 bg-blue-500/20 text-blue-100'
                    : 'border-white/10 bg-white/5 text-slate-300 hover:border-white/25 hover:bg-white/10'
                }`}
              >
                {cat}
              </button>
            ))}
          </div>
        </div>

        {catalogLoading ? (
          <div className="card mt-3 flex items-center justify-center gap-2 p-8 text-sm text-slate-400">
            <Loader2 size={16} className="animate-spin" />Loading free-course catalog…
          </div>
        ) : catalog.length === 0 ? (
          <div className="card mt-3 p-8 text-center text-sm text-slate-400">
            No courses matched “{catalogQuery || category}”. Try another search or use any custom topic above.
          </div>
        ) : (
          <motion.div
            className="mt-3 grid gap-3 md:grid-cols-2 xl:grid-cols-3"
            initial="hidden"
            animate="show"
          >
            {shownCourses.map((c, i) => (
              <motion.div
                key={c.id}
                className="card flex flex-col justify-between p-4 transition hover:border-blue-400/40 hover:bg-white/[0.04]"
                initial={{ opacity: 0, y: 12 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{ duration: 0.28, delay: Math.min(i, PAGE_SIZE) * 0.035 }}
                whileHover={{ y: -3 }}
              >
                <div>
                  <div className="flex items-start justify-between gap-2">
                    <div className="font-medium leading-snug text-white">{c.title}</div>
                    <span className={`shrink-0 rounded-full border px-2 py-0.5 text-[10px] font-medium capitalize ${levelClass(c.level)}`}>
                      {c.level}
                    </span>
                  </div>
                  <div className="mt-2 flex flex-wrap items-center gap-1.5">
                    <span className="rounded border border-white/10 bg-white/5 px-2 py-0.5 text-[11px] text-slate-300">
                      {c.category}
                    </span>
                    <span className="inline-flex items-center gap-1 rounded border border-blue-500/25 bg-blue-500/10 px-2 py-0.5 text-[11px] text-blue-200">
                      <ExternalLink size={10} />{c.source}
                    </span>
                  </div>
                  <div className="mt-2.5 flex flex-wrap gap-1.5">
                    {c.topics.slice(0, 5).map((t) => (
                      <span key={t} className="rounded bg-white/5 px-2 py-0.5 text-[11px] text-slate-300">{t}</span>
                    ))}
                  </div>
                </div>
                <div className="mt-4 flex flex-wrap items-center justify-between gap-2">
                  <a
                    className="inline-flex items-center gap-1 text-xs text-blue-300 hover:underline"
                    href={c.source_url}
                    target="_blank"
                    rel="noreferrer"
                  >
                    View free source <ExternalLink size={11} />
                  </a>
                  <button className="btn-primary" disabled={ctx.busy} onClick={() => startCourse(c)}>
                    <Play size={13} />Start diagnostic
                  </button>
                </div>
              </motion.div>
            ))}
          </motion.div>
        )}

        {!catalogLoading && visibleCourses < catalog.length && (
          <div className="mt-4 flex justify-center">
            <button className="btn-ghost" onClick={() => setVisibleCourses((v) => v + PAGE_SIZE)}>
              Load more courses ({catalog.length - visibleCourses} remaining)
            </button>
          </div>
        )}
      </div>

      {filteredAttempts.length > 0 && (
        <div className="card p-4">
          <h3 className="mb-3 text-sm font-semibold text-white">Past diagnostic reports</h3>
          <div className="divide-y divide-white/5">
            {filteredAttempts.map((a) => (
              <div key={a.id} className="flex flex-wrap items-center justify-between gap-2 py-2.5 text-sm">
                <div>
                  <span className="font-medium text-white">{a.subject}</span>
                  <span className="ml-2 text-xs text-slate-400">
                    {a.correct_count}/{a.total_count} ({a.overall_score}%)
                  </span>
                  {a.weak_topics.length > 0 && (
                    <span className="ml-2 text-xs text-amber-300">Weak: {a.weak_topics.join(', ')}</span>
                  )}
                </div>
                <button className="btn-ghost text-xs" onClick={() => openAttempt(a.id)}>View report</button>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  )
}
