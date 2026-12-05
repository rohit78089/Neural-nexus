export type Priority = 'Critical' | 'High' | 'Medium' | 'Low'
export interface Analysis {
  title: string; document_type: string; summary: string
  important_dates: { date: string; label: string; uncertain: boolean }[]
  people_and_organizations: string[]; required_deliverables: string[]; risks: string[]; missing_information: string[]
}
export interface Doc {
  id: string; filename: string; document_type: string; summary: string | null; created_at: string
  analyzed: boolean; analysis_source: 'gemini' | 'fallback' | null; analysis_note: string | null
  char_count: number; analysis: Analysis | null
}
export interface Task {
  id: string; document_id: string; title: string; description: string; priority: Priority; due_date: string | null
  status: 'pending' | 'completed'; evidence: string; dependencies: string[]; next_action: string
  priority_reason: string; due_uncertain: boolean; inferred_date: string | null; inferred_label: string | null; user_edited: boolean; source_document?: string; created_at: string
}
export interface Step {
  order: number; task_id: string; title: string; priority: Priority; due_date: string | null
  suggested_action: string; depends_on_steps: number[]; status: string
}
export interface Workflow {
  id: string; title: string; objective: string; steps: Step[]; progress: number; completion_criteria: string; status: string; created_at: string
}
export interface Action {
  id: string; workflow_id: string | null; action_type: string; content: string; approval_status: string; created_at: string; title: string
}
export interface Stats {
  documents: number; tasks: number; pending: number; completed: number; overdue: number
  by_priority: Record<Priority, number>; upcoming: { id: string; title: string; due_date: string; priority: Priority }[]
}
export interface Activity { id: string; event_type: string; description: string; created_at: string }
export interface Health { status: string; ai_configured: boolean; model: string }
