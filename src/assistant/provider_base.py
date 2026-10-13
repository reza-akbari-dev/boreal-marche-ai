from abc import ABC, abstractmethod
from typing import List, Optional

from pydantic import BaseModel


class AssistantCitation(BaseModel):
    source: str
    section: Optional[str] = None


class AssistantResponse(BaseModel):
    provider: str
    language: str
    tool_used: Optional[str] = None
    answer: str
    citations: List[AssistantCitation] = []
    refused: bool = False


class AssistantProvider(ABC):

    @abstractmethod
    def answer(
        self,
        question: str
    ) -> AssistantResponse:
        pass