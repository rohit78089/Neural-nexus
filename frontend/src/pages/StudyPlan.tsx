import { useState } from 'react'
import { Calendar, Check, ChevronDown, ExternalLink, RotateCcw } from 'lucide-react'
import { api } from '../api'
import type { Ctx } from '../ctx'
import PriorityBadge from '../components/PriorityBadge'

export default function StudyPlan({ ctx }: { ctx: Ctx }) {
  const [openPrompt, setOpenPrompt] = useState<string | null>(null)
  const q = ctx.query.toLowerCase()
  const plans = ctx.studyPlans.filter(
    (p) => !q || p.title.toLowerCase().includes(q) || p.weak_topics.some((w) => w.toLowerCase().includes(q)),
  )

  return (
    <div className="space-y-4">
      {plans.length === 0 && (
        <div className="glass flex flex-wrap items-center justify-between gap-3 p-4 text-sm">
          <span className="text-slate-300">
            No study plans yet. Complete a diagnostic quiz to generate a focused 3–5 step study plan.
          </span>
          <button className="btn-primary" onClick={() => ctx.go('coach')}>Go to Diagnostic Quiz</button>
        </div>
      )}

      {plans.map((plan) => (
        <div key={plan.id} className="card p-5">
          <div className="flex flex-wrap items-start justify-between gap-3">
            <div>
              <h3 className="text-base font-semibold text-white">{plan.title}</h3>
              <p className="mt-0.5 text-sm text-slate-400">{plan.objective}</p>
              {plan.weak_topics.length > 0 && (
                <div className="mt-2 flex flex-wrap items-center gap-1.5 text-xs">
                  <span className="text-slate-500">Targeting weak topics:</span>
                  {plan.weak_topics.map((wt) => (
                    <span key={wt} className="rounded border border-red-500/30 bg-red-500/10 px-2 py-0.5 text-red-200">
                      {wt}
                    </span>
                  ))}
                </div>
              )}
              {plan.course && (
                <a
                  className="mt-2 inline-flex flex-wrap items-center gap-1.5 text-xs text-blue-300 hover:underline"
                  href={plan.course.source_url}
                  target="_blank"
                  rel="noreferrer"
                >
                  <ExternalLink size={12} />
                  Recommended free course: {plan.course.title} · {plan.course.source}
                </a>
              )}
            </div>

            <div className="flex flex-col items-end gap-2">
              <div className="w-44">
                <div className="mb-1 flex justify-between text-xs text-slate-400">
                  <span>Progress ({plan.steps.length} steps)</span>
                  <span>{plan.progress}%</span>
                </div>
                <div className="h-2 rounded-full bg-white/10">
                  <div
                    className="h-2 rounded-full bg-gradient-to-r from-blue-500 to-violet-500 transition-all"
                    style={{ width: `${plan.progress}%` }}
                  />
                </div>
              </div>
              <div className="flex flex-wrap gap-2">
                <a className="btn-ghost text-xs" href={`/api/coach/study-plans/${plan.id}/calendar`} download>
                  <Calendar size={13} />Export .ics schedule
                </a>
                {plan.weak_topics.length > 0 && (
                  <button
                    className="btn-primary text-xs"
                    onClick={() =>
                      ctx.launchQuiz({
                        course_id: plan.course_id ?? undefined,
                        topic: plan.course_id ? undefined : plan.title.replace(/^Study Plan:\s*/i, ''),
                        focus_topics: plan.weak_topics,
                        num_questions: 6,
                      })
                    }
                  >
                    <RotateCcw size={13} />Re-quiz weak topics
                  </button>
                )}
              </div>
            </div>
          </div>

          {plan.generation_note && (
            <p className="mt-3 rounded-lg border border-amber-500/30 bg-amber-500/10 p-2 text-xs text-amber-200">
              {plan.generation_note}
            </p>
          )}

          <ol className="mt-5 space-y-0">
            {plan.steps.map((s, i) => {
              const key = `${plan.id}-${s.order}`
              const isOpen = openPrompt === key
              return (
                <li key={s.order} className="relative flex gap-4 pb-5 last:pb-0">
                  {i < plan.steps.length - 1 && <span className="absolute left-[10px] top-6 h-full w-px bg-white/10" />}
                  <button
                    onClick={() => ctx.run(() => api.toggleStudyStep(plan.id, s.order, !s.completed))}
                    title={s.completed ? 'Mark incomplete' : 'Mark step complete'}
                    className={`z-10 mt-0.5 flex h-5 w-5 shrink-0 items-center justify-center rounded border transition ${
                      s.completed
                        ? 'border-emerald-400 bg-emerald-500/30 text-emerald-300'
                        : 'border-slate-500 bg-navy-800 hover:border-blue-400'
                    }`}
                  >
                    {s.completed && <Check size={13} />}
                  </button>

                  <div className="min-w-0 flex-1">
                    <div className="flex flex-wrap items-center gap-2">
                      <span className={`font-medium ${s.completed ? 'text-slate-400 line-through' : 'text-white'}`}>
                        {s.order}. {s.title}
                      </span>
                      <PriorityBadge priority={s.priority} />
                      <span className="rounded bg-white/5 px-2 py-0.5 text-xs text-blue-300">{s.topic}</span>
                      <span className="text-xs text-slate-400">~{s.estimated_minutes} min</span>
                    </div>
                    {s.objective && <p className="mt-1 text-xs text-slate-400">{s.objective}</p>}
                    <p className="mt-1 text-sm text-slate-200">{s.action}</p>

                    {s.resource_url && (
                      <a
                        className="mt-1.5 inline-flex flex-wrap items-center gap-1 text-xs text-blue-300 hover:underline"
                        href={s.resource_url}
                        target="_blank"
                        rel="noreferrer"
                      >
                        <ExternalLink size={12} />
                        Recommended free resource: {s.resource_title || 'Open course'} · {s.resource_source}
                      </a>
                    )}

                    {s.practice_prompt && (
                      <div className="mt-2">
                        <button
                          className="inline-flex items-center gap-1 text-xs text-violet-300 hover:underline"
                          onClick={() => setOpenPrompt(isOpen ? null : key)}
                        >
                          <ChevronDown size={13} className={isOpen ? 'rotate-180 transition' : 'transition'} />
                          {isOpen ? 'Hide practice prompt' : 'Show practice prompt'}
                        </button>
                        {isOpen && (
                          <div className="mt-1.5 rounded-lg border border-violet-500/25 bg-violet-500/10 p-2.5 text-xs text-violet-100">
                            {s.practice_prompt}
                          </div>
                        )}
                      </div>
                    )}
                  </div>
                </li>
              )
            })}
          </ol>

          <div className="mt-4 border-t border-white/10 pt-3 text-xs text-slate-400">
            Done when: {plan.completion_criteria}
          </div>
        </div>
      ))}
    </div>
  )
}
