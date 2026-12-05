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
    html: str


class WikiInfo(BaseModel):
    id: int
    key: str
    title: str
    source: WikiSource
    details: str
    """ Markdown formatted info. """
