# Personal Trading Journal and AI Trade Coach

> **Project status: Work in progress.** The local database schema, command-line workflow, educational notebooks, and browser prototype are implemented. Import reliability, automated tests, packaging, and the optional AI integration still need development.

> **Privacy note:** Real brokerage exports, captured account JSON, and the local SQLite database are intentionally excluded. Never commit brokerage credentials or private account history.

A local SQLite trading journal for recording trades, watchlist ideas, price snapshots, and AI-style trade reviews.

This project is designed for a small-account trader who wants to learn disciplined execution instead of guessing. It keeps the factual trading history in a local database and adds an AI review layer on top.

## Why This Exists

Trading chats disappear. Broker screens show orders, but they do not explain the reasoning behind the trade. This app keeps:

- what you bought or sold
- why you entered
- your stop-watch and target-watch levels
- price snapshots over time
- trade notes and lessons
- AI-generated review prompts and responses

## Project Structure

```text
trading_journal/
  prototype/
    index.html
    styles.css
    app.js
  Trading_Journal_AI_Coach_Beginner_Guide.ipynb
  ai_review.py
  database.py
  journal.py
  schema.sql
  data/       # created locally and ignored by Git
  exports/    # created locally and ignored by Git
```

## Prototype Dashboard

Open this file in a browser:

```text
prototype/index.html
```

The prototype is intentionally self-contained. It uses sample data from the QUBT trade and teaches the calculations in `prototype/app.js` with inline comments.

The prototype does not place, cancel, or modify trades. It is a learning and display layer only.

## Beginner Notebook

The notebook guide is:

```text
Trading_Journal_AI_Coach_Beginner_Guide.ipynb
```

It explains the database, trade table, P/L calculation, stop-watch logic, price snapshots, and AI-review prompt structure.

The Robinhood import notebook is:

```text
Robinhood_Main_Account_Import_Guide.ipynb
```

It explains the main-account import pipeline, raw broker orders, executions, import runs, and the CSV summary export.

## Main Account Import

The normalized import code is:

```text
import_robinhood_history.py
```

Place your own broker export in a local ignored `data/imports/` directory. Generated summaries belong in the ignored `exports/` directory.

## Current AI Integration

The first AI layer is offline and deterministic. It creates a structured trade review from your saved trade data without sending anything to a cloud service.

Later, the same prompt can be sent to an AI model. The database already has an `ai_reviews` table to store:

- the prompt
- the response
- the review type
- the model name
- the related trade

This is the correct architecture: facts stay in SQLite, AI interpretation is stored separately.

## Quick Start

From this folder:

```powershell
python journal.py init
python journal.py seed-qubt
python journal.py summary
python journal.py review 1 --current-price 11.16
```

If your Python launcher works, the shorter form is:

```powershell
py journal.py summary
```

## Seeded Trade

The starter data records the QUBT trade:

- Ticker: `QUBT`
- Side: buy
- Quantity: 1 share
- Entry price: `$11.10`
- Status: filled
- Stop-watch level: `$10.90`
- Target-watch level: `$12.00`
- Strategy: swing trade / volatility setup

## Handshake AI Showcase Framing

Project title:

```text
Personal Trading Journal and AI Trade Coach
```

Project description:

```text
A local SQLite app that helps beginner traders track trades, watchlist ideas, price snapshots, risk levels, and AI-generated trade reviews. It solves the problem of losing trade reasoning inside chats or broker screens by turning each trade into structured data and a reviewable learning record.
```

AI tools/models used:

```text
Codex for development, AI-style review prompts, and future model-ready trade review architecture.
```

Impact:

```text
The project helps a beginner trader practice disciplined entries, stop-watch levels, target-watch levels, and post-trade review instead of chasing volatile tickers without a plan.
```
