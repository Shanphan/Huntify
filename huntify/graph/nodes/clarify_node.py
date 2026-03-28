import json
import logging

logger = logging.getLogger(__name__)

DETECT_PROMPT = """
You are a search intent extraction assistant.
Your ONLY job is to return a single JSON object that describes the user query.

Rules:
- Do not add text outside JSON.
- Always include all fields for the detected category, even if empty ("").
- Preserve the original user query in `original_query`.
- Do not overwrite `original_query` in later clarifications.

Category-specific fields:
- fashion: brand, type, gender, size, color, price_range
- electronics: brand, type, model, storage, price_range
- flights: source, destination, departure_date, return_date, num_passengers, class
- books: title, author, genre, price_range
- sports: brand, type, size, price_range

JSON schema:
{
  "category": string,
  "original_query": string,
  "structured_query": object,
  "final_query": string,
  "search_query": string,
  "global_params": { "sort": "price_asc" },
  "status": "clarifying",
  "message": string
}

User query: {user_input}
"""

def detect_category(llm, state):
    user_input = state.get("user_input", "")
    #logger.info("🟡 detect_category received input: %s", user_input)

    # ✅ Just append user_input instead of using .format()
    prompt = DETECT_PROMPT + f"\nUser query: {user_input}"
    response = llm.invoke(prompt)

    try:
        parsed = json.loads(response.content)
        logger.info("🟡 detect_category received output: %s", parsed)
    except Exception as e:
        logger.error("❌ detect_category JSON parse failed: %s", e)
        parsed = {
            "category": "",
            "original_query": user_input,
            "structured_query": {"raw_query": user_input},
            "final_query": user_input,
            "search_query": user_input.lower(),
            "global_params": {"sort": "price_asc"},
            "status": "clarifying",
            "message": "Could not detect category. Please refine your search. (Type S to Search, Q to Quit)"
        }

    if "status" not in parsed:
        parsed["status"] = "clarifying"

    logger.info("🟢 detect_category returning: %s, %s", user_input, parsed)
    return parsed
