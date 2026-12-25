const { chromium } = require("playwright"),
  assert = require("node:assert/strict");
(async () => {
  const b = await chromium.launch({
    executablePath: "/usr/bin/chromium",
    args: ["--no-sandbox"],
  });
  const p = await b.newPage({ viewport: { width: 1366, height: 768 } });
  const errors = [];
  p.on("pageerror", (e) => errors.push(e));
  p.setDefaultTimeout(2300);
  await p.goto("http://localhost:3000");
  const click = (a) => p.click('[data-act="' + a + '"]'),
    tab = (n) => click("pref:tab:" + n),
    toggle = (k) => click("toggle:" + k);
  const state = () => p.evaluate(() => JSON.parse(localStorage.aether));
  await click("dock:Settings");
  await p.screenshot({ path: "scratch/prefs.png" });
  await tab(0);
  await click("pref:theme:dark");
  assert(await p.isVisible("body.dark"));
  await click("pref:accent:2");
  await click("pref:wall:2");
  await p.selectOption("[data-select=wallpaperFit]", "contain");
  await p.fill("#findPref", "magnify");
  await p.fill("#findPref", "dock");
  await p.click(".pane button");
  for (const k of [
    "clock",
    "folders",
    "calendar",
    "weather",
    "widgets",
    "magnify",
  ])
    await toggle(k);
  assert(!(await p.isVisible("#hero")));
  await tab(2);
  await toggle("muted");
  await toggle("loop");
  await p.locator("[data-range=volume]").press("End");
  assert.equal((await state()).volume, 100);
  await tab(3);
  await toggle("quiet");
  await click("alerts");
  assert((await p.textContent("#popup")).includes("Disturb"));
  await p.keyboard.press("Escape");
  await tab(4);
  for (let k of ["military", "seconds", "fahrenheit"]) await toggle(k);
  await tab(5);
  await p.fill("#displayName", "Sam");
  await p.selectOption("[data-select=idle]", "1");
  await p.click('.pane [data-act="Lock screen"]');
  assert.equal(await p.textContent("#lock h2"), "Sam");
  await click("unlock");
  await tab(6);
  for (let k of ["reduced", "contrast", "solid"]) await toggle(k);
  await p.reload();
  assert.equal((await state()).theme, "dark");
  await click("dock:Settings");
  await tab(7);
  let [d] = await Promise.all([
    p.waitForEvent("download"),
    click("pref:export"),
  ]);
  assert.equal(d.suggestedFilename(), "Aether-data.json");
  await click("dock:Notes");
  await p.fill("#Notes textarea", "Keep this");
  await click("dock:Settings");
  await click("pref:confirm");
  await click("pref:reset");
  assert.equal((await state()).theme, "light");
  assert.equal((await state()).notes, "Keep this");
  await tab(0);
  await p.click('[aria-label="Quick settings"]');
  await click("night");
  assert(await p.isVisible("body.dark"));
  await click("night");
  await p.keyboard.press("Escape");
  await p.setViewportSize({ width: 390, height: 844 });
  await p.screenshot({ path: "scratch/mobile.png" });
  for (let i = 0; i < 21; i++) {
    await p.selectOption("#categories", String(i));
    assert(
      await p.evaluate(
        () =>
          document.querySelector(".pane").scrollWidth <=
          document.querySelector(".pane").clientWidth,
      ),
    );
  }
  assert.deepEqual(errors, []);
  await b.close();
})().catch((e) => {
  console.error(e);
  process.exit(1);
});
