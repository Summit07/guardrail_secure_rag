from typing import List, Optional
from pydantic import BaseModel, Field


class AskRequest(BaseModel):
    question: str = Field(
        ...,
        min_length=1,
        max_length=2000,
        description="The query to ask the RAG assistant.",
        example="What is RAG?"
    )
    role: str = Field(
        default="student",
        description="User role for Access Control ('student' or 'admin').",
        example="student"
    )


class AskResponse(BaseModel):
    answer: str = Field(
        ...,
        description="The validated answer returned by the secure RAG system."
    )
    sources: List[str] = Field(
        default_factory=list,
        description="List of source filenames retrieved and used for context."
    )

