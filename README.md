# Huntify - AI-Powered Deal Hunter

Huntify is an intelligent product deal-finding Telegram bot built with **LangGraph** and **LangChain**. It understands natural language product queries, intelligently clarifies incomplete requests through conversation, and scrapes real-time deals from Flipkart.

## What It Does

- **Understands intent** - Detects product category (fashion, electronics, sports, books, flights), extracts brand, price range, size, model, etc.
- **Conversational clarification** - Asks follow-up questions when your query is vague, progressively building a structured search
- **Real-time scraping** - Fetches live product listings from Flipkart with prices, discounts, and direct links
- **Telegram interface** - Chat with the bot like a human shopping assistant

## Architecture

Huntify uses a **LangGraph state machine** to orchestrate the conversation flow:

```
START
  |
  v
[detect_category] -- LLM parses user query, extracts category & attributes
  |
  v
[clarify_query] -- Asks for missing fields or handles S/Q commands
  |
  v
(Router)
  |-- status = READY_TO_SEARCH --> [search_node] --> END
  |-- status = aborted ----------> [abort_node]  --> END
  |-- status = clarifying -------> END (wait for next message)
```

### Supported Categories & Attributes

| Category    | Extracted Attributes                          |
|-------------|-----------------------------------------------|
| Fashion     | brand, type, size, color, price_range         |
| Electronics | brand, type, model, storage, price_range      |
| Sports      | brand, type, size, price_range                |
| Books       | title, author, genre, price_range             |
| Flights     | origin, destination, date, class, price_range |

## Tech Stack

- **LangGraph** - State machine orchestration
- **LangChain + OpenAI (GPT-4o-mini)** - Intent detection & query understanding
- **Playwright + BeautifulSoup** - Flipkart web scraping
- **python-telegram-bot** - Telegram bot interface
- **Pydantic** - Settings & validation

## Setup

### 1. Install dependencies

```bash
pip install -r requirements.txt
playwright install
```

### 2. Configure environment variables

Create a `.env` file in the project root:

```env
OPENAI_API_KEY=sk-proj-your-key-here
TELEGRAM_BOT_TOKEN=your-telegram-bot-token
```

Get your Telegram bot token from [BotFather](https://t.me/BotFather).

### 3. Run the bot

```bash
huntify
```

Or directly:

```bash
python huntify/main.py
```

## Usage

1. Open your Telegram bot and send `/start`
2. Type a product query in natural language
3. The bot will ask clarifying questions if needed
4. Type **S** to search or **Q** to quit at any time
5. Get top 5 deals with prices and direct Flipkart links

### Commands

| Command  | Action                        |
|----------|-------------------------------|
| `/start` | Initialize the bot            |
| `/new`   | Reset and start a new search  |
| `S`      | Trigger search with current query |
| `Q`      | Abort the current search      |

## Examples

### Example 1: Sports - Cricket Bat

**User:** `Cricket bat`

**Bot detects category and extracts attributes:**
```json
{
  "category": "sports",
  "original_query": "Cricket bat",
  "structured_query": {
    "brand": "",
    "type": "Cricket bat",
    "size": "",
    "price_range": ""
  },
  "status": "clarifying"
}
```

**Bot responds:** "Please provide: brand and price range. (Type S to Search, Q to Quit)"

---

### Example 2: Electronics - iPhone

**User:** `iPhone`

**Bot detects category and extracts attributes:**
```json
{
  "category": "electronics",
  "original_query": "iphone",
  "structured_query": {
    "brand": "Apple",
    "type": "",
    "model": "iPhone",
    "storage": "",
    "price_range": ""
  },
  "status": "clarifying"
}
```

**Bot responds:** "Please provide: type, storage, and price range. (Type S to Search, Q to Quit)"

---

### Example 3: Multi-turn Conversation - Sony OLED TV

**Turn 1 - User:** `sony oled tv`

```json
{
  "category": "electronics",
  "original_query": "sony oled tv",
  "structured_query": {
    "brand": "Sony",
    "type": "TV",
    "model": "",
    "storage": "",
    "price_range": ""
  },
  "status": "clarifying"
}
```

**Turn 2 - User:** `give me under 5000`

The bot merges this into the existing query:
```json
{
  "structured_query": {
    "brand": "Sony",
    "type": "TV",
    "model": "oled",
    "storage": "",
    "price_range": "under 5000"
  },
  "final_query": "sony oled tv, under 5000",
  "search_query": "sony oled tv under 5000",
  "status": "clarifying"
}
```

**Turn 3 - User:** `S`

The bot searches Flipkart and returns top 5 deals:

```
Top Deals:

1. Sony Bravia OLED 55" - Rs.4,499
   https://www.flipkart.com/sony-bravia-oled...

2. Sony OLED Smart TV - Rs.4,899
   https://www.flipkart.com/sony-oled-smart...

...
```

Search metadata:
```json
{
  "final_query": "sony oled tv under 5000",
  "search_query": "sony oled tv under 5000",
  "url": "https://www.flipkart.com/search?q=sony+oled+tv+under+5000&sort=price_asc",
  "products_found": 29,
  "products_returned": 5
}
```

## Project Structure

```
huntify/
├── main.py                      # Entry point - starts Telegram bot
├── config/
│   ├── settings.py              # Environment config (API keys)
│   └── logging.py               # Logging setup
├── graph/
│   ├── flow.py                  # LangGraph state machine definition
│   ├── nodes/
│   │   ├── clarify_node.py      # Category detection (LLM)
│   │   ├── clarify_query.py     # Query refinement & S/Q handling
│   │   ├── search_node.py       # Flipkart search execution
│   │   └── abort_node.py        # Search cancellation
│   └── tools/
│       ├── telegram.py          # Telegram bot handlers
│       └── flipkart_scraper.py  # Playwright-based Flipkart scraper
└── utils/
    └── normalizer.py            # Search query normalization
```

## License

MIT
