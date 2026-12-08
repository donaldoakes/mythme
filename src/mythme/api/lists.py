from fastapi import APIRouter, HTTPException
from mythme.data.lists import ListData
from mythme.model.list import UserList

router = APIRouter()


@router.get("/user-lists", response_model_exclude_none=True)
async def get_user_lists() -> list[UserList]:
    return ListData().get_user_lists() or []


@router.get("/user-lists/{category}", response_model_exclude_none=True)
async def get_category_lists(category: str) -> list[UserList]:
    user_lists = ListData().get_user_lists(category)
    if not user_lists:
        raise HTTPException(
            status_code=404,
            detail=f"User list category not found: {category}",
        )
    return user_lists


@router.get("/user-lists/{category}/{user}", response_model_exclude_none=True)
async def get_user_list(category: str, user: str) -> UserList:
    user_list = ListData().get_user_list(category, user)
    if not user_list:
        raise HTTPException(
            status_code=404,
            detail=f"User list not found: {category}/{user}",
        )
    return user_list
