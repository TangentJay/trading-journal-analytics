// This prototype is intentionally self-contained.
// Beginner translation:
// - "Self-contained" means the page does not need a server, package manager,
//   database connection, or API key just to open and learn from it.
// - Later, this sample object can be replaced by data exported from SQLite.
const trade = {
  ticker: "QUBT",
  side: "buy",
  quantity: 1,
  entryPrice: 11.10,
  currentPrice: 11.16,
  bid: 11.15,
  ask: 11.17,
  stopWatch: 10.90,
  targetWatch: 12.00,
  strategy: "Swing trade / volatility setup",
  thesis: "One-month volatility setup with support watched near 11.00-11.20.",
};

const watchlist = [
  {
    ticker: "QUBT",
    theme: "Quantum computing",
    price: 11.16,
    bias: "Active trade",
    support: 11.00,
    resistance: 12.00,
    risk: "Volatile; watch 10.90 as invalidation.",
  },
  {
    ticker: "SOFI",
    theme: "Fintech / AI-enabled finance",
    price: 16.75,
    bias: "Bounce watch",
    support: 16.50,
    resistance: 17.50,
    risk: "Cleaner liquidity, but weak until it reclaims resistance.",
  },
  {
    ticker: "SOUN",
    theme: "Voice AI",
    price: 8.17,
    bias: "Reclaim watch",
    support: 8.00,
    resistance: 8.65,
    risk: "Needs buyer confirmation above short-term resistance.",
  },
  {
    ticker: "LASE",
    theme: "Laser / defense tech",
    price: 3.16,
    bias: "Momentum scalp",
    support: 3.00,
    resistance: 3.50,
    risk: "Extreme mover; easy to chase late.",
  },
];

const journalNotes = [
  "A trade plan should be written before the entry, not after the price starts moving.",
  "The stop-watch level is not an automatic sell order here. It is the level that tells you the original idea may be failing.",
  "The target-watch level is where you start evaluating profit-taking instead of hoping for unlimited upside.",
  "A small account should focus on process quality: clean entry, defined risk, and review notes.",
];

function formatMoney(value) {
  // Intl.NumberFormat is the professional browser API for currency formatting.
  // It prevents sloppy output like 11.1 when you mean $11.10.
  return new Intl.NumberFormat("en-US", {
    style: "currency",
    currency: "USD",
    minimumFractionDigits: 2,
  }).format(value);
}

function formatPercent(value) {
  // Percent values are easier to compare than raw dollars when tickers have
  // different prices. A 10 cent move matters more on a $3 stock than a $300 stock.
  return `${value >= 0 ? "+" : ""}${value.toFixed(2)}%`;
}

function calculateTradeStats(currentTrade) {
  // Profit/loss is usually abbreviated as P/L.
  // For a long trade: current value - entry cost.
  const entryCost = currentTrade.quantity * currentTrade.entryPrice;
  const currentValue = currentTrade.quantity * currentTrade.currentPrice;
  const profitLoss = currentValue - entryCost;
  const profitLossPercent = (profitLoss / entryCost) * 100;

  // Distance to stop/target helps you understand risk versus reward.
  const dollarsToStop = currentTrade.currentPrice - currentTrade.stopWatch;
  const dollarsToTarget = currentTrade.targetWatch - currentTrade.currentPrice;

  return {
    entryCost,
    currentValue,
    profitLoss,
    profitLossPercent,
    dollarsToStop,
    dollarsToTarget,
  };
}

function getRiskState(currentTrade) {
  // This function turns raw price data into a plain-English risk state.
  // Notice that it does not predict the future; it only compares price to
  // the plan levels you already wrote down.
  if (currentTrade.currentPrice <= currentTrade.stopWatch) {
    return {
      label: "Stop-watch hit",
      className: "bad",
      meaning: "The trade is at or below the invalidation area. Review before doing anything.",
    };
  }

  if (currentTrade.currentPrice >= currentTrade.targetWatch) {
    return {
      label: "Target-watch hit",
      className: "good",
      meaning: "The trade is at or above the target area. Consider reviewing profit-taking rules.",
    };
  }

  return {
    label: "Inside plan",
    className: "warn",
    meaning: "The trade is still between the stop-watch and target-watch levels.",
  };
}

function renderMetrics() {
  const stats = calculateTradeStats(trade);
  const riskState = getRiskState(trade);

  const metrics = [
    {
      label: "Ticker",
      value: trade.ticker,
      help: trade.strategy,
    },
    {
      label: "Entry",
      value: formatMoney(trade.entryPrice),
      help: `${trade.quantity} share filled`,
    },
    {
      label: "Current",
      value: formatMoney(trade.currentPrice),
      help: `Bid/ask ${formatMoney(trade.bid)} / ${formatMoney(trade.ask)}`,
    },
    {
      label: "Unrealized P/L",
      value: `${formatMoney(stats.profitLoss)} (${formatPercent(stats.profitLossPercent)})`,
      help: "Unrealized means not locked in by selling yet.",
    },
    {
      label: "Stop-Watch",
      value: formatMoney(trade.stopWatch),
      help: `${formatMoney(stats.dollarsToStop)} above stop-watch level.`,
    },
    {
      label: "Target-Watch",
      value: formatMoney(trade.targetWatch),
      help: `${formatMoney(stats.dollarsToTarget)} below target-watch level.`,
    },
    {
      label: "Risk State",
      value: riskState.label,
      help: riskState.meaning,
    },
  ];

  document.querySelector("#tradeMetrics").innerHTML = metrics
    .map(
      (metric) => `
        <article class="metric">
          <span class="metric-label">${metric.label}</span>
          <div class="metric-value">${metric.value}</div>
          <p class="metric-help">${metric.help}</p>
        </article>
      `,
    )
    .join("");
}

function renderAiReview() {
  const stats = calculateTradeStats(trade);
  const riskState = getRiskState(trade);

  // This is "AI-style" output: it follows the same structure a model would use,
  // but it is generated locally from deterministic rules for now.
  const reviewItems = [
    `Setup quality: ${trade.ticker} is a speculative volatility setup, not a guaranteed profit trade.`,
    `Position check: current unrealized P/L is ${formatMoney(stats.profitLoss)} (${formatPercent(stats.profitLossPercent)}).`,
    `Risk state: ${riskState.meaning}`,
    `Invalidation: weakness below ${formatMoney(trade.stopWatch)} challenges the original thesis.`,
    `Next review: watch whether price can hold above entry and build toward ${formatMoney(trade.targetWatch)}.`,
  ];

  document.querySelector("#aiReview").innerHTML = reviewItems
    .map((item) => `<div class="review-item">${item}</div>`)
    .join("");
}

function renderWatchlist() {
  document.querySelector("#watchlistRows").innerHTML = watchlist
    .map((item) => {
      const pillClass = item.bias.includes("Active")
        ? "good"
        : item.bias.includes("Momentum")
          ? "bad"
          : "warn";

      return `
        <tr>
          <td><strong>${item.ticker}</strong></td>
          <td>${item.theme}</td>
          <td>${formatMoney(item.price)}</td>
          <td><span class="pill ${pillClass}">${item.bias}</span></td>
          <td>${formatMoney(item.support)}</td>
          <td>${formatMoney(item.resistance)}</td>
          <td>${item.risk}</td>
        </tr>
      `;
    })
    .join("");
}

function renderNotes() {
  document.querySelector("#journalNotes").innerHTML = journalNotes
    .map((note) => `<li>${note}</li>`)
    .join("");
}

// The browser loads this file from top to bottom. Keeping a clear boot sequence
// makes the app easier to debug: data first, helper functions second, rendering last.
renderMetrics();
renderAiReview();
renderWatchlist();
renderNotes();
