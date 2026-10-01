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
          weight: style.fontWeight, radius: style.r };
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
      return { width: bounds.width, height: bounds.height, outside, boxOverflow,
        numbers: styles(".sequenceNumber"), circles: styles("marker[id$='-sequencenumber'] circle"),
        actors: styles("text.actor, text.actor tspan"), notes: styles(".noteText, .noteText tspan"),
        actorBoxes: styles("rect.actor"), noteBoxes: styles("rect.note"),
        messages: styles(".messageText"), nodes: styles(".nodeLabel, .node .label text"),
        nodeSpans: styles(".node .label text tspan"),
        nodeBoxes: styles(".node > rect"), edges: styles(".edgeLabel span"),
        tasks: styles("text.taskText"), outsideTasks: styles(".taskTextOutsideLeft,.taskTextOutsideRight"),
        taskBoxes: styles("rect.task"), sections: styles("[class*='sectionTitle']"),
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
      assert.ok(evidence.tasks.length && evidence.outsideTasks.length);
      for (const text of evidence.tasks) assert.equal(text.fill, ink);
      if (item.theme === "dark") for (const text of evidence.outsideTasks) assert.equal(text.fill, "rgb(211, 211, 211)");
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
