import datetime
from typing import Optional
from urllib.parse import quote, urljoin
from bs4 import BeautifulSoup, Tag
import pypandoc  # type: ignore[import-untyped]
from mythme.model.chat import ChatMessage
from mythme.model.program import ProgramType
from mythme.model.wiki import WikiInfo, WikipediaPage, WikipediaSearchResult
from mythme.utils.config import config
from mythme.utils.recommend import predict_rating
from mythme.utils.wikipedia import (
    get_autocomplete,
    get_search_results,
    get_page,
    full_markdown_links,
)
from mythme.utils.bedrock import invoke_chat

CURRENT_YEAR = datetime.datetime.now().year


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

    def get_def_program_year(
        self, search_result: WikipediaSearchResult
    ) -> Optional[int]:
        op = search_result.title.lower().rfind("(")
        cl = search_result.title.lower().rfind(")")
        if op == -1 or cl == -1 or cl <= op:
            return None
        tit_substr = search_result.title.lower()[op + 1 : cl]
        # check if tit_substr starts with a 4-digit year
        if len(tit_substr) < 4 or not tit_substr[:4].isdigit():
            return None
        if tit_substr[:4].isdigit():
            yr = int(tit_substr[:4])
            if yr > 1900 and yr <= CURRENT_YEAR:
                return yr
            return yr
        return None

    def get_soft_program_type(
        self, search_result: WikipediaSearchResult
    ) -> Optional[ProgramType]:
        if search_result.description:
            desc = search_result.description.lower()
            if "film" in desc:
                return "movie"
            if " series" in desc:
                return "tvshow"
        return None

    def get_search_matches(self, search: str) -> Optional[list[WikipediaSearchResult]]:
        search_results = get_autocomplete(search)
        if not search_results:
            return []
        return list(
            filter(
                lambda sr: (
                    self.get_def_program_type(sr) or self.get_soft_program_type(sr)
                ),
                search_results,
            )
        )

    def get_soft_program_year(
        self, search_result: WikipediaSearchResult
    ) -> Optional[int]:
        if search_result.description:
            desc = search_result.description.lower()
            for word in desc.split():
                if word.isdigit() and len(word) == 4:
                    yr = int(word)
                    if yr > 1900 and yr < CURRENT_YEAR:
                        return yr
        return None

    def get_search_result(
        self,
        title: str,
        type: Optional[ProgramType] = None,
        year: Optional[int] = None,
    ) -> Optional[WikipediaSearchResult]:
        search_results = get_search_results(title)
        if not search_results:
            return None
        if type:
            for result in search_results:
                typ = self.get_def_program_type(result)
                if typ and typ == type:
                    if type == "movie" and year:
                        yr = self.get_def_program_year(result)
                        if yr and yr == year:
                            return result
                        yr = self.get_soft_program_year(result)
                        if yr and yr == year:
                            return result
                    else:
                        return result
            for result in search_results:
                typ = self.get_soft_program_type(result)
                if typ and typ == type:
                    if type == "movie" and year:
                        yr = self.get_def_program_year(result)
                        if yr and yr == year:
                            return result
                        yr = self.get_soft_program_year(result)
                        if yr and yr == year:
                            return result
                    else:
                        return result
            # otherwise any program type will do
            for result in search_results:
                typ = self.get_def_program_type(result)
                if typ:
                    return result
            for result in search_results:
                typ = self.get_soft_program_type(result)
                if typ:
                    return result
        return None

    def get_page(self, key: str) -> Optional[WikipediaPage]:
        return get_page(key)

    def find_page(
        self, title: str, type: Optional[ProgramType] = None, year: Optional[int] = None
    ) -> Optional[WikipediaPage]:
        search_result = self.get_search_result(title, type, year)
        if not search_result:
            return None
        return get_page(search_result.key)

    def get_info(self, key: str) -> Optional[WikiInfo]:
        page = get_page(key)
        if not page:
            return None
        return self.page_to_info(page)

    def find_info(
        self, title: str, type: Optional[ProgramType] = None, year: Optional[int] = None
    ) -> Optional[WikiInfo]:
        search_result = self.get_search_result(title, type, year)
        if not search_result:
            return None
        page = get_page(search_result.key)
        if not page:
            return None
        return self.page_to_info(page)

    def page_to_info(self, page: WikipediaPage) -> WikiInfo:
        html = BeautifulSoup(page.html, "html.parser")
        lead = html.find("section", attrs={"data-mw-section-id": "0"})
        if lead is None:
            raise ValueError("Wikipedia HTML has no lead section")
        # remove all non <p> child elements from the lead section
        for child in list(lead.children):
            if not isinstance(child, Tag) or child.name != "p":
                child.extract()
        sections = [lead]
        recep_section = next(
            (
                s
                for s in html.find_all("section")
                if (heading := s.find(["h2", "h3", "h4", "h5", "h6"], recursive=False))
                and heading.get_text(strip=True) == "Reception"
            ),
            None,
        )
        if recep_section:
            sections.append(recep_section)

        md = f"## {page.title}\n"
        for section in sections:
            for citation in section.select(
                'sup.reference, [typeof~="mw:Extension/ref"], '
                '[typeof~="mw:Extension/references"], '
                ".mw-references-wrap, .reflist, ol.references"
            ):
                if citation.parent is not None:
                    citation.decompose()
            for link in section.find_all("a", href=True):
                href = link.get("href")
                if isinstance(href, str) and href.startswith(("./", "../", "/")):
                    link["href"] = urljoin("https://en.wikipedia.org/wiki/", href)
            prepare_tables(html, section)
            section_md = (
                full_markdown_links(
                    pypandoc.convert_text(str(section), "gfm-raw_html", format="html")
                )
                + "\n"
            )
            if section == recep_section:
                ratings_md = self.extract_ratings(section_md)
                if ratings_md:
                    md += ratings_md
                user = "Skip"
                predicted = predict_rating(user=user, wiki_md=md + section_md)
                md += f"\n**Predicted rating for {user}: {predicted[0]}**\n\n{predicted[1]}\n"

            md += section_md

        article_url = f"https://en.wikipedia.org/wiki/{quote(page.key, safe='')}"
        md = (
            md + f"Content adapted from [Wikipedia]({article_url}), "
            "licensed under [CC BY-SA 4.0]"
            "(https://creativecommons.org/licenses/by-sa/4.0/).\n"
        )

        return WikiInfo(
            id=page.id,
            key=page.key,
            title=page.title,
            source="wikipedia",
            details=md,
        )

    def extract_ratings(self, details: str) -> str:
        prompt = "Here's some wiki information about a specific movie or TV show:\n\n"
        prompt += f"```markdown\n{details}\n```\n\n"
        prompt += """If there's a Reception section and it contains Rotten Tomatoes
  and/or Metacritic and/or CinemaScore ratings, extract these into tabular format. If the item is a TV series and
  the Reception section has ratings for individual seasons, average these to obtain an overall rating
  for the specified site. Column headers should "Site" and "Rating", and should be left-aligned.
  Include only the ratings table and no other text in your response."""

        system_prompt = """You are a movie and TV show rating assistant.
 Your job is to extract ratings from the provided details."""

        response = invoke_chat(
            config.chat.mythme_models["wiki_details"],
            [ChatMessage(role="user", content=prompt)],
            system_prompt=system_prompt,
        )

        md = response.content.text.strip()
        if md.startswith("|"):
            return f"## Ratings\n{md}\n\n"
        return ""


def prepare_tables(html: BeautifulSoup, section: Tag) -> None:
    for table in reversed(section.find_all("table")):
        table.attrs = {}
        if not table.find("thead", recursive=False):
            body = table.find("tbody", recursive=False)
            container = body if body else table
            row = container.find("tr", recursive=False)
            if isinstance(row, Tag):
                cells = row.find_all(["th", "td"], recursive=False)
                if cells and all(
                    cell.name == "th"
                    and not cell.has_attr("colspan")
                    and not cell.has_attr("rowspan")
                    and str(cell.get("scope", "")).lower() != "row"
                    for cell in cells
                ):
                    head = html.new_tag("thead")
                    if body:
                        body.insert_before(head)
                    else:
                        row.insert_before(head)
                    head.append(row.extract())

        markdown = pypandoc.convert_text(str(table), "gfm-raw_html", format="html")
        if "[TABLE]" not in markdown:
            continue

        rows = [
            row for row in table.find_all("tr") if row.find_parent("table") is table
        ]
        if not rows:
            raise ValueError("Cannot convert Wikipedia table without rows")
        replacement = html.new_tag("div")
        caption = table.find("caption", recursive=False)
        if caption:
            caption.name = "div"
            replacement.append(caption.extract())
        for row in rows:
            cells = row.find_all(["th", "td"], recursive=False)
            if not cells:
                continue
            line = html.new_tag("div")
            for index, cell in enumerate(cells):
                if index:
                    line.append(": ")
                for content in list(cell.contents):
                    line.append(content.extract())
            replacement.append(line)
        table.replace_with(replacement)
