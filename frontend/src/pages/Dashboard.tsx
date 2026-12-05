import { AlertTriangle, Award, BrainCircuit, CheckCircle2, ListChecks, Play, Target } from 'lucide-react'
import type { Ctx } from '../ctx'
import StatCard from '../components/StatCard'
import TopicChart from '../components/TopicChart'

export default function Dashboard({ ctx }: { ctx: Ctx }) {
  const coach = ctx.stats?.coach
  if (!ctx.stats || !coach) return <p className="text-slate-400">Loading...</p>

  const latestPlan = ctx.studyPlans[0]
  const latestAttempt = ctx.attempts[0]

  return (
    <div className="space-y-6">
      {coach.quizzes_taken === 0 && (
        <div className="glass flex flex-wrap items-center justify-between gap-3 p-4 text-sm">
          <div>
            <div className="font-medium text-white">Start with a 2-minute diagnostic quiz</div>
            <p className="text-xs text-slate-400">
              Identify weak sub-topics, review topic-wise mastery, and get a focused 3–5 step study plan.
            </p>
          </div>
          <div className="flex gap-2">
            <button className="btn-ghost" onClick={() => ctx.go('documents')}>Upload study notes</button>
            <button
              className="btn-primary"
              onClick={() => ctx.launchQuiz({ topic: 'Python & Data Structures', difficulty: 'intermediate', num_questions: 8 })}
            >
              <Play size={14} />Try Python & DSA demo
            </button>
          </div>
        </div>
      )}

      <div className="grid grid-cols-2 gap-4 lg:grid-cols-4">
        <StatCard label="Diagnostics taken" value={coach.quizzes_taken} icon={<BrainCircuit size={20} />} />
        <StatCard label="Average score" value={`${coach.avg_score}%`} icon={<Award size={20} />} tone="text-emerald-400" />
        <StatCard label="Weak topics flagged" value={coach.weak_topics_count} icon={<AlertTriangle size={20} />} tone="text-amber-400" />
        <StatCard label="Study plan progress" value={`${coach.active_plan_progress}%`} icon={<ListChecks size={20} />} tone="text-violet-400" />
      </div>

      <div className="grid gap-4 lg:grid-cols-3">
        <div className="card p-4 lg:col-span-2">
          <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
            <h3 className="text-sm font-semibold text-white">
              Topic-wise mastery {latestAttempt ? `· ${latestAttempt.subject}` : ''}
            </h3>
            {coach.quizzes_taken > 0 && (
              <span
                className={`rounded-full px-2.5 py-0.5 text-xs font-medium ${
                  coach.risk_level === 'High Risk'
                    ? 'bg-red-500/15 text-red-300'
                    : coach.risk_level === 'Medium Risk'
                      ? 'bg-amber-500/15 text-amber-300'
                      : 'bg-emerald-500/15 text-emerald-300'
                }`}
              >
                {coach.risk_level} ({coach.risk_score}/100)
              </span>
            )}
          </div>
          <TopicChart topics={coach.topic_mastery} height={210} />
        </div>

        <div className="card flex flex-col justify-between p-4">
          <div>
            <h3 className="mb-3 flex items-center gap-2 text-sm font-semibold text-white">
              <Target size={15} className="text-red-400" />Topics to improve (Weak &amp; Medium)
            </h3>
            {coach.topic_mastery.length === 0 ? (
              <p className="text-sm text-slate-500">No diagnostic results yet.</p>
            ) : coach.weak_topics.length === 0 ? (
              <p className="text-sm text-emerald-300">All assessed topics are Strong (≥80%).</p>
            ) : (
              <ul className="space-y-2 text-sm">
                {coach.topic_mastery
                  .filter((t) => coach.weak_topics.includes(t.topic))
                  .map((t) => (
                    <li key={t.topic} className="flex items-center justify-between rounded-lg border border-white/10 bg-white/5 px-3 py-2">
                      <div className="min-w-0">
                        <div className="truncate font-medium text-white">{t.topic}</div>
                        <div className="text-[11px] text-slate-400">{t.status} · {t.risk_level}</div>
                      </div>
                      <span className={`shrink-0 text-xs font-semibold ${t.status === 'Weak' ? 'text-red-300' : 'text-amber-300'}`}>
                        {t.percentage}% ({t.correct}/{t.total})
                      </span>
                    </li>
                  ))}
              </ul>
            )}
          </div>
          {latestAttempt && coach.weak_topics.length > 0 && (
            <button
              className="btn-primary mt-4 w-full justify-center"
              onClick={() =>
                ctx.launchQuiz({
                  course_id: latestAttempt.course_id ?? undefined,
                  topic: latestAttempt.course_id ? undefined : latestAttempt.subject,
                  focus_topics: coach.weak_topics,
                  num_questions: 6,
                })
              }
            >
              Re-quiz weak topics
            </button>
          )}
        </div>
      </div>

      <div className="grid gap-4 lg:grid-cols-2">
        <div className="card p-4">
          <div className="mb-3 flex items-center justify-between">
            <h3 className="text-sm font-semibold text-white">Active 3–5 step study plan</h3>
            {latestPlan && (
              <button className="text-xs text-blue-400 hover:underline" onClick={() => ctx.go('study-plan')}>
                Open plan
              </button>
            )}
          </div>
          {!latestPlan ? (
            <p className="text-sm text-slate-500">Submit a diagnostic quiz to generate a focused 3–5 step study plan.</p>
          ) : (
            <div className="space-y-2">
              <div className="flex items-center justify-between text-xs text-slate-400">
                <span className="truncate font-medium text-slate-200">{latestPlan.title}</span>
                <span>{latestPlan.progress}% done</span>
              </div>
              <ul className="space-y-1.5 text-sm">
                {latestPlan.steps.map((s) => (
                  <li key={s.order} className="flex items-center gap-2 text-slate-300">
                    <CheckCircle2 size={14} className={s.completed ? 'shrink-0 text-emerald-400' : 'shrink-0 text-slate-600'} />
                    <span className={`truncate ${s.completed ? 'line-through text-slate-500' : ''}`}>
                      {s.order}. {s.title}
                    </span>
                    <span className="ml-auto shrink-0 text-xs text-slate-500">{s.estimated_minutes}m</span>
                  </li>
                ))}
              </ul>
            </div>
          )}
        </div>

        <div className="card p-4">
          <div className="mb-3 flex items-center justify-between">
            <h3 className="text-sm font-semibold text-white">Recent diagnostic attempts</h3>
            <button className="text-xs text-blue-400 hover:underline" onClick={() => ctx.go('coach')}>
              New diagnostic
            </button>
          </div>
          {ctx.attempts.length === 0 ? (
            <p className="text-sm text-slate-500">Nothing yet.</p>
          ) : (
            <ul className="space-y-2 text-sm">
              {ctx.attempts.slice(0, 5).map((a) => (
                <li key={a.id} className="flex items-center justify-between gap-2">
                  <button
                    className="truncate text-left text-slate-200 hover:text-blue-300"
                    onClick={() => {
                      ctx.setActiveAttempt(a)
                      ctx.setActiveQuiz(null)
                      ctx.go('coach')
                    }}
                  >
                    {a.subject}
                  </button>
                  <span className="shrink-0 text-xs text-slate-400">
                    {a.overall_score}% · {a.weak_topics.length} weak
                  </span>
                </li>
              ))}
            </ul>
          )}
        </div>
      </div>
    </div>
  )
}
