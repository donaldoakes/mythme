import pytest
import pypandoc  # type: ignore[import-untyped]
from bs4 import BeautifulSoup

from mythme.data.wikis import WikiData
from mythme.model.wiki import WikipediaPage, WikipediaSearchResult


@pytest.fixture
def wiki_info(monkeypatch):
    search_result = WikipediaSearchResult(
        id=1, key="Example", title="Example", description="film"
    )
    page = WikipediaPage(
        id=1,
        key="Example",
        title="Example",
        html="""
        <html><body>
          <section data-mw-section-id="0">
            <p>Lead with <a href="./Article">article</a>.</p>
            <table><tr><th>Title</th><th>Year</th></tr>
              <tr><td>Rendered infobox</td><td>2024</td></tr></table>
          </section>
          <section data-mw-section-id="1"><h2>Plot</h2><p>Plot text</p></section>
          <section data-mw-section-id="2"><h2 id="Reception">Reception</h2>
            <p>Reception text</p>
            <section data-mw-section-id="3">
              <h3>Critical response</h3><p>Critical text</p>
            </section>
          </section>
          <section data-mw-section-id="4"><h2>References</h2><p>References text</p></section>
        </body></html>
        """,
    )
    monkeypatch.setattr(
        WikiData, "get_search_result", lambda *args: search_result
    )
    monkeypatch.setattr("mythme.data.wikis.get_page", lambda result: page)
    return page


def test_get_info_converts_selected_rendered_sections(wiki_info):
    info = WikiData().find_info("Example", "movie")

    assert info is not None
    assert "Lead with [article](https://en.wikipedia.org/wiki/Article" in info.details
    assert "Rendered infobox" not in info.details
    assert "| Title" not in info.details
    assert "Reception text" in info.details
    assert "Critical text" in info.details
    assert "Plot text" not in info.details
    assert "References text" not in info.details
    assert "Raw source" not in info.details


def test_get_info_without_reception(wiki_info):
    wiki_info.html = '<section data-mw-section-id="0"><p>Lead only</p></section>'
    info = WikiData().find_info("Example", "movie")
    assert info is not None
    assert "Lead only" in info.details


def test_get_info_rejects_missing_lead(wiki_info):
    wiki_info.html = '<section data-mw-section-id="1"><h2>Plot</h2></section>'
    with pytest.raises(ValueError, match="lead section"):
        WikiData().find_info("Example", "movie")


def test_get_info_preserves_complex_table_content(wiki_info):
    wiki_info.html = """
        <section data-mw-section-id="0"><p>Lead text</p></section>
        <section data-mw-section-id="1"><h2>Reception</h2>
          <table><tr><th colspan="2">Film</th></tr>
          <tr><th>Starring</th><td><ul>
            <li><a href="./Actor">Actor</a></li><li>Second actor</li>
          </ul></td></tr></table>
        </section>
    """
    info = WikiData().find_info("Example", "movie")
    assert info is not None
    assert "[TABLE]" not in info.details
    assert "Starring" in info.details
    assert "[Actor](https://en.wikipedia.org/wiki/Actor)" in info.details
    assert "Second actor" in info.details


def test_get_info_qualifies_image_link_targets(wiki_info):
    wiki_info.html = """
        <section data-mw-section-id="0">
          <p><a href="./File:Example.jpg"><img src="//example.com/image.jpg" alt="Example"></a></p>
          <a href="./File:Discarded.jpg"><img src="//example.com/discarded.jpg" alt="Discarded"></a>
        </section>
    """
    info = WikiData().find_info("Example", "movie")
    assert info is not None
    assert "](https://en.wikipedia.org/wiki/File:Example.jpg)" in info.details
    assert "Discarded" not in info.details


def test_complex_table_preserves_nested_table_once(wiki_info):
    wiki_info.html = """
        <section data-mw-section-id="0"><p>Lead text</p></section>
        <section data-mw-section-id="1"><h2>Reception</h2>
          <table><caption>Credits</caption>
            <tr><th>Cast</th><td><ul><li>Actor</li><li>Other</li></ul></td></tr>
            <tr><td>Nested</td><td><table>
              <tr><th>Role</th><th>Name</th></tr>
              <tr><td>Lead</td><td>Unique name</td></tr>
            </table></td></tr>
          </table>
        </section>
    """
    info = WikiData().find_info("Example", "movie")
    assert info is not None
    assert "Credits" in info.details
    assert info.details.count("Unique name") == 1
    assert "[TABLE]" not in info.details


def test_get_info_renders_table_headers_and_caption_without_metadata(wiki_info):
    wiki_info.html = """
        <section data-mw-section-id="0"><p>Lead text</p></section>
        <section data-mw-section-id="1"><h2>Reception</h2>
          <table id="mwBgM" class="wikitable" about="#mwt558"
                 mw='{"parts": ["template metadata"]}' style="float:right"
                 typeof="mw:Transclusion">
            <caption>Critical response of <i>Example</i></caption>
            <tbody><tr><th>Season</th><th><a href="./Ratings">Ratings</a></th></tr>
            <tr><th>1</th><td>97%</td></tr></tbody>
          </table>
        </section>
    """
    info = WikiData().get_info("Example")
    assert info is not None
    rendered = BeautifulSoup(
        pypandoc.convert_text(info.details, "html", format="gfm"), "html.parser"
    )
    table = rendered.find("table")
    assert table is not None
    assert [cell.get_text(strip=True) for cell in table.select("thead th")] == [
        "Season",
        "Ratings",
    ]
    assert [cell.get_text(strip=True) for cell in table.select("tbody td")] == [
        "1",
        "97%",
    ]
    assert "[Ratings](https://en.wikipedia.org/wiki/Ratings)" in info.details
    assert "Critical response of *Example*" in info.details
    assert "mwBgM" not in info.details
    assert "template metadata" not in info.details
    assert "mw:Transclusion" not in info.details


def test_get_info_preserves_table_with_row_headers(wiki_info):
    wiki_info.html = """
        <section data-mw-section-id="0"><p>Lead text</p></section>
        <section><h2>Reception</h2>
          <table><tbody><tr><th>Season 1</th><td>97%</td></tr>
            <tr><th>Season 2</th><td>98%</td></tr></tbody></table>
          <table><tbody><tr><th scope="row">First</th></tr>
            <tr><th scope="row">Second</th></tr></tbody></table>
        </section>
    """
    info = WikiData().get_info("Example")
    assert info is not None
    rendered = BeautifulSoup(
        pypandoc.convert_text(info.details, "html", format="gfm"), "html.parser"
    )
    tables = rendered.select("table")
    assert [cell.get_text(strip=True) for cell in tables[0].select("tbody td")] == [
        "Season 1",
        "97%",
        "Season 2",
        "98%",
    ]
    assert [cell.get_text(strip=True) for cell in tables[1].select("tbody td")] == [
        "First",
        "Second",
    ]


def test_get_info_removes_footnotes_and_credits_the_article(wiki_info):
    wiki_info.key = "Example_(film)"
    wiki_info.html = """
        <section data-mw-section-id="0">
          <p>Lead<sup class="mw-ref reference" typeof="mw:Extension/ref">
            <a href="./Example#cite_note-1">[1]</a></sup>.
            Ordinary <sup>2</sup> and <a href="./Another_page">link</a>.</p>
        </section>
        <section data-mw-section-id="1"><h2>Reception</h2>
          <p>Review<sup class="reference"><a href="#cite_note-2">[2]</a></sup>.</p>
          <section><h3>Response</h3>
            <p>Nested<span typeof="mw:Extension/ref">[note]</span>.</p>
            <div class="mw-references-wrap" typeof="mw:Extension/references">
              <ol class="references"><li>Footnote body</li></ol>
            </div>
          </section>
        </section>
    """
    info = WikiData().find_info("Example", "movie")
    assert info is not None
    assert "Lead." in info.details
    assert "Review." in info.details
    assert "Nested." in info.details
    assert "cite_note" not in info.details
    assert "Footnote body" not in info.details
    assert "[note]" not in info.details
    assert "Ordinary ²" in info.details
    assert "https://en.wikipedia.org/wiki/Another_page" in info.details
    assert "https://en.wikipedia.org/wiki/Example_%28film%29" in info.details
    assert "Wikipedia" in info.details
    assert "https://creativecommons.org/licenses/by-sa/4.0/" in info.details
    assert info.details.index("Wikipedia") > info.details.index("Nested.")
