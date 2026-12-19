/* Build the analytic summary (Word) from deliverables/facts.json and the dashboard screenshots.
 *
 * Run:  NODE_PATH=<folder with node_modules for docx> node scripts/10_build_summary.js
 * Writes deliverables/Canadian Tire - Youth crime and retail risk (analytic summary).docx
 */
const fs = require("fs");
const path = require("path");
const D = require("docx");
const { Document, Packer, Paragraph, TextRun, Table, TableRow, TableCell, ImageRun, Footer, AlignmentType, LevelFormat, HeadingLevel, BorderStyle, WidthType, ShadingType, PageNumber } = D;

const ROOT = path.resolve(__dirname, "..");
const OUT = path.join(ROOT, "deliverables");
const F = JSON.parse(fs.readFileSync(path.join(OUT, "facts.json"), "utf8"));
const FILE = path.join(OUT, "Canadian Tire - Youth crime and retail risk (analytic summary).docx");

// ---------- numbers ----------
const Pc = (v, d = 0) => `${(v * 100).toFixed(d)}%`;
const X = (v, d = 1) => `${v.toFixed(d)}×`;
const N = (v) => Math.round(v).toLocaleString("en-CA");
const R = F.region, M = F.models, J = F.journey, T = F.trial, CT = F.courts, CK = F.checks, S = F.scale, Y = F.youth_act, CO = F.correlations_all;
const SL = J["Stock loss"], SD = J["Store damage and break-ins"], SF = J["Staff and customer safety"], ALL = J["All offences"];
const months = (d) => (d / 30.4).toFixed(1);
const NW = { 6: "six", 7: "seven", 8: "eight", 9: "nine", 10: "ten" };
const PAGES = NW[S.dashboard_pages] || String(S.dashboard_pages);
const rr = (o) => `${o.ratio.toFixed(2)} (${o.lo.toFixed(2)} to ${o.hi.toFixed(2)})`;

// ---------- layout constants (US Letter, 1 inch margins) ----------
const W = 9360; // content width in DXA
const INK = "191919", RED = "C8102E", DARK = "2B2D2F", LIGHT = "F3F3F3", MID = "D9D9D9", GREY = "666666";

// ---------- building blocks ----------
function runs(text, base = {}) {
  // **bold** markup
  return text.split("**").map((t, i) => new TextRun({ text: t, bold: i % 2 === 1 || base.bold, color: base.color, size: base.size, italics: base.italics })).filter((r) => r);
}
const p = (text, o = {}) => new Paragraph({ children: runs(text, o), spacing: { after: o.after ?? 120, line: 276 }, alignment: o.align, keepNext: o.keepNext, pageBreakBefore: o.pageBreakBefore });
const b = (text) => new Paragraph({ children: runs(text), numbering: { reference: "bullets", level: 0 }, spacing: { after: 80, line: 276 } });
const h1 = (text, pb = false) => new Paragraph({ heading: HeadingLevel.HEADING_1, children: [new TextRun(text)], pageBreakBefore: pb });
const h2 = (text) => new Paragraph({ heading: HeadingLevel.HEADING_2, children: [new TextRun(text)] });
const cap = (text) => new Paragraph({ children: [new TextRun({ text, bold: true, size: 19, color: GREY })], spacing: { before: 160, after: 80 }, keepNext: true });
const note = (text) => new Paragraph({ children: [new TextRun({ text, italics: true, size: 18, color: GREY })], spacing: { before: 60, after: 160 } });
const mono = (text) => new Paragraph({ children: [new TextRun({ text, font: "Courier New", size: 19 })], spacing: { after: 40 }, shading: { type: ShadingType.CLEAR, fill: LIGHT, color: "auto" }, indent: { left: 120 } });

function table(rows, widths, o = {}) {
  const size = o.size || 19;
  const border = { style: BorderStyle.SINGLE, size: 4, color: MID };
  const borders = { top: border, bottom: border, left: border, right: border };
  const total = widths.reduce((a, c) => a + c, 0);
  const trs = rows.map((r, i) => new TableRow({
    tableHeader: i === 0, cantSplit: true,
    children: r.map((c, j) => new TableCell({
      width: { size: widths[j], type: WidthType.DXA }, borders, verticalAlign: "center",
      margins: { top: 60, bottom: 60, left: 100, right: 100 },
      shading: i === 0 ? { type: ShadingType.CLEAR, fill: DARK, color: "auto" } : i % 2 === 0 ? { type: ShadingType.CLEAR, fill: LIGHT, color: "auto" } : { type: ShadingType.CLEAR, fill: "FFFFFF", color: "auto" },
      children: [new Paragraph({ alignment: o.align && o.align[j] ? o.align[j] : AlignmentType.LEFT, children: runs(String(c), { size, bold: i === 0 || (o.boldFirst && j === 0), color: i === 0 ? "FFFFFF" : INK }) })],
    })),
  }));
  return new Table({ width: { size: total, type: WidthType.DXA }, columnWidths: widths, rows: trs });
}
function fig(name, widthIn, caption, alt) {
  const im = F.images[name], px = Math.round(widthIn * 96), h = Math.round(px * im.h / im.w);
  return [
    new Paragraph({ alignment: AlignmentType.CENTER, spacing: { before: 120, after: 60 }, keepNext: true, children: [new ImageRun({ type: "png", data: fs.readFileSync(path.join(OUT, "images", im.file)), transformation: { width: px, height: h }, altText: { title: caption, description: alt, name } })] }),
    new Paragraph({ alignment: AlignmentType.CENTER, spacing: { after: 160 }, children: [new TextRun({ text: caption, italics: true, size: 18, color: GREY })] }),
  ];
}
const gap = () => new Paragraph({ children: [], spacing: { after: 80 } });

// =====================================================================
const body = [];
const add = (...x) => x.flat().forEach((e) => body.push(e));

// ---------- title ----------
add(new Paragraph({ heading: HeadingLevel.TITLE, children: [new TextRun("Youth crime and retail risk in Ontario")] }));
add(new Paragraph({ spacing: { after: 60 }, children: [new TextRun({ text: "Analytic summary", size: 30, bold: true, color: RED })] }));
add(new Paragraph({ spacing: { after: 240 }, children: [new TextRun({ text: "Prepared for Canadian Tire  |  Advanced Analytics case study  |  December 2026", size: 20, color: GREY })] }));

// ---------- 1. summary ----------
add(h1("1. Summary"));
add(p(`This report answers the three questions in the case study brief and adds a fourth that matters to a retailer: what happens to a case after it is filed. It uses ${N(S.received)} youth court cases received at ${S.courts} Ontario courts and 2011 census characteristics for ${S.health_units} health units. The file does not say which population it covers. Its layout and court totals match the Ontario Court of Justice youth statistics, so we treat it as youth court cases.`));
add(p("**What we found**", { keepNext: true }));
add(b(`**Region is the clearest pattern.** Per 1,000 people aged 17 and under, northern Ontario's youth case rate is ${X(R.stock_loss.ratio)} the rest of the province for stock loss, ${X(R.store_damage.ratio)} for store damage and break-ins, ${X(R.safety.ratio)} for staff and customer safety and ${X(R.all.ratio)} for all youth cases.`));
add(b(`**Community makeup adds little beyond region.** Of 15 census characteristics, ${F.correlations_summary.reliable} link to youth case rates and ${F.correlations_summary.hold_after_gap} still do once the north–south gap is removed. Held together with region, immigrant share still goes with lower rates only for store damage (rate ratio ${M.store_damage.immigrant.ratio.toFixed(2)} per standard deviation) and youth act offences (${M.ycja.immigrant.ratio.toFixed(2)}).`));
add(b(`**Youth act offences have much the same drivers as other offences.** ${Y.agree} characteristics link the same way for both. The ${Y.differ_reliably.length} that differ reliably are employment and unemployment measures, and none differ once the north–south gap is removed.`));
add(b(`**Trial rate depends on the offence, not the community.** ${Pc(T.overall, 1)} of completed cases go to trial: ${Pc(T.rate["Theft"], 1)} for theft, ${Pc(T.rate["Sexual Assault"], 1)} for sexual assault. Four areas have clearly more trials than their own offence mix predicts, and no community characteristic explains why.`));
add(b(`**After a case is filed, most reported cases end without a verdict.** A stock-loss case stays open about ${Math.round(SL.days)} days (${months(SL.days)} months) over ${SL.appearances.toFixed(1)} court appearances. ${Pc(SL.withdrawn)} are withdrawn or stayed, ${Pc(SL.guilty)} end in a guilty plea and ${Pc(SL.trial, 1)} reach trial. ${Pc(ALL.collapse)} of cases that reach a trial date end that day without a trial.`));
add(b(`**The court matters.** Newmarket, Toronto and Brampton withdraw or stay ${X(CT.wd_high[CT.wd_high.length - 1].ratio, 2)} to ${X(CT.wd_high[0].ratio, 2)} what their offence mix predicts, and ${CT.wd_low.length} courts far fewer. Region, court size and community makeup do not account for the differences.`));
add(p("**What it means for Canadian Tire**", { keepNext: true }));
add(b("Plan regional loss prevention around the north–south gap first, and use community makeup as context only."));
add(b(`Keep evidence for at least the typical case length (about ${months(SL.days)} months for theft, ${months(SF.days)} for safety incidents), and do not rely on a verdict for recovery.`));
add(b(`Ask Crown and local diversion contacts how theft cases are handled in the courts that matter most. The 12 courts that hear the most stock-loss cases hear ${Pc(CT.top12_share)} of them.`));
add(b("Ask about witness-on-call arrangements, because most trial dates end without testimony."));
add(b("Join Canadian Tire's own incident, shrink and store-location data to test whether the court patterns match what stores see."));

// ---------- 2. question and scope ----------
add(h1("2. The question and the scope"));
add(p("The brief asks us to prepare and combine two tables, test for correlations, explore the data, and present the findings as a client deliverable. It suggests three questions. We answered each and added a fourth, framed for a retailer."));
add(cap("Table 1. Questions and where they are answered"));
add(table([["Question", "Short answer", "Section"],
  ["What are the demographic drivers of crime (cases received)?", "Region first. Immigrant share and school completion link to lower rates, and most other links fade once the north is set aside.", "5.1 to 5.3"],
  ["Are the drivers of youth act offences different from those of all offences?", "Mostly no. Only employment and unemployment measures differ, and not once the north–south gap is removed.", "5.4"],
  ["What drives the trial rate?", "The type of offence. No community characteristic is reliable. Four areas have more trials than their offence mix predicts.", "5.5"],
  ["What happens after a case is filed? (added)", "About four months, usually a withdrawal or guilty plea, and trial dates rarely produce a trial. Courts differ.", "5.6, 5.7"]], [3100, 5200, 1060], { size: 19, boldFirst: true }));
add(gap());
add(p(`The accompanying dashboard has ${PAGES} pages, one for each question. This report follows the same order and every figure here comes from the same checked data.`));

// ---------- 3. data and preparation ----------
add(h1("3. Data and preparation"));
add(h2("3.1 What we were given"));
add(table([["Sheet", "Contents", "Size"],
  ["population_education_income", "2011 census characteristics for each Ontario health unit: family structure, income, work, education, immigration and visible minority share", "35 rows, 36 columns"],
  ["Criminal_Offences", "For each court location and offence type: cases received, completed and pending, average days and appearances, and how cases ended (before trial, at the trial date, after a trial)", "1,674 rows, 21 columns"]], [2600, 5300, 1460], { size: 19, boldFirst: true }));
add(gap());
add(h2("3.2 Fixes that made the join trustworthy"));
add(b(`**Ottawa has no demographics.** The court file counts ${S.ottawa_cases} Ottawa cases under Leeds, Grenville and Lanark. Ottawa's own health unit is missing from the census sheet, which is short ${N(F.ottawa.missing_population)} people against Ottawa's 2011 census population of ${N(F.ottawa.census_population)}. Leaving Ottawa in Leeds would show ${F.ottawa.leeds_supplied.toFixed(0)} cases per 1,000 young people there instead of ${F.ottawa.leeds_corrected.toFixed(0)}. Ottawa is left out of the demographic analysis and kept in every total and in all court analyses.`));
add(b("**Two courts sat in the wrong area.** The Perth and Simcoe courts were matched by name to Perth District and Simcoe Muskoka. The towns are in Lanark and Norfolk counties, and the court service's own regions agree, so both were moved."));
add(b("**Formats did not match.** The file had 68 spellings for 35 health units, percentages stored as text for 42 courts and decimals for 12, one offence group with two names and four negative counts that are valid transfer adjustments."));
add(p(`Rates use the number of people aged 17 and under as the base, because raw counts mostly measure population (correlation 0.93). A full list of ${F.quality_log.length} issues and their treatment is in Appendix D, and the data dictionary workbook defines all 57 columns.`));
add(h2("3.3 Validation"));
add(p(`Each analysis step ends in automated checks that must pass before results are written. Across the four steps, ${CK.all_passed} of ${CK.all_total} checks pass. They include recalculating shares and trial rates from counts, confirming that expected counts add up to observed totals, and testing every statistical routine against an independent calculation.`));

// ---------- 4. approach ----------
add(h1("4. Approach"));
add(table([["Step", "What we did", "Checks"],
  ["A. Prepare", "Cleaned and joined the two sheets, moved two misplaced courts, tested the Ottawa exclusion three ways, and built a data dictionary", `${CK.checks.passed} of ${CK.checks.total}`],
  ["B. Correlate", "Spearman rank correlations of 15 characteristics with case rates, with 95% ranges from 2,000 resamples, 10,000 permutation tests, a correction for testing 15 things at once, a version with the north–south gap removed, and leave-one-area-out checks", `${CK.step2_checks.passed} of ${CK.step2_checks.total}`],
  ["C. Model", "Small regressions that hold region and one or two characteristics together, with an equal-weight check. A ridge and lasso cross-check on which characteristics matter", `${CK.step3_checks.passed} of ${CK.step3_checks.total}`],
  ["C. Explore", "How long cases take, how they end, trial dates, and each court compared with what its own offence mix predicts. Court-level regressions and a community check", `${CK.step4_checks.passed} of ${CK.step4_checks.total}`],
  ["D. Present", `The dashboard (${PAGES} pages), a client presentation and this summary`, "n/a"]], [1500, 6460, 1400], { size: 19, boldFirst: true }));
add(gap());
add(p("**How to read the results.** A correlation runs from −1 to 1. A rate ratio of 1 means no difference, 2 means twice the rate and 0.8 means 20% lower. A result is called reliable when it holds after allowing for many tests at once. Links describe area averages and do not show cause. The models are for explanation and are not used to forecast. Appendix C defines every term."));

// ---------- 5. findings ----------
add(h1("5. Findings", true));
add(h2("5.1 Where youth case rates are highest"));
add(p(`Northern Ontario has ${N(F.north_units)} health units. Their youth case rate is well above the rest of the province in every risk group, and widest for store damage and break-ins.`));
add(cap("Table 2. Youth case rates, northern Ontario against the rest"));
const rk = [["Stock loss", "stock_loss", S.stock_loss_cases], ["Store damage and break-ins", "store_damage", S.store_damage_cases], ["Staff and customer safety", "safety", S.safety_cases], ["All youth cases", "all", S.received]];
add(table([["Risk group", "Cases received", "Northern rate", "Rest of Ontario", "Ratio"], ...rk.map(([n, k, c]) => [n, N(c), R[k].north_rate.toFixed(1), R[k].rest_rate.toFixed(1), X(R[k].ratio)])], [3300, 1500, 1500, 1560, 1500], { size: 19, boldFirst: true, align: [AlignmentType.LEFT, AlignmentType.RIGHT, AlignmentType.RIGHT, AlignmentType.RIGHT, AlignmentType.RIGHT] }));
add(note("Rates are cases per 1,000 people aged 17 and under. Cases received covers all 54 courts. Rates use the 35 health units with demographics, so Ottawa is excluded."));
add(p(`The highest areas for stock loss are ${R.stock_loss.top.map((u) => `${u.unit} (${u.rate.toFixed(1)})`).join(", ")} per 1,000.`));

add(h2("5.2 What goes with case rates"));
add(p(`Taken one at a time, ${F.correlations_summary.reliable} of 15 characteristics link to youth case rates after allowing for 15 tests at once. Areas with more immigrants, more recent immigrants and more high school graduates have lower rates. Only ${F.correlations_summary.hold_after_gap} still hold once the north–south gap is removed, because northern areas differ from the south on many characteristics. For example, the median northern area is ${F.immigrant_median.north.toFixed(0)}% immigrants against ${F.immigrant_median.rest.toFixed(0)}% elsewhere.`));
add(fig("drivers_all", 6.0, "Figure 1. Correlation of each characteristic with the youth case rate (filled: reliable; diamonds: north–south gap removed)", "Dot plot of the correlation of 15 area characteristics with the youth case rate"));
const ck = ["immigrant_pct", "recent_imm_pct_of_pop", "visible_minority_pct", "hs_grad_pct_25_29", "employment_rate_25_54", "lone_parent_male_pct", "avg_income_2010", "low_income_family_pct", "unemployment_rate"];
add(cap("Table 3. Selected correlations with the youth case rate"));
add(table([["Characteristic", "Correlation (95% range)", "North–south gap removed", "Holds after the gap?"], ...ck.map((k) => { const c = CO[k]; return [c.label, `${c.rho.toFixed(2)} (${c.lo.toFixed(2)} to ${c.hi.toFixed(2)})`, c.rho_north.toFixed(2), c.q < 0.05 && c.q_north < 0.05 ? "Yes" : c.q < 0.05 ? "No, fades" : "Not reliable"]; })], [3500, 2400, 1900, 1560], { size: 18, boldFirst: true }));
add(note("For stock loss and staff safety, none of the reliable links hold once the gap is removed. For store damage, 5 of 6 do."));

add(h2("5.3 Do the links survive when characteristics are held together?"));
add(p("A small regression puts region and one or two characteristics in a single model and asks whether each link still shows once the others are held the same. The immigration measures move together, so immigrant share stands in for the group. Three combinations were set in advance from the correlation results, and nothing was searched across all combinations."));
const names = { stock_loss: "Stock loss", store_damage: "Store damage and break-ins", safety: "Staff and customer safety", all: "All youth cases", ycja: "Youth act offences", other: "All other offences" };
const verdict = (v, o) => (v === "holds" ? `Holds, ${o.ratio.toFixed(2)}` : v === "partial" ? `Partly, ${o.ratio.toFixed(2)}` : `No link, ${o.ratio.toFixed(2)}`);
add(cap("Table 4. Rate ratio per standard deviation, with region and the other characteristic held the same"));
add(table([["Risk type", "Northern gap, alone", "Northern gap, held", "Immigrant share", "High school completion"], ...Object.entries(names).map(([k, n]) => [n, X(M[k].north_alone.ratio), X(M[k].north_held.ratio), verdict(M[k].immigrant_verdict, M[k].immigrant), verdict(M[k].hs_verdict, M[k].hs)])], [2700, 1500, 1500, 1860, 1800], { size: 18, boldFirst: true }));
add(note("Holds: clear in both the main result and an equal-weight check. Partly: clear only when larger areas count more. One standard deviation is about 12 points of immigrant share and 4 points of high school completion."));
add(p(`For store damage and break-ins, immigrant share still goes with a ${Pc(1 - M.store_damage.immigrant.ratio)} lower rate per standard deviation, with ${rr(M.store_damage.immigrant)} as the 95% range. Immigrant share and school completion account for ${Pc(M.store_damage.gap_absorbed)} of the northern gap for store damage and ${Pc(M.ycja.gap_absorbed)} for youth act offences. For the other risk types the gap barely moves, so region is a link in its own right.`));
add(fig("models_forest_store_damage", 5.6, "Figure 2. Store damage and break-ins: rate ratios with region and the characteristics held the same", "Forest plot of rate ratios for region, immigrant share and school completion"));
add(p(`As a cross-check, ridge and lasso regression let all 15 characteristics and region compete at once. They agree on which characteristics matter and in which direction. They also point to one lead the small models underuse: male lone-parent share goes with higher rates in every risk type (kept in ${Pc(F.ml.male_lone_parent_picked_min)} to ${Pc(F.ml.male_lone_parent_picked_max)} of resamples). Treat it as a lead to test.`));

add(h2("5.4 Youth act offences against all other offences"));
add(p(`Youth Criminal Justice Act offences are charges under the youth justice law itself, such as breaking a youth order. They are ${Pc(Y.share, 1)} of cases and are not shop crime. Because all cases already include them, we compare them with all other offences.`));
add(fig("youth_act", 5.8, "Figure 3. Correlations for youth act offences (red) and all other offences (grey)", "Dumbbell chart comparing the correlations of 15 characteristics for youth act offences and other offences"));
add(b(`${Y.agree} of 15 characteristics link the same way for both groups, and areas with high youth act rates also have high rates for other offences (correlation ${Y.rate_correlation.toFixed(2)}).`));
add(b(`${Y.differ_reliably.length} characteristics differ reliably, all about work: ${Y.differ_reliably.map((d) => d.label.toLowerCase()).join(", ")}. None differ once the north–south gap is removed.`));
add(b(`Held with region, immigrant share links to youth act offences more strongly (${M.ycja.immigrant.ratio.toFixed(2)} per standard deviation) than to other offences (${M.other.immigrant.ratio.toFixed(2)}, no link).`));

add(h2("5.5 What drives the trial rate"));
add(p(`${Pc(T.overall, 1)} of completed cases (${T.trials} of ${N(T.disposed)}) end in a trial. The type of offence matters most, and the offences in Canadian Tire's retail groups almost never go to trial.`));
add(fig("trial_offence", 4.4, "Figure 4. Trial rate by offence type, with 95% range", "Dot plot of the share of completed cases that ended in a trial, by offence type"));
add(b(`Theft ${Pc(T.rate["Theft"], 1)}, fraud ${Pc(T.rate["Fraud"], 1)}, possession of stolen property ${Pc(T.rate["Possess Stolen Property"], 1)}. Robbery ${Pc(T.rate["Robbery"], 1)}, major assault ${Pc(T.rate["Major Assault"], 1)}, sexual assault ${Pc(T.rate["Sexual Assault"], 1)}.`));
add(b(`Differences between areas are far larger than chance (chi-square ${T.chi_square.toFixed(0)} on ${T.chi_df} degrees of freedom), yet the offence mix explains little of them. ${T.high_areas.length} areas have clearly more trials than their own mix predicts: ${T.high_areas.map((a) => `${a.unit} (${a.trials} against ${a.expected.toFixed(0)} expected)`).join(", ")}.`));
add(b(`No community characteristic links reliably to the trial rate (smallest adjusted p-value ${T.smallest_q.toFixed(2)}), and no regression beats simply using the expected number of trials.`));

add(h2("5.6 After a case is filed"));
add(p("These figures use all 54 courts, including Ottawa, because they need no demographics."));
add(cap("Table 5. Length and outcomes of completed cases"));
const gr = ["Stock loss", "Store damage and break-ins", "Staff and customer safety", "Other offences", "All offences"];
add(table([["Group", "Completed", "Days", "Appearances", "Withdrawn or stayed", "Guilty plea", "Trial"], ...gr.map((g) => [g, N(J[g].disposed), Math.round(J[g].days), J[g].appearances.toFixed(1), Pc(J[g].withdrawn), Pc(J[g].guilty), Pc(J[g].trial, 1)])], [2500, 1100, 800, 1200, 1460, 1200, 1100], { size: 18, boldFirst: true, align: [AlignmentType.LEFT, AlignmentType.RIGHT, AlignmentType.RIGHT, AlignmentType.RIGHT, AlignmentType.RIGHT, AlignmentType.RIGHT, AlignmentType.RIGHT] }));
add(note("Average days run from the first scheduled appearance to the last and leave out cases with bench warrants. The file does not say why a case is withdrawn or stayed."));
add(b(`**Length.** Theft takes ${Math.round(F.journey_types_days["Theft"])} days, break and enter ${Math.round(F.journey_types_days["Break and Enter"])}, robbery ${Math.round(F.journey_types_days["Robbery"])} and sexual assault ${Math.round(F.journey_types_days["Sexual Assault"])}. Pending cases match cases received times average days over 365 (within 5% and correlated ${CT.little_corr.toFixed(2)} across courts), which fits a 12-month period.`));
add(b(`**Endings.** Where a case is heard changes the odds. ${Pc(F.journey_stock_regions.high.share)} of stock-loss cases are withdrawn or stayed in the ${F.journey_stock_regions.high.region} court region, against ${Pc(F.journey_stock_regions.low.share)} in the ${F.journey_stock_regions.low.region}.`));
add(fig("journey_regions", 5.8, "Figure 5. How stock-loss cases ended, by court region", "Stacked bars of how stock-loss cases ended in each court region"));
add(b(`**Trial dates.** A case reaches a trial date when it is still open on its scheduled trial day. ${Pc(ALL.collapse)} of the ${N(ALL.trial_date)} that did ended that day without a trial, through a guilty plea or a withdrawal. For stock loss it is ${Pc(SL.collapse)}, but only ${SL.trial_date} cases reached a trial date. No court stands out beyond chance (spread ${CT.spread.collapse.toFixed(1)}, where 1.0 is chance alone).`));
add(fig("journey_trialdate", 5.8, "Figure 6. How cases that reached a trial date ended, by risk group", "Stacked bars of how cases ended on their trial date"));

add(h2("5.7 Courts compared"));
add(p(`Courts hear different mixes of offences, so each court is compared with the result its own mix predicts. A ratio of 1.4 means 40% more than expected. A court is flagged only when it is beyond what chance allows across ${S.courts} courts.`));
add(b(`**Withdrawals.** ${CT.wd_high.length} courts withdraw or stay far more than expected: ${CT.wd_high.map((c) => `${c.court} ${X(c.ratio, 2)}`).join(", ")}. ${CT.wd_low.length} courts have far fewer, led by ${CT.wd_low.slice(0, 3).map((c) => `${c.court} ${X(c.ratio, 2)}`).join(", ")}. The spread between courts is ${CT.spread.withdrawn.toFixed(1)} times what chance alone would give.`));
add(b(`**Guilty pleas** mirror this: ${CT.gp_high.length} courts have more than expected, led by ${CT.gp_high.slice(0, 3).map((c) => c.court).join(", ")}, while Toronto, Brampton and Newmarket have far fewer.`));
add(b(`**Case length.** ${CT.slow.length} courts run at least 25% slower than expected (${CT.slow.map((c) => c.court).join(", ")}) and ${CT.fast} at least 20% faster. Only averages are in the file, so there is no test of chance, and small courts swing with a few long cases.`));
add(...fig("courts_withdrawn_short", 4.8, "Figure 7. Withdrawn or stayed against expected: highest 12 and lowest 12 of 54 courts", "Dot plot of the ratio of withdrawn or stayed cases to expected for 24 courts"));
add(h2("5.8 Why the courts differ"));
const mw = CT.models.withdrawn;
add(b(`**Court region and size.** Court-level regressions on 53 courts (Toronto is one court and is described, not modelled) show northern courts and larger courts do not clearly differ on length, withdrawals, guilty pleas or trial-date endings. For withdrawals the ratio for northern courts is ${mw.north["Main result"].ratio.toFixed(2)} (95% range ${mw.north["Main result"].lo.toFixed(2)} to ${mw.north["Main result"].hi.toFixed(2)}). The spread between courts only falls from ${CT.spread.withdrawn.toFixed(1)} to ${CT.spread.withdrawn_model.toFixed(1)}.`));
add(b(`**Communities.** ${F.communities.reliable} census characteristics link to each health unit's withdrawal ratio, led by ${F.communities.top[0].label.toLowerCase()} (correlation ${F.communities.top[0].rho.toFixed(2)}). ${F.communities.hold_without} still do without Toronto, Peel and York, the three areas whose courts stand out most. So the links mostly show those three courts, not a general pattern across communities.`));
add(b("**Likely cause.** Something the file lacks, such as local diversion programs, Crown screening or the detail of cases within an offence type. The file does not say why a case is withdrawn, so this is a possibility to check, not a finding."));
add(...fig("courts_communities", 5.4, "Figure 8. Community characteristics against the withdrawal ratio (filled: reliable; diamonds: north–south gap removed)", "Dot plot of the correlation of 15 characteristics with the ratio of withdrawals to expected"));

// ---------- 6. implications ----------
add(h1("6. What this means for Canadian Tire", true));
add(table([["What we found", "What it means", "Suggested action"],
  [`The north has ${X(R.stock_loss.ratio)} to ${X(R.store_damage.ratio)} the youth case rate. Store damage is highest`, "Regional exposure is mostly geographic", "Start regional loss-prevention planning with the north, store damage first, and test it against store incident data"],
  [`Stock-loss cases stay open about ${months(SL.days)} months and safety cases ${months(SF.days)}`, "Evidence and records may be needed for months", "Keep footage, receipts and incident records for at least the typical case length"],
  [`${Pc(SL.withdrawn)} of stock-loss cases are withdrawn or stayed and ${Pc(SL.guilty)} end in a guilty plea`, "A verdict is not a reliable route to recovery", "Pair police reports with recovery and loss-prevention steps that do not rely on a conviction"],
  [`${CT.wd_high.map((c) => c.court).join(", ")} withdraw far more than expected. 12 courts hear ${Pc(CT.top12_share)} of stock-loss cases`, "Local court practice matters", "Ask Crown and local diversion contacts in those courts how theft cases are handled, starting with the 12 busiest (Appendix E)"],
  [`${Pc(ALL.collapse)} of trial dates end without a trial`, "Staff may be scheduled and never heard", "Ask the Crown about witness-on-call arrangements"],
  ["Area makeup adds little beyond region", "No demographic lever for these offences", "Use area data as context only, never to profile customers, staff or neighbourhoods"]], [3200, 2400, 3760], { size: 19, boldFirst: true }));

// ---------- 7. limitations ----------
add(h1("7. Limitations"));
add(b("**Youth court only.** Adult cases, which are likely most retail crime, are not in the file."));
add(b("**Court location, not store location.** A theft case is counted at the court that heard it. The file does not say where it happened or whether a shop was involved."));
add(b("**One undated period.** It fits a 12-month window and is closest to the published 2013 report, so use it for patterns and not for current risk. Demographics refer to 2010 and 2011."));
add(b(`**${S.health_units} health units, ${F.north_units} of them northern.** These are patterns to investigate, not rules, and small differences cannot be detected.`));
add(b("**Links, not causes.** Results describe area averages. A characteristic may stand in for something the file lacks, and nothing here says anything about individuals."));
add(b("**Our retail groups are a judgement.** Stock loss, store damage and break-ins, and staff and customer safety combine offence types that matter to retailers. They are not categories in the source."));

// ---------- 8. next steps ----------
add(h1("8. Next steps"));
add(b("Join Canadian Tire's store locations, incidents and shrink by health unit and court area, then test whether the court patterns match the company's own data."));
add(b("Add Ottawa's 2011 profile as one row in data/external/ottawa_demographics.csv. Ottawa then joins every analysis and the dashboard note disappears."));
add(b("Add adult and police-reported data and a newer census."));
add(b("Refresh the dashboard each year as a standing regional view."));

// ---------- appendices ----------
add(h1("Appendix A. Validation checks", true));
add(table([["Step", "Checks passed", "Examples"],
  ["A. Prepare", `${CK.checks.passed} of ${CK.checks.total}`, "Shares and trial rates recalculated from counts match the source. Disposals add up. Every health unit name joins"],
  ["B. Correlate", `${CK.step2_checks.passed} of ${CK.step2_checks.total}`, "Rank correlations match pandas. Permutation results stable across two seeds. Intervals contain the estimates"],
  ["C. Model", `${CK.step3_checks.passed} of ${CK.step3_checks.total}`, "Score equations satisfied. Leave-one-out by weights equals refitting. Ridge matches an independent solution. Ridge cannot predict shuffled outcomes"],
  ["C. Explore", `${CK.step4_checks.passed} of ${CK.step4_checks.total}`, "Expected counts add up to observed. Count intervals match exact Poisson. Pending cases fit a 12-month window"]], [1700, 1600, 6060], { size: 19, boldFirst: true }));
add(h1("Appendix B. Reproducing the analysis"));
add(p("All scripts are in the scripts folder and rebuild every number from the source workbook. Run them from the project folder in this order:"));
["python scripts/02_prepare_data.py", "python scripts/03_check_ottawa.py", "python scripts/04_correlations.py", "python scripts/05_models.py", "python scripts/06_court_outcomes.py", "python scripts/01_build_data_dictionary.py", "cd deliverables/dashboard", "streamlit run streamlit_app.py"].forEach((l) => add(mono(l)));
add(gap());
add(p("The presentation and this summary are built from the same checked data by scripts/07_capture_screenshots.py, 08_collect_facts.py, 09_build_deck.js and 10_build_summary.js."));
add(h1("Appendix C. Glossary"));
add(table([["Term", "Meaning"],
  ["Case rate", "Cases received per 1,000 people aged 17 and under, for each health unit"],
  ["Correlation", "How closely two things move together across areas, from −1 to 1. It uses ranks, so one extreme area cannot dominate"],
  ["Reliable", "Holds after allowing for many tests at once (false-discovery adjusted p-value below 0.05)"],
  ["North–south gap removed", "The seven northern units are shifted to the same average as the rest before comparing"],
  ["Rate ratio", "1 means no difference, 2 means twice the rate, 0.8 means 20% lower. Per standard deviation for a characteristic, and northern against the rest for region"],
  ["Held the same", "A characteristic's link is measured among areas that are alike on the other characteristics in the model"],
  ["Expected result", "The Ontario figure for each offence type applied to a court's own mix of offences"],
  ["Withdrawn or stayed", "A case ended without a verdict because the Crown withdrew or stayed it. The file does not say why"],
  ["Trial date ending", "A case still open on its scheduled trial day that ended that day, with a plea or a withdrawal, without a trial"]], [2600, 6760], { size: 19, boldFirst: true }));
add(h1("Appendix D. Data quality log"));
add(table([["Priority", "Issue", "Treatment"], ...F.quality_log.map((q) => [q.priority, q.issue, q.treatment])], [900, 4300, 4160], { size: 17, boldFirst: true }));
add(h1("Appendix E. The 12 courts that hear the most stock-loss cases", true));
add(table([["Court", "Region", "Stock loss", "Length", "Withdrawn", "Guilty plea", "Stands out"], ...CT.top12.map((c) => [c.court, c.region, N(c.stock), X(c.days, 2), X(c.wd, 2), X(c.gp, 2), c.stands])], [1250, 1200, 900, 800, 1000, 950, 3260], { size: 17, boldFirst: true }));
add(note(`These courts hear ${Pc(CT.top12_share)} of Ontario's stock-loss cases. Ratios are to the result expected from each court's own offence mix.`));
add(h1("Appendix F. The Ottawa exclusion"));
add(p(`Three tests support leaving Ottawa out of the demographic analysis. The census sheet is short ${N(F.ottawa.missing_population)} people against Ottawa's 2011 population of ${N(F.ottawa.census_population)}. Leaving Ottawa in Leeds, Grenville and Lanark gives a false result. And adding Ottawa at any plausible value for each of ${F.ottawa.drivers_tested} characteristics does not reverse any strong correlation.`, { keepNext: true }));
add(...fig("ottawa_check", 5.4, "Figure 9. Range of correlations if Ottawa were added at any value seen in the other areas", "Dot plot of the range of correlations if Ottawa were added"));

// ---------- document ----------
const doc = new Document({
  creator: "Advanced Analytics case study", title: "Youth crime and retail risk in Ontario: analytic summary", description: "Analytic summary for Canadian Tire",
  styles: {
    default: { document: { run: { font: "Calibri", size: 22, color: INK } } },
    paragraphStyles: [
      { id: "Title", name: "Title", basedOn: "Normal", next: "Normal", quickFormat: true, run: { font: "Calibri", size: 52, bold: true, color: DARK }, paragraph: { spacing: { before: 0, after: 80 } } },
      { id: "Heading1", name: "Heading 1", basedOn: "Normal", next: "Normal", quickFormat: true, run: { font: "Calibri", size: 32, bold: true, color: DARK }, paragraph: { spacing: { before: 320, after: 140 }, keepNext: true, outlineLevel: 0 } },
      { id: "Heading2", name: "Heading 2", basedOn: "Normal", next: "Normal", quickFormat: true, run: { font: "Calibri", size: 26, bold: true, color: RED }, paragraph: { spacing: { before: 240, after: 100 }, keepNext: true, outlineLevel: 1 } },
    ],
  },
  numbering: { config: [{ reference: "bullets", levels: [{ level: 0, format: LevelFormat.BULLET, text: "•", alignment: AlignmentType.LEFT, style: { paragraph: { indent: { left: 540, hanging: 270 } } } }] }] },
  sections: [{
    properties: { page: { size: { width: 12240, height: 15840 }, margin: { top: 1440, right: 1440, bottom: 1300, left: 1440 } } },
    footers: { default: new Footer({ children: [new Paragraph({ alignment: AlignmentType.CENTER, children: [new TextRun({ text: "Youth crime and retail risk in Ontario  |  Analytic summary  |  Page ", size: 18, color: GREY }), new TextRun({ children: [PageNumber.CURRENT], size: 18, color: GREY })] })] }) },
    children: body,
  }],
});
Packer.toBuffer(doc).then((buf) => { fs.writeFileSync(FILE, buf); console.log("wrote", FILE); });
