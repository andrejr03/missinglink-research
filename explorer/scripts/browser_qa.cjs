const { chromium } = require(process.argv[2]);
const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const out = process.argv[3];
const origin = process.env.EXPLORER_QA_ORIGIN || "http://127.0.0.1:8765";
const mode = process.env.EXPLORER_QA_MODE || "exploratory";
const studyA = JSON.parse(fs.readFileSync(path.join(__dirname, "../empirical/v1.1/study_a.json"), "utf8"));
const layer16 = studyA.families.F1.layers.find(row => row.layer === 16).same_level.balanced.value;
const routes = {
  "/": "Can a probe follow a cue and still track its target?",
  "/problems": "Problem Laboratory",
  "/alignment": "Training Alignment Laboratory",
  "/matched": "Matched Intervention Laboratory",
  "/layers": "Layer Analysis",
  "/structure": "Structural Generalisation",
  "/controls": "Text-only Control Laboratory",
  "/behaviour": "The Model’s Own Answers",
  "/verification": "Answers and Evidence Laboratory",
  "/reproducibility": "Evidence and Reproducibility",
  "/limitations": "Limitations and Contributions",
  "/prompt": "Interactive Prompt Explorer",
  "/arithmetic": "Arithmetic Graph Explorer",
  "/confirmatory": "Confirmatory Design",
};
const exploratory = Object.keys(routes).slice(0, 11);
const charts = {"/": 2, "/alignment": 2, "/matched": 2, "/layers": 2, "/structure": 3, "/controls": 2, "/behaviour": 3};
const status = (page, text) => page.locator("main [role=status]").filter({hasText: text}).first().waitFor();
const option = (page, name) => page.locator("main").getByText(name, {exact: true}).first().click();

async function settle(page) {
  await page.evaluate(() => document.fonts.ready);
  await page.waitForFunction(() => !document.querySelector('main [data-stale="true"]') &&
    !document.querySelector('[data-testid="stStatusWidget"]'));
  await page.waitForTimeout(350);
}

async function ready(page, route) {
  await page.getByRole("heading", {name: routes[route], exact: true}).waitFor();
  if (charts[route]) {
    await page.waitForFunction(n => [...document.querySelectorAll("main .js-plotly-plot .main-svg")]
      .filter(el => el.checkVisibility()).length >= n, charts[route]);
  }
  await settle(page);
  assert.equal(await page.locator("[data-testid=stException]").count(), 0, route);
  assert.equal(new URL(page.url()).pathname, route);
}

async function visit(page, route) {
  await page.goto(origin + route);
  await ready(page, route);
}

async function shot(page, name, {full = false} = {}) {
  const before = page.viewportSize();
  if (full) {
    const height = await page.locator('[data-testid="stMainBlockContainer"]').evaluate(el => el.scrollHeight);
    await page.setViewportSize({width: before.width, height: Math.max(before.height, Math.min(height + 20, 8000))});
  }
  await page.locator("main").evaluate(el => { el.scrollTop = 0; });
  await settle(page);
  await page.screenshot({path: path.join(out, name + ".png"), animations: "disabled"});
  if (full) await page.setViewportSize(before);
}

// Nothing may leave its container: the page itself, chart labels, status lines, prompts or labelled figures.
async function layout(page, route) {
  const found = await page.locator("main").evaluate(main => {
    const width = main.clientWidth, problems = [];
    if (main.scrollWidth > width + 1) problems.push(`page ${main.scrollWidth} > ${width}`);
    for (const el of main.querySelectorAll("h1,h2,h3,p,li,dt,dd,button,a,label,.ml-status,.ml-prompt,.ml-item,.ml-prose,.ml-mix span")) {
      if (!el.checkVisibility()) continue;
      const box = el.getBoundingClientRect();
      if (box.width && (box.right > width + main.getBoundingClientRect().left + 1 || box.left < main.getBoundingClientRect().left - 1)) {
        if (!el.closest('[role=tablist],[data-testid="stDataFrame"]')) problems.push(`outside: ${el.textContent.slice(0, 50)}`);
      }
      if (el.matches(".ml-mix span") && el.scrollWidth > el.clientWidth + 1) problems.push(`clipped: ${el.textContent}`);
    }
    for (const plot of main.querySelectorAll(".js-plotly-plot")) {
      if (!plot.checkVisibility()) continue;
      const frame = plot.getBoundingClientRect();
      const texts = [...plot.querySelectorAll("text")].filter(t => t.textContent.trim() && t.getBoundingClientRect().width);
      const boxes = texts.map(t => [t.textContent, t.getBoundingClientRect()]);
      for (const [label, b] of boxes) {
        if (b.left < frame.left - 1 || b.right > frame.right + 1 || b.top < frame.top - 1 || b.bottom > frame.bottom + 1) {
          problems.push(`chart label outside: ${label}`);
        }
      }
      for (let i = 0; i < boxes.length; i++) for (let j = i + 1; j < boxes.length; j++) {
        const [a, p] = boxes[i], [c, q] = boxes[j];
        const x = Math.min(p.right, q.right) - Math.max(p.left, q.left), y = Math.min(p.bottom, q.bottom) - Math.max(p.top, q.top);
        if (x > 2 && y > 3) problems.push(`chart labels overlap: ${a} / ${c}`);
      }
    }
    return problems;
  });
  assert.deepEqual(found, [], `${route} at ${page.viewportSize().width}`);
}

const interact = {
  "/": async page => {
    for (const text of ["0.698", "0.679", "0.513"]) await page.locator("main").getByText(text).first().waitFor();
    await status(page, "EXPLORATORY");
  },
  "/problems": async page => {
    await status(page, "DETERMINATE");
    await option(page, "Not enough information");
    await status(page, "INDETERMINATE");
    await settle(page);
    await shot(page, "02-problem-not-enough-information", {full: true});
    await option(page, "F2L");
    await page.getByText(/F2L uses the same switch/).waitFor();
  },
  "/alignment": async page => {
    await page.getByText("0.642", {exact: true}).first().waitFor();
    await page.getByText("1.006", {exact: true}).first().waitFor();
    await page.getByRole("radio", {name: "75 %"}).first().focus();
    await page.keyboard.press("ArrowLeft");
    await page.getByRole("heading", {name: "Balanced, 50 %", exact: true}).waitFor();
    await option(page, "New vs restated");
    await page.getByText("Ranking contrast, new vs restated", {exact: true}).waitFor();
  },
  "/matched": async page => {
    await option(page, "Two tokens (KW → KE)");
    await page.getByText(/Two tokens change/).waitFor();
    await settle(page);
    assert((await page.locator("main .ml-prompt mark").count()) >= 2);
    await shot(page, "04-matched-two-tokens", {full: true});
    await option(page, "One token (KR → KE)");
    await page.getByText(/One token changes/).waitFor();
    await option(page, "Instruction only (K0 → KQ)");
    await page.getByText(/derived from the published K0 and KW prompts/).waitFor();
  },
  "/layers": async page => {
    await page.getByText("0.698", {exact: true}).first().waitFor();
    await page.getByRole("slider").first().focus();
    await page.keyboard.press("ArrowLeft");
    await page.locator("main .ml-prose").getByText(layer16.toFixed(3), {exact: true}).waitFor();
    await option(page, "F2L");
    await page.getByText(/Full F2L test set/).waitFor();
  },
  "/structure": async page => {
    await option(page, "Aligned, 100 %");
    await page.waitForFunction(() => document.querySelector("main .js-plotly-plot .main-svg"));
    await page.getByRole("heading", {name: "How the harder families differ"}).waitFor();
    const family = page.getByRole("radiogroup", {name: "Graph family"});
    await family.getByText("F2L", {exact: true}).click();
    await status(page, "Path length: 6");
    await option(page, "Inspect the one-edge limit");
    await page.getByText(/No single edge joins the two disjoint neighbourhoods/).waitFor();
    await option(page, "Switch endpoints");
    await status(page, "does not connect");
  },
  "/controls": async page => {
    await option(page, "New vs restated");
    await page.getByText("Effect of alignment, new vs restated", {exact: true}).waitFor();
    await status(page, "READING RULE");
  },
  "/behaviour": async page => {
    await status(page, "POST HOC");
    await option(page, "Each wording of F1");
    await page.locator("main .js-plotly-plot").getByText("F1, weight fact").first().waitFor();
  },
  "/verification": async page => {
    await status(page, "INCOMPLETE");
    await option(page, "Add the omitted item: pen");
    await page.locator("main [role=status]").filter({hasText: "Every price in the prompt must be a positive whole number"}).waitFor();
    await page.getByRole("slider").first().focus();
    for (let i = 0; i < 8; i++) await page.keyboard.press("ArrowRight");
    await status(page, "Any helmet price from $29 upwards works");
    await settle(page);
    await shot(page, "09-q153-tested-by-hand", {full: true});
    await option(page, "Q256 · invented citation");
    await page.locator("main .ml-words .bad").filter({hasText: "rake"}).waitFor();
    await status(page, "VALID PROOF");
    await settle(page);
    await shot(page, "10-q256-invented-citation", {full: true});
    await option(page, "Browse all items");
    await page.getByRole("combobox").first().waitFor();
  },
  "/reproducibility": async page => {
    await status(page, "VERIFIED");
    for (const name of ["Measures", "Model and machine", "Verification", "Documents"]) {
      await page.getByRole("tab", {name, exact: true}).click();
      await settle(page);
    }
    await page.getByRole("button", {name: /manuscript/i}).filter({visible: true}).first().waitFor();
  },
  "/limitations": async page => { await page.getByText(/not peer reviewed/i).first().waitFor(); },
  "/prompt": async page => {
    await option(page, "KW");
    await page.getByRole("heading", {name: "KW-00", exact: true}).waitFor();
    assert.deepEqual(await page.locator("main .ml-prompt mark").allTextContents(), ["weighs", "grams", "costs", "dollars"]);
    await page.getByRole("radio", {name: "KW"}).focus();
    await page.keyboard.press("ArrowRight");
    await page.getByRole("heading", {name: "KR-00", exact: true}).waitFor();
    assert.deepEqual(await page.locator("main .ml-prompt mark").allTextContents(), ["tray", "jacket"]);
  },
  "/arithmetic": async page => {
    await option(page, "K0-10 · Switched");
    await page.getByRole("heading", {name: "Two verified positive assignments", exact: true}).waitFor();
    await status(page, "frame stays at $43");
  },
  "/confirmatory": async page => {
    await status(page, "NOT RUN");
    await option(page, "Decorrelated");
    await status(page, "each label");
    assert.equal(await page.locator("main [data-testid=stPlotlyChart]").count(), 0);
  },
};
const names = {"/": "01-research-overview", "/alignment": "03-training-alignment", "/layers": "05-layer-analysis",
  "/structure": "06-structural-generalisation", "/controls": "07-text-only-controls", "/behaviour": "08-model-answers",
  "/reproducibility": "11-evidence-and-reproducibility", "/limitations": "12-limitations-and-contributions",
  "/confirmatory": "13-confirmatory-not-run"};

// A release with one altered byte must leave every result page empty and the teaching pages working.
async function refused(page) {
  for (const route of exploratory) {
    await page.goto(origin + route);
    await page.getByRole("heading", {name: routes[route], exact: true}).waitFor();
    await status(page, "UNAVAILABLE");
    await settle(page);
    const schematic = route === "/structure" ? 1 : 0;  // the teaching diagram does not depend on the release
    if (schematic) await page.locator("main .js-plotly-plot .main-svg").first().waitFor();
    assert.equal(await page.locator("main [data-testid=stPlotlyChart]").count(), schematic, route);
    const text = await page.locator("main").innerText();
    assert(!/0\.\d{3}/.test(text), route);
  }
  await shot(page, "refused-release");
  await visit(page, "/prompt");
}

async function main() {
  fs.mkdirSync(out, { recursive: true });
  const browser = await chromium.launch({channel: "chrome", headless: true});
  try {
    const context = await browser.newContext({viewport: {width: 1440, height: 1000}, deviceScaleFactor: 1});
    const errors = [];
    const failed = [];
    const external = [];
    await context.route("**/*", route => {
      const url = new URL(route.request().url());
      if (url.origin === origin) return route.continue();
      external.push(url.href);
      return route.abort();
    });
    const page = await context.newPage();
    page.on("response", r => { if (r.status() >= 400) failed.push([r.status(), r.url()]); });
    page.on("pageerror", e => errors.push(e.message));
    page.on("console", message => {
      if (["error", "warning"].includes(message.type())) errors.push(message.text());
    });
    const finish = () => {
      console.log("Browser diagnostics", JSON.stringify({consoleMessages: errors.length, external, failedRequests: failed.length}));
      assert.deepEqual(external, [], "External page requests during local runtime");
      // On a pasted deep link, Streamlit first asks for a route-relative health endpoint and then retries at the root.
      const expected = failed.filter(([code, url]) => code === 404 &&
        /^\/[a-z]+\/_stcore\/(health|host-config)$/.test(new URL(url).pathname));
      assert.deepEqual(failed, expected, "Unexpected local request failures");
      assert.deepEqual(errors, expected.map(() => "Failed to load resource: the server responded with a status of 404 (Not Found)"),
                       "Unexpected browser warnings or errors");
    };
    if (mode !== "exploratory") {
      assert.equal(mode, "refused");
      await refused(page);
      finish();
      return;
    }
    await visit(page, "/");
    assert.equal(await page.title(), "MissingLink Research Explorer");
    const links = page.locator('[data-testid="stSidebarNavLink"]');
    assert.equal(await links.count(), Object.keys(routes).length);
    for (const route of Object.keys(routes)) {
      if (route !== "/") await page.locator(`[data-testid="stSidebarNavLink"][href$="${route}"]`).click();
      await ready(page, route);
      await layout(page, route);
      if (names[route]) await shot(page, names[route], {full: route !== "/confirmatory"});
      await interact[route](page);
      await settle(page);
      await layout(page, route);
      assert.equal(await page.locator("[data-testid=stException]").count(), 0, route);
      console.log("1440 verified", route);
    }
    for (const width of [390, 320]) {
      await page.setViewportSize({width, height: 844});
      for (const route of Object.keys(routes)) {
        await visit(page, route);
        await layout(page, route);
        if (["/", "/alignment", "/verification"].includes(route)) {
          await shot(page, `narrow-${width}-${route === "/" ? "overview" : route.slice(1)}`, {full: true});
        }
        console.log(width, "verified", route);
      }
    }
    // The menu opens and navigates on a phone.
    await page.getByTestId("stExpandSidebarButton").click();
    await page.locator('[data-testid="stSidebarNavLink"][href$="/controls"]').click();
    await ready(page, "/controls");
    console.log("320 menu verified");
    finish();
  } finally { await browser.close(); }
}

main().catch(e => { console.error(e); process.exitCode = 1; });
