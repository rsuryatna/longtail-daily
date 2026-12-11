"use strict";

const $ = (id) => document.getElementById(id);

function fmtUsd(value) {
  if (value === null || value === undefined) return "—";
  const abs = Math.abs(value);
  if (abs >= 1e12) return "$" + (value / 1e12).toFixed(2) + "T";
  if (abs >= 1e9) return "$" + (value / 1e9).toFixed(2) + "B";
  if (abs >= 1e6) return "$" + (value / 1e6).toFixed(1) + "M";
  if (abs >= 1e3) return "$" + (value / 1e3).toFixed(1) + "K";
  return "$" + value.toFixed(2);
}

function fmtPrice(value) {
  if (value === null || value === undefined) return "—";
  if (value >= 100) return "$" + value.toLocaleString("en-US", { maximumFractionDigits: 0 });
  if (value >= 1) return "$" + value.toFixed(2);
  return "$" + value.toPrecision(3);
}

function fmtPct(value) {
  if (value === null || value === undefined) return "—";
  const sign = value > 0 ? "+" : "";
  return sign + value.toFixed(2) + "%";
}

function pctClass(value) {
  if (value === null || value === undefined || value === 0) return "flat";
  return value > 0 ? "up" : "down";
}

function esc(text) {
  return String(text).replace(/[&<>"']/g, (c) => ({
    "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;",
  }[c]));
}

function renderHeadline(r) {
  const h = r.headline;
  const eco = r.solana_ecosystem;
  const stats = [
    {
      label: "SOL",
      value: fmtPrice(h.sol_price_usd),
      sub: `<span class="${pctClass(h.sol_change_24h_pct)}">${fmtPct(h.sol_change_24h_pct)} 24h</span>` +
           ` · <span class="${pctClass(h.sol_change_7d_pct)}">${fmtPct(h.sol_change_7d_pct)} 7d</span>`,
    },
    {
      label: "Solana ecosystem",
      value: fmtUsd(eco.market_cap_usd),
      sub: `${eco.coins_tracked} coins tracked · ${eco.coins_excluded_stable_wrapped} stable/wrapped excluded · ${fmtUsd(eco.volume_24h_usd)} 24h volume`,
    },
    {
      label: "Ecosystem breadth",
      value: eco.breadth_green_pct === null ? "—" : eco.breadth_green_pct.toFixed(1) + "% green",
      sub: `of ${eco.breadth_sample} liquid ecosystem coins`,
    },
    {
      label: "Global market",
      value: fmtUsd(h.total_market_cap_usd),
      sub: `<span class="${pctClass(h.total_market_cap_change_24h_pct)}">${fmtPct(h.total_market_cap_change_24h_pct)} 24h</span>` +
           ` · BTC dominance ${h.btc_dominance_pct.toFixed(1)}%`,
    },
    {
      label: "Fear &amp; Greed",
      value: h.fear_and_greed === null ? "—" : String(h.fear_and_greed),
      sub: esc((h.fear_and_greed_label || "").replace(/_/g, " ")),
    },
  ];
  $("headline").innerHTML = stats.map((s) => `
    <div class="stat">
      <div class="label">${s.label}</div>
      <div class="value">${s.value}</div>
      <div class="sub">${s.sub}</div>
    </div>`).join("");
}

function renderNarratives(r) {
  const rot = r.rotation;
  $("rotation-summary").innerHTML =
    `Strongest narrative: <strong>${esc(rot.strongest || "—")}</strong> ` +
    `<span class="${pctClass(rot.strongest_change_24h_pct)}">${fmtPct(rot.strongest_change_24h_pct)}</span> · ` +
    `Weakest: <strong>${esc(rot.weakest || "—")}</strong> ` +
    `<span class="${pctClass(rot.weakest_change_24h_pct)}">${fmtPct(rot.weakest_change_24h_pct)}</span>`;

  const scalePool = r.narratives.filter((n) => !n.outlier);
  const maxChange = Math.max(...scalePool.map((n) => Math.abs(n.change_24h_pct || 0)), 1);
  $("narratives").innerHTML = r.narratives.map((n) => {
    const width = Math.min(100, (Math.abs(n.change_24h_pct || 0) / maxChange) * 100);
    const color = n.outlier ? "#e8c766" : (n.change_24h_pct >= 0 ? "var(--green)" : "var(--red)");
    return `
    <div class="narrative-row">
      <div class="name">${esc(n.name)}${n.outlier ? '<span class="flag">composition?</span>' : ""}</div>
      <div class="bar-track"><div class="bar-fill" style="width:${width}%;background:${color}"></div></div>
      <div class="mcap">${fmtUsd(n.market_cap_usd)}</div>
      <div class="change ${pctClass(n.change_24h_pct)}">${fmtPct(n.change_24h_pct)}</div>
    </div>`;
  }).join("");

  const flagged = r.narratives.filter((n) => n.outlier);
  $("narrative-method").textContent = flagged.length
    ? `Flagged: ${flagged.map((n) => n.name).join(", ")} moved beyond ±25% in 24h — ` +
      `that is almost certainly a category composition change, so it is excluded from the rotation call.`
    : "No category moved beyond ±25% in 24h, so no composition-change flags today.";
}

function moverRow(m) {
  return `
  <div class="mover-row">
    <div class="coin"><span class="symbol">${esc(m.symbol)}</span><span class="name">${esc(m.name)}</span></div>
    <div class="nums"><span class="price">${fmtPrice(m.price_usd)}</span>` +
    `<span class="${pctClass(m.change_24h_pct)}"><strong>${fmtPct(m.change_24h_pct)}</strong></span></div>
  </div>`;
}

function renderMovers(r) {
  $("gainers").innerHTML = r.solana_ecosystem.top_gainers.map(moverRow).join("");
  $("losers").innerHTML = r.solana_ecosystem.top_losers.map(moverRow).join("");
}

function renderOnchain(r) {
  $("pools").innerHTML = r.solana_onchain.trending_pools.slice(0, 6).map((p) => `
    <div class="pool-row">
      <div>
        <div class="pair">${esc(p.name || "—")}</div>
        <div class="meta">liquidity ${fmtUsd(p.reserve_usd)} · volume ${fmtUsd(p.volume_24h_usd)}</div>
      </div>
      <div class="nums"><span class="${pctClass(p.change_24h_pct)}"><strong>${fmtPct(p.change_24h_pct)}</strong></span></div>
    </div>`).join("");
  $("trending").innerHTML = r.trending_coins.map((c) =>
    `<span class="chip">${esc(c.symbol)} <span class="rank">#${c.market_cap_rank ?? "—"}</span></span>`
  ).join("");
}

function recapText(r) {
  const h = r.headline;
  const eco = r.solana_ecosystem;
  const rot = r.rotation;
  const date = r.generated_at.slice(0, 10);
  const gainer = eco.top_gainers[0];
  const loser = eco.top_losers[0];
  const lines = [
    `Longtail Daily — Solana recap, ${date}`,
    ``,
    `SOL ${fmtPrice(h.sol_price_usd)} (${fmtPct(h.sol_change_24h_pct)} 24h, ${fmtPct(h.sol_change_7d_pct)} 7d). ` +
      `Global market ${fmtUsd(h.total_market_cap_usd)} (${fmtPct(h.total_market_cap_change_24h_pct)}), ` +
      `BTC dominance ${h.btc_dominance_pct.toFixed(1)}%, Fear & Greed ${h.fear_and_greed}.`,
    `Solana ecosystem: ${fmtUsd(eco.market_cap_usd)} across ${eco.coins_tracked} tracked coins ` +
      `(stablecoins/wrapped excluded); only ${eco.breadth_green_pct.toFixed(1)}% of liquid coins are green today.`,
    `Narrative rotation: strongest ${rot.strongest} (${fmtPct(rot.strongest_change_24h_pct)}), ` +
      `weakest ${rot.weakest} (${fmtPct(rot.weakest_change_24h_pct)}).`,
  ];
  if (gainer) lines.push(`Top liquid mover: ${gainer.symbol} ${fmtPct(gainer.change_24h_pct)}.`);
  if (loser) lines.push(`Weakest liquid mover: ${loser.symbol} ${fmtPct(loser.change_24h_pct)}.`);
  lines.push(``, `Data: CoinGecko API. Not financial advice.`);
  return lines.join("\n");
}

async function renderArchive() {
  try {
    const res = await fetch("data/archive-index.json");
    const { dates } = await res.json();
    $("archive").innerHTML = dates.slice().reverse().map((d) =>
      `<span class="chip">${esc(d)}</span>`).join("") || '<span class="chip">No archive yet</span>';
  } catch {
    $("archive").innerHTML = '<span class="chip">Archive unavailable</span>';
  }
}

async function main() {
  try {
    const res = await fetch("data/latest.json");
    if (!res.ok) throw new Error("HTTP " + res.status);
    const recap = await res.json();
    $("updated").textContent = "Recap generated " + recap.generated_at.replace("T", " ").replace("Z", " UTC");
    renderHeadline(recap);
    renderNarratives(recap);
    renderMovers(recap);
    renderOnchain(recap);
    $("recap-text").textContent = recapText(recap);
    $("app").hidden = false;
    renderArchive();
  } catch (err) {
    const el = $("error");
    el.hidden = false;
    el.textContent = "Could not load the latest recap (" + err.message + "). " +
      "Run scripts/generate.py to produce docs/data/latest.json.";
    $("updated").textContent = "";
  }
}

$("copy-recap").addEventListener("click", async () => {
  try {
    await navigator.clipboard.writeText($("recap-text").textContent);
    $("copy-status").textContent = "Copied.";
  } catch {
    $("copy-status").textContent = "Copy failed — select the text manually.";
  }
});

main();
