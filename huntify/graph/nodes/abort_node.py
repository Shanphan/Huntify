def abort_node(state):
    return {
        "message": "Search aborted. You can start again anytime!",
        "structured_query": {},
        "final_query": "",
        "search_query": "",
        "global_params": {"sort": "price_asc"},
        "status": "aborted"
    }
