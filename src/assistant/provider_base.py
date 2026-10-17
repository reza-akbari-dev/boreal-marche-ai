from abc import ABC, abstractmethod
from typing import List, Optional

from pydantic import BaseModel, Field


class AssistantCitation(BaseModel):
    source: str
    section: Optional[str] = None
    evidence: Optional[str] = None


class AssistantResponse(BaseModel):
    provider: str
    language: str
    tool_used: Optional[str] = None
    answer: str
    citations: List[AssistantCitation] = Field(
        default_factory=list
    )
    refused: bool = False


class AssistantProvider(ABC):

    @abstractmethod
    def answer(
        self,
        question: str
    ) -> AssistantResponse:
        pass