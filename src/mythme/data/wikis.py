from typing import Optional
from mythme.model.program import ProgramType
from mythme.model.wiki import WikiInfo, WikipediaPage, WikipediaSearchResult
from mythme.utils.wikipedia import get_search_results, get_page


class WikiData:
    def get_def_program_type(
        self, search_result: WikipediaSearchResult
    ) -> Optional[ProgramType]:
        if search_result.title.endswith(" (TV series)"):
            return "tvshow"
        else:
            tit = search_result.title.lower()
            if tit.endswith("film)"):
                return "movie"
        return None

    def get_soft_program_type(
        self, search_result: WikipediaSearchResult
    ) -> Optional[ProgramType]:
        desc = search_result.description.lower()
        if "film" in desc:
            return "movie"
        if " series" in desc:
            return "tvshow"
        return None

    def get_search_result(
        self, title: str, type: Optional[ProgramType] = None
    ) -> Optional[tuple[WikipediaSearchResult, ProgramType]]:
        search_results = get_search_results(title)
        if not search_results:
            return None
        if type:
            for result in search_results:
                typ = self.get_def_program_type(result)
                if typ and typ == type:
                    return (result, typ)
            for result in search_results:
                typ = self.get_soft_program_type(result)
                if typ and typ == type:
                    return (result, typ)
            # otherwise any program type will do
            for result in search_results:
                typ = self.get_def_program_type(result)
                if typ:
                    return (result, typ)
            for result in search_results:
                typ = self.get_soft_program_type(result)
                if typ:
                    return (result, typ)
        return None

    def get_page(
        self, title: str, type: Optional[ProgramType] = None
    ) -> Optional[WikipediaPage]:
        search_result = self.get_search_result(title, type)
        if not search_result:
            return None
        return get_page(search_result[0])

    def get_info(
        self, title: str, type: Optional[ProgramType] = None
    ) -> Optional[WikiInfo]:
        search_result = self.get_search_result(title, type)
        if not search_result:
            return None
        page = get_page(search_result[0])
        if not page:
            return None
        if page.content_model != "wikitext":
            raise ValueError("Unsupported content model: " + page.content_model)
        return WikiInfo(
            id=page.id,
            key=page.key,
            title=page.title,
            type=search_result[1],
            source="wikipedia",
            description=search_result[0].description,
            details=page.source,
        )
