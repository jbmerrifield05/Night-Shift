// Builds slides/Riding_the_Rebalancers.pptx from results/summary.json + results/deck_data.json
//   node slides/build_deck.js
const path = require("path");
const fs = require("fs");
const pptxgen = require("pptxgenjs");
const { applyTheme } = require(process.env.PPTX_SKILL + "/scripts/apply_theme.js");

const ROOT = path.resolve(__dirname, "..");
const S = JSON.parse(fs.readFileSync(path.join(ROOT, "results/summary.json")));
const DD = JSON.parse(fs.readFileSync(path.join(ROOT, "results/deck_data.json")));
const TXT = require("./deck_text.js")(S, DD);         // all wording and numbers live in deck_text.js
const OUT = path.join(ROOT, "slides", "The_Night_Shift.pptx");

const THEME = {
  name: "Closing Bell",
  headFontFace: "Cambria",
  bodyFontFace: "Calibri",
  colors: {
    dk1: "14213D", lt1: "FFFFFF", dk2: "4A5568", lt2: "F3F5F9",
    accent1: "257DE0", accent2: "F47230", accent3: "00B894", accent4: "F2A600",
    accent5: "6A4CE2", accent6: "EC4647", hlink: "257DE0", folHlink: "6A4CE2",
  },
};
const HEX = { navy: "14213D", ink: "191919", ink2: "666666", grid: "E6E6E6", blue: "257DE0", orange: "F47230",
  aqua: "00B894", gray: "9C9C9C", red: "EC4647", tint: "F3F5F9", white: "FFFFFF", ice: "CADCFC" };

const pres = new pptxgen();
pres.layout = "LAYOUT_WIDE";                             // 13.33 x 7.5 in
pres.author = "Jackson Merrifield";
pres.title = "The Night Shift";
pres.theme = { headFontFace: THEME.headFontFace, bodyFontFace: THEME.bodyFontFace };
const C = pres.SchemeColor;

// ------------------------------------------------------------------ layouts
pres.defineSlideMaster({
  title: "TITLE_DARK",
  background: { color: HEX.navy },
  objects: [
    { placeholder: { options: { name: "title", type: "title", x: 0.8, y: 2.1, w: 11.7, h: 1.3, fontSize: 48, bold: true,
      color: C.background1, fontFace: THEME.headFontFace, valign: "bottom", align: "left" }, text: "" } },
    { placeholder: { options: { name: "body", type: "body", x: 0.8, y: 3.5, w: 11.0, h: 1.0, fontSize: 22,
      color: "CADCFC", valign: "top", align: "left" }, text: "" } },
  ],
});
pres.defineSlideMaster({
  title: "CONTENT",
  background: { color: HEX.white },
  margin: [0.5, 0.6, 0.6, 0.6],
  objects: [
    { placeholder: { options: { name: "title", type: "title", x: 0.6, y: 0.3, w: 10.2, h: 1.0, fontSize: 26, bold: true,
      color: C.text1, fontFace: THEME.headFontFace, valign: "middle", align: "left" }, text: "" } },
    { text: { text: "The Night Shift  |  FIN 7053", options: { x: 0.6, y: 7.05, w: 6, h: 0.3, fontSize: 10, color: HEX.ink2 } } },
  ],
  slideNumber: { x: 12.3, y: 7.05, w: 0.5, h: 0.3, fontSize: 10, color: HEX.ink2, align: "right" },
});
pres.defineSlideMaster({
  title: "CLOSING_DARK",
  background: { color: HEX.navy },
  objects: [
    { placeholder: { options: { name: "title", type: "title", x: 0.6, y: 0.45, w: 12.1, h: 1.0, fontSize: 34, bold: true,
      color: C.background1, fontFace: THEME.headFontFace, align: "left" }, text: "" } },
  ],
  slideNumber: { x: 12.3, y: 7.05, w: 0.5, h: 0.3, fontSize: 10, color: "CADCFC", align: "right" },
});

// ------------------------------------------------------------------ helpers
const axis = (extra = {}) => ({
  catAxisLabelColor: HEX.ink2, valAxisLabelColor: HEX.ink2, catAxisLabelFontSize: 11, valAxisLabelFontSize: 11,
  catAxisLabelFontFace: "+mn-lt", valAxisLabelFontFace: "+mn-lt", valGridLine: { color: HEX.grid, size: 0.75 },
  catGridLine: { style: "none" }, catAxisLineShow: false, valAxisLineShow: false, legendFontFace: "+mn-lt",
  legendFontSize: 11, legendColor: HEX.ink2, titleFontFace: "+mn-lt", titleColor: HEX.ink, titleFontSize: 13, ...extra,
});
function tag(slide, label, x = 11.0) {
  slide.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y: 0.5, w: 1.7, h: 0.38, rectRadius: 0.19, fill: { color: C.background2 },
    line: { color: C.background2 }, objectName: "section tag" });
  slide.addText(label, { x, y: 0.5, w: 1.7, h: 0.38, fontSize: 11, bold: true, color: C.accent1, align: "center",
    valign: "middle", margin: 0, isTextBox: true, objectName: "section tag text" });
}
function card(slide, x, y, w, h, opts = {}) {
  slide.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y, w, h, rectRadius: 0.08, fill: { color: opts.fill || C.background2 },
    line: { color: opts.fill || C.background2 }, objectName: opts.name || "card" });
}
function stat(slide, x, y, w, big, label, color) {
  card(slide, x, y, w, 1.25, { name: `stat ${label}` });
  slide.addText(big, { x: x + 0.15, y: y + 0.08, w: w - 0.3, h: 0.7, fontSize: 30, bold: true, color: color || C.accent1,
    fontFace: THEME.headFontFace, margin: 0, isTextBox: true, valign: "bottom" });
  slide.addText(label, { x: x + 0.15, y: y + 0.8, w: w - 0.3, h: 0.38, fontSize: 12, color: C.text2, margin: 0,
    isTextBox: true, valign: "top" });
}
function bullets(slide, items, x, y, w, h, size = 15) {
  slide.addText(items.map((t, i) => ({ text: t, options: { bullet: { indent: 18 }, breakLine: i < items.length - 1,
    paraSpaceAfter: 8 } })), { x, y, w, h, fontSize: size, color: C.text1, valign: "top", isTextBox: true, margin: 0.05 });
}
function source(slide, text) {
  slide.addText(text, { x: 0.6, y: 6.62, w: 12.1, h: 0.36, fontSize: 10, color: HEX.ink2, italic: true, isTextBox: true,
    margin: 0, valign: "bottom" });
}
function content(sectionTitle, title, tagLabel) {
  const s = pres.addSlide({ masterName: "CONTENT", sectionTitle });
  s.addText(title, { placeholder: "title" });
  if (tagLabel) tag(s, tagLabel);
  return s;
}

// ------------------------------------------------------------------ slides
let currentSection = null;
TXT.slides.forEach((spec) => {
  if (spec.section !== currentSection) { pres.addSection({ title: spec.section }); currentSection = spec.section; }
  spec.build({ pres, C, HEX, THEME, S, DD, section: spec.section, content: (t, g) => content(spec.section, t, g),
    tag, card, stat, bullets, source, axis });
});

(async () => {
  await pres.writeFile({ fileName: OUT });
  await applyTheme(OUT, THEME);
  console.log("wrote", OUT);
})();
