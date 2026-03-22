import requests
from bs4 import BeautifulSoup
import json
import os
import time
from scrapers.config import BANKS
from playwright.sync_api import sync_playwright

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
}

def scrape_page_js(url: str) -> str:
    """For JavaScript-heavy pages."""
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            page = browser.new_page()
            page.goto(url, timeout=15000)
            page.wait_for_timeout(3000)  # wait for JS to render
            content = page.inner_text("body")
            browser.close()
            return content
    except Exception as e:
        print(f"  [ERROR] Playwright failed for {url}: {e}")
        return ""

def scrape_page(url: str) -> str:
    """Fetch and extract clean text from a URL."""
    try:
        response = requests.get(url, headers=HEADERS, timeout=10)
        response.encoding = "utf-8"
        soup = BeautifulSoup(response.text, "lxml")

        # Remove noise
        for tag in soup(["script", "style", "nav", "footer", "header"]):
            tag.decompose()

        text = soup.get_text(separator="\n")
        # Clean up blank lines
        lines = [line.strip() for line in text.splitlines() if line.strip()]
        return "\n".join(lines)

    except Exception as e:
        print(f"  [ERROR] Failed to scrape {url}: {e}")
        return ""

def scrape_all_banks(output_dir: str = "knowledge_base"):
    """Scrape all banks and save results as JSON."""
    os.makedirs(output_dir, exist_ok=True)

    for bank_id, bank_info in BANKS.items():
        print(f"\nScraping {bank_info['name']}...")
        bank_data = {
            "bank": bank_info["name"],
            "topics": {}
        }

        for topic, url in bank_info["urls"].items():
            print(f"  [{topic}] {url}")
            use_js = bank_id in ["ameriabank", "evoca"]
            text = scrape_page_js(url) if use_js else scrape_page(url)
            bank_data["topics"][topic] = {
                "url": url,
                "content": text
            }
            time.sleep(1)  # polite delay between requests

        output_path = os.path.join(output_dir, f"{bank_id}.json")
        with open(output_path, "w", encoding="utf-8") as f:
            json.dump(bank_data, f, ensure_ascii=False, indent=2)

        print(f"  Saved to {output_path}")

    print("\nDone scraping all banks.")