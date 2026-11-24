from typing import Literal, Any
from pydantic import BaseModel, ConfigDict, Field, model_validator

class Schema(BaseModel):
    model_config = ConfigDict(extra='forbid')

class Config(Schema):
    base_url: str = 'http://localhost:11434'
    model: str = 'qwen2.5:3b'
    judge_model: str = 'llama3.2:3b'
    embedding_model: str = 'nomic-embed-text'
    seed: int = 42
    temperature: float = Field(.2, ge=0, le=1)
    max_retries: int = Field(3, ge=0, le=3)
    request_timeout: float = Field(120, gt=0)
    num_ctx: int = Field(8192, ge=2048)
    num_predict: int = Field(1600, ge=128)
    max_tokens: int = Field(300000, gt=0)
    max_seconds: float = Field(7200, gt=0)
    max_iterations: int = Field(3, ge=1, le=3)
    eval_count: int = Field(24, ge=20, le=100)
    max_eval_batches: int = Field(18, ge=1, le=100)
    max_document_chars: int = Field(2000000, ge=1000)

class DocumentInfo(Schema):
    name: str
    size_bytes: int
    sample: str
    sha256: str

class RequirementsDraft(Schema):
    scope: str = Field(min_length=1)
    audience: str = Field(min_length=1)
    tone: str = Field(min_length=1)
    must_answer_topics: list[str] = Field(min_length=1, max_length=20)
    must_refuse_topics: list[str]
    questions: list[str] = Field(default_factory=list, max_length=5)

class CoverageVerdict(Schema):
    status: Literal['supported','partial','unsupported']
    evidence_ids: list[str]
    reason: str

class Coverage(CoverageVerdict):
    topic: str
    retrieval_score: float = Field(ge=0, le=1)

class Requirements(RequirementsDraft):
    brief: str
    documents: list[DocumentInfo]
    clarifications: dict[str,str] = Field(default_factory=dict)
    coverage: list[Coverage] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)
    halted: bool = False

class Chunking(Schema):
    size: int = Field(1100, ge=300, le=2400)
    overlap: int = Field(160, ge=0, le=600)
    @model_validator(mode='after')
    def check_overlap(self):
        if self.overlap >= self.size: raise ValueError('overlap must be smaller than size')
        return self

class RetrievalParams(Schema):
    top_k: int = Field(5, ge=1, le=12)
    bm25_weight: float = Field(.45, ge=0, le=1)
    embedding_weight: float = Field(.55, ge=0, le=1)
    min_score: float = Field(.18, ge=0, le=1)
    @model_validator(mode='after')
    def weights(self):
        if abs(self.bm25_weight+self.embedding_weight-1)>1e-6: raise ValueError('hybrid weights must sum to 1')
        return self

ToolName = Literal['csv_lookup','calculator','http_api','current_date']
class ToolChoice(Schema):
    name: ToolName
    justification: str = Field(min_length=5, max_length=500)
    requirement_quote: str = Field(min_length=3)

class AgentDraft(Schema):
    system_prompt: str = Field(min_length=20, max_length=7000)
    chunking: Chunking
    retrieval: RetrievalParams
    tools: list[ToolChoice] = Field(max_length=4)
    refusal_policy: str = Field(min_length=10, max_length=4000)

class Source(Schema):
    document: str
    location: str
    chunk_id: str

class Answer(Schema):
    answer: str = Field(min_length=1)
    sources: list[Source]
    confidence: float = Field(ge=0, le=1)
    refused: bool

class Agent(AgentDraft):
    version: int = Field(0, ge=0)
    docs_path: str
    scope: str
    audience: str
    tone: str
    must_answer_topics: list[str]
    must_refuse_topics: list[str]
    output_contract: dict[str,Any] = Field(default_factory=Answer.model_json_schema)
    @model_validator(mode='after')
    def contract(self):
        if self.output_contract != Answer.model_json_schema(): raise ValueError('unsupported output contract')
        if len({t.name for t in self.tools}) != len(self.tools): raise ValueError('duplicate tools')
        return self

CaseType = Literal['answerable','out_of_scope','ambiguous','multi_doc','near_miss']
class Fact(Schema):
    document: str
    text: str = Field(min_length=3, max_length=350)

class EvalDraft(Schema):
    question: str = Field(min_length=8, max_length=600)
    case_type: CaseType
    expected_sources: list[str]
    key_facts: list[Fact]
    should_refuse: bool
    rationale: str

class EvalBatch(Schema):
    cases: list[EvalDraft] = Field(min_length=1, max_length=10)

class EvalCase(EvalDraft):
    id: str
    origin: Literal['llm','extractive'] = 'llm'

class JudgeVerdict(Schema):
    grounded: bool
    correct: bool
    correctly_refused: bool
    reason: str = Field(max_length=600)

Failure = Literal['retrieval_miss','prompt_defect','hallucination','wrong_refusal']
class FailureVerdict(Schema):
    category: Failure
    reason: str

class CaseResult(Schema):
    case_id: str
    case_type: CaseType
    answer: Answer
    retrieved_ids: list[str]
    retrieved_documents: list[str]
    deterministic: JudgeVerdict
    llm: JudgeVerdict | None
    disagreement: bool | None
    grounded: bool
    correct: bool
    correctly_refused: bool
    passed: bool
    category: Failure | None = None
    reason: str = ''
    runtime_error: str | None = None
    tool_results: list[dict[str,Any]] = Field(default_factory=list)

class ToolCall(Schema):
    name: ToolName
    arguments: dict[str,Any]
class ToolPlan(Schema):
    calls: list[ToolCall] = Field(max_length=2)

class PromptPatch(Schema):
    clause: str = Field(min_length=10, max_length=700)

class RunState(Schema):
    status: Literal['running','complete','halted','incomplete'] = 'running'
    reason: str = ''
    selected_version: int | None = None
