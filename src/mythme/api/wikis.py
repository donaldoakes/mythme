from typing import Optional
from fastapi import APIRouter, HTTPException
from mythme.data.wikis import WikiData
from mythme.model.program import ProgramType
from mythme.model.wiki import WikiInfo, WikipediaPage

router = APIRouter()


@router.get("/wikis/{title}", response_model_exclude_none=True)
async def get_rating(title: str, type: Optional[ProgramType] = None) -> WikiInfo:
    wiki_info = WikiData().get_info(title, type)
    if not wiki_info:
        raise HTTPException(
            status_code=404,
            detail=f"Wiki not found: {title} {f'({type})' if type else ''}",
        )
    return wiki_info


@router.get("/wiki-pages/{title}", response_model_exclude_none=True)
async def get_page(title: str, type: Optional[ProgramType] = None) -> WikipediaPage:
    page = WikiData().get_page(title, type)
    if not page:
        raise HTTPException(
            status_code=404,
            detail=f"Wiki page not found: {title} {f'({type})' if type else ''}",
        )
    return page
