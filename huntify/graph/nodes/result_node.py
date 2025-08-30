# huntify/graph/nodes/result_node.py
async def result_node(state: dict) -> dict:
    products = state.get("products", [])
    structured = state.get("structured_query", {})
    sort_by = structured.get("sort_by", "")

    if not products:
        return {"message": "❌ No deals found on Flipkart."}

    # Friendly label for sorting
    sort_label = ""
    if sort_by == "price":
        sort_label = "(sorted by price: low → high)"
    elif sort_by == "price_desc":
        sort_label = "(sorted by price: high → low)"
    elif sort_by == "discount":
        sort_label = "(sorted by best discount)"

    # Format deals
    msg = "\n\n".join([
        f"{p['title']}\n₹{p['price']} (was ₹{p.get('original_price', p['price'])}, {p.get('discount', '')})\n"
        f"[View on Flipkart]({p['url']})"
        for p in products
    ])

    return {
        "message": f"🔥 Top Flipkart Deals {sort_label}:\n\n{msg}",
        "parse_mode": "Markdown"
    }
