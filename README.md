# Playwright Infinite Scroll Scraper

A scraper for pages that load more items with JavaScript while you scroll. A plain HTTP request to such a page returns no items, so this project drives a headless Chromium browser with Playwright.

The source is [quotes.toscrape.com/scroll](https://quotes.toscrape.com/scroll), a public website made for scraping practice.

## Features

- **Waits for items, not for time.** After each scroll it waits until the item count grows and stops when no new item appears.
- **Uses less bandwidth.** It blocks images, fonts and media.
- **Reads fast.** It reads all items in one browser call.
- **Cleans the data.** It trims text, drops incomplete rows and removes duplicates.
- **Saves two formats.** JSON and CSV.

## Run it

```bash
python -m venv .venv
source .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -r requirements.txt
playwright install chromium

python scroll_scraper.py
python scroll_scraper.py --show-browser   # watch the browser work
```

The results go to `output/quotes.json` and `output/quotes.csv`.

## Tests

```bash
python -m pytest
```

The tests open a small local page with its own infinite scroll, so they need no internet connection. GitHub Actions runs them on every push. A manual run of the workflow also scrapes the live site and refreshes `sample_output/`.
