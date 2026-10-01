// Inspect computed styles and geometry in the renderer's own Chromium runtime.
import assert from "node:assert/strict";
import fs from "node:fs";
import { createRequire } from "node:module";

const [renderer, manifestPath] = process.argv.slice(2);
const require = createRequire(renderer);
const { default: puppeteer } = await import(require.resolve("puppeteer"));
const manifest = JSON.parse(fs.readFileSync(manifestPath, "utf8"));
const browser = await puppeteer.launch({ headless: true });
const results = [];
try {
  for (const item of manifest) {
    const page = await browser.newPage();
    await page.setViewport({ width: 2600, height: 1800, deviceScaleFactor: 1 });
    await page.setContent(`<style>body{margin:0;background:${item.theme === "dark" ? "#0b1220" : "#ffffff"};}</style>` + fs.readFileSync(item.path, "utf8"));
    await page.evaluate(async () => {
      await document.fonts.ready;
      await new Promise(resolve => requestAnimationFrame(() => requestAnimationFrame(resolve)));
    });
    const evidence = await page.evaluate(() => {
      const rect = element => element.getBoundingClientRect();
      const contains = (outer, inner) => inner.left >= outer.left - 1 && inner.right <= outer.right + 1 && inner.top >= outer.top - 1 && inner.bottom <= outer.bottom + 1;
      const styles = selector => [...document.querySelectorAll(selector)].map(element => {
        const style = getComputedStyle(element);
        return { text: element.textContent.trim(), fill: style.fill, color: style.color,
          background: style.backgroundColor, stroke: style.stroke, size: style.fontSize,
          weight: style.fontWeight, radius: style.r, className: element.getAttribute("class") };
      });
      const svg = document.querySelector("svg"), bounds = rect(svg);
      const outside = [...svg.querySelectorAll("text, foreignObject")].filter(element => {
        const box = rect(element);
        return box.width && box.height && !contains(bounds, box);
      }).map(element => element.textContent.trim());
      const boxOverflow = [];
      for (const [textSelector, boxSelector] of [["text.actor", "rect.actor"], [".noteText", "rect.note"]]) {
        const boxes = [...document.querySelectorAll(boxSelector)].map(rect);
        for (const text of document.querySelectorAll(textSelector)) {
          if (!boxes.some(box => contains(box, rect(text)))) boxOverflow.push(text.textContent.trim());
        }
      }
      const rgb = value => value.match(/[\d.]+/g).map(Number);
      const blend = (foreground, background, opacity = 1) => foreground.slice(0, 3).map((value, index) => {
        const alpha = (foreground[3] ?? 1) * opacity;
        return value * alpha + background[index] * (1 - alpha);
      });
      const luminance = color => color.slice(0, 3).map(value => {
        const channel = value / 255;
        return channel <= 0.04045 ? channel / 12.92 : ((channel + 0.055) / 1.055) ** 2.4;
      }).reduce((sum, value, index) => sum + value * [0.2126, 0.7152, 0.0722][index], 0);
      const canvas = blend(rgb(getComputedStyle(svg).backgroundColor), rgb(getComputedStyle(document.body).backgroundColor));
      const bands = [...document.querySelectorAll("rect.section")];
      const ganttContrast = [...document.querySelectorAll("text.sectionTitle, text.taskTextOutsideLeft, text.taskTextOutsideRight")].map(text => {
        const box = rect(text), x = (box.left + box.right) / 2, y = (box.top + box.bottom) / 2;
        const band = bands.find(element => {
          const bounds = rect(element);
          return x >= bounds.left && x <= bounds.right && y >= bounds.top && y <= bounds.bottom;
        });
        const background = band ? blend(rgb(getComputedStyle(band).fill), canvas, Number(getComputedStyle(band).opacity)) : canvas;
        const foreground = blend(rgb(getComputedStyle(text).fill), background, Number(getComputedStyle(text).opacity));
        const light = luminance(foreground), dark = luminance(background);
        return { text: text.textContent.trim(), foreground, background,
          ratio: (Math.max(light, dark) + 0.05) / (Math.min(light, dark) + 0.05) };
      });
      return { width: bounds.width, height: bounds.height, outside, boxOverflow,
        numbers: styles(".sequenceNumber"), circles: styles("marker[id$='-sequencenumber'] circle"),
        actors: styles("text.actor, text.actor tspan"), notes: styles(".noteText, .noteText tspan"),
        actorBoxes: styles("rect.actor"), noteBoxes: styles("rect.note"),
        messages: styles(".messageText"), nodes: styles(".nodeLabel, .node .label text"),
        nodeSpans: styles(".node .label text tspan"),
        nodeBoxes: styles(".node > rect"), edges: styles(".edgeLabel span"),
        tasks: styles("text.taskText"), outsideTasks: styles(".taskTextOutsideLeft,.taskTextOutsideRight"),
        taskBoxes: styles("rect.task"), sections: styles("[class*='sectionTitle']"),
        sectionBands: styles("rect.section"), ganttContrast,
        svgNodeLabels: document.querySelector(".node .label text") !== null };
    });
    assert.deepEqual(evidence.outside, [], `${item.kind}/${item.theme}: text outside SVG`);
    assert.deepEqual(evidence.boxOverflow, [], `${item.kind}/${item.theme}: text outside boxes`);
    const ink = "rgb(17, 24, 39)";
    if (item.kind === "sequence") {
      assert.deepEqual(evidence.numbers.map(value => Number(value.text)), Array.from({ length: 12 }, (_, i) => i + 1));
      for (const number of evidence.numbers) {
        assert.equal(number.fill, "rgb(255, 255, 255)");
        assert.equal(number.size, "18px"); assert.equal(number.weight, "700"); assert.equal(number.stroke, "none");
      }
      assert.equal(evidence.circles.length, 1);
      assert.deepEqual([evidence.circles[0].fill, evidence.circles[0].stroke, evidence.circles[0].radius], ["rgb(29, 78, 216)", "none", "10px"]);
      assert.ok(evidence.actors.length && evidence.notes.length && evidence.messages.length);
      for (const text of [...evidence.actors, ...evidence.notes]) assert.equal(text.fill, ink);
      for (const box of evidence.actorBoxes) assert.equal(box.fill, "rgb(241, 245, 249)");
      for (const box of evidence.noteBoxes) assert.equal(box.fill, "rgb(254, 243, 199)");
      if (item.theme === "dark") for (const text of evidence.messages) assert.equal(text.fill, "rgb(211, 211, 211)");
    } else if (item.kind === "gantt") {
      assert.equal(evidence.width, 1400);
      assert.ok(evidence.sections.some(value => value.text.includes("DEMO-012")));
      assert.ok(evidence.sections.some(value => value.text.includes("DEMO-013")));
      assert.ok(evidence.sections.some(value => value.text.includes("DEMO-014")));
      assert.ok(evidence.tasks.length && evidence.outsideTasks.length);
      for (const text of evidence.tasks) assert.equal(text.fill, ink);
      assert.ok(evidence.outsideTasks.some(value => value.className.includes("activeText")));
      for (const text of evidence.ganttContrast) assert.ok(text.ratio >= 4.5,
        `${item.kind}/${item.theme}: ${text.text} contrast ${text.ratio.toFixed(2)} is below 4.5`);
    } else if (item.kind === "invocation") {
      assert.equal(evidence.width, 1900);
      assert.equal(evidence.tasks.length, 1);
      assert.equal(evidence.outsideTasks.length, 1);
      assert.equal(evidence.tasks[0].text, "SHIP 60m00s");
      assert.equal(evidence.tasks[0].fill, "rgb(255, 255, 255)");
      assert.equal(evidence.outsideTasks[0].text, "SPEC 1s");
      assert.equal(evidence.outsideTasks[0].fill, item.theme === "dark" ? "rgb(248, 250, 252)" : "rgb(15, 23, 42)");
      assert.equal(evidence.taskBoxes.length, 2);
      for (const box of evidence.taskBoxes) assert.equal(box.fill, item.theme === "dark" ? "rgb(59, 130, 246)" : "rgb(37, 99, 235)");
    } else {
      assert.equal(evidence.nodes.length, 3);
      assert.equal(evidence.svgNodeLabels, item.kind === "flowchart-svg");
      for (const text of evidence.nodes) assert.equal(item.kind === "flowchart-svg" ? text.fill : text.color, ink);
      for (const text of evidence.nodeSpans) assert.equal(text.fill, ink);
      for (const box of evidence.nodeBoxes) assert.equal(box.fill, "rgb(241, 245, 249)");
      if (item.theme === "dark") for (const text of evidence.edges) assert.equal(text.color, "rgb(204, 204, 204)");
    }
    await (await page.$("svg")).screenshot({ path: item.path.replace(/\.svg$/, ".png") });
    results.push({ kind: item.kind, theme: item.theme, ...evidence });
    await page.close();
  }
} finally {
  await browser.close();
}
const output = manifestPath.replace(/-render-manifest\.json$/, "-computed-styles.json");
fs.writeFileSync(output, JSON.stringify(results, null, 2) + "\n");
console.log(`Verified ${results.length} light/dark exports: effective styles, numbering, SVG bounds and box fit.`);
