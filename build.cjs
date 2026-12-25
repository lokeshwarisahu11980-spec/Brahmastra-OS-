require("fs").mkdirSync("dist", { recursive: true });
const fs = require("fs"),
  read = (f) => fs.readFileSync(f, "utf8"),
  data = (f) => fs.readFileSync(f).toString("base64");
const js = require("esbuild").buildSync({
  entryPoints: ["desktop.js"],
  bundle: true,
  minify: true,
  write: false,
}).outputFiles[0].text;
fs.writeFileSync(
  "dist/index.html",
  `<!doctype html><html lang=en><meta charset=utf-8><meta name=viewport content="width=device-width, initial-scale=1"><title>Aether OS</title><style>@font-face{font-family:Inter;src:url(data:font/woff2;base64,${data("node_modules/@fontsource-variable/inter/files/inter-latin-wght-normal.woff2")});font-weight:100 900}#wall,#lock,.wall{background-image:url(data:image/png;base64,${data("alpine.png")})}${read("style.css")}</style><body><script>${js}</script></body></html>`,
);
fs.writeFileSync(
  "dist/version.json",
  JSON.stringify({ version: require("./package.json").version }),
);
