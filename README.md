# TarazBan 🧾  
*A Telegram-based personal accounting / expense-tracking bot for Persian (Iran) users*

**TarazBan** helps users log expenses or incomes by sending text or voice messages in Telegram. The bot parses entries (amount, currency, description, type), stores them per user in a PostgreSQL database, and allows users to view history and summaries for defined time periods.  

---

## Table of Contents  
- [Motivation & Purpose](#motivation--purpose)  
- [Key Features (MVP)](#key-features-mvp)  
- [Planned / Future Features](#planned--future-features)  
- [Architecture & Tech Stack](#architecture--tech-stack)  
- [Setup & Installation (Developer)](#setup--installation-developer)  
- [Environment Variables / Configuration](#environment-variables--configuration)  
- [Usage & Bot Commands (User)](#usage--bot-commands-user)  
- [Database Schema (simplified)](#database-schema-simplified)  
- [Project Structure (suggested)](#project-structure-suggested)  
- [How to Contribute / Extend](#how-to-contribute--extend)  
- [License & Disclaimer](#license--disclaimer)  

---

## Motivation & Purpose  
- Many existing expense-tracking bots exist, but few (if any) offer a **Persian-language interface**, **Iran Rial (تومان / ریال) support**, and **voice/text input** optimized for Persian.  
- Target audience: Iranian individuals who want a quick, easy way to track their daily expenses/incomes — without installing separate apps, just via Telegram.  
- TarazBan aims to be **lightweight, privacy-aware, easy-to-use** and leverages a familiar platform (Telegram).  

---

## Key Features (MVP)  
These features define the Minimum Viable Product:

- Persian-language interface (bot messages, replies, prompts)  
- Users identified by their Telegram ID — no separate registration  
- Add expense or income via simple **text commands** (e.g. “120 ۰۰۰ تومان ناهار”)  
- Predefined categories (food, transport, utilities, entertainment, etc.) + support for **custom categories**  
- Record data in PostgreSQL — each user’s transactions stored separately  
- Retrieve transaction **history** (e.g. last N entries, or by date range)  
- View **summary reports** over a period (e.g. this month, last week): total spent, total income, balance  
- Basic error handling and input validation (e.g. incorrect format, missing amount)  

---

## Planned / Future Features (Post-MVP)  
Once core functionality is stable, consider adding:

- Natural language parsing: allow free-form Persian sentences (“امروز ۵۰ هزار تومان قهوه خریدم”) and extract fields automatically  
- Voice message support: accept voice notes, convert to text (speech-to-text), then parse transaction  
- Receipt/image upload (photo of receipt) + OCR to extract amount/date/vendor — convert into structured record  
- Budget / spending limits per category + alerts (e.g. warn when user spends > 80% of monthly budget)  
- Recurring transactions (monthly rent, salary, subscriptions, etc.)  
- Export / backup: CSV, Excel, JSON — for user to download or backup their data  
- Analytics & insights: charts (expense by category, trends), comparison (this month vs previous), savings rate, biggest spending categories  
- Multi-currency support (in case user logs in foreign currencies) + exchange rate conversion (optional)  
- Data privacy & security: encryption of sensitive fields, secure storage, data deletion by user request  

---

## Architecture & Tech Stack  

**Language & frameworks**  
- Python 3.8+ (preferably 3.10+)  
- Telegram Bot API — e.g. using `python-telegram-bot` or `aiogram` (both widely used) :contentReference[oaicite:1]{index=1}  
- PostgreSQL as database (user + transaction storage)  
- Optional: ORM such as `SQLAlchemy` (recommended for maintainability)  

**Bot deployment model**  
- Polling (for early/dev versions) — easier to set up  
- Later: webhook model (if you host on a server) for more stability & scalability :contentReference[oaicite:2]{index=2}  

**Environment & configuration**  
- Use environment variables (e.g. `.env` file) for sensitive configs: bot token, database credentials, optional API keys  

---

## Setup & Installation (Developer)  

```powershell
# 1) (Optional) create and activate virtual environment
python -m venv .venv
.\.venv\Scripts\Activate.ps1

# 2) Install dependencies
pip install -r requirements.txt

# 3) Database
# For Dev/Test, SQLite works out of the box (no extra steps)
# For PostgreSQL (optional):
# docker compose up -d

# 4) Create .env from example and set TELEGRAM_BOT_TOKEN
Copy-Item .env.example .env
# Then edit .env to set TELEGRAM_BOT_TOKEN and optionally DATABASE_URL/AI settings

# 5) Start bot (polling mode)
python .\bot.py

Logs are written to `logs/tarazban.log` with rotation.
