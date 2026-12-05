from typing import Dict, List, Optional
from pydantic import BaseModel, Field, field_validator


class TextIn(BaseModel):
    text: str
    title: Optional[str] = None
    kind: str = "text"


class QuizQuestion(BaseModel):
    id: str = ""
    topic: str
    difficulty: str = "intermediate"
    question: str
    options: List[str]
    correct_index: int = 0
    explanation: str = ""

    @field_validator("options")
    @classmethod
    def _opts(cls, v):
        cleaned = [str(x).strip() for x in (v or []) if str(x).strip()]
        if len(cleaned) < 2:
            raise ValueError("Question must have at least 2 options")
        while len(cleaned) < 4:
            cleaned.append(f"None of the above ({len(cleaned) + 1})")
        return cleaned[:4]

    @field_validator("correct_index")
    @classmethod
    def _cidx(cls, v):
        try:
            idx = int(v)
        except (TypeError, ValueError):
            idx = 0
        return idx if 0 <= idx < 4 else 0

    @field_validator("difficulty")
    @classmethod
    def _diff(cls, v):
        v = (v or "intermediate").lower()
        return v if v in ("beginner", "intermediate", "advanced") else "intermediate"


class GeneratedQuiz(BaseModel):
    title: str = "Diagnostic Quiz"
    subject: str = "General"
    questions: List[QuizQuestion] = Field(default_factory=list)


class QuizGenerateIn(BaseModel):
    topic: Optional[str] = None
    course_id: Optional[str] = None
    document_id: Optional[str] = None
    difficulty: str = "intermediate"
    num_questions: int = 8
    focus_topics: List[str] = Field(default_factory=list)


class QuizSubmitIn(BaseModel):
    quiz_id: str
    answers: Dict[str, int]


class StudyStep(BaseModel):
    order: int = 1
    topic: str
    title: str
    objective: str = ""
    action: str = ""
    practice_prompt: str = ""
    estimated_minutes: int = 30
    priority: str = "High"
    completed: bool = False
    resource_title: str = ""
    resource_url: str = ""
    resource_source: str = ""

    @field_validator("priority")
    @classmethod
    def _prio(cls, v):
        v = (v or "High").strip().capitalize()
        return v if v in ("Critical", "High", "Medium", "Low") else "High"

    @field_validator("estimated_minutes")
    @classmethod
    def _mins(cls, v):
        try:
            m = int(v)
        except (TypeError, ValueError):
            m = 30
        return max(10, min(180, m))


class GeneratedStudyPlan(BaseModel):
    title: str = ""
    objective: str = ""
    completion_criteria: str = ""
    steps: List[StudyStep] = Field(default_factory=list)


class StudyPlanGenerateIn(BaseModel):
    attempt_id: str
    regenerate: bool = False


class StudyStepPatchIn(BaseModel):
    completed: bool
