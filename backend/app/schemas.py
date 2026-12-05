from typing import List, Optional
from pydantic import BaseModel, Field, field_validator, model_validator


class ImportantDate(BaseModel):
    date: str = ""
    label: str = ""
    uncertain: bool = False


class ExtractedTask(BaseModel):
    title: str
    description: str = ""
    due_date: Optional[str] = None
    due_uncertain: bool = False
    importance: str = "medium"  # low | medium | high
    evidence: str = ""
    dependencies: List[str] = Field(default_factory=list)
    suggested_next_action: str = ""

    @field_validator("due_date")
    @classmethod
    def _due(cls, v):
        if not v:
            return None
        try:
            from datetime import datetime
            return datetime.strptime(str(v).strip()[:10], "%Y-%m-%d").date().isoformat()
        except ValueError:
            return None

    @model_validator(mode="after")
    def _flag(self):
        return self

    @field_validator("importance")
    @classmethod
    def _imp(cls, v):
        v = (v or "medium").lower()
        return v if v in ("low", "medium", "high") else "medium"


class AnalysisResult(BaseModel):
    title: str = "Untitled"
    document_type: str = "other"
    summary: str = ""
    important_dates: List[ImportantDate] = Field(default_factory=list)
    people_and_organizations: List[str] = Field(default_factory=list)
    tasks: List[ExtractedTask] = Field(default_factory=list)
    required_deliverables: List[str] = Field(default_factory=list)
    risks: List[str] = Field(default_factory=list)
    missing_information: List[str] = Field(default_factory=list)


class TextIn(BaseModel):
    text: str
    title: Optional[str] = None
    kind: str = "text"  # text | email


class AnalyzeIn(BaseModel):
    document_id: str


class TaskPatch(BaseModel):
    title: Optional[str] = None
    description: Optional[str] = None
    priority: Optional[str] = None
    due_date: Optional[str] = None
    status: Optional[str] = None
    next_action: Optional[str] = None


class WorkflowIn(BaseModel):
    document_id: Optional[str] = None


class ActionIn(BaseModel):
    action_type: str
    workflow_id: Optional[str] = None
    document_id: Optional[str] = None


class ActionApproveIn(BaseModel):
    action_id: str


class ActionPatch(BaseModel):
    content: str
