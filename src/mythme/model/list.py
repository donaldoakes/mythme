from typing import Optional
from pydantic import BaseModel


class UserListItem(BaseModel):
    title: str
    artist: Optional[str] = None
    year: Optional[int] = None
    rating: float


class UserList(BaseModel):
    username: str
    type: Optional[str] = None
    category: str
    items: list[UserListItem]
