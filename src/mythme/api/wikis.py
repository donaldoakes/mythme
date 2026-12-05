from typing import Optional
from fastapi import APIRouter, HTTPException
from mythme.data.wikis import WikiData
from mythme.model.program import ProgramType
from mythme.model.wiki import WikiInfo, WikipediaPage, WikipediaSearchResult

router = APIRouter()


@router.get("/wiki-matches", response_model_exclude_none=True)
async def get_wiki_matches(
    search: str,
) -> list[WikipediaSearchResult]:
    search_results = WikiData().get_search_matches(search)
    if not search_results:
        raise HTTPException(
            status_code=404,
            detail=f"Results not found: {search}",
        )
    return search_results


@router.get("/wikis/{title}", response_model_exclude_none=True)
async def get_wiki_info(
    title: str, type: Optional[ProgramType] = None, year: Optional[int] = None
) -> WikiInfo:
    wiki_info = WikiData().get_info(title, type, year)
    if not wiki_info:
        raise HTTPException(
            status_code=404,
            detail=f"Wiki not found: {title}{f' ({type})' if type else ''} {f' - {year}' if year else ''}",
        )
    return wiki_info


@router.get("/wiki-pages/{title}", response_model_exclude_none=True)
async def get_page(
    title: str, type: Optional[ProgramType] = None, year: Optional[int] = None
) -> WikipediaPage:
    page = WikiData().get_page(title, type, year)
    if not page:
        raise HTTPException(
            status_code=404,
            detail=f"Wiki page not found: {title}{f' ({type})' if type else ''} {f' - {year}' if year else ''}",
        )
    return page
