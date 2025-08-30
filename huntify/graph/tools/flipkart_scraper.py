# huntify/graph/tools/flipkart_scraper.py

import logging
from bs4 import BeautifulSoup
from typing import List, Dict
import re
from playwright.async_api import async_playwright

logger = logging.getLogger(__name__)
BASE_URL = "https://www.flipkart.com"


def clean_price(text: str) -> str:
    return text.replace("₹", "").replace(",", "").strip()


def extract_prices(text: str) -> List[str]:
    return re.findall(r"₹\s?[\d,]+", text)


def extract_discount(text: str) -> str:
    match = re.search(r"\d{1,3}%\s*off", text, flags=re.IGNORECASE)
    return match.group() if match else ""


def parse_flipkart_html(html: str) -> List[Dict]:
    soup = BeautifulSoup(html, "html.parser")
    anchors = soup.find_all("a", href=True)
    products = []
    seen_links = set()

    for a in anchors:
        href = a["href"]
        if not ("/p/" in href or "pid=" in href):
            continue

        full_link = BASE_URL + href
        text = a.get_text(separator=" ", strip=True)
        prices = extract_prices(text)
        discount = extract_discount(text)

        # ✅ Extract name from slug
        slug = href.split("/")[1] if len(href.split("/")) > 1 else "unknown-product"
        name = slug.replace("-", " ").title()

        # ✅ Extract image
        img = a.find("img")
        image_url = img["src"] if img and img.has_attr("src") else ""

        if not prices:
            continue

        product = {
            "title": name,
            "price": int(clean_price(prices[0])),
            "original_price": int(clean_price(prices[1])) if len(prices) > 1 else int(clean_price(prices[0])),
            "discount": discount,
            "url": full_link,
            "image": image_url,
        }

        if full_link not in seen_links:
            products.append(product)
            seen_links.add(full_link)

    logger.info(f"[flipkart_scraper.py] Extracted {len(products)} products.")
    return products


async def scrape_flipkart_products(structured: dict, query=None) -> List[Dict]:
    """
    Scrapes Flipkart with either:
    - query: str (final search string)
    - query: dict (with keys like 'search_query', 'price_max', 'sort_by')
    """

    search_term = ""

    # If query is a string → use directly
    if isinstance(query, str):
        search_term = query

    # If query is a dict → extract
    elif isinstance(query, dict):
        search_term = query.get("search_query", "")
        if not search_term:
            search_term = " ".join(v for v in structured.values() if v)

    # Final fallback
    if not search_term:
        search_term = "shoes"

    # ✅ Base Flipkart search URL
    #url = f"{BASE_URL}/search?q={search_term.replace(' ', '+')}"
    url = f"{BASE_URL}/search?q={search_term.replace(' ', '+')}&sort=price_asc"

        

    # ✅ Handle sorting if query is dict
    if isinstance(query, dict):
        sort_by = query.get("sort_by", "").lower()
        if sort_by == "price":
            url += "&sort=price_asc"
        elif sort_by == "price_desc":
            url += "&sort=price_desc"
        elif sort_by == "discount":
            url += "&sort=discount_desc"

    logger.info(f"[flipkart_scraper] Final Flipkart URL: {url}")

    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        page = await browser.new_page()
        await page.goto(url, timeout=60000)
        content = await page.content()
        await browser.close()

    products = parse_flipkart_html(content)

    # ✅ Apply price filter if query is dict
    if isinstance(query, dict) and query.get("price_max"):
        products = [p for p in products if p["price"] <= query["price_max"]]

    return products[:5]


