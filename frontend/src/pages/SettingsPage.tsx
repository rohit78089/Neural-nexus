import type { Ctx } from '../ctx'

export default function SettingsPage({ ctx }: { ctx: Ctx }) {
  const h = ctx.health
  return (
    <div className="card max-w-xl space-y-3 p-5 text-sm">
      <h3 className="font-semibold text-white">AI provider</h3>
      <div className="flex justify-between"><span className="text-slate-400">Backend</span><span>{h ? 'Online' : 'Offline'}</span></div>
      <div className="flex justify-between"><span className="text-slate-400">Provider</span><span>Google Gemini (AI Studio)</span></div>
      <div className="flex justify-between"><span className="text-slate-400">Model</span><span>{h?.model ?? 'unknown'}</span></div>
      <div className="flex justify-between"><span className="text-slate-400">API key</span><span className={h?.ai_configured ? 'text-emerald-300' : 'text-amber-300'}>{h?.ai_configured ? 'Configured' : 'Not set (rule-based fallback is used)'}</span></div>
      <p className="border-t border-white/10 pt-3 text-xs text-slate-500">
        The key lives only in backend/.env as GEMINI_API_KEY and is never sent to the browser. Edit that file and restart the backend to change it or the model (GEMINI_MODEL).
      </p>
    </div>
  )
}
