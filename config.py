# ============================================
# КОНФІГУРАЦІЯ БОТА — ЗАПОВНИ ЦІ ДАНІ
# ============================================

BOT_TOKEN = "8539384647:AAHE1uC0-JH9vhU8Bixg1sYqfrO_g9ZuMsc"

# Wayforpay
WFP_MERCHANT_ACCOUNT = "dasha_fit_lovable_app"
WFP_MERCHANT_SECRET  = "0a96c6ebefc5f044ac9acfd623356980340ec06c"
WFP_CURRENCY         = "UAH"
WFP_AMOUNT           = "1199"
WFP_PRODUCT_NAME     = "Місячна трансформація"
WFP_DOMAIN           = "https://dasha-fit.lovable.app"

# Закрита група (отримай chat_id після додавання бота як адміна)
PRIVATE_GROUP_LINK   = "https://t.me/+pz3gjAkorgc4OGZi"
PRIVATE_GROUP_ID     = -1003504632724

# Адмін Telegram user_id (твій особистий, щоб отримувати звіти)
ADMIN_IDS            = [613373027]

# Webhook (після деплою на Railway/Render)
WEBHOOK_HOST         = "https://web-production-7273a.up.railway.app"
WEBHOOK_PATH         = f"/webhook/{BOT_TOKEN}"
WEBAPP_PORT          = 8000

SUBSCRIPTION_DAYS    = 30
