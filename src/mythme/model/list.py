from typing import Literal, Optional
from pydantic import BaseModel

RatedCategory = Literal["Documentaries", "Movies", "Novels", "TV Shows", "TV Sitcoms"]


class UserListItem(BaseModel):
    title: str
    artist: Optional[str] = None
    year: Optional[int] = None
    rating: float


class UserList(BaseModel):
    username: str
    type: Optional[str] = None
    category: RatedCategory
    items: list[UserListItem]
