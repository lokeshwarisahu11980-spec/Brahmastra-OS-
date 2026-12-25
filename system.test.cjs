const { chromium } = require("playwright"),
  assert = require("node:assert/strict");
(async () => {
  const b = await chromium.launch({
    executablePath: "/usr/bin/chromium",
    args: ["--no-sandbox"],
  });
  const p = await b.newPage({ viewport: { width: 1344, height: 850 } });
  const errors = [];
  p.on("pageerror", (err) => errors.push(err));
  p.setDefaultTimeout(3400);
  await p.goto("http://localhost:3000");
  const click = (a) => p.click('[data-act="' + a + '"]'),
    tab = (n) => click("pref:tab:" + n),
    sw = (k) => click("toggle:" + k),
    pick = (k, v) => p.selectOption('[data-select="' + k + '"]', v);
  const db = () => p.evaluate(() => JSON.parse(localStorage.aether));
  await click("dock:Settings");
  await tab(17);
  await click("pref:update");
  await p.waitForSelector('.review:has-text("current version")');
  await tab(10);
  await sw("offline");
  await tab(17);
  await click("pref:update");
  assert.match(await p.textContent(".review"), /Work offline/);
  await tab(10);
  await sw("offline");
  await tab(16);
  await click("pref:permissions");
  await p.waitForSelector('.pane .prefLine:has-text("Microphone")');
  await tab(11);
  await click("pref:devices");
  await p.waitForFunction(() =>
    document
      .querySelector(".pane")
      .textContent.match(
        /visible to this site|unavailable|Microphone|Camera|Speaker/,
      ),
  );
  await tab(9);
  await sw("nightLight");
  await pick("colorFilter", "sepia(1)");
  assert.equal(
    await p.evaluate(
      () => document.querySelector("#tint").style.backdropFilter,
    ),
    "sepia(1)",
  );
  await tab(14);
  await click("pref:pin:Mail");
  assert(await p.isHidden('[data-act="dock:Mail"]'));
  await pick("startup", "Notes");
  await tab(4);
  await pick("zone", "Pacific/Kiritimati");
  await pick("locale", "fr-FR");
  await sw("monday");
  assert.equal(await p.textContent(".cal .grid small"), "L");
  await tab(19);
  await sw("schedule");
  await p.fill("[data-select=focusStart]", "00:00");
  await p.fill("[data-select=focusEnd]", "23:59");
  assert.equal((await db()).focusStart, "00:00");
  await tab(20);
  await sw("showBell");
  assert(await p.isHidden('[aria-label="Notifications"]'));
  await tab(18);
  await pick("engine", "Bing");
  await sw("searchFolders");
  await click("search");
  assert.equal(await p.locator('#popup [data-act^="folder:"]').count(), 0);
  await p.keyboard.press("Escape");
  await tab(13);
  await sw("controlsLeft");
  await pick("double", "Minimize");
  await p.dblclick("#Settings nav");
  assert(await p.isHidden("#Settings"));
  await click("dock:Settings");
  await tab(0);
  const tiny = Buffer.from(
    "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAwMCAO+jRZkAAAAASUVORK5CYII=",
    "base64",
  );
  await p.setInputFiles("#picture", {
    name: "test.png",
    mimeType: "image/png",
    buffer: tiny,
  });
  await p.waitForSelector('[data-act="pref:clearWall"]');
  await tab(7);
  const [d] = await Promise.all([
    p.waitForEvent("download"),
    click("pref:export"),
  ]);
  await p.setInputFiles("#backup", {
    name: "bad.json",
    mimeType: "application/json",
    buffer: Buffer.from("{}"),
  });
  await p.waitForSelector('#feedback:has-text("Invalid backup")');
  await click("pref:confirm");
  await click("pref:reset");
  await p.setInputFiles("#backup", await d.path());
  await click("pref:restore");
  await p.waitForSelector("#Notes");
  assert.equal((await db()).engine, "Bing");
  await click("dock:Settings");
  await tab(5);
  await p.click(".routes summary");
  await p.fill("[name=next]", "4276");
  await p.fill("[name=repeat]", "4276");
  await p.click("#pinForm button");
  await p.waitForSelector('summary:has-text("Change or remove")', {
    state: "attached",
  });
  await click("Lock screen");
  await p.fill("#unlockForm input", "3100");
  await p.keyboard.press("Enter");
  await p.waitForSelector('#unlockForm small:has-text("Incorrect")');
  assert(await p.isVisible("#lock"));
  await p.reload();
  await p.fill("#unlockForm input", "4276");
  await p.keyboard.press("Enter");
  await p.waitForSelector("#lock", { state: "hidden" });
  await click("dock:Settings");
  await tab(5);
  await p.click(".routes summary");
  await p.fill("#pinForm [name=current]", "4276");
  await p.click("#pinForm [value=remove]");
  await p.waitForSelector('summary:has-text("Set a screen PIN")');
  assert.deepEqual(errors, []);
  await b.close();
})().catch((err) => {
  console.error(err);
  process.exit(1);
});
