"""Scrape a page that loads more items while you scroll, using Playwright."""
import argparse
import csv
import json
import logging
from pathlib import Path

from playwright.sync_api import TimeoutError as PlaywrightTimeout
from playwright.sync_api import sync_playwright

URL = "https://quotes.toscrape.com/scroll"
FIELDS = ["text", "author", "tags"]
log = logging.getLogger(__name__)

# Read all cards in one browser call. This is faster than one call per element.
READ_CARDS = """
cards => cards.map(card => ({
    text: card.querySelector('.text')?.textContent ?? '',
    author: card.querySelector('.author')?.textContent ?? '',
    tags: [...card.querySelectorAll('.tag')].map(tag => tag.textContent.trim()),
}))
"""


def scroll_to_end(page, selector, max_scrolls=100, wait_ms=4000):
    """Scroll until no new item appears within wait_ms. Return the item count."""
    page.wait_for_selector(selector)
    count = page.locator(selector).count()
    for _ in range(max_scrolls):
        page.evaluate("window.scrollTo(0, document.body.scrollHeight)")
        try:
            page.wait_for_function(
                "([selector, count]) => document.querySelectorAll(selector).length > count",
                arg=[selector, count],
                timeout=wait_ms,
            )
        except PlaywrightTimeout:
            return count
        count = page.locator(selector).count()
        log.info("%d items loaded", count)
    log.warning("Stopped after %d scrolls, there may be more items", max_scrolls)
    return count


def clean(rows):
    """Trim text, drop incomplete rows and remove duplicates."""
    seen, result = set(), []
    for row in rows:
        text = row["text"].strip().strip("“”").strip()
        author = " ".join(row["author"].split())
        if not text or not author or (text, author) in seen:
            continue
        seen.add((text, author))
        result.append({"text": text, "author": author, "tags": row["tags"]})
    return result


def scrape(url=URL, headless=True, max_scrolls=100, wait_ms=4000, **launch_options):
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=headless, **launch_options)
        try:
            page = browser.new_page()
            # Images and fonts are not needed, so skip them to save bandwidth.
            page.route(
                "**/*",
                lambda route: route.abort()
                if route.request.resource_type in {"image", "font", "media"}
                else route.continue_(),
            )
            page.goto(url, wait_until="domcontentloaded")
            scroll_to_end(page, ".quote", max_scrolls, wait_ms)
            return clean(page.locator(".quote").evaluate_all(READ_CARDS))
        finally:
            browser.close()


def save(rows, folder):
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "quotes.json").write_text(
        json.dumps(rows, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    with open(folder / "quotes.csv", "w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, FIELDS)
        writer.writeheader()
        writer.writerows({**row, "tags": "|".join(row["tags"])} for row in rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", default="output", help="output folder")
    parser.add_argument("--max-scrolls", type=int, default=100)
    parser.add_argument("--show-browser", action="store_true", help="watch it run")
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")

    rows = scrape(headless=not args.show_browser, max_scrolls=args.max_scrolls)
    if not rows:
        raise SystemExit("No quotes found: the page layout may have changed")
    save(rows, args.output)
    print(f"Saved {len(rows)} quotes to {args.output}/")


if __name__ == "__main__":
    main()
