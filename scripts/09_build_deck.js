/* Build the client presentation from deliverables/facts.json and the dashboard screenshots.
 *
 * Run:  NODE_PATH=<folder with node_modules for pptxgenjs> node scripts/09_build_deck.js
 * Needs pptxgenjs, and the PowerPoint skill's apply_theme.js (set APPLY_THEME_JS to its path).
 * Writes deliverables/Canadian Tire - Youth crime and retail risk (presentation).pptx
 */
const fs = require("fs");
const path = require("path");
const pptxgen = require("pptxgenjs");

const ROOT = path.resolve(__dirname, "..");
const OUT = path.join(ROOT, "deliverables");
const F = JSON.parse(fs.readFileSync(path.join(OUT, "facts.json"), "utf8"));
const IMG = (n) => path.join(OUT, "images", F.images[n].file);
const APPLY = process.env.APPLY_THEME_JS || "C:/Users/Muzzy/.claude/plugins/cache/anthropic-agent-skills/document-skills/c82f95bc9d46/skills/pptx/scripts/apply_theme.js";
const FILE = path.join(OUT, "Canadian Tire - Youth crime and retail risk (presentation).pptx");

// ---------- number helpers (every figure comes from facts.json) ----------
const P = (v, d = 0) => `${(v * 100).toFixed(d)}%`;
const X = (v, d = 1) => `${v.toFixed(d)}×`;
const N = (v) => Math.round(v).toLocaleString("en-CA");
const J = F.journey, R = F.region, M = F.models, T = F.trial, CT = F.courts, CK = F.checks;
const SL = J["Stock loss"], SD = J["Store damage and break-ins"], SF = J["Staff and customer safety"], ALL = J["All offences"];
const months = (d) => (d / 30.4).toFixed(1);
const NW = { 6: "six", 7: "seven", 8: "eight", 9: "nine", 10: "ten" };
const PAGES = NW[F.scale.dashboard_pages] || String(F.scale.dashboard_pages);

// ---------- theme ----------
const THEME = {
  name: "Canadian Tire case study", headFontFace: "Calibri", bodyFontFace: "Calibri",
  colors: { dk1: "191919", lt1: "FFFFFF", dk2: "2B2D2F", lt2: "F3F3F3", accent1: "C8102E", accent2: "3D3D3D", accent3: "257DE0", accent4: "8C8F92", accent5: "2370CD", accent6: "D9D9D9", hlink: "C8102E", folHlink: "8C8F92" },
};
const HEX = { ink: "191919", red: "C8102E", grey: "8C8F92", light: "F3F3F3", mid: "D9D9D9", dark: "2B2D2F", blue: "257DE0", muted: "666666", grid: "E7E7E7" };
const pres = new pptxgen();
pres.layout = "LAYOUT_WIDE"; // 13.33 x 7.5 in
pres.theme = { headFontFace: THEME.headFontFace, bodyFontFace: THEME.bodyFontFace };
pres.title = "Youth crime and retail risk in Ontario";
pres.subject = "Advanced Analytics case study";
const C = pres.SchemeColor;
const FOOT = "Youth crime and retail risk in Ontario  |  Advanced Analytics case study";

// ---------- layouts ----------
pres.defineSlideMaster({
  title: "TITLE",
  objects: [
    { rect: { x: 0, y: 0, w: 13.33, h: 7.5, fill: { color: C.text2 } } },
    { placeholder: { options: { name: "title", type: "title", x: 0.8, y: 1.9, w: 6.9, h: 1.9, fontSize: 44, bold: true, color: C.background1, valign: "top", align: "left", margin: 0 }, text: "" } },
    { placeholder: { options: { name: "subtitle", type: "body", x: 0.8, y: 4.0, w: 6.9, h: 1.5, fontSize: 20, color: C.accent6, valign: "top", align: "left", margin: 0 }, text: "" } },
  ],
});
const contentObjects = (dark) => [
  ...(dark ? [{ rect: { x: 0, y: 0, w: 13.33, h: 7.5, fill: { color: C.text2 } } }] : []),
  { placeholder: { options: { name: "title", type: "title", x: 0.6, y: 0.4, w: 12.1, h: 1.15, fontSize: 30, bold: true, color: dark ? C.background1 : C.text1, valign: "top", align: "left", margin: 0 }, text: "" } },
  { text: { text: FOOT, options: { x: 0.6, y: 7.05, w: 9, h: 0.3, fontSize: 10, color: C.accent4, margin: 0 } } },
];
pres.defineSlideMaster({ title: "CONTENT", background: { color: "FFFFFF" }, objects: contentObjects(false), slideNumber: { x: 12.1, y: 7.05, w: 0.6, h: 0.3, fontSize: 10, color: C.accent4, align: "right" } });
pres.defineSlideMaster({ title: "CONTENT_DARK", objects: contentObjects(true), slideNumber: { x: 12.1, y: 7.05, w: 0.6, h: 0.3, fontSize: 10, color: C.accent4, align: "right" } });

// ---------- building blocks ----------
function slide(section, title, notes, layout = "CONTENT") {
  const s = pres.addSlide({ masterName: layout, sectionTitle: section });
  s.addText(title, { placeholder: "title" });
  if (notes) s.addNotes(notes);
  return s;
}
function source(s, text) {
  s.addText(text, { x: 0.6, y: 6.68, w: 12.1, h: 0.3, fontSize: 10, color: C.accent4, margin: 0, isTextBox: true, objectName: "Source note" });
}
function fit(name, bx, by, bw, bh, align = "left") {
  const { w, h } = F.images[name]; const r = w / h;
  let ww = bw, hh = bw / r;
  if (hh > bh) { hh = bh; ww = bh * r; }
  const x = align === "center" ? bx + (bw - ww) / 2 : bx;
  return { x, y: by, w: ww, h: hh };
}
function picture(s, name, bx, by, bw, bh, alt, align = "left") {
  const p = fit(name, bx, by, bw, bh, align);
  s.addImage({ path: IMG(name), ...p, altText: alt, objectName: name });
  return p;
}
function card(s, x, y, w, h, name) {
  s.addShape(pres.ShapeType.roundRect, { x, y, w, h, rectRadius: 0.08, fill: { color: C.background2 }, line: { color: C.background2, width: 0 }, objectName: name || "Card" });
}
function badge(s, n, x, y, d = 0.5) {
  s.addShape(pres.ShapeType.ellipse, { x, y, w: d, h: d, fill: { color: C.accent1 }, line: { color: C.accent1, width: 0 }, objectName: `Badge ${n}` });
  s.addText(String(n), { x, y, w: d, h: d, align: "center", valign: "middle", fontSize: 16, bold: true, color: C.background1, margin: 0, isTextBox: true });
}
function stat(s, x, y, w, big, label, opts = {}) {
  s.addText(big, { x, y, w, h: opts.bh || 0.8, fontSize: opts.size || 40, bold: true, color: opts.color || C.accent1, margin: 0, valign: "middle", isTextBox: true, fit: "shrink" });
  s.addText(label, { x, y: y + (opts.bh || 0.8), w, h: opts.lh || 0.9, fontSize: opts.lsize || 14, color: C.text1, margin: 0, valign: "top", isTextBox: true });
}
function bullets(s, items, x, y, w, h, size = 14, color = C.text1, gap = 8) {
  s.addText(items.map((t, i) => ({ text: t, options: { bullet: true, breakLine: i < items.length - 1, paraSpaceAfter: gap } })), { x, y, w, h, fontSize: size, color, margin: 0, valign: "top", isTextBox: true });
}
function richBullets(s, items, x, y, w, h, size = 14, color = C.text1, gap = 8) {
  // items: [[bold, rest], ...]
  const runs = [];
  items.forEach(([b, r], i) => {
    runs.push({ text: b, options: { bold: true, bullet: true } });
    runs.push({ text: r, options: { breakLine: i < items.length - 1, paraSpaceAfter: gap } });
  });
  s.addText(runs, { x, y, w, h, fontSize: size, color, margin: 0, valign: "top", isTextBox: true });
}
const chartBase = { catAxisLabelFontFace: "+mn-lt", valAxisLabelFontFace: "+mn-lt", dataLabelFontFace: "+mn-lt", legendFontFace: "+mn-lt", catAxisLabelFontSize: 12, valAxisLabelFontSize: 11, legendFontSize: 12, dataLabelFontSize: 12,
  catAxisLabelColor: HEX.ink, valAxisLabelColor: HEX.muted, dataLabelColor: HEX.ink, legendColor: HEX.ink, valGridLine: { color: HEX.grid, size: 0.5 }, catGridLine: { style: "none" }, showLegend: true, legendPos: "t" };
function table(s, rows, x, y, w, colW, opts = {}) {
  const fs_ = opts.size || 13;
  const body = rows.map((r, i) => r.map((c, j) => {
    const cell = typeof c === "object" && c !== null && c.text !== undefined ? c : { text: String(c) };
    const base = i === 0 ? { bold: true, color: "FFFFFF", fill: { color: HEX.dark } } : { color: HEX.ink, fill: { color: i % 2 ? "FFFFFF" : HEX.light }, bold: j === 0 };
    return { text: cell.text, options: { fontSize: fs_, valign: "middle", margin: [0.04, 0.08, 0.04, 0.08], border: { type: "solid", pt: 0.5, color: HEX.mid }, ...base, ...(cell.options || {}) } };
  }));
  s.addTable(body, { x, y, w, colW, rowH: opts.rowH, autoPage: false, objectName: opts.name || "Table" });
}

// =====================================================================
pres.addSection({ title: "Summary" });
// 1. Title
{
  const s = pres.addSlide({ masterName: "TITLE", sectionTitle: "Summary" });
  s.addText("Youth crime and retail risk in Ontario", { placeholder: "title" });
  s.addText("What court data tells Canadian Tire about where risk is highest, what goes with it, and what happens after a case is filed", { placeholder: "subtitle" });
  s.addText("Advanced Analytics case study  |  December 2026", { x: 0.8, y: 6.6, w: 6.5, h: 0.4, fontSize: 14, color: C.accent4, margin: 0, isTextBox: true });
  s.addImage({ path: IMG("dashboard_overview"), ...fit("dashboard_overview", 8.1, 1.6, 4.5, 3.4), altText: "Screenshot of the retail exposure page of the dashboard", objectName: "Dashboard screenshot", shadow: { type: "outer", color: "000000", opacity: 0.35, blur: 12, offset: 4, angle: 90 } });
  s.addText("The accompanying dashboard", { x: 8.1, y: 4.65, w: 4.5, h: 0.4, fontSize: 14, color: C.accent6, margin: 0, isTextBox: true });
  s.addNotes("Open by framing the question: a retailer cares about youth crime only as far as it affects stores, staff and the cases that follow a report. The deck answers the three questions in the brief and adds what happens after a case is filed.");
}
// 2. Executive summary
{
  const s = slide("Summary", "Region is the clearest pattern, and where a case is heard shapes what happens next",
    "Four numbers carry the story. Region first: the north has two to four times the rate. Then what happens after a case is filed: most reported theft is withdrawn, stayed or settled by a plea, it takes about four months, and trial dates rarely produce testimony.");
  const w = 2.85, g = 0.23, y = 1.8, h = 2.5;
  const cards = [
    [`${X(R.stock_loss.ratio)}–${X(R.store_damage.ratio)}`, "Northern Ontario's youth case rate against the rest of the province, from stock loss to store damage"],
    [P(SL.withdrawn), `of stock-loss cases are withdrawn or stayed. ${P(SL.guilty)} end in a guilty plea and ${P(SL.trial, 1)} reach trial`],
    [`${Math.round(SL.days)} days`, `a stock-loss case stays open (${months(SL.days)} months), over ${SL.appearances.toFixed(1)} court appearances`],
    [P(ALL.collapse), "of youth cases that reach a trial date end that day without a trial"],
  ];
  cards.forEach(([big, label], i) => {
    const x = 0.6 + i * (w + g);
    card(s, x, y, w, h, `Summary card ${i + 1}`);
    stat(s, x + 0.25, y + 0.25, w - 0.5, big, label, { size: 38, bh: 0.8, lh: 1.6 });
  });
  s.addText("What this means", { x: 0.6, y: 4.6, w: 12.1, h: 0.4, fontSize: 18, bold: true, color: C.text1, margin: 0, isTextBox: true });
  richBullets(s, [
    ["Plan around region first. ", `The north–south gap is stronger than any community characteristic. Immigrant share adds a link only for store damage and youth act offences.`],
    ["Do not count on court outcomes. ", `Most reported cases end without a verdict, so evidence may need keeping for months and recovery should not depend on a conviction.`],
    ["Ask local questions where it matters. ", `Three Greater Toronto courts withdraw far more than their offence mix predicts. The 12 courts hearing the most stock-loss cases hear ${P(CT.top12_share)} of them.`],
  ], 0.6, 5.1, 12.1, 1.55, 15, C.text1, 8);
}
pres.addSection({ title: "Approach" });
// 3. Approach
{
  const s = slide("Approach", "Four steps took us from two raw tables to advice for stores",
    "The brief asked for data preparation, correlations, exploration and a client-style presentation. We added a step the brief did not ask for but a retailer needs: what happens to a case after it is filed.");
  const steps = [["A", "Prepare", "Clean and join two tables: 2011 census by health unit and youth court cases by court and offence."],
                 ["B", "Correlate", "Test which of 15 area characteristics go with case rates, allowing for many tests and for the north–south split."],
                 ["C", "Explore and model", "Hold characteristics together in small regressions, follow cases through court, and compare courts."],
                 ["D", "Present", `The dashboard (${PAGES} pages), this deck and an analytic summary, all rebuilt from one set of scripts.`]];
  const w = 2.85, g = 0.23;
  steps.forEach(([l, t, d], i) => {
    const x = 0.6 + i * (w + g);
    card(s, x, 1.8, w, 2.45, `Step ${l}`);
    badge(s, l, x + 0.25, 2.0);
    s.addText(t, { x: x + 0.9, y: 2.0, w: w - 1.1, h: 0.5, fontSize: 18, bold: true, color: C.text1, margin: 0, valign: "middle", isTextBox: true });
    s.addText(d, { x: x + 0.25, y: 2.7, w: w - 0.5, h: 1.45, fontSize: 14, color: C.text1, margin: 0, valign: "top", isTextBox: true });
  });
  s.addText("The data", { x: 0.6, y: 4.6, w: 12.1, h: 0.4, fontSize: 18, bold: true, color: C.text1, margin: 0, isTextBox: true });
  const d = F.scale;
  const facts = [[`${d.health_units}`, "health units with 2011 census figures"], [`${d.courts}`, "court locations"], [`${d.offence_types}`, "offence types"], [N(d.received), "cases received"], [N(d.completed), "cases completed"]];
  facts.forEach(([b, l], i) => {
    const x = 0.6 + i * 2.45;
    s.addText(b, { x, y: 5.1, w: 2.3, h: 0.7, fontSize: 32, bold: true, color: C.accent1, margin: 0, isTextBox: true });
    s.addText(l, { x, y: 5.8, w: 2.3, h: 0.6, fontSize: 14, color: C.text1, margin: 0, valign: "top", isTextBox: true });
  });
  source(s, "The file does not say which population it covers. Its layout and court totals match the Ontario Court of Justice youth statistics, so we treat it as youth court cases.");
}
// 4. Data preparation
{
  const s = slide("Approach", "Three fixes made the join between the two tables trustworthy",
    "Ottawa is the one to explain. The court file counts 889 Ottawa cases under Leeds, Grenville and Lanark, and the census sheet has no Ottawa row. We tested the exclusion three ways before leaving Ottawa out of the demographic analysis. It stays in every total and in all the court analyses.");
  const items = [
    ["Ottawa has no demographics", `The file counts ${F.ottawa.cases} Ottawa cases under Leeds, Grenville and Lanark, which would show ${F.ottawa.leeds_supplied.toFixed(0)} cases per 1,000 young people instead of ${F.ottawa.leeds_corrected.toFixed(0)}. The census sheet is short ${N(F.ottawa.missing_population)} people, and Ottawa's 2011 population was ${N(F.ottawa.census_population)}. Ottawa is left out of the demographic analysis and kept in all totals and court analyses.`],
    ["Two courts sit in the wrong area", "The Perth and Simcoe courts were matched by name to Perth District and Simcoe Muskoka. The towns are in Lanark and Norfolk counties, and the court service's own regions agree. Both were moved."],
    ["Formats did not match", "68 spellings for 35 health units, percentages stored as text for 42 courts and decimals for 12, one offence group with two names, and four negative counts that are valid transfer adjustments."],
  ];
  const w = 3.95, g = 0.125;
  items.forEach(([t, d], i) => {
    const x = 0.6 + i * (w + g);
    card(s, x, 1.8, w, 3.55, `Fix ${i + 1}`);
    badge(s, i + 1, x + 0.25, 2.0);
    s.addText(t, { x: x + 0.9, y: 2.0, w: w - 1.1, h: 0.5, fontSize: 17, bold: true, color: C.text1, margin: 0, valign: "middle", isTextBox: true, fit: "shrink" });
    s.addText(d, { x: x + 0.25, y: 2.7, w: w - 0.5, h: 2.55, fontSize: 14, color: C.text1, margin: 0, valign: "top", isTextBox: true });
  });
  s.addText([{ text: `${CK.all_passed} of ${CK.all_total}`, options: { bold: true, color: C.accent1, fontSize: 28 } }, { text: "  validation checks pass across all four analysis steps, and every figure in this deck is read from the checked data", options: { fontSize: 14, color: C.text1 } }],
    { x: 0.6, y: 5.75, w: 12.1, h: 0.7, margin: 0, valign: "middle", isTextBox: true });
}

pres.addSection({ title: "Findings: where and why" });
// 5. Where
{
  const s = slide("Findings: where and why", "Northern Ontario has 2 to 4 times the youth case rate of the rest of the province",
    "Rates are cases per 1,000 people aged 17 and under, so large areas are not penalised for size. The north is seven health units. The ratio is highest for store damage and break-ins at 4.4 times.");
  const cats = ["Stock loss", "Store damage and break-ins", "Staff and customer safety"];
  const keys = ["stock_loss", "store_damage", "safety"];
  s.addChart(pres.charts.BAR, [{ name: "Northern Ontario", labels: cats, values: keys.map((k) => +R[k].north_rate.toFixed(1)) }, { name: "Rest of Ontario", labels: cats, values: keys.map((k) => +R[k].rest_rate.toFixed(1)) }],
    { x: 0.6, y: 1.75, w: 7.6, h: 4.8, barDir: "col", barGrouping: "clustered", chartColors: [HEX.red, HEX.grey], barGapWidthPct: 60, showValue: true, dataLabelPosition: "outEnd", dataLabelFormatCode: "0.0", showValAxisTitle: true, valAxisTitle: "Cases per 1,000 people aged 17 and under", valAxisTitleFontSize: 11, valAxisTitleColor: HEX.muted, valAxisTitleFontFace: "+mn-lt", ...chartBase, objectName: "Chart: north against rest" });
  stat(s, 8.7, 1.8, 4.0, X(R.store_damage.ratio), "store damage and break-ins, the widest gap", { size: 44, bh: 0.85, lh: 0.55, lsize: 14 });
  stat(s, 8.7, 3.35, 4.0, X(R.safety.ratio), "staff and customer safety", { size: 44, bh: 0.85, lh: 0.55, lsize: 14 });
  stat(s, 8.7, 4.9, 4.0, X(R.stock_loss.ratio), "stock loss (theft, fraud, stolen property)", { size: 44, bh: 0.85, lh: 0.55, lsize: 14 });
  const t = R.stock_loss.top;
  source(s, `Highest areas for stock loss, cases per 1,000: ${t.map((u) => `${u.unit} ${u.rate.toFixed(1)}`).join(", ")}. All youth cases: ${X(R.all.ratio)}. Ottawa is excluded (no demographics).`);
}
// 6. Correlations
{
  const s = slide("Findings: where and why", "Immigrant share and school completion go with lower rates, and several other links fade",
    "These are correlations across 35 health units, one characteristic at a time. A filled mark survives a correction for testing fifteen things at once. The diamonds show what remains once the north-south gap is removed. Income and low-income measures show nothing reliable.");
  const p = picture(s, "drivers_all", 0.6, 1.75, 8.3, 4.9, "Dot plot of the correlation of 15 area characteristics with the youth case rate", "left");
  const cs = F.correlations_summary, co = F.correlations_by_outcome;
  const x = 9.3;
  stat(s, x, 1.8, 3.5, `${cs.reliable} of 15`, "characteristics link to youth case rates after allowing for 15 tests at once", { size: 36, bh: 0.75, lh: 1.0, lsize: 14 });
  stat(s, x, 3.65, 3.5, `${cs.hold_after_gap}`, "still hold once the north–south gap is removed: immigrants, recent immigrants and school completion", { size: 36, bh: 0.75, lh: 1.25, lsize: 14 });
  s.addText(`For stock loss and staff safety, none of the ${co.stock_loss.reliable} and ${co.safety.reliable} links hold. For store damage, ${co.store_damage.hold_after_gap} of ${co.store_damage.reliable} do.`, { x, y: 5.7, w: 3.5, h: 0.95, fontSize: 14, color: C.text1, margin: 0, valign: "top", isTextBox: true });
  source(s, `Correlations link area averages and do not show cause. Northern areas have fewer immigrants (median ${F.immigrant_median.north.toFixed(0)}% against ${F.immigrant_median.rest.toFixed(0)}%), so the two patterns overlap.`);
}
// 7. Models
{
  const s = slide("Findings: where and why", "Held together, only immigrant share still links, and only for store damage and youth act offences",
    "The small regression puts region, immigrant share and high school completion in one model. A rate ratio of 0.85 means a 15 percent lower rate per one standard deviation, about 12 points of immigrant share. Holds means clear in both the main result and the equal-weight check. Partly means clear only when larger areas count more.");
  const rows = [["Risk type", "Immigrant share", "High school completion"]];
  const names = { stock_loss: "Stock loss", store_damage: "Store damage and break-ins", safety: "Staff and customer safety", all: "All youth cases", ycja: "Youth act offences", other: "All other offences" };
  const cell = (v, ratio) => v === "holds" ? { text: `Holds (${ratio.toFixed(2)}×)`, options: { bold: true, color: HEX.red } } : v === "partial" ? { text: `Partly (${ratio.toFixed(2)}×)`, options: { color: HEX.ink } } : { text: "No link", options: { color: HEX.grey } };
  Object.entries(names).forEach(([k, n]) => rows.push([n, cell(M[k].immigrant_verdict, M[k].immigrant.ratio), cell(M[k].hs_verdict, M[k].hs.ratio)]));
  table(s, rows, 0.6, 1.8, 7.1, [2.9, 2.05, 2.15], { size: 14, rowH: 0.5, name: "Table: which links hold" });
  s.addText("Rate ratio per one standard deviation, with region and the other characteristic held the same. Holds: clear in both checks. Partly: clear only when larger areas count more.", { x: 0.6, y: 5.45, w: 7.1, h: 0.9, fontSize: 12, color: C.accent4, margin: 0, valign: "top", isTextBox: true });
  const sd = M.store_damage, yd = M.ycja;
  const cats7 = ["Stock loss", "Store damage", "Staff safety", "All youth", "Youth act", "Other"], keys7 = ["stock_loss", "store_damage", "safety", "all", "ycja", "other"];
  s.addText("Northern gap, as a rate ratio", { x: 8.0, y: 1.75, w: 4.75, h: 0.3, fontSize: 13, bold: true, color: C.text1, margin: 0, isTextBox: true });
  s.addChart(pres.charts.BAR, [{ name: "Region alone", labels: cats7, values: keys7.map((k) => +M[k].north_alone.ratio.toFixed(1)) }, { name: "Characteristics held", labels: cats7, values: keys7.map((k) => +M[k].north_held.ratio.toFixed(1)) }],
    { x: 8.0, y: 2.05, w: 4.75, h: 2.9, barDir: "col", barGrouping: "clustered", chartColors: [HEX.red, HEX.grey], barGapWidthPct: 50, showValue: true, dataLabelPosition: "outEnd", dataLabelFormatCode: "0.0", dataLabelFontSize: 11, catAxisLabelFontSize: 10, valAxisMinVal: 0, ...chartBase, dataLabelFontSize: 11, catAxisLabelFontSize: 10, objectName: "Chart: north gap before and after" });
  s.addText(`Immigrant share and school completion account for ${P(sd.gap_absorbed)} of the northern gap for store damage and ${P(yd.gap_absorbed)} for youth act offences. Region stays a clear link in its own right.`, { x: 8.0, y: 5.05, w: 4.75, h: 1.4, fontSize: 14, color: C.text1, margin: 0, valign: "top", isTextBox: true });
  source(s, "Machine-learning cross-check (ridge and lasso) agrees on which characteristics matter and adds one lead: male lone-parent share goes with higher rates in every risk type.");
}
// 8. Youth act
{
  const s = slide("Findings: where and why", "Youth act offences have much the same drivers as all other offences",
    "Youth Criminal Justice Act offences are charges under the youth justice law itself, such as breaking a youth order. They are not shop crime. We compare them with all other offences, not with all cases, because all cases already include them.");
  picture(s, "youth_act", 0.6, 1.75, 8.3, 4.9, "Dumbbell chart comparing correlations for youth act offences and all other offences", "left");
  const Y = F.youth_act;
  const x = 9.3;
  stat(s, x, 1.8, 3.5, P(Y.share, 1), "of cases in the file are youth act offences", { size: 36, bh: 0.75, lh: 0.55, lsize: 14 });
  stat(s, x, 3.2, 3.5, `${Y.agree} of 15`, "characteristics link the same way for both groups", { size: 36, bh: 0.75, lh: 0.55, lsize: 14 });
  stat(s, x, 4.6, 3.5, `${Y.differ_reliably.length}`, `differ reliably: employment and unemployment measures. None differ once the north–south gap is removed`, { size: 36, bh: 0.75, lh: 1.2, lsize: 14 });
  source(s, `Areas with high youth act rates also have high rates for other offences (correlation ${Y.rate_correlation.toFixed(2)}). One regional view serves both.`);
}
// 9. Trial rate
{
  const s = slide("Findings: where and why", "Offence type decides who goes to trial: theft almost never does, violent and sexual offences often do",
    "Only about two percent of completed cases end in a trial. The offence mix matters far more than community makeup. Four areas have clearly more trials than their own mix predicts, and no characteristic we tested explains why.");
  const types = ["Homicide", "Other Sexual Offences", "Sexual Assault", "Major Assault", "Robbery", "Break and Enter", "Common Assault", "Fraud", "Possess Stolen Property", "Theft", "Mischief"];
  const retail = new Set(["Major Assault", "Robbery", "Break and Enter", "Common Assault", "Fraud", "Possess Stolen Property", "Theft", "Mischief"]);
  const lab = { "Other Sexual Offences": "Other sexual offences", "Sexual Assault": "Sexual assault", "Major Assault": "Major assault", "Break and Enter": "Break and enter", "Common Assault": "Common assault", "Possess Stolen Property": "Possess stolen property" };
  s.addChart(pres.charts.BAR, [{ name: "Trial rate", labels: types.map((t) => lab[t] || t), values: types.map((t) => +(T.rate[t] * 100).toFixed(1)) }],
    { x: 0.6, y: 1.75, w: 6.6, h: 4.75, barDir: "bar", barGrouping: "clustered", chartColors: types.map((t) => (retail.has(t) ? HEX.red : HEX.grey)), barGapWidthPct: 40, showValue: true, dataLabelPosition: "outEnd", dataLabelFormatCode: '0.0"%"', valAxisLabelFormatCode: '0"%"', valAxisMaxVal: 30, catAxisOrientation: "maxMin", showLegend: false, ...chartBase, showLegend: false, objectName: "Chart: trial rate by offence" });
  s.addText("Red: offences in Canadian Tire's three retail groups. Grey: other offences.", { x: 0.6, y: 6.35, w: 6.6, h: 0.3, fontSize: 11, color: C.accent4, margin: 0, isTextBox: true });
  const x = 7.7;
  stat(s, x, 1.8, 5.0, P(T.overall, 1), `of completed cases go to trial (${T.trials} of ${N(T.disposed)}). Most end in a withdrawal, a stay or a guilty plea`, { size: 36, bh: 0.75, lh: 0.9, lsize: 14 });
  stat(s, x, 3.5, 5.0, `${P(T.rate["Theft"], 1)} theft`, `Fraud ${P(T.rate["Fraud"], 1)}, stolen property ${P(T.rate["Possess Stolen Property"], 1)}. Retail offences almost never need a trial`, { size: 32, bh: 0.7, lh: 0.65, lsize: 14 });
  stat(s, x, 4.8, 5.0, `${T.high_areas.length} areas`, `${T.high_areas.map((a) => a.unit).join(", ")} have clearly more trials than their own offence mix predicts. No community characteristic explains it`, { size: 32, bh: 0.7, lh: 1.0, lsize: 14 });
  source(s, "Share of completed cases that ended in a trial, selected offence types. All 31 types, with 95% ranges, are on the dashboard Trial rate page.");
}

pres.addSection({ title: "Findings: after a case is filed" });
// 10. Journey
{
  const s = slide("Findings: after a case is filed", `A reported theft stays open about ${months(SL.days)} months and usually ends in a withdrawal or guilty plea`,
    "This is the part that matters most for how a retailer treats a report. Roughly three in five stock-loss cases are withdrawn or stayed, and about a third end in a guilty plea. The file does not say why a case is withdrawn.");
  const groups = ["Stock loss", "Store damage and break-ins", "Staff and customer safety", "Other offences", "All offences"];
  const series = [["Guilty plea", "guilty"], ["Withdrawn or stayed", "withdrawn"], ["Other", null], ["Trial", "trial"]];
  const data = series.map(([n, k]) => ({ name: n, labels: groups, values: groups.map((g) => k ? J[g][k] : 1 - J[g].guilty - J[g].withdrawn - J[g].trial) }));
  s.addChart(pres.charts.BAR, data, { x: 0.6, y: 1.75, w: 8.0, h: 4.8, barDir: "bar", barGrouping: "percentStacked", chartColors: [HEX.blue, HEX.grey, HEX.mid, HEX.red], barGapWidthPct: 45, showValue: true, dataLabelPosition: "ctr", dataLabelFormatCode: '[>=0.07]0%;""', dataLabelColor: "FFFFFF", valAxisLabelFormatCode: "0%", catAxisOrientation: "maxMin", ...chartBase, dataLabelColor: "FFFFFF", objectName: "Chart: how cases end" });
  stat(s, 9.0, 1.8, 3.7, `${Math.round(SL.days)} days`, `to complete a stock-loss case, over ${SL.appearances.toFixed(1)} court appearances. Store damage ${Math.round(SD.days)} days, staff safety ${Math.round(SF.days)}`, { size: 36, bh: 0.75, lh: 1.3, lsize: 14 });
  stat(s, 9.0, 3.85, 3.7, `${P(SL.withdrawn)} · ${P(SL.guilty)}`, `withdrawn or stayed · guilty plea. Only ${P(SL.trial, 1)} of stock-loss cases reach trial`, { size: 32, bh: 0.75, lh: 1.1, lsize: 14 });
  s.addText(`Region changes the odds: ${P(F.journey_stock_regions.high.share)} of stock-loss cases are withdrawn or stayed in ${F.journey_stock_regions.high.region}, against ${P(F.journey_stock_regions.low.share)} in the ${F.journey_stock_regions.low.region}.`, { x: 9.0, y: 5.75, w: 3.7, h: 0.9, fontSize: 14, color: C.text1, margin: 0, valign: "top", isTextBox: true });
  source(s, "How completed cases ended, all 54 courts. The file does not say why a case is withdrawn or stayed. Average days exclude cases with bench warrants.");
}
// 11. Trial dates
{
  const s = slide("Findings: after a case is filed", "Most trial dates end without a trial, in every court",
    "A case reaches a trial date when it is still open on its scheduled trial day. About three in four end that day with a guilty plea or a withdrawal, so no witness testifies. No court stands out beyond chance, so this is the same everywhere. If store staff are scheduled as witnesses, it is worth asking about witness-on-call arrangements.");
  const groups = ["Stock loss", "Store damage and break-ins", "Staff and customer safety", "Other offences", "All offences"];
  const series = [["Trial held", "trial_date_trial"], ["Guilty plea on the day", "trial_date_guilty"], ["Withdrawn on the day", "trial_date_withdrawn"], ["Other on the day", "trial_date_other"]];
  s.addChart(pres.charts.BAR, series.map(([n, k]) => ({ name: n, labels: groups, values: groups.map((g) => J[g][k]) })), { x: 0.6, y: 1.75, w: 8.0, h: 4.8, barDir: "bar", barGrouping: "percentStacked", chartColors: [HEX.red, HEX.blue, HEX.grey, HEX.mid], barGapWidthPct: 45, showValue: true, dataLabelPosition: "ctr", dataLabelFormatCode: '[>=0.07]0%;""', valAxisLabelFormatCode: "0%", catAxisOrientation: "maxMin", ...chartBase, dataLabelColor: "FFFFFF", objectName: "Chart: trial dates" });
  stat(s, 9.0, 1.8, 3.7, P(ALL.collapse), `of youth cases that reached a trial date ended that day without a trial (${N(ALL.trial_date)} cases)`, { size: 40, bh: 0.8, lh: 1.2, lsize: 14 });
  stat(s, 9.0, 3.85, 3.7, P(SL.collapse), `for stock loss, but only ${SL.trial_date} cases reached a trial date, so read it as rough`, { size: 40, bh: 0.8, lh: 1.2, lsize: 14 });
  s.addText(`No court stands out beyond chance on trial-date endings (spread ${CT.spread.collapse.toFixed(1)}, where 1.0 is chance alone).`, { x: 9.0, y: 5.85, w: 3.7, h: 0.8, fontSize: 14, color: C.text1, margin: 0, valign: "top", isTextBox: true });
  source(s, "Cases still open on their scheduled trial day, by how they ended that day.");
}
// 12. Courts
{
  const s = slide("Findings: after a case is filed", "Where a case is heard changes the odds: three Greater Toronto courts withdraw far more than expected",
    "Each court's expected number of withdrawals applies the Ontario rate for every offence type to that court's own mix. A ratio of 1.4 means 40 percent more than expected. Toronto, Newmarket and Brampton are the three; thirteen courts have far fewer. The file does not say why, and local diversion programmes or Crown practice are possible.");
  const hi5 = CT.wd_high, lo5 = CT.wd_low.slice(0, 5).reverse();
  const cc = [...hi5, ...lo5];
  s.addChart(pres.charts.BAR, [{ name: "Ratio to expected", labels: cc.map((c) => c.court), values: cc.map((c) => +c.ratio.toFixed(2)) }],
    { x: 0.6, y: 1.75, w: 6.2, h: 4.7, barDir: "bar", barGrouping: "clustered", chartColors: cc.map((c) => (c.ratio > 1 ? HEX.red : HEX.blue)), barGapWidthPct: 40, showValue: true, dataLabelPosition: "outEnd", dataLabelFormatCode: '0.00"×"', valAxisMinVal: 0, valAxisMaxVal: 2, valAxisMajorUnit: 0.5, valAxisLabelFormatCode: "0.0", catAxisOrientation: "maxMin", showLegend: false, ...chartBase, showLegend: false, showValAxisTitle: true, valAxisTitle: "Withdrawn or stayed, against expected (1.0 is as expected)", valAxisTitleFontSize: 11, valAxisTitleColor: HEX.muted, valAxisTitleFontFace: "+mn-lt", objectName: "Chart: courts against expectation" });
  const x = 7.3, hi = CT.wd_high, lo = CT.wd_low;
  stat(s, x, 1.8, 5.4, `${hi.length} courts`, `withdraw or stay far more than their offence mix predicts: ${hi.map((c) => `${c.court} ${X(c.ratio, 2)}`).join(", ")}`, { size: 36, bh: 0.75, lh: 1.1, lsize: 14 });
  stat(s, x, 3.7, 5.4, `${lo.length} courts`, `far fewer, led by ${lo.slice(0, 3).map((c) => `${c.court} ${X(c.ratio, 2)}`).join(", ")}`, { size: 36, bh: 0.75, lh: 0.85, lsize: 14 });
  stat(s, x, 5.45, 5.4, `${X(CT.spread.withdrawn, 0)}`, "the spread between courts compared with what chance alone would give", { size: 32, bh: 0.65, lh: 0.6, lsize: 14 });
  source(s, `Ratio of withdrawn or stayed cases to the number expected from each court's own offence mix. Highest three and lowest five of ${F.scale.courts} courts; all are on the dashboard.`);
}
// 13. Why
{
  const s = slide("Findings: after a case is filed", "Region, court size and community makeup do not explain the court differences",
    "Court-level regressions on 53 courts show northern courts and larger courts do not clearly differ on length, withdrawals, guilty pleas or trial-date endings. Several census characteristics link to withdrawals, but that comes from three areas, Toronto, Peel and York. Without them the links fade. The cause is probably something the file lacks, such as local practice.");
  const top = F.communities.top;
  s.addChart(pres.charts.BAR, [{ name: "All 35 areas", labels: top.map((t) => t.label.replace(/ \(%.*\)/, "")), values: top.map((t) => +t.rho.toFixed(2)) }, { name: "Without Toronto, Peel and York", labels: top.map((t) => t.label.replace(/ \(%.*\)/, "")), values: top.map((t) => +t.rho_no.toFixed(2)) }],
    { x: 0.6, y: 1.75, w: 7.4, h: 4.8, barDir: "bar", barGrouping: "clustered", chartColors: [HEX.red, HEX.grey], barGapWidthPct: 50, showValue: true, dataLabelPosition: "outEnd", dataLabelFormatCode: "0.00", valAxisMinVal: 0, valAxisMaxVal: 0.7, valAxisLabelFormatCode: "0.0", catAxisOrientation: "maxMin", showValAxisTitle: true, valAxisTitle: "Correlation with the withdrawn or stayed ratio", valAxisTitleFontSize: 11, valAxisTitleColor: HEX.muted, valAxisTitleFontFace: "+mn-lt", ...chartBase, objectName: "Chart: community links" });
  const x = 8.4;
  stat(s, x, 1.8, 4.3, `${F.communities.reliable} → ${F.communities.hold_without}`, "community characteristics that link to withdrawals, and how many still do without Toronto, Peel and York", { size: 36, bh: 0.75, lh: 1.25, lsize: 14 });
  stat(s, x, 3.85, 4.3, `${CT.spread.withdrawn.toFixed(1)} → ${CT.spread.withdrawn_model.toFixed(1)}`, "spread between courts without and with region and size (1.0 is chance alone)", { size: 36, bh: 0.75, lh: 1.0, lsize: 14 });
  s.addText("The cause is probably something this file lacks, such as local diversion programs, Crown screening or case detail.", { x, y: 5.75, w: 4.3, h: 0.9, fontSize: 14, color: C.text1, margin: 0, valign: "top", isTextBox: true });
  source(s, `Correlations across health units between the characteristic and each unit's ratio of withdrawals to expected. ${top.filter((t) => t.q < 0.05).length} of the ${top.length} shown are reliable in the full sample and ${top.filter((t) => t.q_no < 0.05).length} without the three areas.`);
}

pres.addSection({ title: "Recommendations" });
// 14. Recommendations
{
  const s = slide("Recommendations", "What this means for Canadian Tire",
    "Each row links a finding to a suggested action. These are suggestions to test with the company's own incident data, which is the main next step. None of them rely on profiling people or neighbourhoods.");
  const rows = [["What we found", "What it means", "Suggested action"],
    [`The north has ${X(R.stock_loss.ratio)} to ${X(R.store_damage.ratio)} the youth case rate. Store damage is highest`, "Regional exposure is mostly geographic", "Start regional loss-prevention planning with the north, store damage first, and test it against store incident data"],
    [`Stock-loss cases stay open about ${months(SL.days)} months, safety cases ${months(SF.days)}`, "Evidence and records may be needed for months", "Keep footage, receipts and incident records for at least the typical case length"],
    [`${P(SL.withdrawn)} of stock-loss cases are withdrawn or stayed, ${P(SL.guilty)} end in a guilty plea`, "A verdict is not a reliable route to recovery", "Pair police reports with recovery and loss-prevention steps that do not rely on a conviction"],
    [`${CT.wd_high.map((c) => c.court).join(", ")} withdraw far more than expected. 12 courts hear ${P(CT.top12_share)} of stock-loss cases`, "Local court practice matters", "Ask Crown and local diversion contacts in those courts how theft cases are handled, starting with the 12 busiest"],
    [`${P(ALL.collapse)} of trial dates end without a trial`, "Staff may be scheduled and never heard", "Ask the Crown about witness-on-call arrangements"]];
  table(s, rows, 0.6, 1.6, 12.1, [4.0, 2.85, 5.25], { size: 13, rowH: [0.45, 0.8, 0.8, 0.8, 0.8, 0.8], name: "Table: recommendations" });
  s.addText("Area makeup adds little beyond region, so use it as context only and never to profile customers, staff or neighbourhoods.", { x: 0.6, y: 6.3, w: 12.1, h: 0.4, fontSize: 14, bold: true, color: C.accent1, margin: 0, valign: "middle", isTextBox: true });
}
// 15. Limits and next steps
{
  const s = slide("Recommendations", "What we cannot say, and what we would do next",
    "Be clear about limits. This is youth court data, which is probably a small part of retail crime. It describes court locations, not stores. The next test is Canadian Tire's own incident, shrink and store-location data joined by health unit and court area.", "CONTENT_DARK");
  s.addText("Limits", { x: 0.6, y: 1.8, w: 5.8, h: 0.45, fontSize: 20, bold: true, color: C.background1, margin: 0, isTextBox: true });
  bullets(s, ["Youth court only. Adult cases, likely most retail crime, are not in the file.",
    "Court location, not store location. The file does not say whether a shop was involved.",
    "One undated period that fits a 12-month window and is closest to the 2013 published report.",
    `${F.scale.health_units} health units, 7 of them northern. These are patterns, not rules.`,
    "Links between area averages. They do not show cause and say nothing about people."], 0.6, 2.4, 5.9, 4.1, 15, C.background1, 10);
  s.addText("Next steps", { x: 6.9, y: 1.8, w: 5.8, h: 0.45, fontSize: 20, bold: true, color: C.background1, margin: 0, isTextBox: true });
  bullets(s, ["Join Canadian Tire's store locations, incidents and shrink by health unit and court area, then test whether the court patterns match the company's own data.",
    "Add Ottawa's 2011 profile (one row) to bring it into the driver analysis. The dashboard shows how.",
    "Add adult and police-reported data and a newer census.",
    "Refresh the dashboard each year as a standing regional view."], 6.9, 2.4, 5.8, 4.1, 15, C.background1, 10);
}

pres.addSection({ title: "Appendix" });
// A1 approach in detail
{
  const s = slide("Appendix", "Appendix A: the methods behind each step",
    "Reference slide for questions on method. Every step ends in automated checks that must pass before results are written.");
  const rows = [["Step", "Method", "Checks passed"],
    ["Prepare", "Cleaned names, formats and group labels. Moved two misplaced courts. Excluded Ottawa from demographic analysis after three tests. Rates per 1,000 people aged 17 and under", `${CK.checks.passed} of ${CK.checks.total}`],
    ["Correlate", "Spearman rank correlation, 2,000 bootstrap resamples, 10,000 permutation tests, false-discovery correction across 15 tests, north–south gap removed, leave-one-area-out", `${CK.step2_checks.passed} of ${CK.step2_checks.total}`],
    ["Model", "Poisson regression with population exposure and an equal-weight check, three combinations set in advance, ridge and lasso as a cross-check, expected trials from offence mix", `${CK.step3_checks.passed} of ${CK.step3_checks.total}`],
    ["Courts", "Expected result per court from its own offence mix, approximate count intervals, Bonferroni across 54 courts, court regressions on 53 courts, community check without three outlying areas", `${CK.step4_checks.passed} of ${CK.step4_checks.total}`]];
  table(s, rows, 0.6, 1.8, 12.1, [1.6, 8.7, 1.8], { size: 14, rowH: 0.85, name: "Table: methods" });
  source(s, "All scripts, the data dictionary and the dashboard are delivered with this deck and rebuild every number from the source workbook.");
}
// A2 Ottawa
{
  const s = slide("Appendix", "Appendix B: leaving Ottawa out of the driver analysis does not change the conclusions",
    "Three tests support the exclusion. The population missing from the census sheet is within 15 people of Ottawa's 2011 census population. Leaving Ottawa in Leeds would give a false result. And adding Ottawa with any plausible value for each driver does not reverse any strong correlation.");
  picture(s, "ottawa_check", 0.6, 1.75, 7.9, 4.9, "Range of correlations if Ottawa were added at any value seen in the other areas", "left");
  const O = F.ottawa;
  richBullets(s, [["The area is missing. ", `The file lacks ${N(O.missing_population)} people. Ottawa's 2011 census population was ${N(O.census_population)}.`],
    ["Leaving it in Leeds is wrong. ", `Leeds, Grenville and Lanark would show ${O.leeds_supplied.toFixed(0)} cases per 1,000 instead of ${O.leeds_corrected.toFixed(0)}.`],
    ["Conclusions hold. ", `Testing Ottawa at every plausible value for each of ${O.drivers_tested} characteristics, no strong link changes direction.`],
    ["How to resolve it. ", "Add Ottawa's 2011 profile as one row and rerun. Ottawa then joins every analysis."]], 8.9, 1.8, 3.9, 4.8, 14, C.text1, 10);
}
// A3 dashboard tour
{
  const s = slide("Appendix", `Appendix C: the dashboard has ${PAGES} pages, each answering one question`,
    "The dashboard is a Streamlit app that reads the same checked data as this deck. It runs locally and every chart has a table view.");
  picture(s, "dashboard_overview", 0.6, 1.75, 4.1, 3.2, "Retail exposure page of the dashboard", "left");
  picture(s, "dashboard_models", 4.85, 1.75, 4.1, 3.2, "Small models page of the dashboard", "left");
  picture(s, "dashboard_courts", 9.1, 1.75, 3.65, 2.85, "Courts compared page of the dashboard", "left");
  richBullets(s, [["Overview: ", "retail exposure by region"], ["Drivers: ", "what drives cases, youth act offences, small models"], ["After a case is filed: ", "trial rate, case journey, courts compared"], ["Notes: ", "data notes, Ottawa decision, validation checks"]], 0.6, 5.1, 6.2, 1.6, 14, C.text1, 6);
  s.addText("Run: cd deliverables/dashboard, then streamlit run streamlit_app.py", { x: 7.2, y: 5.2, w: 5.5, h: 0.4, fontSize: 14, bold: true, color: C.text1, margin: 0, isTextBox: true });
  s.addText("Each page opens with the answer, explains how to read it, and closes with what it means for Canadian Tire.", { x: 7.2, y: 5.65, w: 5.5, h: 0.9, fontSize: 14, color: C.text1, margin: 0, valign: "top", isTextBox: true });
}
// A4 courts table
{
  const s = slide("Appendix", "Appendix D: the 12 courts that hear the most stock-loss cases, against expectation",
    "These twelve courts hear about two thirds of Ontario's stock-loss cases. Ratios compare each court with the result its own mix of offences predicts. A mark appears only where a court stands out beyond chance across 54 courts, or is at least 25 percent slower or 20 percent faster.");
  const rows = [["Court", "Region", "Stock-loss cases", "Case length", "Withdrawn or stayed", "Guilty plea", "Stands out"]];
  CT.top12.forEach((c) => rows.push([c.court, c.region, N(c.stock), X(c.days, 2), X(c.wd, 2), X(c.gp, 2), c.stands]));
  table(s, rows, 0.6, 1.65, 12.1, [1.45, 1.4, 1.25, 1.1, 1.45, 1.1, 4.35], { size: 12, rowH: 0.36, name: "Table: top 12 courts" });
  source(s, `The 12 courts hear ${P(CT.top12_share)} of Ontario's stock-loss cases. Ratios are to the result expected from each court's own offence mix.`);
}
// A5 data quality
{
  const s = slide("Appendix", "Appendix E: data quality issues found, and how each was treated",
    "The full log of fourteen issues is in the data dictionary workbook (Data Dictionary.xlsx). These are the high and medium priority items.");
  const rows = [["Priority", "Issue", "Treatment"]];
  F.quality_log.filter((q) => q.priority === "High" || q.priority === "Medium").forEach((q) => rows.push([q.priority, q.issue, q.treatment]));
  table(s, rows, 0.6, 1.7, 12.1, [1.0, 6.0, 5.1], { size: 11, rowH: 0.5, name: "Table: data quality" });
}

(async () => {
  await pres.writeFile({ fileName: FILE });
  const { applyTheme } = require(APPLY);
  await applyTheme(FILE, THEME);
  console.log("wrote", FILE);
})();
