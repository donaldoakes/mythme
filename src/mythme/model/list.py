from typing import Literal, Optional
from pydantic import BaseModel

ListCategoryType = Literal["Critics"]


class UserListItem(BaseModel):
    title: str
    artist: Optional[str] = None
    year: Optional[int] = None
    rating: float


class UserList(BaseModel):
    username: str
    type: ListCategoryType
    category: str
    items: list[UserListItem]
