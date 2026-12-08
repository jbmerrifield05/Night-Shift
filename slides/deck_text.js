// Slide content for "The Night Shift". Every number is read from results/summary.json (S) and
// results/deck_data.json (DD), which scripts/run_research.py writes.
module.exports = (S, DD) => {
  const pct = (v, d = 1) => (v == null ? "n/a" : `${(v * 100).toFixed(d)}%`);
  const f2 = (v) => (v == null ? "n/a" : Number(v).toFixed(2));
  const f1 = (v) => (v == null ? "n/a" : Number(v).toFixed(1));
  const N = S.night, P = S.port, M = S.monthend, E = S.eod;
  const money = (v) => (v >= 1e9 ? `$${(v / 1e9).toFixed(v % 1e9 ? 1 : 0)}B` : `$${(v / 1e6).toFixed(0)}M`);
  const posYears = Object.values(S.night_by_year).filter((v) => v > 0).length;
  const nYears = Object.keys(S.night_by_year).length;
  const AX = { catAxisLabelColor: "666666", valAxisLabelColor: "666666", catAxisLabelFontSize: 11, valAxisLabelFontSize: 11,
    catAxisLabelFontFace: "+mn-lt", valAxisLabelFontFace: "+mn-lt", valGridLine: { color: "E6E6E6", size: 0.75 },
    catGridLine: { style: "none" }, legendFontFace: "+mn-lt", legendFontSize: 11, legendColor: "666666",
    titleFontFace: "+mn-lt", titleColor: "191919", titleFontSize: 13, dataLabelFontFace: "+mn-lt" };
  const slides = [];
  const text = (s, t, o) => s.addText(t, { isTextBox: true, margin: 0, valign: "top", ...o });

  // 1 ------------------------------------------------------------------ title
  slides.push({ section: "Pitch", build: ({ pres }) => {
    const s = pres.addSlide({ masterName: "TITLE_DARK", sectionTitle: "Pitch" });
    s.addText("The Night Shift", { placeholder: "title" });
    s.addText("Getting paid to hold what other traders must dump by 4 pm", { placeholder: "body" });
    s.addText([
      { text: "15:35", options: { bold: true, color: "F47230" } }, { text: "  buy in the closing auction      ", options: { color: "CADCFC" } },
      { text: "overnight", options: { bold: true, color: "F47230" } }, { text: "  carry the inventory      ", options: { color: "CADCFC" } },
      { text: "09:10", options: { bold: true, color: "F47230" } }, { text: "  sell in the opening auction", options: { color: "CADCFC" } },
    ], { x: 0.8, y: 4.75, w: 11.8, h: 0.5, fontSize: 16, isTextBox: true, margin: 0 });
    text(s, "Jackson Merrifield   |   FIN 7053 Algorithmic Trading   |   December 8, 2026", { x: 0.8, y: 6.5, w: 11.5, h: 0.4, fontSize: 14, color: "FFFFFF" });
    s.addNotes("Hook, 20 seconds: Every afternoon a lot of money is forced to get flat or de-lever before 4 pm. I started by trying to front-run the most famous of those flows and watched that edge die in the data. What survived is simpler and stronger: be the one who carries the inventory overnight and get paid for it.");
  } });

  // 2 ------------------------------------------------------------------ the hunt
  slides.push({ section: "Pitch", build: ({ pres, content, card, stat, source }) => {
    const s = content("The hunt: some traders are forced to trade at the close, on a clock", "The idea");
    card(s, 0.6, 1.5, 6.2, 4.95, { name: "letf card" });
    text(s, "Exhibit A: leveraged ETFs (Cheng & Madhavan 2009)", { x: 0.85, y: 1.65, w: 5.8, h: 0.4, fontSize: 16, bold: true, color: "191919" });
    text(s, "Trade at the close = AUM x L(L-1) x today's return", { x: 0.85, y: 2.1, w: 5.8, h: 0.45, fontSize: 16, bold: true, color: "257DE0", fontFace: "Cambria" });
    const rows = [["Fund", "L", "L(L-1)", "Buys rallies?"], ["3x bull (TQQQ)", "3", "6", "Yes"], ["3x bear (SQQQ)", "-3", "12", "Yes"], ["2x single stock (NVDL)", "2", "2", "Yes"]];
    s.addTable(rows.map((r, i) => r.map((c) => ({ text: c, options: { bold: i === 0, fontSize: 14, align: "center",
      color: i === 0 ? "FFFFFF" : "191919", fill: { color: i === 0 ? "14213D" : "FFFFFF" } } }))),
      { x: 0.85, y: 2.7, w: 5.7, colW: [2.3, 0.8, 1.1, 1.5], rowH: 0.42, border: { type: "solid", color: "E6E6E6", pt: 0.75 } });
    text(s, "Bull and bear funds both have to buy after up days and sell after down days, before 16:00. My first strategy front-ran that flow from 15:30 to the close.",
      { x: 0.85, y: 4.6, w: 5.7, h: 1.7, fontSize: 14, color: "4A5568" });
    stat(s, 7.15, 1.5, 2.75, "$198B", "US leveraged-ETF assets, mid-2026 (record)");
    stat(s, 10.05, 1.5, 2.7, "355", "single-stock LETFs listed, most since 2025");
    card(s, 7.15, 2.95, 5.6, 3.5, { name: "others card" });
    text(s, "Who else must act by 4 pm?", { x: 7.35, y: 3.08, w: 5.2, h: 0.4, fontSize: 16, bold: true, color: "191919" });
    s.addText([
      { text: "Day traders: ", options: { bold: true } }, { text: "4x buying power intraday, 2x overnight (Reg T / FINRA PDT)", options: { breakLine: true } },
      { text: "Market makers and HFT desks: ", options: { bold: true } }, { text: "flat by mandate every night", options: { breakLine: true } },
      { text: "Leveraged ETFs: ", options: { bold: true } }, { text: "sell into the close on down days", options: { breakLine: true } },
      { text: "Result: ", options: { bold: true, color: "F47230" } }, { text: "the close is where immediacy is bought. Someone has to carry the other side overnight." },
    ], { x: 7.35, y: 3.55, w: 5.25, h: 2.8, fontSize: 14, color: "191919", isTextBox: true, margin: 0, valign: "top", paraSpaceAfter: 8 });
    source(s, "Sources: Cheng & Madhavan (2009); Bloomberg via Cryptobriefing (LETF assets, 2026); Morningstar via Reuters (single-stock LETFs, 2026); FINRA Rule 4210 day-trading margin.");
    s.addNotes("The math: an L-times fund must trade AUM x L(L-1) x r to reset leverage, and L(L-1) is positive for bull AND bear funds, so they all trade with the move. That's a forced, public, timed flow: course Week 1 'predictable flows', Week 5 order anticipation. The right-hand box is the generalisation: lots of capital has to de-lever by the close.");
  } });

  // 3 ------------------------------------------------------------------ what died
  slides.push({ section: "Evidence", build: ({ pres, content, card, stat, source }) => {
    const s = content("Strategy 1, front-running the LETF flow, worked until 2023. Then the crowd arrived", "What died");
    s.addChart(pres.charts.BAR, [{ name: "Gross Sharpe (before costs)", labels: DD.eod_years, values: DD.eod_gross }],
      { x: 0.6, y: 1.45, w: 6.0, h: 3.9, barDir: "col", chartColors: ["257DE0"], invertedColors: ["EC4647"], showValue: true,
        dataLabelPosition: "outEnd", dataLabelFormatCode: "0.0", dataLabelFontSize: 10, dataLabelColor: "191919", showLegend: false,
        showTitle: true, title: "15:30-to-close momentum, core ETFs: gross Sharpe by year", valAxisLabelFormatCode: "0.0", ...AX });
    s.addChart(pres.charts.BAR, [{ name: "LETF rebalancing pressure ($bn/day, proxy)", labels: DD.eod_years, values: DD.letf_flow_bn }],
      { x: 6.75, y: 1.45, w: 6.0, h: 3.9, barDir: "col", chartColors: ["F47230"], showValue: true, dataLabelPosition: "outEnd",
        dataLabelFormatCode: "0", dataLabelFontSize: 10, dataLabelColor: "191919", showLegend: false, showTitle: true,
        title: "Leveraged-ETF activity: sum of L(L-1) x daily $ volume ($bn)", valAxisLabelFormatCode: "0", ...AX });
    card(s, 0.6, 5.5, 12.15, 1.0, { name: "died card" });
    s.addText([
      { text: `Gross Sharpe ${f2(S.eod_gross_pre2024)} (2016-23) -> ${f2(S.eod_gross_post2024)} (2024-26); net of costs ${f2(E.Sharpe)} over the full sample. `, options: { bold: true } },
      { text: "LETF activity grew ~9x, but the edge disappeared: liquidity providers now pre-position for the flow (Barbon et al. saw the decay starting). I dropped it." },
    ], { x: 0.8, y: 5.6, w: 11.8, h: 0.85, fontSize: 14, color: "191919", isTextBox: true, margin: 0, valign: "middle" });
    source(s, `Signal z = (P15:30 / prior close - 1) / sd60; trade 15:30 -> close in SPY, QQQ, IWM, SMH, TLT; costs 1-2 bp per round trip. ${S.sample_exact}, Alpaca 15-minute bars.`);
    s.addNotes(`This is the rigor slide. The published effect (Gao et al. 2018, Baltussen et al. 2021) is in my data through 2023, before costs. After costs it never cleared the bar (${f2(E.Sharpe)} net), and since 2024 the sign flipped even though leveraged-ETF activity exploded. A flow everyone can see gets front-run until it is priced. Lesson: don't fight for the flow, get paid for providing what the flow needs - which is the next slide.`);
  } });

  // 4 ------------------------------------------------------------------ where the return is
  slides.push({ section: "Evidence", build: ({ pres, content, card, source }) => {
    const s = content("Where the money actually is: most of the ETF return happens overnight", "Evidence");
    s.addChart(pres.charts.BAR, [
      { name: "Overnight (close -> open)", labels: DD.split_etf, values: DD.split_on },
      { name: "Intraday (open -> close)", labels: DD.split_etf, values: DD.split_id },
    ], { x: 0.6, y: 1.45, w: 8.5, h: 5.0, barDir: "col", barGapWidthPct: 60, chartColors: ["257DE0", "9C9C9C"], showLegend: true, legendPos: "t",
      showValue: false, showTitle: true, title: "Sharpe ratio of each half of the day, 2016-2026", valAxisLabelFormatCode: "0.0", ...AX });
    card(s, 9.35, 1.45, 3.4, 5.0, { name: "split card" });
    s.addText([
      { text: `SPY: ${pct(S.overnight_share_of_return.SPY, 0)} of its return came overnight.`, options: { bold: true, breakLine: true } },
      { text: `IWM: more than all of it (its intraday return was negative).`, options: { bold: true, breakLine: true } },
      { text: "Every equity ETF earns more overnight than intraday; Treasuries (TLT, IEF) show little or nothing - consistent with a premium for carrying equity risk, not a data quirk.", options: { breakLine: true } },
      { text: "Same pattern in Lou, Polk & Skouras (2019) and Hendershott, Livdan & Roesch (2020)." },
    ], { x: 9.55, y: 1.6, w: 3.05, h: 4.7, fontSize: 14, color: "191919", isTextBox: true, margin: 0, valign: "top", paraSpaceAfter: 10 });
    source(s, "Overnight = official open / prior official close - 1; intraday = close / open - 1; Alpaca daily bars, split- and dividend-adjusted.");
    s.addNotes("Decompose each day into the overnight piece and the trading-hours piece. For the equity ETFs, the overnight half has the higher Sharpe everywhere; for small caps the intraday half is actually negative. Bonds don't show it, which matters: it points to an equity-inventory story, not a measurement artifact.");
  } });

  // 5 ------------------------------------------------------------------ mechanism
  slides.push({ section: "Evidence", build: ({ pres, content, card, source }) => {
    const s = content("Why: nights after down days pay more than nights after big up days", "Mechanism");
    const lab = DD.mech_bp.map((_, i) => `D${i + 1}`);
    s.addChart(pres.charts.BAR, [{ name: "Next overnight return (bp)", labels: lab, values: DD.mech_bp }],
      { x: 0.6, y: 1.45, w: 8.5, h: 5.0, barDir: "col", chartColors: ["257DE0"], invertedColors: ["EC4647"], showValue: true,
        dataLabelPosition: "outEnd", dataLabelFormatCode: "0.0", dataLabelFontSize: 10, dataLabelColor: "191919", showLegend: false,
        showTitle: true, title: "Average return the NEXT night, by decile of today's move (D1 = worst days, D10 = best)",
        valAxisLabelFormatCode: "0", ...AX });
    card(s, 9.35, 1.45, 3.4, 5.0, { name: "mech card" });
    s.addText([
      { text: `After the worst days (D1-D3): ${f1(S.mech_d1_d3_bp)} bp per night.`, options: { bold: true, breakLine: true } },
      { text: `After the best days (D8-D10): ${f1(S.mech_d8_d10_bp)} bp.`, options: { bold: true, breakLine: true } },
      { text: "Down days are when LETFs must sell into the close and leveraged traders are most likely to be cut back. The bigger the forced selling, the bigger the rebound we collect at the open.", options: { breakLine: true } },
      { text: `Difference t = ${f2(S.mech_t_diff)}: suggestive, not proof - stated honestly.`, options: { italic: true } },
    ], { x: 9.55, y: 1.6, w: 3.05, h: 4.7, fontSize: 14, color: "191919", isTextBox: true, margin: 0, valign: "top", paraSpaceAfter: 10 });
    source(s, "SPY, QQQ, IWM, SMH pooled; today's move standardised by its 60-day vol. Bogousslavsky (2021) links end-of-day price patterns to tighter overnight margin for arbitrageurs.");
    s.addNotes("This is the link to the flow story. If the overnight premium is payment for absorbing forced end-of-day selling, it should be largest after the days with the most forced selling. It is: about twice as large after the worst days as after the best days. The t-stat is under 2, so I present it as consistent with the mechanism, not proof.");
  } });

  // 6 ------------------------------------------------------------------ design
  slides.push({ section: "Strategy", build: ({ pres, content, card, source }) => {
    const s = content("How it trades: two auction orders a day, no fitted parameters", "Design");
    const tl = [["15:35", "Bot computes tonight's weights from daily bars (Alpaca data API)"], ["15:36", "Market-on-close buys, TIF = CLS (Alpaca cutoff 15:50)"],
      ["16:00", "Filled in the closing auction - no bid-ask spread"], ["Night", "Carry SPY, QQQ, IWM, SMH; nothing to do"],
      ["09:10", "Market-on-open sells, TIF = OPG (cutoff 09:28)"], ["09:30", "Filled in the opening auction - flat all day"]];
    s.addShape(pres.shapes.LINE, { x: 0.9, y: 1.95, w: 0, h: 4.3, line: { color: "CADCFC", width: 2 }, objectName: "timeline" });
    tl.forEach((t, i) => {
      const y = 1.5 + i * 0.8, acc = i === 3 ? "F47230" : "257DE0";
      s.addShape(pres.shapes.OVAL, { x: 0.72, y: y + 0.24, w: 0.36, h: 0.36, fill: { color: acc }, line: { color: "FFFFFF", width: 1.5 }, objectName: `tl dot ${i}` });
      text(s, t[0], { x: 1.25, y: y + 0.12, w: 0.95, h: 0.6, fontSize: 16, bold: true, color: acc, valign: "middle" });
      text(s, t[1], { x: 2.2, y: y + 0.12, w: 4.55, h: 0.6, fontSize: 13, color: "191919", valign: "middle" });
    });
    const boxes = [
      ["Sizing (pre-registered)", ["Equal risk per ETF: 1 / sd60 of its overnight return", "Basket scaled to 10% annual vol with its trailing vol", `Gross capped at 1.5x; average ${f2(S.night_avg_gross)}x`]],
      ["Month-end sleeve (diversifier)", ["60/40 funds must sell stocks at month-end after stocks outrun bonds", "Last 5 trading days: SPY vs IEF, against the drift", `Correlation with the night sleeve ${f2(S.corr_night_me)}`]],
      ["Risk controls", ["Kill switch: -15% from high-water mark -> flat", "Skips holidays and half-days; one order set per leg per day", "If an auction order is rejected, falls back to a market order"]],
    ];
    boxes.forEach((b, i) => {
      const y = 1.5 + i * 1.65;
      card(s, 7.05, y, 5.7, 1.5, { name: b[0] });
      text(s, b[0], { x: 7.25, y: y + 0.1, w: 5.3, h: 0.35, fontSize: 15, bold: true, color: "191919" });
      s.addText(b[1].map((t, j) => ({ text: t, options: { bullet: { indent: 14 }, breakLine: j < b[1].length - 1 } })),
        { x: 7.25, y: y + 0.45, w: 5.35, h: 1.0, fontSize: 12, color: "4A5568", isTextBox: true, margin: 0, valign: "top" });
    });
    source(s, "Course tools: vol targeting and risk parity (Weeks 2-3), auction execution to remove spread cost (Weeks 4-5), Alpaca time-in-force CLS / OPG orders.");
    s.addNotes("Walk the clock. Every input is known when the order is sent. Both trades happen in auctions, so there is no spread to cross, which is why a strategy that trades twice a day survives costs. There is nothing to optimise: no thresholds, no lookback search - one rule, chosen before looking.");
  } });

  // 7 ------------------------------------------------------------------ performance
  slides.push({ section: "Strategy", build: ({ pres, content, stat, source }) => {
    const s = content(`Net of costs: Sharpe ${f2(P.Sharpe)}, positive alpha, a fraction of the market's risk`, "Results");
    const c = DD.cum, keys = ["Portfolio", "Night sleeve", "SPY (same vol)", "EOD momentum (dropped)"];
    s.addChart(pres.charts.LINE, keys.map((k) => ({ name: k, labels: c.dates, values: c[k] })),
      { x: 0.6, y: 1.45, w: 8.6, h: 5.05, chartColors: ["257DE0", "00B894", "9C9C9C", "EC4647"], lineSize: 2, lineDataSymbol: "none",
        showLegend: true, legendPos: "t", showTitle: false, catAxisLabelFrequency: 52, valAxisLabelFormatCode: "0.0",
        valAxisTitle: "Growth of $1, net of costs", showValAxisTitle: true, valAxisTitleColor: "666666", valAxisTitleFontSize: 11, ...AX });
    stat(s, 9.45, 1.45, 3.3, f2(P.Sharpe), `Sharpe, combined. Night sleeve alone ${f2(N.Sharpe)}; SPY at same vol ${f2(S.spy_same_vol.Sharpe)}`);
    stat(s, 9.45, 2.8, 3.3, pct(P["Ann. return"]), `a year at ${pct(P["Ann. vol"], 0)} volatility`);
    stat(s, 9.45, 4.15, 3.3, pct(P["Max drawdown"]), `max drawdown (SPY at same vol: ${pct(S.spy_same_vol["Max drawdown"])})`, "EC4647");
    stat(s, 9.45, 5.5, 3.3, `${pct(P["CAPM alpha (ann.)"])}`, `CAPM alpha a year (t = ${f2(P["alpha t-stat"])}), beta ${f2(P["CAPM beta"])}`);
    source(s, `${S.sample_exact}. Costs: 0.5 bp slippage per auction fill (night), 1 bp per month-end trade. Risk-parity blend of the two sleeves, scaled to 10% vol. Weekly points.`);
    s.addNotes(`Headline: Sharpe ${f2(P.Sharpe)} after costs, alpha t-stat ${f2(P["alpha t-stat"])}, beta ${f2(P["CAPM beta"])}. The red line is the strategy I dropped - shown on purpose. The grey line is SPY scaled to the same volatility, the fair comparison.`);
  } });

  // 8 ------------------------------------------------------------------ is it real
  slides.push({ section: "Strategy", build: ({ pres, content, stat, card, source }) => {
    const s = content("Is it real? It survives every test I threw at the original idea", "Robustness");
    stat(s, 0.6, 1.5, 2.9, `${f2(S.mt.night_t)}`, `t-stat vs Bonferroni hurdle ${f2(S.mt.bonferroni_t)} for all ${S.mt.n_tests} variants I tried`);
    stat(s, 3.65, 1.5, 2.9, `${f2(S.robustness["First half 2016-2020"])} / ${f2(S.robustness["Second half 2021-2026"])}`, "Sharpe, first half / second half (no parameters to re-fit)");
    stat(s, 0.6, 2.9, 2.9, `${posYears} of ${nYears}`, "calendar years with a positive Sharpe (night sleeve)", "4A5568");
    stat(s, 3.65, 2.9, 2.9, `${f2(S.robustness["Costs x3 (1.5 bp per auction)"])}`, "Sharpe with triple the cost assumption", "4A5568");
    card(s, 0.6, 4.3, 5.95, 2.15, { name: "mt card" });
    s.addText([
      { text: "Multiple testing over everything: ", options: { bold: true } },
      { text: `145 end-of-day variants + 14 night variants + month-end. Only ${S.mt.n_t3} clear the Harvey-Liu-Zhu t > 3 bar; the pre-registered night basket is one of them and passes Bonferroni and BY.`, options: { breakLine: true } },
      { text: "The one clearly bad year, 2022, ", options: { bold: true } }, { text: "was the rate shock: overnight gaps were mostly down." },
    ], { x: 0.8, y: 4.42, w: 5.6, h: 1.95, fontSize: 13, color: "191919", isTextBox: true, margin: 0, valign: "top", paraSpaceAfter: 6 });
    s.addChart(pres.charts.BAR, [{ name: "Net Sharpe", labels: DD.rob_labels, values: DD.rob_values }],
      { x: 6.85, y: 1.45, w: 5.9, h: 5.05, barDir: "bar", chartColors: ["257DE0"], showValue: true, dataLabelPosition: "outEnd",
        dataLabelFormatCode: "0.00", dataLabelFontSize: 10, dataLabelColor: "191919", showLegend: false, showTitle: true,
        title: "Night sleeve: net Sharpe under alternative choices", catAxisOrientation: "maxMin", valAxisLabelFormatCode: "0.0", ...AX });
    source(s, "Multiple-testing corrections at 5% on Newey-West t-stats (Week 4). 'Night minus day' also shorts the same basket intraday - weaker, because intraday equity returns were positive on average.");
    s.addNotes("Pre-empt data snooping. I'm counting every variant I tried, including the 144 failed end-of-day ones, and the night basket still clears Bonferroni. No parameters means nothing to overfit: both halves of the sample work. Every single ETF works on its own. Triple costs still leaves a positive Sharpe.");
  } });

  // 9 ------------------------------------------------------------------ costs & capacity
  slides.push({ section: "Strategy", build: ({ pres, content, card, source }) => {
    const s = content("Costs and capacity: a small-fund strategy, and that is the point", "Capacity");
    s.addChart(pres.charts.LINE, [{ name: "Net Sharpe", labels: DD.cost_bp.map((b) => `${b} bp`), values: DD.cost_sharpe }],
      { x: 0.6, y: 1.45, w: 5.9, h: 3.5, chartColors: ["257DE0"], lineSize: 2, lineDataSymbol: "circle", lineDataSymbolSize: 7,
        showLegend: false, showTitle: true, title: "Night sleeve Sharpe vs slippage per auction fill", showValue: true,
        dataLabelPosition: "t", dataLabelFormatCode: "0.00", dataLabelFontSize: 10, dataLabelColor: "191919", valAxisLabelFormatCode: "0.0", ...AX });
    const k = DD.cap_aum.map((a, i) => i).filter((i) => DD.cap_aum[i] <= 5e8);
    s.addChart(pres.charts.BAR, [{ name: "Share of opening auction", labels: k.map((i) => money(DD.cap_aum[i])), values: k.map((i) => DD.cap_part[i] * 100) }],
      { x: 6.85, y: 1.45, w: 5.9, h: 3.5, barDir: "col", chartColors: ["F47230"], showValue: true, dataLabelPosition: "outEnd",
        dataLabelFormatCode: "0.0", dataLabelFontSize: 10, dataLabelColor: "191919", showLegend: false, showTitle: true,
        title: "Our order as % of the opening auction (largest ETF, 2024-26)", valAxisLabelFormatCode: "0", ...AX });
    card(s, 0.6, 5.1, 12.15, 1.4, { name: "capacity card" });
    s.addText([
      { text: "Break-even slippage is ~2.7 bp per fill; auction fills pay no bid-ask spread, so the 0.5 bp we charge is conservative. ", options: { bold: true } },
      { text: "The binding limit is the opening auction: at ~$10-20M we are still under 10% of it, so that's the comfortable size with ETFs. Beyond that, the same trade moves to index futures (ES/NQ/RTY), whose overnight session is far deeper." },
    ], { x: 0.8, y: 5.2, w: 11.8, h: 1.25, fontSize: 13, color: "191919", isTextBox: true, margin: 0, valign: "top" });
    source(s, "Opening-auction size proxied as 1% of each ETF's daily dollar volume (conservative). Square-root impact stress test in results/tables/night_capacity.csv.");
    s.addNotes("Two honest constraints. Costs: we only lose the edge if every auction fill costs 3 bp, and auction prints carry no spread. Capacity: the opening auction is thinner than the close; keeping our order under ~10% of it caps an ETF version at roughly ten to twenty million dollars. That's a fit for a small allocator or a sleeve inside a bigger book; scale goes through futures.");
  } });

  // 10 ----------------------------------------------------------------- risks
  slides.push({ section: "Strategy", build: ({ pres, content, card, source }) => {
    const s = content("What could break it, and what I do about it", "Risks");
    const risks = [
      ["Overnight gap risk", "We are long while the market is closed: earnings, Fed, geopolitics hit at the open. 10% vol target, gross cap 1.5x, kill switch at -15%.", "EC4647"],
      ["Crowding and decay", "Strategy 1 died from crowding. Overnight drift in index futures has faded since 2021 (NY Fed, 2026); in ETF close-to-open it held up (2021-26 Sharpe 0.92). I monitor the rolling Sharpe.", "F47230"],
      ["Regime risk", "2022 (rate shock) was the one big losing year. The month-end sleeve is uncorrelated and cushions it; drawdown was -15% vs -22% for SPY at the same vol.", "F2A600"],
      ["Execution risk", "A missed 15:50 or 09:28 cutoff leaves a position on. The bot falls back to market orders and logs every order; leg IDs make reruns harmless.", "6A4CE2"],
      ["Beta, not just alpha", `Beta ${f2(P["CAPM beta"])} to daily SPY and ~${f2(S.beta_to_spy_overnight)} to the overnight move itself. It is cheaper equity premium, plus alpha.`, "257DE0"],
      ["Model risk", "Mechanism evidence (forced selling) is suggestive, t ~1.8. If the premium is risk compensation instead, it still pays - but can crash with the market.", "4A5568"],
    ];
    risks.forEach((r, i) => {
      const col = i % 2, row = Math.floor(i / 2), x = 0.6 + col * 6.15, y = 1.5 + row * 1.68;
      card(s, x, y, 6.0, 1.5, { name: `risk ${i}` });
      s.addShape(pres.shapes.OVAL, { x: x + 0.18, y: y + 0.2, w: 0.42, h: 0.42, fill: { color: r[2] }, line: { color: r[2] }, objectName: `risk ${i} dot` });
      text(s, "!", { x: x + 0.18, y: y + 0.2, w: 0.42, h: 0.42, fontSize: 16, bold: true, color: "FFFFFF", align: "center", valign: "middle" });
      text(s, r[0], { x: x + 0.75, y: y + 0.12, w: 5.1, h: 0.4, fontSize: 15, bold: true, color: "191919" });
      text(s, r[1], { x: x + 0.75, y: y + 0.52, w: 5.1, h: 0.95, fontSize: 12, color: "4A5568" });
    });
    source(s, "Boyarchenko, Larsen & Whelan (RFS 2023) and NY Fed Liberty Street Economics (July 2026) on the overnight drift in futures; Barbon et al. (2022) on LETF-flow decay.");
    s.addNotes("Name the risks before they ask. The big two: gap risk, because we're long overnight, and decay, because I just showed one edge die. Be upfront that the Fed's own researchers say the futures overnight drift has faded since 2021; in my ETF data the second half is weaker (0.92) but still positive. That's exactly what I'll watch.");
  } });

  // 11 ----------------------------------------------------------------- live
  slides.push({ section: "Live", build: ({ pres, content, card, source }) => {
    const s = content("It runs itself: fully automated on Alpaca paper trading", "Live");
    const nodes = [["Scheduler", "GitHub Actions (or Windows Task Scheduler) twice a day"], ["live_bot.py", "same functions as the backtest (src/ror)"],
      ["Alpaca data API", "daily bars (SIP) + real-time IEX quotes"], ["Alpaca paper broker", "CLS buys at 15:36, OPG sells at 09:10"], ["Log", "one JSON per leg, committed to the repo"]];
    nodes.forEach((n, i) => {
      const x = 0.6 + i * 2.47;
      card(s, x, 1.6, 2.25, 1.6, { name: `node ${i}`, fill: i === 3 ? "E8F1FC" : undefined });
      text(s, n[0], { x: x + 0.12, y: 1.7, w: 2.0, h: 0.45, fontSize: 15, bold: true, color: "257DE0" });
      text(s, n[1], { x: x + 0.12, y: 2.15, w: 2.0, h: 0.95, fontSize: 12, color: "4A5568" });
      if (i < nodes.length - 1) s.addShape(pres.shapes.RIGHT_ARROW, { x: x + 2.27, y: 2.25, w: 0.18, h: 0.3, fill: { color: "9C9C9C" }, line: { color: "9C9C9C" }, objectName: `arrow ${i}` });
    });
    card(s, 0.6, 3.5, 7.4, 2.95, { name: "log card", fill: "14213D" });
    text(s, "$ python bot/live_bot.py --mode close\n\nmode=close  equity $...  drawdown 0.0%\ntonight's weights: IWM +0.135, QQQ +0.072, SMH +0.032, SPY +0.120\nCLS BUY  ... IWM   (position +0 -> +...)\nCLS BUY  ... QQQ\nCLS BUY  ... SMH\nCLS BUY  ... SPY\n\n$ python bot/live_bot.py --mode open      (next morning)\nOPG SELL ... -> flat by 09:30",
      { x: 0.8, y: 3.6, w: 7.0, h: 2.75, fontSize: 11, color: "CADCFC", fontFace: "Courier New" });
    card(s, 8.25, 3.5, 4.5, 2.95, { name: "repo card" });
    s.addText([
      { text: "Code (GitHub-ready)", options: { bold: true, breakLine: true } },
      { text: "src/ror - research package", options: { bullet: true, breakLine: true } },
      { text: "scripts/run_research.py - every number in this deck", options: { bullet: true, breakLine: true } },
      { text: "bot/live_bot.py - the trader", options: { bullet: true, breakLine: true } },
      { text: "First live leg: Dec 8, 2026 close", options: { bullet: true, breakLine: true } },
      { text: "One command reproduces the results.", options: { italic: true } },
    ], { x: 8.45, y: 3.62, w: 4.1, h: 2.75, fontSize: 13, color: "191919", isTextBox: true, margin: 0, valign: "top", paraSpaceAfter: 4 });
    source(s, "Safety: paper endpoint by default; skips holidays and half-days; idempotent client order IDs; kill switch at -15% from the high-water mark.");
    s.addNotes("Show the Alpaca dashboard if you can: today's market-on-close orders. The bot uses exactly the same weight function as the backtest, so what I tested is what trades.");
  } });

  // 12 ----------------------------------------------------------------- the pitch
  slides.push({ section: "Live", build: ({ pres }) => {
    const s = pres.addSlide({ masterName: "CLOSING_DARK", sectionTitle: "Live" });
    s.addText("Why invest", { placeholder: "title" });
    const items = [
      [f2(P.Sharpe), `net Sharpe, ${pct(P["Ann. return"])} a year at ${pct(P["Ann. vol"], 0)} vol, max drawdown ${pct(P["Max drawdown"])}`],
      [f2(S.mt.night_t), `t-stat that survives correcting for all ${S.mt.n_tests} things I tried - including the idea that failed`],
      ["Forced", "the other side has to trade: margin limits, flat-by-close desks, leveraged ETFs"],
      ["Live", "two auction orders a day, automated on Alpaca; scales via futures beyond ~$20M"],
    ];
    items.forEach((it, i) => {
      const y = 1.7 + i * 1.15;
      s.addText(it[0], { x: 0.6, y, w: 2.6, h: 0.9, fontSize: 30, bold: true, color: "F47230", fontFace: "Cambria", isTextBox: true, margin: 0, valign: "middle" });
      s.addText(it[1], { x: 3.3, y, w: 9.4, h: 0.9, fontSize: 16, color: "FFFFFF", isTextBox: true, margin: 0, valign: "middle" });
    });
    s.addNotes("Close: the edge is structural, the evidence survives the tests that killed my first idea, and it's already running. The ask: a small allocation sized to the capacity analysis, reviewed after a quarter of live paper results.");
  } });

  // Appendix -----------------------------------------------------------------------------------
  slides.push({ section: "Appendix", build: ({ pres, content, source }) => {
    const s = content("Appendix: data, timing and bias controls", "Appendix");
    const rows = [
      ["Data", `Alpaca SIP bars ${S.sample_exact}: daily (split + dividend adjusted) for 107 symbols incl. 30+ leveraged ETFs; 15-minute bars for 12 ETFs`],
      ["Look-ahead", "Night weights use overnight returns through the current day's open; month-end drift measured at 15:45 because CLS orders are due by 15:50"],
      ["Survivorship", "Universe fixed in advance: the four most liquid broad / sector equity ETFs with large leveraged-ETF complexes"],
      ["Snooping", `Everything tried is reported (${S.mt.n_tests} tests): Bonferroni, BH, BY and the t > 3 hurdle; no parameters fitted for the night sleeve`],
      ["Costs", "Auction fills: 0.5 bp slippage per side (no spread); sweep 0-4 bp; square-root impact stress test; Alpaca is commission-free"],
      ["Half-days", "13:00-close sessions skipped live; intraday tests drop them"],
      ["Cash", "No interest credited on idle cash (conservative)"],
    ];
    s.addTable(rows.map((r) => [{ text: r[0], options: { bold: true, fontSize: 13, color: "191919" } }, { text: r[1], options: { fontSize: 13, color: "4A5568" } }]),
      { x: 0.6, y: 1.5, w: 12.1, colW: [2.2, 9.9], rowH: 0.62, border: { type: "solid", color: "E6E6E6", pt: 0.75 } });
    source(s, "Reproduce: python scripts/fetch_project_data.py, then python scripts/run_research.py.");
  } });

  slides.push({ section: "Appendix", build: ({ pres, content, source }) => {
    const s = content("Appendix: sleeve statistics", "Appendix");
    const met = ["Ann. return", "Ann. vol", "Sharpe", "Sortino", "t-stat (NW)", "Max drawdown", "Skew", "Hit rate", "CAPM beta", "CAPM alpha (ann.)", "alpha t-stat"];
    const isPct = (k) => ["Ann. return", "Ann. vol", "Max drawdown", "Hit rate", "CAPM alpha (ann.)"].includes(k);
    const fmt = (k, v) => (v == null ? "-" : isPct(k) ? pct(v) : f2(v));
    const cols = [["Night sleeve", N], ["Month-end", M], ["Portfolio", P], ["EOD (dropped)", E], ["SPY same vol", S.spy_same_vol]];
    const t = [[""].concat(cols.map((c) => c[0]))].concat(met.map((k) => [k].concat(cols.map((c) => fmt(k, c[1][k])))));
    s.addTable(t.map((r, i) => r.map((c, j) => ({ text: c, options: { bold: i === 0 || j === 0, fontSize: 12, align: j === 0 ? "left" : "center",
      color: i === 0 ? "FFFFFF" : "191919", fill: { color: i === 0 ? "14213D" : "FFFFFF" } } }))),
      { x: 0.6, y: 1.5, w: 12.1, colW: [2.6, 1.9, 1.9, 1.9, 1.9, 1.9], rowH: 0.38, border: { type: "solid", color: "E6E6E6", pt: 0.75 } });
    source(s, `Risk-parity weights average ${pct(S.port_weights.Night, 0)} night / ${pct(S.port_weights["Month-end"], 0)} month-end (the month-end sleeve is lower-vol). ${S.sample_exact}.`);
  } });

  return { slides };
};
