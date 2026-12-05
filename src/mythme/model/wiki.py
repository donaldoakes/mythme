from typing import Literal, Optional
from pydantic import BaseModel
from mythme.model.program import ProgramType

WikiSource = Literal["wikipedia"]


class WikipediaSearchResult(BaseModel):
    id: int
    key: str
    title: str
    description: Optional[str] = None


class WikipediaPage(BaseModel):
    id: int
    key: str
    title: str
    content_model: str
    # source: str
    html: str


class WikiInfo(BaseModel):
    id: int
    key: str
    title: str
    type: ProgramType
    source: WikiSource
    description: Optional[str] = None
    details: str
    """ Markdown formatted info. """
