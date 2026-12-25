"""Evidence-grounded business insights; no raw dataset rows sent to LLM."""
from typing import Literal
from pydantic import BaseModel, Field

class InsightResponse(BaseModel):
    summary: str = Field(min_length=5, max_length=1000)
    findings: list[str] = Field(default_factory=list, max_length=5)
    caveats: list[str] = Field(default_factory=list, max_length=5)

def generate_insights(evidence: dict) -> dict:
    """Call Groq only with compact, structured analytical evidence."""
    from langchain_groq import ChatGroq
    model = ChatGroq(model="openai/gpt-oss-20b", temperature=0, max_retries=1)
    result = model.with_structured_output(InsightResponse).invoke([
        ("system", "You are a cautious data analyst. Summarize ONLY the supplied evidence. "
         "Do not invent figures, causes, or trends. If verification is missing, "
         "clearly flag that in caveats. Do not recommend actions unsupported by evidence. "
         "Keep findings short and cite the metric names in the evidence."),
        ("human", str(evidence)[:12000]),
    ])
    return result.model_dump()
