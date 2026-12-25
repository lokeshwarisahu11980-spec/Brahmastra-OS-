require("fs").mkdirSync("scratch", { recursive: true });
const { chromium } = require("playwright");
(async () => {
  let b = await chromium.launch({
    executablePath: "/usr/bin/chromium",
    args: ["--no-sandbox"],
  });
  let p = await b.newPage();
  p.on("pageerror", console.log);
  await p.goto("http://localhost:3000");
  await p.evaluate(() => document.fonts.ready);
  await p.evaluate(async () => {
    const img = new Image();
    img.src = getComputedStyle(
      document.querySelector("#wall"),
    ).backgroundImage.slice(5, -2);
    await img.decode();
  });
  for (let [width, height] of [
    [390, 844],
    [1366, 768],
  ]) {
    await p.setViewportSize({ width, height });
    await p.screenshot({ path: "scratch/" + width + ".png" });
  }
  p.setDefaultTimeout(2000);
  for (let a of [
    "Files",
    "Browser",
    "Mail",
    "Calendar",
    "Photos",
    "Notes",
    "Music",
    "Terminal",
    "Settings",
    "Trash",
    "Launcher",
  ])
    await p.click('[data-act="dock:' + a + '"]');
  await p.fill("#query", "calc");
  await p.keyboard.press("Enter");
  await p.keyboard.type("23+4");
  await p.keyboard.press("Enter");
  require("node:assert").equal(await p.textContent("#Calculator output"), "27");
  await p.click('[data-act="dock:Notes"]');
  await p.fill("#Notes textarea", "Saved text");
  await p.reload();
  await p.click('[data-act="dock:Notes"]');
  require("node:assert").equal(
    await p.inputValue("#Notes textarea"),
    "Saved text",
  );
  await p.click('#Notes [aria-label="Maximize"]');
  await p.waitForSelector("#Notes.max");
  await p.click('#Notes [aria-label="Minimize"]');
  await p.click('[data-act="menu:File"]');
  await p.click('[data-act="New folder"]');
  await p.fill("#new input", "Example");
  await p.keyboard.press("Enter");
  await p.waitForSelector('#Files .gallery button:has-text("Example")');
  await p.click('[data-act="menu:Aether"]');
  await p.click('[data-act="Lock screen"]');
  await p.click('[data-act="unlock"]');
  await b.close();
})().catch((e) => {
  console.log(e);
  process.exit(1);
});
