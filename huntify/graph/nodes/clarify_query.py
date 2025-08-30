import json
import logging
import re
from huntify.utils.normalizer import normalize_search_query

logger = logging.getLogger(__name__)

CLARIFY_PROMPT = """
You are a shopping assistant.
Update the structured_query with new user input.

Rules:
1. Always preserve the category and the original_query.
2. Do not modify already filled fields in structured_query.
3. Only fill fields that are currently empty ("").
4. If some fields are still empty, update `message` to ask ONLY for those missing fields.
5. If all required fields are filled, message should say:
   "All details provided. Type S to Search or Q to Quit."
6. Do NOT return status. The system will set it.
7. Always include:
   - original_query (unchanged from detect_category)
   - final_query (combine original_query with all filled fields)
   - search_query (normalized, lowercase, no commas)
   - global_params: { "sort": "price_asc" }

Example:
User input: "male, size 9"
Previous structured_query:
{
  "brand": "Nike",
  "type": "shoes",
  "gender": "",
  "size": "",
  "color": "",
  "price_range": ""
}

Output JSON:
{
  "original_query": "Nike shoes",
  "structured_query": {
    "brand": "Nike",
    "type": "shoes",
    "gender": "male",
    "size": "9",
    "color": "",
    "price_range": ""
  },
  "final_query": "Nike shoes, male, size 9",
  "search_query": "nike shoes male size 9",
  "global_params": {"sort": "price_asc"},
  "message": "Please provide color and price range. (Type S to Search, Q to Quit)"
}
"""

def clarify_with_llm(llm, user_input: str, state: dict):
    logger.info("🟡 clarify_with_llm received input: %s, state: %s", user_input, state)

    cmd = user_input.strip().lower()

    # --- Quit ---
    if cmd in {"q", "quit"}:
        return {
            "message": "Search aborted.",
            "original_query": state.get("original_query", ""),
            "structured_query": state.get("structured_query", {}),
            "final_query": "",
            "search_query": "",
            "global_params": {"sort": "price_asc"},
            "status": "aborted",
            "_reset": True
        }

    # --- Search ---
    if cmd in {"s", "search"}:
        structured_query = state.get("structured_query", {})
        final_query = state.get("final_query") or state.get("original_query") or user_input
        search_query = normalize_search_query(final_query)

        return {
            "message": f"Searching {final_query}...",
            "original_query": state.get("original_query", user_input),
            "structured_query": structured_query,
            "final_query": final_query,
            "search_query": search_query,
            "global_params": {"sort": "price_asc"},
            "status": "READY_TO_SEARCH"
        }

    # --- Invalid category case ---
    if not state.get("category"):
        return {
            "message": "❌ Couldn’t understand your query. Please try another search.",
            "_reset": True,
            "status": "error"
        }

    # --- Normal clarification ---
    prompt = CLARIFY_PROMPT + f"""
Current structured_query:
{json.dumps(state.get("structured_query", {}), indent=2)}

Original query: {state.get("original_query", "")}
User input: {user_input}
"""
    response = llm.invoke(prompt)

    # Try to extract JSON safely
    raw = response.content.strip()
    json_str = raw

    # If model wraps with text, extract JSON block only
    match = re.search(r"\{.*\}", raw, flags=re.DOTALL)
    if match:
        json_str = match.group(0)

    try:
        parsed = json.loads(json_str)
    except Exception as e:
        logger.error("❌ clarify_with_llm JSON parse failed: %s | Raw: %s", e, raw[:200])
        parsed = {
            "message": "Sorry, could not process that. Please re-enter.",
            "original_query": state.get("original_query", user_input),
            "structured_query": state.get("structured_query", {}),
            "final_query": state.get("final_query", state.get("original_query", user_input)),
            "search_query": state.get("search_query", normalize_search_query(user_input)),
            "global_params": {"sort": "price_asc"}
        }

    # --- Ensure required fields ---
    if not parsed.get("original_query"):
        parsed["original_query"] = state.get("original_query", user_input)

    if not parsed.get("final_query"):
        parsed["final_query"] = state.get("final_query", state.get("original_query", user_input))

    if not parsed.get("search_query"):
        parsed["search_query"] = normalize_search_query(parsed["final_query"])

    # --- Status controlled by system ---
    parsed["status"] = "clarifying"

    # --- Append search context ---
    if parsed.get("message"):
        parsed["message"] = f"{parsed['message']}\n\n🔍 Current search: {parsed['final_query']}"

    logger.info("🟢 clarify_with_llm returning: %s", parsed)
    return parsed
