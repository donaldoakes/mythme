from mythme.utils.wikipedia import full_markdown_links


def test_full_markdown_links_resolves_pandoc_article_links():
    markdown = (
        '[crime comedy\nfilm](crime_comedy_film "crime comedy film") '
        '[film](Star_Wars_(film) "film") '
        '[nested](A_(B_(C)) "nested") '
        '[talk](Talk:Film "talk") [section](Foo#History "section")'
    )
    assert full_markdown_links(markdown) == (
        '[crime comedy\nfilm](https://en.wikipedia.org/wiki/crime_comedy_film "crime comedy film") '
        '[film](https://en.wikipedia.org/wiki/Star_Wars_(film) "film") '
        '[nested](https://en.wikipedia.org/wiki/A_(B_(C)) "nested") '
        '[talk](https://en.wikipedia.org/wiki/Talk:Film "talk") '
        '[section](https://en.wikipedia.org/wiki/Foo#History "section")'
    )


def test_full_markdown_links_preserves_non_article_links():
    markdown = (
        '[web](https://example.com/a) [mail](mailto:user@example.com) '
        '[protocol](//example.com/a) [local](#History) '
        '![image](Example.jpg "caption") [broken](unfinished'
    )
    assert full_markdown_links(markdown) == markdown


def test_full_markdown_links_resolves_root_relative_link():
    assert full_markdown_links("[article](/wiki/Foo)") == (
        "[article](https://en.wikipedia.org/wiki/Foo)"
    )


def test_full_markdown_links_is_idempotent():
    converted = full_markdown_links('[talk](Talk:Film "talk")')
    assert full_markdown_links(converted) == converted
