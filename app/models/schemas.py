"""Pydantic 数据模型：题库、组题请求/响应、判分结果、内容等。"""
from __future__ import annotations

from typing import Optional

from pydantic import BaseModel, Field


# ------------------------- 题库（符合框架 02 · 3.1/3.2 schema） -------------------------

class Question(BaseModel):
    id: str
    level: int
    topic: str
    subtopic: str
    type: str  # single_choice | multiple_choice | calculation | short_answer
    stem: str
    options: Optional[list[str]] = None
    answer: str
    answer_detail: Optional[str] = None
    explanation: Optional[str] = None
    difficulty: int = 1
    source: str = ""
    tags: list[str] = []
    ai_generated: bool = False


class KnowledgeCard(BaseModel):
    id: str
    level: int
    topic: str
    subtopic: str
    title: str
    summary: str
    key_formulas: list[str] = []
    common_pitfalls: list[str] = []
    source_ref: Optional[str] = None


# ------------------------- 组题 -------------------------

class QuizRequest(BaseModel):
    level: int = 1
    count: int = 10
    topic: Optional[str] = None
    types: Optional[list[str]] = None


class QuizQuestion(BaseModel):
    """下发给考生的题目（不含标准答案）。"""
    id: str
    level: int
    topic: str
    subtopic: str
    type: str
    stem: str
    options: Optional[list[str]] = None
    difficulty: int = 1
    tags: list[str] = []
    ai_generated: bool = False


class QuizResponse(BaseModel):
    level: int
    questions: list[QuizQuestion]
    total_available: int
    requested: int
    truncated: bool = False
    note: str = ""


# ------------------------- 判分 -------------------------

class GradeSubmission(BaseModel):
    question_id: str
    user_answer: str = ""


class GradeRequest(BaseModel):
    level: int
    submissions: list[GradeSubmission]


class GradingResult(BaseModel):
    question_id: str
    topic: str = ""
    subtopic: str = ""
    type: str = ""
    user_answer: str = ""
    correct_answer: str = ""
    max_score: int = 1
    score: float = 0
    is_correct: bool = False
    key_points: list[str] = []
    missed_points: list[str] = []
    analysis: str = ""
    suggestion: str = ""
    weak_knowledge: list[str] = []


class WeakTopic(BaseModel):
    topic: str
    subtopic: str
    missed: int
    accuracy: float


class GradeSummary(BaseModel):
    total_score: float
    total_max: float
    accuracy: float
    objective_accuracy: Optional[float] = None
    subjective_accuracy: Optional[float] = None
    weak_topics: list[WeakTopic] = []
    note: str = ""


class GradeResponse(BaseModel):
    level: int
    results: list[GradingResult]
    summary: GradeSummary


# ------------------------- 内容生成（框架/核心/速讲/导学） -------------------------

class FrameworkNode(BaseModel):
    name: str
    count: int
    children: list["FrameworkNode"] = []


class FrameworkResponse(BaseModel):
    level: int
    tree: FrameworkNode
    generated_by: str = "knowledge"


class QuickLecture(BaseModel):
    level: int
    topic: str
    title: str
    content_markdown: str
    generated_by: str = "mock"


class StudyGuide(BaseModel):
    level: int
    title: str
    content_markdown: str
    generated_by: str = "mock"
