import asyncio
import logging
from huntify.graph.tools.flipkart_scraper import scrape_flipkart_products
# from huntify.graph.tools.amazon_scraper import scrape_amazon_products  # 🔜 future

logger = logging.getLogger(__name__)

def search_node(state: dict) -> dict:
    """
    Executes product search across Flipkart (and later Amazon).
    Expects structured_query from ClarifyNode.
    Returns dict with products + formatted message.
    """
    structured = state.get("structured_query", {})
    query = state.get("search_query") or structured.get("raw_query", "")

    logger.info("[search_node] User query: %s", query)
    logger.info("[search_node] Structured query: %s", structured)

    async def run_scrapers():
        try:
            flipkart_results = await scrape_flipkart_products(structured, query=state.get("search_query"))
        except Exception as e:
            logger.error("[search_node] Flipkart scraper failed: %s", e)
            flipkart_results = []
        return flipkart_results

    merged_results = asyncio.run(run_scrapers())
    logger.info("[search_node] Found %s products total", len(merged_results))

    # Format Telegram message with Markdown links
    if not merged_results:
        message = f"❌ No results found for: {query}"
    else:
        top_results = merged_results[:5]
        lines = [
            f"• [{r.get('title')}]({r.get('url')}) — ₹{r.get('price')}"
            for r in top_results
        ]
        message = f"🔍 Results for: {query}\n\n" + "\n".join(lines)

    return {
        "message": message,
        "products": merged_results,
        "structured_query": structured,
        "final_query": state.get("final_query", ""),
        "search_query": query,
        "global_params": state.get("global_params", {}),
        "status": "done",
        "parse_mode": "Markdown"  # 👈 Tell Telegram to render links
    }
