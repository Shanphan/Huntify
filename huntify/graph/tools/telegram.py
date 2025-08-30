import logging
from telegram import Update
from telegram.ext import Application, CommandHandler, MessageHandler, filters, ContextTypes
from huntify.config.settings import settings
from huntify.graph.flow import build_flow
from langchain_openai import ChatOpenAI

logger = logging.getLogger(__name__)

# Initialize LLM
llm = ChatOpenAI(model="gpt-4o-mini")

# Build LangGraph flow once
app_flow = build_flow(llm)

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.chat_data["huntify_state"] = {}
    await update.message.reply_text(
        "👋 Hi! I’m Huntify. Send me a query (e.g., 'Nike shoes under 5000')."
    )

async def new(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.chat_data["huntify_state"] = {}
    await update.message.reply_text("🆕 Started a new search. Please enter your query.")

async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_input = update.message.text.strip()
    logger.info("💬 Telegram received: %s", user_input)

    # 🔹 Reset commands
    if user_input.lower() in {"/start", "/new", "q"}:
        context.chat_data["huntify_state"] = {}
        await update.message.reply_text("🆕 Search reset. Enter your query.")
        return

    # 1. Load previous state
    prev_state = context.chat_data.get("huntify_state", {}) or {}

    # 2. Merge state + new input
    seed = {**prev_state, "user_input": user_input}

    # 3. Run LangGraph
    state = await app_flow.ainvoke(seed)

    # 4. Save updated state
    if state.get("_reset"):
        context.chat_data["huntify_state"] = {}
    else:
        context.chat_data["huntify_state"] = state

    # 5. Prepare message
    msg = state.get("message") or "❌ No response"
    products = state.get("products", [])

    # Format product results if available
    if products:
        lines = []
        for p in products[:5]:  # show top 5
            title = p.get("title", "Unknown Item")
            url = p.get("url", "")
            price = p.get("price", "N/A")
            lines.append(f"- [{title}]({url}) — *₹{price}*")
        msg = "🛒 **Top Deals**\n\n" + "\n".join(lines)

    # 6. Send reply (safe Markdown)
    parse_mode = state.get("parse_mode") or "Markdown"
    await update.message.reply_text(
        msg,
        parse_mode=parse_mode,
        disable_web_page_preview=True
    )



def run_bot():
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s | %(levelname)s | %(name)s | %(message)s"
    )

    # Silence noisy libraries
    logging.getLogger("httpx").setLevel(logging.WARNING)
    logging.getLogger("telegram").setLevel(logging.WARNING)
    logging.getLogger("telegram.ext").setLevel(logging.WARNING)

    app = Application.builder().token(settings.TELEGRAM_BOT_TOKEN).build()

    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("new", new))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message))

    logger.info("🤖 Huntify Telegram bot running...")
    app.run_polling()
