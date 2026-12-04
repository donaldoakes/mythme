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

    def get_page(
        self, title: str, type: Optional[ProgramType] = None
    ) -> Optional[WikipediaPage]:
        search_results = get_search_results(title)
        if not search_results:
            return None
        search_result: Optional[WikipediaSearchResult] = None
        if type:
            for result in search_results:
                typ = self.get_def_program_type(result)
                if typ and typ == type:
                    search_result = result
                    break
            if not search_result:
                for result in search_results:
                    typ = self.get_soft_program_type(result)
                    if typ and typ == type:
                        search_result = result
                        break
        if not search_result and type is None:
            # any program type will do
            for result in search_results:
                typ = self.get_def_program_type(result)
                if typ:
                    search_result = result
                    break
            if not search_result:
                for result in search_results:
                    typ = self.get_soft_program_type(result)
                    if typ:
                        search_result = result
                        break
        if not search_result:
            return None
        return get_page(search_result)

    def get_info(
        self, title: str, type: Optional[ProgramType] = None
    ) -> Optional[WikiInfo]:
        # Implement logic to fetch wiki info based on title and type
        pass
