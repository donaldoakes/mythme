from typing import Optional
from urllib.parse import quote, urljoin
import re
import requests
from pydantic import ValidationError
from mythme.model.wiki import WikipediaPage, WikipediaSearchResult
from mythme.utils.text import validation_error
from mythme.utils.log import logger

wikipedia_url = "https://en.wikipedia.org/w/rest.php/v1"
wikipedia_headers = {
    "User-Agent": "MythMe/0.0.8 (https://github.com/donaldoakes/mythme#mythme; donald.h.oakes@gmail.com)"
}


def api_get(url: str, html: bool = False) -> Optional[dict]:
    response = requests.get(url, headers=wikipedia_headers, timeout=10)
    if response.status_code == 200:
        if html:
            return {"html": response.text}
        return response.json()
    elif response.status_code == 404:
        logger.debug(f"GET {url} not found: {response.text}")
        return None
    else:
        logger.debug(f"GET {url} failed: {response.text}")
        raise Exception(f"GET {url} failed: {response.status_code}")


def get_autocomplete(search: str) -> Optional[list[WikipediaSearchResult]]:
    url = f"{wikipedia_url}/search/title?q={quote(search)}&limit=25"
    data = api_get(url)
    if not data or not data.get("pages", None):
        return None
    try:
        return [WikipediaSearchResult(**page) for page in data["pages"]]
    except ValidationError as err:
        raise validation_error(err)


def get_search_results(title: str) -> Optional[list[WikipediaSearchResult]]:
    url = f"{wikipedia_url}/search/page?q={quote(title)}&limit=10"
    data = api_get(url)
    if not data or not data.get("pages", None):
        return None
    try:
        return [WikipediaSearchResult(**page) for page in data["pages"]]
    except ValidationError as err:
        raise validation_error(err)


def get_page(search_result: WikipediaSearchResult) -> Optional[WikipediaPage]:
    url = f"{wikipedia_url}/page/{search_result.key}"
    data = api_get(url)
    if not data:
        return None
    html_data = api_get(data["html_url"], html=True)
    if html_data is None:
        return None
    data["html"] = html_data["html"]
    try:
        return WikipediaPage(**data)
    except ValidationError as err:
        raise validation_error(err)


def full_markdown_links(markdown: str) -> str:
    """Resolve relative article links in pandoc wikipedia markdown."""
    link_start = re.compile(r"(?<![\\!])\[(?:\\.|[^\]\\])*\]\(")
    title_and_end = re.compile(
        r"""(?:\s+(?:"(?:\\.|[^"\\])*"|'(?:\\.|[^'\\])*'))?\s*\)"""
    )
    absolute_url = re.compile(
        r"^(?:[a-z][a-z0-9+.-]*://|mailto:|tel:|data:|urn:)", re.IGNORECASE
    )
    replacements = []
    for match in link_start.finditer(markdown):
        start = match.end()
        end = start
        depth = 0
        while end < len(markdown):
            char = markdown[end]
            if char == "\\" and end + 1 < len(markdown):
                end += 2
                continue
            if char == "(":
                depth += 1
            elif char == ")":
                if depth == 0:
                    break
                depth -= 1
            elif char.isspace():
                break
            end += 1

        target = markdown[start:end]
        if (
            target
            and depth == 0
            and title_and_end.match(markdown, end)
            and not target.startswith(("#", "//"))
            and not absolute_url.match(target)
        ):
            relative_target = target if target.startswith("/") else "./" + target
            full_url = urljoin("https://en.wikipedia.org/wiki/", relative_target)
            replacements.append((start, end, full_url))

    for start, end, target in reversed(replacements):
        markdown = markdown[:start] + target + markdown[end:]
    return markdown
