from typing import Literal, Optional
from pydantic import BaseModel
from mythme.model.program import ProgramType

WikiSource = Literal["wikipedia"]


class WikipediaSearchResult(BaseModel):
    id: int
    key: str
    title: str
    description: str


class WikipediaPage(BaseModel):
    id: int
    key: str
    title: str
    content_model: str
    source: str


class WikiInfo(BaseModel):
    id: int
    key: str
    title: str
    type: ProgramType
    source: WikiSource
    description: Optional[str] = None
    image: Optional[str] = None
    genre: Optional[str] = None
    details: str
    """ Markdown formatted info. """
