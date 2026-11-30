/* Build reports/PulseIQ_Presentation.pptx  (pptxgenjs, structured deck: theme + layouts + sections)
   Run:  python scripts/export_deck_data.py && python scripts/report_charts.py && node scripts/build_pptx.js */
const path = require("path");
const fs = require("fs");
const pptxgen = require("pptxgenjs");
const React = require("react");
const ReactDOMServer = require("react-dom/server");
const sharp = require("sharp");
const fa = require("react-icons/fa");
const { applyTheme } = require("/mnt/skills/public/pptx/scripts/apply_theme.js");

const ROOT = path.resolve(__dirname, "..");
const D = JSON.parse(fs.readFileSync(path.join(ROOT, "reports", "deck_data.json"), "utf8"));
const F = D.F, N = F.national, I = F.integrity;
const FIG = (n) => path.join(ROOT, "reports", "figs", n + ".png");
const LOGO = path.join(ROOT, "assets", "logo_icon.png");

const THEME = {
  name: "PulseIQ", headFontFace: "Calibri", bodyFontFace: "Calibri",
  colors: { dk1: "0B0F1E", lt1: "FFFFFF", dk2: "1B2447", lt2: "F1F3FF", accent1: "7B5CFF", accent2: "0BB5D6",
            accent3: "14B88A", accent4: "E8A400", accent5: "E0476B", accent6: "6B7399", hlink: "7B5CFF", folHlink: "6B7399" },
};
const HEX = { ink: "0B0F1E", navy: "1B2447", soft: "F1F3FF", vio: "7B5CFF", cya: "0BB5D6", mint: "14B88A", amb: "E8A400", ros: "E0476B", mut: "6B7399", grid: "DDE1F3" };

const pres = new pptxgen();
pres.layout = "LAYOUT_WIDE"; // 13.33 x 7.5
pres.theme = { headFontFace: THEME.headFontFace, bodyFontFace: THEME.bodyFontFace };
pres.title = "PulseIQ - India's Digital Payments Intelligence";
pres.author = "PulseIQ";
const C = pres.SchemeColor;

// ---------- layouts ----------
pres.defineSlideMaster({
  title: "TITLE_DARK", background: { color: HEX.ink },
  objects: [{ placeholder: { options: { name: "title", type: "title", x: 0.8, y: 2.55, w: 8.2, h: 1.6, fontSize: 46, bold: true, color: C.background1, margin: 0, valign: "top", align: "left" }, text: "" } },
            { placeholder: { options: { name: "body", type: "body", x: 0.8, y: 4.3, w: 8.2, h: 1.0, fontSize: 18, color: C.accent6, margin: 0, valign: "top", align: "left" }, text: "" } }],
});
pres.defineSlideMaster({
  title: "CONTENT", background: { color: "FFFFFF" }, margin: [0.5, 0.6, 0.55, 0.6],
  objects: [{ placeholder: { options: { name: "title", type: "title", x: 0.6, y: 0.4, w: 12.1, h: 0.9, fontSize: 32, bold: true, color: C.text2, margin: 0, valign: "top", align: "left" }, text: "" } },
            { text: { text: "PulseIQ · India's Digital Payments Intelligence", options: { x: 0.6, y: 7.05, w: 6, h: 0.3, fontSize: 10, color: C.accent6, margin: 0 } } }],
  slideNumber: { x: 12.2, y: 7.05, w: 0.6, h: 0.3, fontSize: 10, color: C.accent6, align: "right" },
});
pres.defineSlideMaster({
  title: "CLOSE_DARK", background: { color: HEX.navy },
  objects: [{ placeholder: { options: { name: "title", type: "title", x: 0.8, y: 0.6, w: 11.7, h: 0.9, fontSize: 36, bold: true, color: C.background1, margin: 0, valign: "top", align: "left" }, text: "" } }],
  slideNumber: { x: 12.2, y: 7.05, w: 0.6, h: 0.3, fontSize: 10, color: C.accent6, align: "right" },
});

// ---------- helpers ----------
async function icon(Comp, hex, px = 256) {
  const svg = ReactDOMServer.renderToStaticMarkup(React.createElement(Comp, { color: "#" + hex, size: String(px) }));
  const buf = await sharp(Buffer.from(svg)).png().toBuffer();
  return "image/png;base64," + buf.toString("base64");
}
const pct = (x, d = 0) => (x * 100).toFixed(d) + "%";
function stat(s, x, y, w, big, label, colorScheme, name) {
  const fs = big.length <= 8 ? 48 : big.length <= 11 ? 36 : 28;     // shrink long values so they never wrap
  s.addText(big, { x, y, w, h: 0.95, fontSize: fs, bold: true, color: colorScheme, margin: 0, valign: "bottom", objectName: name + " value" });
  s.addText(label, { x, y: y + 1.0, w, h: 0.6, fontSize: 14, color: C.accent6, margin: 0, valign: "top", objectName: name + " label" });
}
function card(s, x, y, w, h, head, body, name, fill = C.background2, headColor = C.text2) {
  s.addShape(pres.ShapeType.roundRect, { x, y, w, h, fill: { color: fill }, rectRadius: 0.12, line: { color: fill, width: 0 }, objectName: name + " card" });
  s.addText(head, { x: x + 0.25, y: y + 0.18, w: w - 0.5, h: 0.5, fontSize: 18, bold: true, color: headColor, margin: 0, valign: "top", objectName: name + " head" });
  s.addText(body, { x: x + 0.25, y: y + 0.72, w: w - 0.5, h: h - 0.9, fontSize: 14, color: C.text1, margin: 0, valign: "top", objectName: name + " body" });
}
const chartBase = () => ({
  catAxisLabelColor: HEX.mut, valAxisLabelColor: HEX.mut, catAxisLabelFontSize: 11, valAxisLabelFontSize: 11,
  catAxisLabelFontFace: "+mn-lt", valAxisLabelFontFace: "+mn-lt", valGridLine: { color: HEX.grid, size: 0.75 }, catGridLine: { style: "none" },
  legendFontSize: 12, legendColor: HEX.navy, legendFontFace: "+mn-lt", dataLabelFontSize: 11, dataLabelColor: HEX.navy, dataLabelFontFace: "+mn-lt",
  titleFontFace: "+mn-lt", titleColor: HEX.navy, titleFontSize: 14,
});
function title(s, t) { s.addText(t, { placeholder: "title" }); }
async function fit(file, x, y, maxW, maxH) {            // keep the PNG's true aspect ratio
  const m = await sharp(file).metadata(); const r = m.width / m.height;
  let w = maxW, h = w / r; if (h > maxH) { h = maxH; w = h * r; }
  return { path: file, x, y, w, h };
}
let slideNo = 0;
function addContent(sectionTitle, titleText, notes) {
  const s = pres.addSlide({ masterName: "CONTENT", sectionTitle });
  title(s, titleText);
  if (notes) s.addNotes(notes);
  slideNo++;
  return s;
}

(async () => {
  const ic = {
    db: await icon(fa.FaDatabase, "FFFFFF"), chart: await icon(fa.FaChartLine, "FFFFFF"), map: await icon(fa.FaMapMarkedAlt, "FFFFFF"),
    file: await icon(fa.FaFilePdf, "FFFFFF"), code: await icon(fa.FaCode, "FFFFFF"), bi: await icon(fa.FaChartBar, "FFFFFF"),
    warn: await icon(fa.FaExclamationTriangle, "FFFFFF"), check: await icon(fa.FaCheckCircle, "FFFFFF"), mobile: await icon(fa.FaMobileAlt, "FFFFFF"),
    store: await icon(fa.FaStore, "FFFFFF"), users: await icon(fa.FaUsers, "FFFFFF"), sql: await icon(fa.FaTerminal, "FFFFFF"),
  };
  const bubble = (s, x, y, d, accent, img, name) => {
    s.addShape(pres.ShapeType.ellipse, { x, y, w: d, h: d, fill: { color: accent }, line: { color: accent, width: 0 }, objectName: name + " badge" });
    s.addImage({ data: img, x: x + d * 0.25, y: y + d * 0.25, w: d * 0.5, h: d * 0.5, objectName: name + " icon", altText: name });
  };

  // 1 ── Title
  pres.addSection({ title: "Opening" });
  let s = pres.addSlide({ masterName: "TITLE_DARK", sectionTitle: "Opening" });
  s.addImage({ path: LOGO, x: 0.8, y: 0.8, w: 1.3, h: 1.3, altText: "PulseIQ logo", objectName: "logo" });
  s.addText([{ text: "Pulse", options: { color: C.background1 } }, { text: "IQ", options: { color: C.accent2 } }], { x: 2.35, y: 0.95, w: 5, h: 1.0, fontSize: 44, bold: true, margin: 0, objectName: "wordmark" });
  s.addText("India's Digital Payments Intelligence", { placeholder: "title" });
  s.addText("What five years of PhonePe Pulse data say about growth, geography and behaviour - and why", { placeholder: "body" });
  s.addText("SQL  ·  Power BI  ·  Streamlit  ·  Business insights", { x: 0.8, y: 6.5, w: 8, h: 0.4, fontSize: 14, color: C.accent2, margin: 0, objectName: "tools line" });
  s.addShape(pres.ShapeType.ellipse, { x: 9.6, y: 1.2, w: 5.2, h: 5.2, fill: { color: C.accent1, transparency: 70 }, line: { color: C.accent1, width: 0 }, objectName: "glow 1" });
  s.addShape(pres.ShapeType.ellipse, { x: 8.2, y: 3.6, w: 3.4, h: 3.4, fill: { color: C.accent2, transparency: 82 }, line: { color: C.accent2, width: 0 }, objectName: "glow 2" });
  s.addNotes("Welcome. PulseIQ turns five years of PhonePe Pulse data into decisions: a SQL analysis, a Streamlit dashboard, a Power BI model and this story.");

  // 2 ── What we built
  pres.addSection({ title: "Context" });
  s = addContent("Context", "One question, four deliverables", "The brief asked for a live geo dashboard with 10+ dropdowns, KPIs, growth rates and insights. We built all of it - and went further with a SQL playground and a data-integrity check.");
  const dl = [["38", "SQL queries", "CTEs, window functions, CAGR, anomaly detection", ic.sql, C.accent1], ["13", "dashboard dropdowns", "year to data-view; brief needed 10", ic.map, C.accent2],
              ["10", "Streamlit pages", "geo map, trends, SQL playground, insights", ic.chart, C.accent3], ["20", "page PDF + this deck", "13 insights: evidence, why, so-what", ic.file, C.accent4]];
  dl.forEach(([big, lab, sub, img, col], i) => {
    const x = 0.6 + i * 3.1;
    s.addShape(pres.ShapeType.roundRect, { x, y: 1.7, w: 2.85, h: 3.3, fill: { color: C.background2 }, rectRadius: 0.12, line: { color: C.background2, width: 0 }, objectName: `deliverable ${i + 1} card` });
    bubble(s, x + 0.3, 1.95, 0.75, col, img, `deliverable ${i + 1}`);
    s.addText(big, { x: x + 0.3, y: 2.85, w: 2.3, h: 0.9, fontSize: 48, bold: true, color: C.text2, margin: 0, objectName: `deliverable ${i + 1} number` });
    s.addText(lab, { x: x + 0.3, y: 3.75, w: 2.3, h: 0.4, fontSize: 16, bold: true, color: C.text1, margin: 0, objectName: `deliverable ${i + 1} label` });
    s.addText(sub, { x: x + 0.3, y: 4.15, w: 2.3, h: 0.7, fontSize: 12, color: C.accent6, margin: 0, valign: "top", objectName: `deliverable ${i + 1} sub` });
  });
  s.addText("Plus: Power BI pack (theme, 40+ DAX measures, Power Query, build guide), logo, read-only SQL sandbox and 23 unit tests.", { x: 0.6, y: 5.4, w: 12.1, h: 0.5, fontSize: 16, color: C.text1, margin: 0, objectName: "extras line" });

  // 3 ── Data & method
  s = addContent("Context", "From six CSVs to a trusted star schema", "Every step is reproducible: python -m etl.preprocess builds the database and runs 18 validation checks.");
  const steps = [["6 raw CSVs", "aggregated, map, top × transaction & user"], ["Clean", "slugs → names, district keys, surrogate keys"], ["Star schema", "2 dimensions + 6 facts + 9 views"], ["38 SQL queries", "KPIs, geography, mix, devices, integrity"], ["Dashboard + BI", "Streamlit, Power BI, PDF, deck"]];
  steps.forEach(([h, b2], i) => {
    const x = 0.6 + i * 2.45;
    s.addShape(pres.ShapeType.roundRect, { x, y: 1.8, w: 2.2, h: 2.2, fill: { color: i === 2 ? C.accent1 : C.background2 }, rectRadius: 0.12, line: { color: C.background2, width: 0 }, objectName: `step ${i + 1} card` });
    s.addText(h, { x: x + 0.15, y: 1.95, w: 1.9, h: 0.5, fontSize: 18, bold: true, color: i === 2 ? C.background1 : C.text2, margin: 0, objectName: `step ${i + 1} head` });
    s.addText(b2, { x: x + 0.15, y: 2.5, w: 1.9, h: 1.3, fontSize: 14, color: i === 2 ? C.background1 : C.text1, margin: 0, valign: "top", objectName: `step ${i + 1} body` });
  });
  stat(s, 0.6, 4.5, 3.6, "18 / 18", "automated validation checks pass", C.accent3, "checks");
  stat(s, 4.6, 4.5, 3.6, "0", "mismatches between aggregated and district totals", C.accent3, "recon");
  stat(s, 8.6, 4.5, 4.2, "1 gap", "brand data ends 2022 Q1 - disclosed, not hidden", C.accent4, "gap");

  // 4 ── Headline growth (native chart)
  pres.addSection({ title: "Findings" });
  s = addContent("Findings", "Value grew 40× in five years", "Quarterly value on PhonePe went from about 0.17 lakh crore to 18.9 lakh crore.");
  s.addChart(pres.charts.BAR, [{ name: "₹ lakh crore per quarter", labels: D.quarters, values: D.value_lcr }], {
    x: 0.6, y: 1.5, w: 8.4, h: 5.3, ...chartBase(), barDir: "col", chartColors: [HEX.vio], showLegend: false, showTitle: true, title: "Transaction value per quarter (₹ lakh crore)",
    catAxisLabelRotate: 315, catAxisLabelFontSize: 10, valAxisLabelFormatCode: "0", barGapWidthPct: 40 });
  stat(s, 9.5, 1.6, 3.4, `${N.value_multiple.toFixed(1)}×`, "value 2018 → 2022", C.accent1, "multiple");
  stat(s, 9.5, 3.3, 3.4, pct(N.cagr_value, 0), "compound annual growth", C.accent2, "cagr");
  stat(s, 9.5, 5.0, 3.4, `₹${(N.value_cr_2022 / 1e5).toFixed(1)}L Cr`, "transacted in 2022", C.accent3, "v22");

  // 5 ── Usage-led (log line chart)
  s = addContent("Findings", "Growth is usage-led, not user-led", "Users grew about 4x; transactions per user rose almost 10x. Ticket size barely moved.");
  const idx = (arr) => arr.map((v) => +(v / arr[0]).toFixed(2));
  s.addChart(pres.charts.LINE, [
    { name: "Transactions", labels: D.quarters, values: idx(D.txn_b) }, { name: "Registered users", labels: D.quarters, values: idx(D.users_m) }, { name: "Avg ticket", labels: D.quarters, values: idx(D.ticket) }],
    { x: 0.6, y: 1.5, w: 8.2, h: 5.3, ...chartBase(), chartColors: [HEX.vio, HEX.mint, HEX.amb], lineSize: 3, lineDataSymbolSize: 5, showLegend: true, legendPos: "b",
      valAxisLogScaleBase: 10, showTitle: true, title: "Index, 2018 Q1 = 1 (log scale)", catAxisLabelRotate: 315, catAxisLabelFontSize: 10 });
  stat(s, 9.3, 1.6, 3.6, `${N.txn_per_user_q_2018Q1.toFixed(1)} → ${N.txn_per_user_q_2022Q4.toFixed(1)}`, "transactions per user per quarter", C.accent1, "engage");
  stat(s, 9.3, 3.3, 3.6, `${N.users_multiple.toFixed(1)}×`, "registered users (434 M)", C.accent3, "users");
  stat(s, 9.3, 5.0, 3.6, pct(N.cagr_ticket, 1), "ticket-size CAGR", C.accent4, "ticket");

  // 6 ── COVID
  s = addContent("Findings", "COVID cost one quarter, then accelerated the shift", "2020 Q2 was the only quarterly decline in five years. The rebound was +40%.");
  const q = D.quarters.slice(1), qc = D.qoq_count.slice(1);
  s.addChart(pres.charts.BAR, [{ name: "QoQ transaction growth %", labels: q, values: qc }], {
    x: 0.6, y: 1.5, w: 8.4, h: 5.3, ...chartBase(), barDir: "col", chartColors: [HEX.cya], invertedColors: [HEX.ros], showLegend: false, showTitle: true,
    title: "Quarter-on-quarter transaction growth (%)", catAxisLabelRotate: 315, catAxisLabelFontSize: 10, valAxisLabelFormatCode: "0", barGapWidthPct: 40 });
  stat(s, 9.5, 1.6, 3.4, pct(F.covid.qoq, 1), `${F.covid.period}: the only decline`, C.accent5, "dip");
  stat(s, 9.5, 3.3, 3.4, "+" + pct(F.covid.rebound, 0), "rebound the next quarter", C.accent3, "rebound");
  s.addText("Why: lockdowns cut P2P and in-store spend but pushed contactless QR and bill payments - a habit shift that never reversed.", { x: 9.5, y: 5.0, w: 3.4, h: 1.6, fontSize: 14, color: C.text1, margin: 0, valign: "top", objectName: "covid why" });

  // 7 ── Mix flip
  s = addContent("Findings", "Merchant payments now outnumber everything else", "Recharges fell from 37% to 9% of transactions; merchant payments rose from 10% to 53%.");
  const yrs = ["2018", "2019", "2020", "2021", "2022"];
  s.addChart(pres.charts.BAR, Object.entries(D.mix_count).map(([k, v]) => ({ name: k, labels: yrs, values: v })), {
    x: 0.6, y: 1.5, w: 8.4, h: 5.3, ...chartBase(), barDir: "col", barGrouping: "percentStacked", chartColors: [HEX.vio, HEX.cya, HEX.amb, HEX.ros, HEX.mut],
    showLegend: true, legendPos: "b", showValue: true, dataLabelPosition: "ctr", dataLabelColor: "FFFFFF", dataLabelFormatCode: "0", showTitle: true, title: "Share of transactions by payment type (%)" });
  const tk = D.ticket_by_type_2022;
  stat(s, 9.5, 1.6, 3.4, "53%", "of transactions are merchant payments", C.accent2, "m");
  stat(s, 9.5, 3.3, 3.4, "78%", "of value is still P2P", C.accent1, "p");
  s.addText(`Ticket: P2P ₹${tk["Peer-to-peer payments"].toLocaleString()} vs merchant ₹${tk["Merchant payments"]} - ~6× apart. P2P carries the value, merchants the frequency.`, { x: 9.5, y: 5.0, w: 3.4, h: 1.6, fontSize: 14, color: C.text1, margin: 0, valign: "top", objectName: "ticket note" });

  // 8 ── Ticket decomposition
  const T = F.ticket_decomp;
  s = addContent("Findings", "Average ticket fell 9% - mostly a mix effect", "Do not read a falling blended ticket as weaker consumer spending.");
  s.addImage({ ...(await fit(FIG("04_ticket"), 0.6, 1.5, 7.4, 4.2)), altText: "Waterfall of ticket decline", objectName: "ticket waterfall" });
  stat(s, 8.6, 1.6, 4.2, `${(T.mix_share_of_decline * 100).toFixed(0)}%`, "of the decline is mix shift to small merchant payments", C.accent5, "mix");
  stat(s, 8.6, 3.5, 4.2, `₹${T.ticket_2021.toFixed(0)} → ₹${T.ticket_2022.toFixed(0)}`, "average ticket 2021 → 2022", C.accent1, "t");
  s.addText("So what: track a mix-adjusted ticket and value per active user, not the raw average.", { x: 0.6, y: 5.9, w: 7.4, h: 0.8, fontSize: 16, bold: true, color: C.text2, margin: 0, objectName: "ticket sowhat" });

  // 9 ── Geography tile map
  pres.addSection({ title: "Geography" });
  s = addContent("Geography", "Telangana is #1 - until two districts are removed", "The tile map shows the share of 2022 value. On the left, raw data; on the right, excluding Hyderabad and Chhindwara.");
  s.addImage({ ...(await fit(FIG("05_tilemap"), 0.6, 1.45, 9.2, 3.95)), altText: "Tile map raw vs adjusted", objectName: "tile map" });
  stat(s, 10.0, 1.5, 3.0, "14.5%", "Telangana's share of value (raw)", C.accent1, "tg");
  stat(s, 10.0, 3.2, 3.0, "5.9%", "Telangana's share of users", C.accent4, "tgu");
  s.addText(`Raw rank #${I.telangana_rank_raw} → adjusted #${I.telangana_rank_adj}. Maharashtra becomes #1 (${pct(I.adj_leader_share, 1)}).`, { x: 0.6, y: 5.6, w: 12.1, h: 0.6, fontSize: 18, bold: true, color: C.text2, margin: 0, objectName: "tg line" });

  // 10 ── Concentration
  s = addContent("Geography", "Five states hold 54% of value", "Top 5 = 53.9%, top 10 = 80.0%. HHI rose from 675 to 801 and has plateaued since 2020.");
  const ts = F.top_states_2022.slice(0, 10);
  s.addChart(pres.charts.BAR, [{ name: "Share of 2022 value %", labels: ts.map((x) => x.state), values: ts.map((x) => +(x.share * 100).toFixed(1)) }], {
    x: 0.6, y: 1.5, w: 8.4, h: 5.3, ...chartBase(), barDir: "bar", chartColors: [HEX.vio], showLegend: false, showValue: true, dataLabelPosition: "outEnd", dataLabelFormatCode: "0.0",
    catAxisOrientation: "maxMin", valAxisHidden: true, valGridLine: { style: "none" }, showTitle: true, title: "Top 10 states: share of 2022 value (%)" });
  stat(s, 9.5, 1.6, 3.4, pct(F.concentration.top5, 1), "top-5 states", C.accent1, "t5");
  stat(s, 9.5, 3.3, 3.4, `${F.pareto.a.length}`, `'A' states = ${F.pareto.a_share.toFixed(0)}% of value`, C.accent2, "a");
  stat(s, 9.5, 5.0, 3.4, `${F.pareto.c_count}`, `'C' states = only ${F.pareto.c_share.toFixed(1)}%`, C.accent4, "c");

  // 11 ── Regions
  s = addContent("Geography", "The South gained share; East and North lost it", "Regions follow the Zonal Councils, with islands shown separately.");
  const rg = F.regions.filter((r) => r.region !== "Islands").sort((a, b) => b.share22 - a.share22);
  s.addChart(pres.charts.BAR, [{ name: "2018", labels: rg.map((r) => r.region), values: rg.map((r) => +(r.share18 * 100).toFixed(1)) }, { name: "2022", labels: rg.map((r) => r.region), values: rg.map((r) => +(r.share22 * 100).toFixed(1)) }], {
    x: 0.6, y: 1.5, w: 8.4, h: 5.3, ...chartBase(), barDir: "col", barGrouping: "clustered", chartColors: ["C9CFF0", HEX.vio], showLegend: true, legendPos: "b", showValue: true, dataLabelPosition: "outEnd", dataLabelFormatCode: "0.0",
    showTitle: true, title: "Share of national value by region (%)", barGapWidthPct: 60 });
  const south = F.regions.find((r) => r.region === "South");
  stat(s, 9.5, 1.6, 3.4, `+${((south.share22 - south.share18) * 100).toFixed(1)} pp`, "South's gain in share", C.accent3, "south");
  s.addText("Caution: part of the South's gain is the Hyderabad effect. North-East grew fastest (155% CAGR) but from a 1.2% base.", { x: 9.5, y: 3.5, w: 3.4, h: 2.2, fontSize: 14, color: C.text1, margin: 0, valign: "top", objectName: "region note" });

  // 12 ── Engagement
  pres.addSection({ title: "Behaviour" });
  s = addContent("Behaviour", "Sleeping giants: many users, low usage", "West Bengal, Tamil Nadu, Gujarat, Kerala and Punjab have big user bases but below-median engagement.");
  s.addImage({ ...(await fit(FIG("08_engagement"), 0.6, 1.45, 7.9, 4.9)), altText: "Engagement scatter", objectName: "engagement scatter" });
  const SG = F.sleeping_giants;
  stat(s, 8.9, 1.5, 4.0, `${F.activation_districts.n}`, "districts: top-quartile users, bottom-quartile usage", C.accent5, "act");
  stat(s, 8.9, 3.2, 4.0, `+${(SG.uplift_txns_per_qtr / 1e6).toFixed(0)}M`, "transactions per quarter if the 5 states reach the median", C.accent1, "uplift");
  s.addText("Activate, don't acquire: first-payment offers, bill-pay nudges, merchant onboarding.", { x: 8.9, y: 5.0, w: 4.0, h: 1.3, fontSize: 14, bold: true, color: C.text2, margin: 0, valign: "top", objectName: "act so what" });

  // 13 ── Merchant adoption
  s = addContent("Behaviour", "Andhra Pradesh is a top-5 state with 14% merchant share", "Merchant share of value ranges from 9% (Lakshadweep) to 25.5% (Goa).");
  const ms = F.merchant_share_state; const mrows = Object.entries({ ...ms.top, ...ms.bottom }).sort((a, b) => b[1] - a[1]);
  s.addChart(pres.charts.BAR, [{ name: "Merchant share of value %", labels: mrows.map((r) => r[0]), values: mrows.map((r) => +(r[1] * 100).toFixed(1)) }], {
    x: 0.6, y: 1.5, w: 8.4, h: 5.3, ...chartBase(), barDir: "bar", chartColors: [HEX.cya], showLegend: false, showValue: true, dataLabelPosition: "outEnd", dataLabelFormatCode: "0.0",
    catAxisOrientation: "maxMin", valAxisHidden: true, valGridLine: { style: "none" }, showTitle: true, title: "Merchant payments as % of state value, 2022 (India 18.6%)" });
  bubble(s, 9.5, 1.7, 0.9, HEX.cya, ic.store, "merchant");
  s.addText("Why: tourism and compact urban markets (Goa, Himachal, Kerala, Chandigarh) have dense small-merchant economies; Andhra Pradesh and the North-East are 83-87% P2P.", { x: 9.5, y: 2.9, w: 3.4, h: 2.4, fontSize: 14, color: C.text1, margin: 0, valign: "top", objectName: "merchant why" });
  s.addText("So what: QR + soundbox onboarding in Andhra Pradesh is the largest mix opportunity.", { x: 9.5, y: 5.4, w: 3.4, h: 1.2, fontSize: 14, bold: true, color: C.text2, margin: 0, valign: "top", objectName: "merchant sowhat" });

  // 14 ── Devices
  s = addContent("Behaviour", "Mass-market Android; Apple is 2.9% of users", "Brand data ends 2022 Q1. Five Android brands hold 84% of users.");
  const bc = Object.entries(F.brands.change_pp).filter(([k]) => !["Asus", "Gionee", "Micromax", "Huawei"].includes(k)).sort((a, b) => b[1] - a[1]);
  s.addChart(pres.charts.BAR, [{ name: "Change in user share (pp)", labels: bc.map((r) => r[0]), values: bc.map((r) => +r[1].toFixed(1)) }], {
    x: 0.6, y: 1.5, w: 8.4, h: 5.3, ...chartBase(), barDir: "bar", chartColors: [HEX.mint], invertedColors: [HEX.ros], showLegend: false, showValue: true, dataLabelPosition: "outEnd", dataLabelFormatCode: "+0.0;-0.0",
    catAxisOrientation: "maxMin", valAxisHidden: true, valGridLine: { style: "none" }, showTitle: true, title: "Change in share of users, 2018 Q1 → 2022 Q1 (pp)" });
  bubble(s, 9.5, 1.7, 0.9, HEX.vio, ic.mobile, "device");
  stat(s, 9.5, 2.9, 3.4, pct(F.brands.top5_share22, 0), "held by Xiaomi, Vivo, Samsung, Oppo, Realme", C.accent1, "top5");
  s.addText("So what: lite Android builds, OEM pre-installs, and a premium-segment pilot.", { x: 9.5, y: 5.0, w: 3.4, h: 1.6, fontSize: 14, bold: true, color: C.text2, margin: 0, valign: "top", objectName: "device sowhat" });

  // 15 ── Data integrity
  pres.addSection({ title: "Data integrity" });
  s = addContent("Data integrity", "One quarter's growth is mostly two districts", "Hyderabad and Chhindwara added ~1.03 lakh crore in 2022 Q3 while their users grew 5%. Excluding them, national value growth that quarter is +0.5%, not +7.1%.");
  const k0 = D.quarters.length - 8;
  s.addChart(pres.charts.BAR, [{ name: "Raw", labels: D.quarters.slice(k0), values: D.qoq_value_raw.slice(k0) }, { name: "Adjusted", labels: D.quarters.slice(k0), values: D.qoq_value_adj.slice(k0) }], {
    x: 0.6, y: 1.5, w: 8.2, h: 5.3, ...chartBase(), barDir: "col", barGrouping: "clustered", chartColors: [HEX.vio, HEX.cya], showLegend: true, legendPos: "b", showValue: true, dataLabelPosition: "outEnd", dataLabelFormatCode: "0.0",
    showTitle: true, title: "QoQ value growth (%): raw vs excluding 2 flagged districts", barGapWidthPct: 50 });
  stat(s, 9.3, 1.6, 3.6, pct(I.share_of_q3_increase, 0), "of 2022 Q3's value increase = 2 districts", C.accent5, "share");
  stat(s, 9.3, 3.3, 3.6, `${(I.chh_q3_count / I.chh_q2_count).toFixed(0)}×`, "Chhindwara's transactions in one quarter", C.accent5, "chh");
  s.addText("We do not claim the data is wrong - only inconsistent with the user base. Confirm the geo-attribution rule with the data owner.", { x: 9.3, y: 5.0, w: 3.6, h: 1.7, fontSize: 14, color: C.text1, margin: 0, valign: "top", objectName: "integrity caveat" });

  // 16 ── Outlook
  pres.addSection({ title: "Outlook & actions" });
  s = addContent("Outlook & actions", "2023 outlook: two scenarios, one planning baseline", "Growth is decelerating, so the momentum case is the safer planning baseline. Scenario analysis only.");
  const fc = F.forecast.scenarios, hist = D.quarters.slice(-4), hv = D.value_lcr.slice(-4);
  const labs = [...hist, ...fc.map((x) => x.period)];
  const nul = (n) => Array(n).fill(null);
  s.addChart(pres.charts.LINE, [
    { name: "Actual", labels: labs, values: [...hv, ...nul(4)] },
    { name: "Momentum case (base)", labels: labs, values: [...nul(3), hv[3], ...fc.map((x) => +(x.momentum / 1e5).toFixed(2))] },
    { name: "Trend ceiling", labels: labs, values: [...nul(3), hv[3], ...fc.map((x) => +(x.trend / 1e5).toFixed(2))] }], {
    x: 0.6, y: 1.5, w: 8.4, h: 5.3, ...chartBase(), chartColors: [HEX.vio, HEX.cya, HEX.amb], lineSize: 3, lineDataSymbolSize: 7, showLegend: true, legendPos: "b", showTitle: true, title: "Quarterly value (₹ lakh crore)", valAxisLabelFormatCode: "0" });
  const f4 = fc[3];
  stat(s, 9.5, 1.6, 3.4, `₹${(f4.momentum / 1e5).toFixed(1)}–${(f4.trend / 1e5).toFixed(1)}L Cr`, "2023 Q4 range", C.accent1, "range");
  stat(s, 9.5, 3.4, 3.4, `+${((f4.momentum / F.forecast.q4_22 - 1) * 100).toFixed(0)}% to +${((f4.trend / F.forecast.q4_22 - 1) * 100).toFixed(0)}%`, "vs 2022 Q4", C.accent2, "yoy");
  s.addText("Validate against later Pulse releases before use.", { x: 9.5, y: 5.2, w: 3.4, h: 1.0, fontSize: 14, color: C.accent6, margin: 0, valign: "top", objectName: "fc caveat" });

  // 17 ── Recommendations
  s = addContent("Outlook & actions", "Six actions, in priority order", "Each action has a KPI so progress can be tracked on the dashboard.");
  D.recs.forEach((r, i) => {
    const col = i % 3, row = Math.floor(i / 3), x = 0.6 + col * 4.1, y = 1.55 + row * 2.75;
    s.addShape(pres.ShapeType.roundRect, { x, y, w: 3.9, h: 2.55, fill: { color: C.background2 }, rectRadius: 0.12, line: { color: C.background2, width: 0 }, objectName: `rec ${i + 1} card` });
    s.addShape(pres.ShapeType.ellipse, { x: x + 0.2, y: y + 0.2, w: 0.5, h: 0.5, fill: { color: C.accent1 }, line: { color: C.accent1, width: 0 }, objectName: `rec ${i + 1} badge` });
    s.addText(r.priority, { x: x + 0.2, y: y + 0.2, w: 0.5, h: 0.5, fontSize: 16, bold: true, color: C.background1, align: "center", valign: "middle", margin: 0, objectName: `rec ${i + 1} num` });
    s.addText(r.action, { x: x + 0.85, y: y + 0.15, w: 2.9, h: 0.65, fontSize: 15, bold: true, color: C.text2, margin: 0, valign: "middle", objectName: `rec ${i + 1} head` });
    s.addText([{ text: r.detail.length > 120 ? r.detail.slice(0, 117).replace(/\s+\S*$/, "") + "…" : r.detail, options: { breakLine: true, fontSize: 12, color: C.text1 } },
               { text: "KPI: " + r.kpi, options: { fontSize: 13, bold: true, color: C.accent1 } }],
              { x: x + 0.25, y: y + 0.9, w: 3.45, h: 1.55, margin: 0, valign: "top", paraSpaceAfter: 6, objectName: `rec ${i + 1} detail` });
  });

  // 18 ── Dashboard tour
  s = addContent("Outlook & actions", "The dashboard: explore it yourself", "Live demo here: change the filters, switch to the Adjusted view, then run query Q36 in the SQL Playground.");
  const pages = [["Executive Overview", "KPI cards, sparklines, auto-insights"], ["Geo Explorer", "India map, treemap, district drill-down"], ["Growth & Trends", "CAGR, YoY heat-map, outlook"], ["Transaction Types", "mix shift, ticket size, merchants"],
                 ["Users & Devices", "engagement quadrants, brands"], ["Top Performers", "Pareto, top users vs transactions"], ["Compare States", "head-to-head scorecards"], ["Insights & Why", "13 insights + data integrity"], ["SQL Playground", "38 queries, schema, charts"], ["Project Guide", "requirements map, data model"]];
  pages.forEach(([h, b2], i) => {
    const col = i % 5, row = Math.floor(i / 5), x = 0.6 + col * 2.46, y = 1.7 + row * 2.4;
    s.addShape(pres.ShapeType.roundRect, { x, y, w: 2.3, h: 2.15, fill: { color: C.background2 }, rectRadius: 0.12, line: { color: C.background2, width: 0 }, objectName: `page ${i + 1} card` });
    s.addText(String(i + 1).padStart(2, "0"), { x: x + 0.2, y: y + 0.15, w: 1, h: 0.5, fontSize: 24, bold: true, color: C.accent1, margin: 0, objectName: `page ${i + 1} num` });
    s.addText(h, { x: x + 0.2, y: y + 0.7, w: 1.95, h: 0.55, fontSize: 15, bold: true, color: C.text2, margin: 0, valign: "top", objectName: `page ${i + 1} head` });
    s.addText(b2, { x: x + 0.2, y: y + 1.25, w: 1.95, h: 0.8, fontSize: 12, color: C.accent6, margin: 0, valign: "top", objectName: `page ${i + 1} sub` });
  });
  s.addText("13 dropdowns: year · quarter · state · district · region · type · metric · brand · top-N · growth basis · granularity · map style · data view", { x: 0.6, y: 6.5, w: 12.1, h: 0.4, fontSize: 14, color: C.text1, margin: 0, objectName: "dropdown list" });

  // 19 ── Close
  s = pres.addSlide({ masterName: "CLOSE_DARK", sectionTitle: "Outlook & actions" });
  s.addText("Key takeaways", { placeholder: "title" });
  const tks = [["Usage-led growth", `${N.value_multiple.toFixed(0)}× value on ${N.users_multiple.toFixed(1)}× users - frequency, not ticket size.`], ["Mix has flipped", "Merchant payments are 53% of transactions; P2P still holds 78% of value."],
               ["Maturing S-curve", `YoY growth ${pct(N.yoy_value[2019], 0)} → ${pct(N.yoy_value[2022], 0)}; plan for depth, not just reach.`], ["Verify before you act", "Two districts drive ~94% of 2022 Q3's value increase - check the geo-attribution."]];
  tks.forEach(([h, b2], i) => {
    const x = 0.8 + (i % 2) * 6.0, y = 1.9 + Math.floor(i / 2) * 2.2;
    s.addText(h, { x, y, w: 5.6, h: 0.55, fontSize: 24, bold: true, color: C.accent2, margin: 0, objectName: `takeaway ${i + 1} head` });
    s.addText(b2, { x, y: y + 0.6, w: 5.4, h: 1.2, fontSize: 18, color: C.background1, margin: 0, valign: "top", objectName: `takeaway ${i + 1} body` });
  });
  s.addText("Thank you  ·  Questions?", { x: 0.8, y: 6.3, w: 8, h: 0.6, fontSize: 28, bold: true, color: C.background1, margin: 0, objectName: "thanks" });
  s.addImage({ path: LOGO, x: 11.7, y: 6.1, w: 0.9, h: 0.9, altText: "PulseIQ logo", objectName: "closing logo" });
  s.addNotes("Close on the four takeaways, then open the live dashboard for questions.");

  const out = path.join(ROOT, "reports", "PulseIQ_Presentation.pptx");
  await pres.writeFile({ fileName: out });
  await applyTheme(out, THEME);
  console.log("wrote", out);
})().catch((e) => { console.error(e); process.exit(1); });
