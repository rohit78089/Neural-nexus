export type Priority = 'Critical' | 'High' | 'Medium' | 'Low'
export type RiskLevel = 'High Risk' | 'Medium Risk' | 'Low Risk'
export type MasteryLevel = 'Strong' | 'Medium' | 'Weak'

export interface Doc {
  id: string
  filename: string
  document_type: string
  created_at: string
  char_count: number
  preview: string
}

export interface Preset {
  id: string
  title: string
  description: string
  topics: string[]
}

export interface Course {
  id: string
  title: string
  category: string
  level: 'beginner' | 'intermediate' | 'advanced'
  source: string
  source_url: string
  topics: string[]
}

export interface CatalogResponse {
  total: number
  catalog_total: number
  categories: string[]
  courses: Course[]
}

export interface QuizQuestion {
  id: string
  topic: string
  difficulty: 'beginner' | 'intermediate' | 'advanced'
  question: string
  options: string[]
}

export interface Quiz {
  id: string
  title: string
  subject: string
  difficulty: string
  source_doc_id: string | null
  source_type: 'topic' | 'document' | 'course'
  course_id: string | null
  course: Course | null
  generation_source: 'gemini' | 'fallback'
  generation_note: string
  question_count: number
  topics: string[]
  questions: QuizQuestion[]
  created_at: string
}

export interface TopicScore {
  topic: string
  correct: number
  total: number
  percentage: number
  status: MasteryLevel
  risk_level: RiskLevel
}

export interface QuizItemResult {
  question_id: string
  topic: string
  question: string
  options: string[]
  selected_index: number
  correct_index: number
  is_correct: boolean
  explanation: string
}

export interface QuizAttempt {
  id: string
  quiz_id: string
  quiz_title: string
  subject: string
  course_id: string | null
  course: Course | null
  overall_score: number
  correct_count: number
  total_count: number
  risk_score: number
  risk_level: RiskLevel
  topic_scores: TopicScore[]
  weak_topics: string[]
  diagnostic_summary: string
  items?: QuizItemResult[]
  created_at: string
}

export interface StudyStep {
  order: number
  topic: string
  title: string
  objective: string
  action: string
  practice_prompt: string
  estimated_minutes: number
  priority: Priority
  completed: boolean
  resource_title: string
  resource_url: string
  resource_source: string
}

export interface StudyPlan {
  id: string
  attempt_id: string
  quiz_id: string
  title: string
  objective: string
  weak_topics: string[]
  steps: StudyStep[]
  progress: number
  status: 'active' | 'completed'
  completion_criteria: string
  course_id: string | null
  course: Course | null
  generation_source: 'gemini' | 'fallback'
  generation_note: string
  created_at: string
}

export interface CoachStats {
  quizzes_taken: number
  avg_score: number
  risk_score: number
  risk_level: RiskLevel
  weak_topics_count: number
  weak_topics: string[]
  active_plan_progress: number
  topic_mastery: TopicScore[]
  latest_attempt_id: string | null
}

export interface Stats {
  documents: number
  coach: CoachStats
}

export interface Activity {
  id: string
  event_type: string
  description: string
  created_at: string
}

export interface Health {
  status: string
  ai_configured: boolean
  model: string
}
