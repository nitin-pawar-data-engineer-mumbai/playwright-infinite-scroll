import csv
import json
import os

from scroll_scraper import clean, save, scrape

# A small page that adds 5 cards per scroll, up to 15.
HTML = """
<body><div id="list"></div><script>
let n = 0;
function add() {
  for (let i = 0; i < 5 && n < 15; i++, n++)
    document.getElementById('list').insertAdjacentHTML('beforeend',
      `<div class="quote" style="height:400px"><span class="text">“Quote ${n}”</span>
       <small class="author">Author</small><a class="tag">life</a></div>`);
}
add();
addEventListener('scroll', () => {
  if (innerHeight + scrollY >= document.body.scrollHeight - 50) setTimeout(add, 100);
});
</script></body>
"""


def test_scrape_loads_every_item(tmp_path):
    page = tmp_path / "page.html"
    page.write_text(HTML, encoding="utf-8")
    channel = os.getenv("BROWSER_CHANNEL")
    options = {"channel": channel} if channel else {}
    rows = scrape(page.as_uri(), wait_ms=1000, **options)
    assert len(rows) == 15
    assert rows[14] == {"text": "Quote 14", "author": "Author", "tags": ["life"]}


def test_clean_drops_duplicates_and_empty_rows():
    good = {"text": " “Hi” ", "author": "A  B", "tags": []}
    empty = {"text": "", "author": "A", "tags": []}
    assert clean([good, good, empty]) == [{"text": "Hi", "author": "A B", "tags": []}]


def test_save_writes_json_and_csv(tmp_path):
    rows = [{"text": "Hi", "author": "A", "tags": ["x", "y"]}]
    save(rows, tmp_path)
    assert json.loads((tmp_path / "quotes.json").read_text(encoding="utf-8")) == rows
    with open(tmp_path / "quotes.csv", encoding="utf-8") as file:
        assert next(csv.DictReader(file))["tags"] == "x|y"
