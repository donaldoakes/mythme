import pytest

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
        content_model="wikitext",
        source="Raw source should not be used.",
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
    monkeypatch.setattr(WikiData, "get_search_result", lambda *args: (search_result, "movie"))
    monkeypatch.setattr("mythme.data.wikis.get_page", lambda result: page)
    return page


def test_get_info_converts_selected_rendered_sections(wiki_info):
    info = WikiData().get_info("Example", "movie")

    assert info is not None
    assert "Lead with [article](https://en.wikipedia.org/wiki/Article" in info.details
    assert "Rendered infobox" in info.details
    assert "| Title" in info.details
    assert "Reception text" in info.details
    assert "Critical text" in info.details
    assert "Plot text" not in info.details
    assert "References text" not in info.details
    assert "Raw source" not in info.details


def test_get_info_without_reception(wiki_info):
    wiki_info.html = '<section data-mw-section-id="0"><p>Lead only</p></section>'
    info = WikiData().get_info("Example", "movie")
    assert info is not None
    assert "Lead only" in info.details


def test_get_info_rejects_missing_lead(wiki_info):
    wiki_info.html = '<section data-mw-section-id="1"><h2>Plot</h2></section>'
    with pytest.raises(ValueError, match="lead section"):
        WikiData().get_info("Example", "movie")


def test_get_info_preserves_complex_table_content(wiki_info):
    wiki_info.html = """
        <section data-mw-section-id="0">
          <table><tr><th colspan="2">Film</th></tr>
          <tr><th>Starring</th><td><ul>
            <li><a href="./Actor">Actor</a></li><li>Second actor</li>
          </ul></td></tr></table>
        </section>
    """
    info = WikiData().get_info("Example", "movie")
    assert info is not None
    assert "[TABLE]" not in info.details
    assert "Starring" in info.details
    assert "[Actor](https://en.wikipedia.org/wiki/Actor)" in info.details
    assert "Second actor" in info.details


def test_get_info_qualifies_image_link_targets(wiki_info):
    wiki_info.html = """
        <section data-mw-section-id="0">
          <a href="./File:Example.jpg"><img src="//example.com/image.jpg" alt="Example"></a>
        </section>
    """
    info = WikiData().get_info("Example", "movie")
    assert info is not None
    assert "](https://en.wikipedia.org/wiki/File:Example.jpg)" in info.details


def test_complex_table_preserves_nested_table_once(wiki_info):
    wiki_info.html = """
        <section data-mw-section-id="0">
          <table><caption>Credits</caption>
            <tr><th>Cast</th><td><ul><li>Actor</li><li>Other</li></ul></td></tr>
            <tr><td>Nested</td><td><table>
              <tr><th>Role</th><th>Name</th></tr>
              <tr><td>Lead</td><td>Unique name</td></tr>
            </table></td></tr>
          </table>
        </section>
    """
    info = WikiData().get_info("Example", "movie")
    assert info is not None
    assert "Credits" in info.details
    assert info.details.count("Unique name") == 1
    assert "[TABLE]" not in info.details
