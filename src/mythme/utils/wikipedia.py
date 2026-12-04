from typing import Optional
from urllib.parse import quote
import requests
from mythme.model.wiki import WikipediaPage, WikipediaSearchResult
from mythme.utils.log import logger

wikipedia_url = "https://en.wikipedia.org/w/rest.php/v1"
wikipedia_headers = {
    "User-Agent": "MythMe/0.0.8 (https://github.com/donaldoakes/mythme#mythme; donald.h.oakes@gmail.com)"
}


def api_get(url: str) -> Optional[dict]:
    response = requests.get(url, headers=wikipedia_headers, timeout=10)
    if response.status_code == 200:
        return response.json()
    elif response.status_code == 404:
        logger.debug(f"GET {url} not found: {response.text}")
        return None
    else:
        logger.debug(f"GET {url} failed: {response.text}")
        raise Exception(f"GET {url} failed: {response.status_code}")


def get_search_results(title: str) -> Optional[list[WikipediaSearchResult]]:
    url = f"{wikipedia_url}/search/page?q={quote(title)}&limit=10"
    data = api_get(url)
    if not data or not data.get("pages", None):
        return None
    return [WikipediaSearchResult(**page) for page in data["pages"]]


def get_page(search_result: WikipediaSearchResult) -> Optional[WikipediaPage]:
    url = f"{wikipedia_url}/page/{search_result.key}"
    data = api_get(url)
    if not data:
        return None
    return WikipediaPage(**data)
