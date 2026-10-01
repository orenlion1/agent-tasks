// Inspect computed styles and geometry in the renderer's own Chromium runtime.
import assert from "node:assert/strict";
import fs from "node:fs";
import path from "node:path";
import { createRequire } from "node:module";

const [renderer, manifestPath] = process.argv.slice(2);
const require = createRequire(renderer);
const { default: puppeteer } = await import(require.resolve("puppeteer"));
const manifest = JSON.parse(fs.readFileSync(manifestPath, "utf8"));
const browser = await puppeteer.launch({ headless: true });
const results = [];
function clockLabel(instant, zone) {
  const parts = new Intl.DateTimeFormat("en-GB", { timeZone: zone, hourCycle: "h23",
    hour: "2-digit", minute: "2-digit", timeZoneName: "longOffset" }).formatToParts(instant);
  const value = type => parts.find(part => part.type === type).value;
  const offset = value("timeZoneName").replace("GMT", "").replace(":", "") || "+0000";
  return `${value("hour")}:${value("minute")} ${offset}`;
}

async function hostFixtures() {
  const entries = [];
  const mermaidScript = path.join(path.dirname(require.resolve("mermaid")), "mermaid.min.js");
  for (const theme of ["light", "dark"]) {
    const cases = manifest.filter(item => item.theme === theme && item.sourceTheme === "inherit");
    assert.deepEqual(cases.map(item => item.kind).sort(), ["flowchart", "flowchart-svg", "gantt", "sequence"]);
    if (theme === "dark") cases.reverse();
    const page = await browser.newPage();
    const preference = theme === "dark" ? "light" : "dark";
    await page.emulateTimezone(cases[0].timezone);
    await page.emulateMediaFeatures([{ name: "prefers-color-scheme", value: preference }]);
    await page.setContent(`<style>body{margin:0;background:${theme === "dark" ? "#0b1220" : "#ffffff"};}</style><main></main>`);
    await page.addScriptTag({ path: mermaidScript });
    await page.evaluate(host => mermaid.initialize({ startOnLoad: false, theme: host }),
      theme === "dark" ? "dark" : "default");
    let previous = [];
    for (const [index, item] of cases.entries()) {
      const source = fs.readFileSync(item.sourcePath, "utf8");
      const svg = await page.evaluate(async ({ source, id }) => {
        const result = await mermaid.render(id, source);
        const holder = document.createElement("div");
        holder.innerHTML = result.svg;
        document.querySelector("main").append(holder);
        await document.fonts.ready;
        await new Promise(resolve => requestAnimationFrame(() => requestAnimationFrame(resolve)));
        return result.svg;
      }, { source, id: `host-${theme}-${index}` });
      const signatures = await page.evaluate(() => [...document.querySelectorAll("main svg")].map(svg =>
        [...svg.querySelectorAll("text, tspan, rect, circle, path, polygon, line, .nodeLabel, .edgeLabel span")].map(element => {
          const style = getComputedStyle(element);
          return [element.tagName, element.getAttribute("class"), element.textContent,
            style.fill, style.color, style.backgroundColor, style.stroke, style.opacity,
            style.fontSize, style.fontWeight, style.visibility];
        })));
      assert.deepEqual(signatures.slice(0, previous.length), previous,
        `${theme}: rendering ${item.kind} changed a previously rendered diagram's styles`);
      previous = signatures;
      const output = item.path.replace(new RegExp(`-${theme}\\.svg$`), `-host-${theme}.svg`);
      assert.notEqual(output, item.path);
      fs.writeFileSync(output, svg);
      entries.push({ ...item, name: `${item.name}-host`, path: output, renderContext: "host",
        browserPreference: preference, diagramOrder: cases.map(item => item.kind) });
    }
    assert.equal(await page.evaluate(() => matchMedia("(prefers-color-scheme: dark)").matches), preference === "dark");
    await page.close();
  }
  return entries;
}

try {
  const hostEntries = await hostFixtures();
  for (const item of [...manifest, ...hostEntries]) {
    const page = await browser.newPage();
    await page.emulateTimezone(item.timezone);
    if (item.browserPreference) await page.emulateMediaFeatures([
      { name: "prefers-color-scheme", value: item.browserPreference }]);
    await page.setViewport({ width: 2600, height: 1800, deviceScaleFactor: 1 });
    await page.setContent(`<style>body{margin:0;background:${item.theme === "dark" ? "#0b1220" : "#ffffff"};}</style>` + fs.readFileSync(item.path, "utf8"));
    await page.evaluate(async () => {
      await document.fonts.ready;
      await new Promise(resolve => requestAnimationFrame(() => requestAnimationFrame(resolve)));
    });
    const evidence = await page.evaluate(axis => {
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
      const sectionPalette = bands.map(band => {
        const background = blend(rgb(getComputedStyle(band).fill), canvas, Number(getComputedStyle(band).opacity));
        return { className: band.getAttribute("class"), background, luminance: luminance(background) };
      });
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
      let renderedAxis = null;
      if (axis) {
        const bars = [...document.querySelectorAll("rect.task")].filter(bar =>
          bar.id === axis.bar_id || bar.id.endsWith(`-${axis.bar_id}`));
        if (bars.length !== 1) throw new Error(`Expected one actual task bar ${axis.bar_id}`);
        const [bar] = bars;
        const box = rect(bar);
        const ruler = rect(document.querySelector(".grid .domain"));
        renderedAxis = { start: box.left, end: box.right, rulerStart: ruler.left, rulerEnd: ruler.right,
          ticks: [...document.querySelectorAll(".grid .tick")].map(tick => ({
            x: tick.getScreenCTM().e, text: tick.querySelector("text").textContent.trim() })) };
      }
      return { width: bounds.width, height: bounds.height, outside, boxOverflow,
        numbers: styles(".sequenceNumber"), circles: styles("marker[id$='-sequencenumber'] circle"),
        actors: styles("text.actor, text.actor tspan"), notes: styles(".noteText, .noteText tspan"),
        actorBoxes: styles("rect.actor"), noteBoxes: styles("rect.note"),
        messages: styles(".messageText"), nodes: styles(".nodeLabel, .node .label text"),
        nodeSpans: styles(".node .label text tspan"),
        nodeBoxes: styles(".node > rect"), edges: styles(".edgeLabel span, .edgeLabel text, .edgeLabel text tspan"),
        tasks: styles("text.taskText"), outsideTasks: styles(".taskTextOutsideLeft,.taskTextOutsideRight"),
        taskBoxes: styles("rect.task"), sections: styles("[class*='sectionTitle']"),
        sectionBands: styles("rect.section"), sectionPalette, ganttContrast,
        canvas: { background: canvas, luminance: luminance(canvas) },
        clockTicks: [...document.querySelectorAll(".grid .tick text")].map(text => ({
          text: text.textContent.trim(), visible: text.getClientRects().length > 0 &&
            getComputedStyle(text).visibility !== "hidden" && getComputedStyle(text).opacity !== "0" })),
        renderedAxis, browserTimezone: Intl.DateTimeFormat().resolvedOptions().timeZone,
        browserDarkPreference: matchMedia("(prefers-color-scheme: dark)").matches,
        svgNodeLabels: document.querySelector(".node .label text") !== null };
    }, item.axis);
    assert.equal(evidence.browserTimezone, new Intl.DateTimeFormat("en", {
      timeZone: item.timezone }).resolvedOptions().timeZone, "Chromium timezone was not pinned");
    if (item.browserPreference) assert.equal(evidence.browserDarkPreference, item.browserPreference === "dark");
    assert.deepEqual(evidence.outside, [], `${item.kind}/${item.theme}: text outside SVG`);
    assert.deepEqual(evidence.boxOverflow, [], `${item.kind}/${item.theme}: text outside boxes`);
    assert.ok(item.theme === "dark" ? evidence.canvas.luminance <= 0.20 : evidence.canvas.luminance >= 0.80,
      `${item.name}/${item.theme}: exported canvas does not match the selected theme`);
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
      for (const text of evidence.messages) assert.equal(text.fill,
        item.theme === "dark" ? "rgb(211, 211, 211)" : "rgb(51, 51, 51)");
    } else if (item.kind === "gantt") {
      assert.equal(evidence.width, 1400);
      assert.ok(evidence.sections.some(value => value.text.includes("DEMO-012")));
      assert.ok(evidence.sections.some(value => value.text.includes("DEMO-013")));
      assert.ok(evidence.sections.some(value => value.text.includes("DEMO-014")));
      assert.ok(evidence.tasks.length && evidence.outsideTasks.length);
      for (const text of evidence.tasks) assert.equal(text.fill, ink);
      assert.ok(evidence.outsideTasks.some(value => value.className.includes("activeText")));
      for (let band = 0; band < 4; band++) {
        for (const state of ["active", "done"]) assert.ok(evidence.outsideTasks.some(value =>
          new RegExp(`\\b${state}Text${band}\\b`).test(value.className)), `Missing ${state} outside label on section ${band}`);
      }
      for (const text of evidence.ganttContrast) assert.ok(text.ratio >= 4.5,
        `${item.kind}/${item.theme}: ${text.text} contrast ${text.ratio.toFixed(2)} is below 4.5`);
      assert.ok(evidence.sectionPalette.length >= 4, "Missing four-section theme fixture");
      for (const surface of [evidence.canvas, ...evidence.sectionPalette]) {
        assert.ok(item.theme === "dark" ? surface.luminance <= 0.20 : surface.luminance >= 0.80,
          `${item.kind}/${item.theme}: broad background luminance ${surface.luminance.toFixed(3)} violates theme fidelity despite passing text contrast`);
      }
    } else if (item.kind === "timezone") {
      const start = Date.parse(item.axis.start), end = Date.parse(item.axis.end);
      const axis = evidence.renderedAxis;
      assert.ok(Number.isFinite(start) && end > start && axis.end > axis.start);
      // D3 aligns its ruler by half a pixel; compare that ruler to the real bar.
      assert.ok(Math.abs(axis.rulerStart - axis.start) <= 1 && Math.abs(axis.rulerEnd - axis.end) <= 1);
      assert.ok(axis.ticks.length >= 2, `${item.name}: missing clock ticks`);
      assert.equal(evidence.tasks[0].text, `SPEC ${(end - start) / 60000}m00s`);
      const checked = axis.ticks.map(tick => {
        // Bind the exported label to its instant using actual bar/tick geometry.
        const fraction = (tick.x - axis.rulerStart) / (axis.rulerEnd - axis.rulerStart);
        assert.ok(fraction >= -0.00001 && fraction <= 1.00001, `${item.name}: tick outside source interval`);
        const projected = start + fraction * (end - start);
        const instant = Math.round(projected / 60000) * 60000;
        const pixelInMilliseconds = (end - start) / (axis.rulerEnd - axis.rulerStart);
        assert.ok(Math.abs(projected - instant) <= pixelInMilliseconds + 1,
          `${item.name}: unexpected tick geometry`);
        const expected = clockLabel(instant, item.timezone);
        assert.equal(tick.text, expected, `${item.name}/${item.theme}: axis at ${new Date(instant).toISOString()}`);
        return { instant: new Date(instant).toISOString(), label: tick.text };
      });
      evidence.verifiedTicks = checked;
      if (item.name.startsWith("ny-")) {
        assert.equal(checked.length, (end - start) / 3600000 + 1);
        assert.equal(checked[0].instant, new Date(start).toISOString());
        assert.equal(checked.at(-1).instant, new Date(end).toISOString());
      }
    } else if (item.kind === "invocation" || item.kind === "invocation-aggregate") {
      assert.equal(evidence.width, 1900);
      assert.equal(evidence.tasks.length, 1);
      assert.equal(evidence.outsideTasks.length, 1);
      assert.equal(evidence.tasks[0].text, "SHIP 60m00s");
      assert.equal(evidence.tasks[0].fill, "rgb(255, 255, 255)");
      assert.equal(evidence.outsideTasks[0].text, "SPEC 1s");
      assert.equal(evidence.outsideTasks[0].fill, item.theme === "dark" ? "rgb(248, 250, 252)" : "rgb(15, 23, 42)");
      assert.equal(evidence.taskBoxes.length, 2);
      for (const box of evidence.taskBoxes) assert.equal(box.fill, item.theme === "dark" ? "rgb(59, 130, 246)" : "rgb(37, 99, 235)");
      if (item.kind === "invocation-aggregate") {
        assert.ok(evidence.clockTicks.every(tick => !tick.visible), "Aggregate duration chart exposes synthetic wall-clock ticks");
      }
    } else {
      assert.equal(evidence.nodes.length, 3);
      assert.equal(evidence.svgNodeLabels, item.kind === "flowchart-svg");
      for (const text of evidence.nodes) assert.equal(item.kind === "flowchart-svg" ? text.fill : text.color, ink);
      for (const text of evidence.nodeSpans) assert.equal(text.fill, ink);
      for (const box of evidence.nodeBoxes) assert.equal(box.fill, "rgb(241, 245, 249)");
      assert.ok(evidence.edges.length, "Missing rendered flowchart edge-label evidence");
      for (const text of evidence.edges) assert.equal(item.kind === "flowchart-svg" ? text.fill : text.color,
        item.theme === "dark" ? "rgb(204, 204, 204)" : "rgb(51, 51, 51)");
    }
    await (await page.$("svg")).screenshot({ path: item.path.replace(/\.svg$/, ".png") });
    results.push({ kind: item.kind, name: item.name, theme: item.theme, timezone: item.timezone,
      sourceTheme: item.sourceTheme, hostTheme: item.hostTheme, renderContext: item.renderContext ?? "export",
      browserPreference: item.browserPreference, diagramOrder: item.diagramOrder, ...evidence });
    await page.close();
  }
} finally {
  await browser.close();
}
const output = manifestPath.replace(/-render-manifest\.json$/, "-computed-styles.json");
fs.writeFileSync(output, JSON.stringify(results, null, 2) + "\n");
console.log(`Verified ${results.length} light/dark exports: actual local clock ticks, effective styles, numbering, SVG bounds and box fit.`);
