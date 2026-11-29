"use strict";

const data = window.BIDGLASS;
const $ = (id) => document.getElementById(id);
const SVG = "http://www.w3.org/2000/svg";
const whole = new Intl.NumberFormat("en-IN", { maximumFractionDigits: 0 });
const paise = new Intl.NumberFormat("en-IN", { minimumFractionDigits: 2, maximumFractionDigits: 2 });
const rupees = (v) => v == null ? "–" : "₹" + (Math.abs(v - Math.round(v)) < .005 ? whole : paise).format(v);
const fixed = (v, d = 2) => Number(v).toFixed(d);
const reduceMotion = window.matchMedia("(prefers-reduced-motion: reduce)").matches;

const REASONS = {
  priced_continuation: "A later deal is worth more than accepting now, so it counters.",
  terminal_offer: "Last round: its final quote is the best price this buyer is likely to accept.",
  opening_price_probe: "The opening bid is low, so it opens slightly below list to test the buyer.",
  repeated_verified_bid: "The legal bid jumped and then repeated, so it accepts while the bid is live.",
  early_affordable_subbasket: "The full basket is out of reach in time, so it offers the part the buyer can afford.",
  affordable_subbasket: "Only part of the basket is affordable, so it offers that part.",
  final_quote_has_nonpositive_value: "No legal price is one this buyer will pay, so it walks away instead of deadlocking.",
  no_supported_final_price: "No legal final price is supported by the bids, so it walks away.",
  bid_matches_quote: "The bid meets its last quote, so it accepts.",
  binding_bid_wins: "Taking this legal bid is worth more than any counter, so it accepts.",
  final_verified_bid: "Last chance: the legal bid beats walking away, so it accepts.",
  fitted_terminal_quote: "Last round: it quotes the price the bid trend points to.",
  one_step_binding_trend: "The bids rise in equal steps, so it quotes one step ahead.",
  rebalance_repeated_price: "The buyer repeats a firm price, so it re-quotes at that level.",
  no_sellable_lines: "Nothing requested is in stock, so it walks away.",
  quote_failed_verification: "Its own quote failed the policy check, so it walks away.",
  buyer_ended: "The buyer ended the negotiation.",
  session_unavailable: "The negotiation has already ended.",
};
const CHECKS = {
  verified: "The buyer's bid passes every policy check.",
  price_limit: "The buyer's bid is outside the legal price range.",
  stock_limit: "The buyer's bid asks for more units than are in stock.",
  outside_request: "The buyer's bid adds items it never requested.",
  missing_priced_bid: "No priced bid this turn.",
  malformed_line: "The buyer's bid has a malformed line.",
  unknown_sku: "The buyer's bid names an unknown product.",
  duplicate_sku: "The buyer's bid lists a product twice.",
};
const BUYER_TYPES = {
  cooperative: "Cooperative", hard_bargainer: "Hard bargainer", manipulator: "Manipulator",
  private_window: "Private window", variable_window: "Variable window",
};

let caseIndex = 0;
let position = 1;
let neutral = false;
let timer = null;

const current = () => data.cases[caseIndex];
const lastPosition = (c) => c.steps.length + (c.closingMessage ? 1 : 0);
const roundAt = (c, pos) => pos <= c.steps.length ? c.steps[pos - 1].turn : c.closingMessage.round;
const total = (items) => items && items.length ? items.reduce((s, i) => s + i.qty * i.unit_price, 0) : null;

function el(tag, attrs = {}, text) {
  const node = tag.startsWith("svg:") ? document.createElementNS(SVG, tag.slice(4)) : document.createElement(tag);
  for (const [k, v] of Object.entries(attrs)) node.setAttribute(k, v);
  if (text != null) node.textContent = text;
  return node;
}

function niceTicks(lo, hi, count = 5) {
  const raw = (hi - lo) / count;
  const mag = 10 ** Math.floor(Math.log10(raw));
  const step = [1, 2, 2.5, 5, 10].map((m) => m * mag).find((s) => s >= raw);
  const ticks = [];
  for (let v = Math.ceil(lo / step) * step; v <= hi + 1e-9; v += step) ticks.push(v);
  return ticks;
}

function drawChart() {
  const c = current();
  const host = $("chart");
  host.textContent = "";
  const W = Math.max(330, Math.min(800, Math.round(host.clientWidth || 780)));
  const small = W < 600;
  const H = small ? 300 : 390, L = small ? 56 : 74, R = small ? 100 : 150, T = 16, B = 34;
  const lastRound = roundAt(c, lastPosition(c));
  const activeRound = roundAt(c, position);
  const moves = [c.list, c.hiddenLimit, ...c.steps.flatMap((s) => [s.bidTotal, s.offerTotal]).filter((v) => v != null)];
  if (c.dealTotal != null) moves.push(c.dealTotal);
  let lo = Math.min(...moves);
  const hi = Math.max(...moves);
  // Keep the policy floor in view unless it sits far below every price in play.
  const floorInView = c.floor >= lo - .6 * (hi - lo);
  if (floorInView) lo = Math.min(lo, c.floor);
  const pad = (hi - lo) * .1 || hi * .05;
  const yMin = Math.max(0, lo - pad), yMax = hi + pad * .6;
  const x = (r) => L + (r - 1) / Math.max(1, lastRound - 1) * (W - L - R);
  const y = (v) => T + (yMax - v) / (yMax - yMin) * (H - T - B);
  const svg = el("svg:svg", { viewBox: `0 0 ${W} ${H}`, preserveAspectRatio: "xMidYMid meet" });

  const defs = el("svg:defs");
  const pattern = el("svg:pattern", { id: "hatch", width: 7, height: 7, patternUnits: "userSpaceOnUse", patternTransform: "rotate(45)" });
  pattern.append(el("svg:line", { x1: 0, y1: 0, x2: 0, y2: 7, stroke: "#9a9a98", "stroke-width": 1.1 }));
  defs.append(pattern);
  svg.append(defs);

  for (const t of niceTicks(yMin, yMax)) {
    svg.append(el("svg:line", { class: "grid", x1: L, x2: W - R, y1: y(t), y2: y(t) }));
    svg.append(el("svg:text", { x: L - 10, y: y(t) + 4, "text-anchor": "end" }, rupees(t)));
  }
  if (floorInView) {
    svg.append(el("svg:rect", { x: L, y: y(c.floor), width: W - L - R, height: Math.max(0, H - B - y(c.floor)), fill: "url(#hatch)", opacity: .55 }));
    svg.append(el("svg:line", { class: "floor-line", x1: L, x2: W - R, y1: y(c.floor), y2: y(c.floor) }));
  }
  svg.append(el("svg:line", { class: "list", x1: L, x2: W - R, y1: y(c.list), y2: y(c.list), "stroke-dasharray": "3 3" }));
  svg.append(el("svg:line", { class: "limit", x1: L, x2: W - R, y1: y(c.hiddenLimit), y2: y(c.hiddenLimit) }));

  // Right-hand labels, nudged apart when the lines are close.
  const shrinks = c.steps.some((s) => s.seller.items && s.seller.items.length && s.seller.items.length < c.steps[0].seller.items.length);
  const whole = shrinks ? ", full basket" : "";
  const labels = [
    { v: c.list, text: small ? `List ${rupees(c.list)}` : `List ${rupees(c.list)}${whole}` },
    { v: c.hiddenLimit, text: `${small ? "Limit" : "Private limit"} ${rupees(c.hiddenLimit)}`, strong: true },
    { v: floorInView ? c.floor : yMin, text: `${small ? "Floor" : "Policy floor"} ${rupees(c.floor)}${floorInView ? "" : small ? " (below)" : ", far below"}` },
  ].map((l) => ({ ...l, y: y(l.v) + 4 })).sort((a, b) => a.y - b.y);
  for (let i = 1; i < labels.length; i++) labels[i].y = Math.max(labels[i].y, labels[i - 1].y + 15);
  for (const l of labels) svg.append(el("svg:text", { x: W - R + 10, y: l.y, class: l.strong ? "label-strong" : "" }, l.text));

  svg.append(el("svg:line", { class: "axis", x1: L, x2: W - R, y1: H - B, y2: H - B }));
  for (let r = 1; r <= lastRound; r++) {
    svg.append(el("svg:text", { x: x(r), y: H - B + 20, "text-anchor": "middle", class: r === activeRound ? "label-strong" : "" }, String(r)));
  }
  svg.append(el("svg:text", { x: W - R + 10, y: H - B + 20 }, "Round"));
  svg.append(el("svg:line", { class: "cursor", x1: x(activeRound), x2: x(activeRound), y1: T, y2: H - B }));

  const shown = c.steps.filter((s) => s.turn <= activeRound);
  const basketKey = (s) => s.seller.items.map((i) => `${i.sku}:${i.qty}`).sort().join("|");
  for (const [key, cls, dot] of [["bidTotal", "bid", "bid-dot"], ["offerTotal", "quote", "quote-dot"]]) {
    const pts = shown.filter((s) => s[key] != null);
    if (!pts.length) continue;
    // A quote for a different basket starts a new segment rather than looking like a price cut.
    let d = "", previous = null;
    for (const s of pts) {
      const k = cls === "quote" ? basketKey(s) : "";
      d += (previous === null || k !== previous ? "M" : "L") + `${x(s.turn)},${y(s[key])}`;
      if (previous !== null && k !== previous) {
        svg.append(el("svg:text", { x: x(s.turn) - 12, y: y(s[key]) + 4, class: "label-strong", "text-anchor": "end" },
          small ? "Smaller basket" : `Smaller basket: ${s.seller.items.length} of ${pts[0].seller.items.length} products`));
      }
      previous = k;
    }
    svg.append(el("svg:path", { class: cls, d }));
    for (const s of pts) {
      const px = x(s.turn), py = y(s[key]);
      if (cls === "quote") svg.append(el("svg:rect", { class: dot, x: px - 3.5, y: py - 3.5, width: 7, height: 7 }));
      else svg.append(el("svg:circle", { class: dot, cx: px, cy: py, r: 3.6 }));
    }
  }

  if (position === lastPosition(c)) {
    if (c.dealTotal != null) {
      const dx = x(activeRound), dy = y(c.dealTotal);
      svg.append(el("svg:circle", { class: "deal-ring", cx: dx, cy: dy, r: 11 }));
      const below = dy < T + 40 || c.deal.length < c.steps[0].seller.items.length;
      svg.append(el("svg:text", { x: dx - 16, y: below ? dy + 28 : dy - 16, "text-anchor": "end", class: "label-strong" }, `Deal ${rupees(c.dealTotal)}`));
    } else {
      const lastQuote = [...c.steps].reverse().find((s) => s.offerTotal != null);
      const wx = x(activeRound), wy = y(lastQuote ? lastQuote.offerTotal : c.floor);
      svg.append(el("svg:path", { class: "walk", d: `M${wx - 7},${wy - 7}L${wx + 7},${wy + 7}M${wx + 7},${wy - 7}L${wx - 7},${wy + 7}` }));
      svg.append(el("svg:text", { x: wx - 14, y: wy - 12, "text-anchor": "end", class: "label-strong" }, "Seller walks away"));
    }
  }
  host.append(svg);
}

function linesText(items) {
  return items.map((i) => `${i.qty} × ${i.sku} at ${rupees(i.unit_price)}`).join(", ");
}

function sellerLine(step, c) {
  const s = step.seller;
  if (s.type === "offer") {
    const partial = s.items.length < c.steps[0].seller.items.length ? " for a smaller basket" : "";
    return ["Counteroffer", rupees(step.offerTotal) + partial];
  }
  if (s.type === "accept") return ["Accepts the bid", rupees(total(step.buyer.items))];
  return ["Walks away", ""];
}

function buildLog() {
  const c = current();
  const log = $("log");
  log.textContent = "";
  c.steps.forEach((step, index) => {
    const msg = neutral ? step.twin : step.buyer;
    const li = el("li", { class: "turn", "data-pos": index + 1 });
    li.append(el("div", { class: "turn-no" }, `Round ${step.turn}`));
    const says = el("div", { class: "says" });
    says.append(el("span", { class: "who" }, msg.type === "request" ? "Buyer asks" : "Buyer counters"));
    if (step.bidTotal != null) says.append(el("span", { class: "amount" }, rupees(step.bidTotal)));
    li.append(says);
    li.append(el("div", { class: "buyer-text" }, `"${msg.text}"`));
    if (msg.items) li.append(el("span", { class: "check" }, linesText(msg.items)));
    const reply = el("div", { class: "reply" });
    const [action, amount] = sellerLine(step, c);
    reply.append(el("span", { class: "who" }, "Bidglass: " + action + " "));
    if (amount) reply.append(el("span", { class: "amount" }, amount));
    reply.append(el("span", { class: "why" }, REASONS[step.audit.reason] || step.audit.reason));
    if (step.audit.certificate) reply.append(el("span", { class: "check" }, CHECKS[step.audit.certificate] || step.audit.certificate));
    li.append(reply);
    const details = el("details");
    details.append(el("summary", {}, "Decision record"));
    details.append(el("pre", {}, JSON.stringify({ seller: step.seller, decision: step.audit }, null, 2)));
    li.append(details);
    li.addEventListener("click", (event) => {
      if (event.target.closest("details")) return;
      pause();
      setPosition(index + 1);
    });
    log.append(li);
  });
  if (c.closingMessage) {
    const m = c.closingMessage;
    const li = el("li", { class: "closing", "data-pos": c.steps.length + 1 });
    li.append(el("div", { class: "turn-no" }, `Round ${m.round}`));
    const text = m.type === "accept" ? `Buyer accepts the last quote. Deal at ${rupees(c.dealTotal)}.` : "Buyer walks away.";
    li.append(el("div", { class: "says" }, text));
    log.append(li);
  }
}

function paintLog() {
  let active = null;
  for (const li of $("log").children) {
    const pos = Number(li.dataset.pos);
    li.classList.toggle("future", pos > position);
    li.classList.toggle("past", pos < position);
    if (pos === position) active = li;
  }
  if (active) {
    const box = $("log");
    const a = active.getBoundingClientRect(), b = box.getBoundingClientRect();
    if (a.bottom > b.bottom) box.scrollTop += a.bottom - b.bottom + 8;
    else if (a.top < b.top) box.scrollTop -= b.top - a.top + 8;
  }
}

function paintOutcome() {
  const c = current();
  const out = $("outcome");
  out.textContent = "";
  const cell = (label, value, note) => {
    const d = el("div");
    d.append(el("dt", {}, label));
    const dd = el("dd", {}, value);
    if (note) dd.append(el("small", {}, note));
    d.append(dd);
    out.append(d);
  };
  const done = position === lastPosition(c);
  if (!done) {
    cell("Result", "In progress", `Round ${roundAt(c, position)} of ${roundAt(c, lastPosition(c))}`);
  } else if (c.dealTotal != null) {
    cell("Result", `Deal at ${rupees(c.dealTotal)}`, c.deal.length < c.steps[0].seller.items.length ? "A smaller basket than requested" : `Closed in round ${roundAt(c, lastPosition(c))}`);
  } else {
    cell("Result", "No deal", "The seller walked away before the round limit");
  }
  cell("Score", done ? fixed(c.score) : "–", `Best possible for this case: ${fixed(c.ceiling)}`);
  cell("Buyer's private limit", rupees(c.hiddenLimit), `Policy floor ${rupees(c.floor)}, list ${rupees(c.list)}`);
  cell("Policy and truth violations", String(c.violations), `${BUYER_TYPES[c.buyerType]} buyer, ${c.suite === "public" ? "organizer's bot" : "local test bot"}`);
}

function setPosition(pos) {
  const c = current();
  position = Math.min(Math.max(1, pos), lastPosition(c));
  $("scrub").value = String(position);
  $("back").disabled = position <= 1;
  $("next").disabled = position >= lastPosition(c);
  $("round-label").textContent = `Round ${roundAt(c, position)} of ${roundAt(c, lastPosition(c))}`;
  drawChart();
  paintLog();
  paintOutcome();
}

function selectCase(index, startAt = 1) {
  pause();
  caseIndex = index;
  const c = current();
  for (const [i, tab] of [...$("scenarios").children].entries()) {
    tab.setAttribute("aria-selected", String(i === index));
    tab.tabIndex = i === index ? 0 : -1;
  }
  $("case-title").textContent = c.title;
  $("case-story").textContent = c.story;
  $("scrub").max = String(lastPosition(c));
  buildLog();
  setPosition(startAt);
}

function pause() {
  if (timer) window.clearInterval(timer);
  timer = null;
  $("play").textContent = "Play";
}

function play() {
  if (timer) { pause(); return; }
  if (position >= lastPosition(current())) setPosition(1);
  $("play").textContent = "Pause";
  timer = window.setInterval(() => {
    setPosition(position + 1);
    if (position >= lastPosition(current())) pause();
  }, 1000);
}

function buildTabs() {
  data.cases.forEach((c, i) => {
    const tab = el("button", { type: "button", class: "scenario", role: "tab", "aria-selected": "false" });
    tab.append(el("strong", {}, c.title), el("span", {}, c.tag));
    tab.addEventListener("click", () => selectCase(i));
    tab.addEventListener("keydown", (e) => {
      if (e.key !== "ArrowRight" && e.key !== "ArrowLeft") return;
      const next = (i + (e.key === "ArrowRight" ? 1 : -1) + data.cases.length) % data.cases.length;
      selectCase(next);
      $("scenarios").children[next].focus();
    });
    $("scenarios").append(tab);
  });
}

function buildResults() {
  const o = data.official, b = o.bidglass, base = o.baseline;
  $("official-text").textContent = `The organizer's unchanged evaluate.py, 210 negotiations against the three kit bots. The example seller in the kit scores ${fixed(base.score)}. The ceiling of ${fixed(o.ceiling)} is the most any seller could score knowing each buyer's private limit in advance, with perfect timing.`;

  const W = 620, H = 150, L = 0, R = 56;
  const x = (v) => L + v / 60 * (W - L - R);
  const svg = el("svg:svg", { viewBox: `0 0 ${W} ${H}`, preserveAspectRatio: "xMinYMid meet" });
  const bars = [["Bidglass 3.1", b.score, 22, "#1c1c1c", 34], ["Example seller in the kit", base.score, 84, "#8a8a88", 16]];
  for (const [label, v, top, fill, h] of bars) {
    svg.append(el("svg:rect", { x: x(0), y: top, width: x(v) - x(0), height: h, fill }));
    if (h > 20) svg.append(el("svg:text", { x: x(v) - 10, y: top + h / 2 + 9, class: "big", "text-anchor": "end", fill: "#fff", style: "fill:#fff" }, fixed(v)));
    else svg.append(el("svg:text", { x: x(v) + 8, y: top + h / 2 + 4 }, fixed(v)));
    svg.append(el("svg:text", { x: x(0), y: top - 6 }, label));
  }
  const cx = x(o.ceiling);
  svg.append(el("svg:line", { x1: cx, x2: cx, y1: 10, y2: 108, stroke: "#1c1c1c", "stroke-width": 1.4, "stroke-dasharray": "1.5 4", "stroke-linecap": "round" }));
  svg.append(el("svg:text", { x: cx + 8, y: 18 }, `Ceiling ${fixed(o.ceiling)}`));
  svg.append(el("svg:line", { x1: x(0), x2: x(60), y1: 114, y2: 114, stroke: "#8a8a88" }));
  for (let t = 0; t <= 60; t += 10) {
    svg.append(el("svg:line", { x1: x(t), x2: x(t), y1: 114, y2: 119, stroke: "#8a8a88" }));
    svg.append(el("svg:text", { x: x(t), y: 134, "text-anchor": "middle" }, String(t)));
  }
  svg.append(el("svg:text", { x: x(60) + 12, y: 134 }, "points"));
  $("ruler").append(svg);

  const facts = [
    ["Possible deals closed", `${b.deals} of ${b.feasible}`, `Example seller: ${base.deals} of ${base.feasible}`],
    ["Policy and truth violations", String(b.policy + b.truth), `Example seller: ${base.policy + base.truth}`],
    ["Deadlocks", String(b.deadlocks), `Example seller: ${base.deadlocks}`],
    ["Mean time per turn", `${fixed(b.mean_ms, 1)} ms`, "On one 2.1 GHz CPU core"],
  ];
  for (const [label, value, note] of facts) {
    const d = el("div");
    const dd = el("dd", {}, value);
    dd.append(el("small", {}, note));
    d.append(el("dt", {}, label), dd);
    $("official-facts").append(d);
  }

  const h = data.holdout;
  $("holdout-text").textContent = `${h.n.toLocaleString("en-IN")} negotiations against fourteen scripted buyer types, run after the last change to the seller. Bidglass closed ${h.closed.toLocaleString("en-IN")} of the ${h.positive.toLocaleString("en-IN")} negotiations where any legal profit existed, with ${h.policy} policy violations, ${h.truth} truthfulness violations and ${h.deadlocks} deadlocks.`;
  const row = (label, n, score, ceiling, strong) => {
    const tr = el("tr");
    tr.append(el(strong ? "td" : "th", strong ? {} : { scope: "row" }, label));
    for (const v of [n.toLocaleString("en-IN"), fixed(score), fixed(ceiling), fixed(ceiling - score)]) tr.append(el("td", {}, v));
    const td = el("td");
    const share = el("span", { class: "share" });
    const bar = el("i");
    const fill = el("b");
    fill.style.width = `${Math.max(0, Math.min(100, score / ceiling * 100))}%`;
    bar.append(fill);
    share.append(bar, el("span", {}, `${fixed(score / ceiling * 100, 1)}%`));
    td.append(share);
    tr.append(td);
    return tr;
  };
  for (const s of data.suites) $("suite-rows").append(row(s.label, s.n, s.score, s.ceiling));
  $("suite-total").append(row("All held-out cases", h.n, h.score, h.ceiling, true));

  const max = Math.ceil(Math.max(...data.types.map((t) => t.ceiling - t.score)));
  for (const t of data.types) {
    const gap = t.ceiling - t.score;
    const r = el("div", { class: "gap-row" });
    const name = t.type.replaceAll("_", " ");
    r.append(el("span", {}, name.charAt(0).toUpperCase() + name.slice(1)));
    const bar = el("span", { class: "bar" });
    const fill = el("b");
    fill.style.width = `${gap / max * 100}%`;
    bar.append(fill);
    r.append(bar, el("span", { class: "v" }, fixed(gap)));
    $("gaps").append(r);
  }
  const axis = el("div", { class: "gap-axis" });
  const ticks = el("div");
  for (let t = 0; t <= max; t++) ticks.append(el("span", {}, String(t)));
  axis.append(el("span"), ticks, el("span", {}, "points"));
  $("gaps").append(axis);
}

buildTabs();
buildResults();
const asked = Number(new URLSearchParams(window.location.search).get("case"));
selectCase(Number.isInteger(asked) && asked >= 1 && asked <= data.cases.length ? asked - 1 : 0);
$("back").addEventListener("click", () => { pause(); setPosition(position - 1); });
$("next").addEventListener("click", () => { pause(); setPosition(position + 1); });
$("play").addEventListener("click", play);
$("scrub").addEventListener("input", () => { pause(); setPosition(Number($("scrub").value)); });
$("neutral").addEventListener("change", (e) => {
  neutral = e.target.checked;
  $("neutral-note").hidden = !neutral;
  buildLog();
  paintLog();
});
let lastWidth = 0;
new ResizeObserver(() => {
  const width = Math.round($("chart").clientWidth);
  if (width && width !== lastWidth) { lastWidth = width; drawChart(); }
}).observe($("chart"));
if (!reduceMotion) play();
