PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS trades (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    broker_order_id TEXT UNIQUE,
    ticker TEXT NOT NULL,
    side TEXT NOT NULL CHECK (side IN ('buy', 'sell')),
    quantity REAL NOT NULL CHECK (quantity > 0),
    price REAL NOT NULL CHECK (price > 0),
    fees REAL NOT NULL DEFAULT 0,
    status TEXT NOT NULL,
    strategy TEXT,
    thesis TEXT,
    stop_level REAL,
    target_level REAL,
    opened_at TEXT NOT NULL,
    closed_at TEXT,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS watchlist (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    ticker TEXT NOT NULL UNIQUE,
    theme TEXT,
    reason TEXT,
    support_level REAL,
    resistance_level REAL,
    alert_down REAL,
    alert_up REAL,
    active INTEGER NOT NULL DEFAULT 1,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS price_snapshots (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    ticker TEXT NOT NULL,
    price REAL NOT NULL CHECK (price > 0),
    bid REAL,
    ask REAL,
    source TEXT NOT NULL,
    captured_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS trade_notes (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    trade_id INTEGER NOT NULL,
    note_type TEXT NOT NULL,
    note TEXT NOT NULL,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (trade_id) REFERENCES trades (id)
);

CREATE TABLE IF NOT EXISTS ai_reviews (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    trade_id INTEGER,
    ticker TEXT NOT NULL,
    review_type TEXT NOT NULL,
    prompt TEXT NOT NULL,
    response TEXT NOT NULL,
    model TEXT NOT NULL,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (trade_id) REFERENCES trades (id)
);

CREATE TABLE IF NOT EXISTS broker_import_runs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    broker TEXT NOT NULL,
    account_number TEXT NOT NULL,
    account_label TEXT,
    import_scope TEXT NOT NULL,
    source_file TEXT,
    started_at TEXT NOT NULL,
    completed_at TEXT,
    order_count INTEGER NOT NULL DEFAULT 0,
    execution_count INTEGER NOT NULL DEFAULT 0,
    notes TEXT
);

CREATE TABLE IF NOT EXISTS broker_orders (
    id TEXT PRIMARY KEY,
    import_run_id INTEGER NOT NULL,
    account_number TEXT NOT NULL,
    instrument_id TEXT,
    symbol TEXT,
    side TEXT,
    order_type TEXT,
    state TEXT,
    quantity REAL,
    cumulative_quantity REAL,
    limit_price REAL,
    stop_price REAL,
    average_price REAL,
    fees REAL,
    dollar_amount REAL,
    dollar_currency TEXT,
    time_in_force TEXT,
    market_hours TEXT,
    trigger_type TEXT,
    placed_agent TEXT,
    created_at TEXT,
    last_transaction_at TEXT,
    raw_json TEXT NOT NULL,
    FOREIGN KEY (import_run_id) REFERENCES broker_import_runs (id)
);

CREATE TABLE IF NOT EXISTS broker_order_executions (
    id TEXT PRIMARY KEY,
    order_id TEXT NOT NULL,
    import_run_id INTEGER NOT NULL,
    price REAL,
    quantity REAL,
    fees REAL,
    executed_at TEXT,
    raw_json TEXT NOT NULL,
    FOREIGN KEY (order_id) REFERENCES broker_orders (id),
    FOREIGN KEY (import_run_id) REFERENCES broker_import_runs (id)
);

CREATE VIEW IF NOT EXISTS broker_order_summary AS
SELECT
    symbol,
    COUNT(*) AS order_count,
    SUM(CASE WHEN state = 'filled' THEN 1 ELSE 0 END) AS filled_orders,
    SUM(CASE WHEN state LIKE 'cancel%' THEN 1 ELSE 0 END) AS cancelled_orders,
    SUM(CASE WHEN side = 'buy' AND state = 'filled' THEN cumulative_quantity ELSE 0 END) AS filled_buy_quantity,
    SUM(CASE WHEN side = 'sell' AND state = 'filled' THEN cumulative_quantity ELSE 0 END) AS filled_sell_quantity,
    MIN(created_at) AS first_order_at,
    MAX(created_at) AS latest_order_at
FROM broker_orders
GROUP BY symbol;
