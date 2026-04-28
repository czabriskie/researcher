ENV = __import__("os").environ.get("ENV", "dev")

TOOLS: dict[str, dict] = {
    "web_search": {
        "queue_message_type": "web_search",
        "description": "Search public web for equipment loan leads using Serper.dev",
        "worker_lambda": f"researcher-worker-web-search-{ENV}",
    },
    "scrape_url": {
        "queue_message_type": "scrape_url",
        "description": "Scrape and extract structured data from a URL",
        "worker_lambda": f"researcher-worker-scraper-{ENV}",
    },
    "enrich_lead": {
        "queue_message_type": "enrich_lead",
        "description": "Normalize and enrich a raw lead candidate",
        "worker_lambda": f"researcher-worker-enrichment-{ENV}",
    },
    "score_lead": {
        "queue_message_type": "score_lead",
        "description": "Score a lead candidate for fit and risk signals",
        "worker_lambda": f"researcher-worker-scorer-{ENV}",
    },
}
