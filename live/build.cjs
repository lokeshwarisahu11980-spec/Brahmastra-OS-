const fs = require("fs"),
  path = require("path"),
  icons = require("lucide");
const out = path.join(__dirname, "../dist/live");
fs.mkdirSync(out, { recursive: true });
const src = fs.readFileSync(path.join(__dirname, "index.html"), "utf8");
fs.writeFileSync(
  out + "/index.html",
  src.replace(/@([A-Z][a-zA-Z0-9]*)/g, (_, name) => {
    if (!icons[name]) throw Error(name);
    return (
      '<svg aria-hidden="true" viewBox="0 0 24 24">' +
      icons[name]
        .map(
          ([tag, attrs]) =>
            "<" +
            tag +
            " " +
            Object.entries(attrs)
              .map(([k, v]) => k + '="' + v + '"')
              .join(" ") +
            "/>",
        )
        .join("") +
      "</svg>"
    );
  }),
);
require("esbuild").buildSync({
  entryPoints: [path.join(__dirname, "app.js")],
  inject: [path.join(__dirname, "socket-states.js")],
  format: "esm",
  bundle: true,
  minify: true,
  outfile: out + "/app.js",
});
fs.copyFileSync(path.join(__dirname, "style.css"), out + "/style.css");
fs.copyFileSync(
  path.join(
    __dirname,
    "../node_modules/@fontsource-variable/inter/files/inter-latin-wght-normal.woff2",
  ),
  out + "/inter.woff2",
);
const novnc = path.join(__dirname, "../node_modules/@novnc/novnc");
fs.writeFileSync(
  out + "/licenses.txt",
  ["../Inter-LICENSE", "../Lucide-LICENSE"]
    .map((f) => fs.readFileSync(path.join(__dirname, f), "utf8"))
    .concat([
      "noVNC 1.7.0 — https://github.com/novnc/noVNC/tree/v1.7.0",
      ...[
        "/LICENSE.txt",
        "/AUTHORS",
        "/docs/LICENSE.MPL-2.0",
        "/docs/LICENSE.BSD-2-Clause",
        "/docs/LICENSE.BSD-3-Clause",
      ].map((f) => fs.readFileSync(novnc + f, "utf8")),
    ])
    .join("\n\n"),
);

// The downloadable guide also works offline. Only the hosted page links to the VM.
const downloads = path.join(out, "../os");
if (fs.existsSync(path.join(downloads, "Aether.iso"))) {
  const original = fs.readFileSync(
    path.join(__dirname, "../aether-os/download.html"),
    "utf8",
  );
  fs.writeFileSync(
    path.join(downloads, "index.html"),
    original
      .replace(
        '<a href="Aether.iso"',
        '<a href="../live/">Open live desktop →</a><br><a href="Aether.iso"',
      )
      .replace("main a+a{", "main a[download]{"),
  );
}
