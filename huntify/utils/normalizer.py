def normalize_search_query(query: str) -> str:
    """
    Normalize human-friendly query into scraper-friendly string.
    """
    if not query:
        return ""
    q = query.lower()
    q = q.replace(",", " ").replace("₹", "rs")
    q = " ".join(q.split())  # remove extra spaces
    return q.strip()
