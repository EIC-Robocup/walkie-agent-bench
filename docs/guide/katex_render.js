// TeX to HTML for build.py: a JSON list of {tex, display} on stdin, a JSON
// list of HTML strings on stdout. A formula KaTeX cannot parse is reported
// with its text and nothing is written, so a bad formula never reaches print.
const katex = require("katex");

let input = "";
process.stdin.on("data", (d) => (input += d));
process.stdin.on("end", () => {
  const items = JSON.parse(input);
  const out = [];
  const errors = [];
  items.forEach((it, i) => {
    try {
      out.push(katex.renderToString(it.tex, {
        displayMode: it.display, throwOnError: true, output: "htmlAndMathml", strict: "ignore",
      }));
    } catch (e) {
      errors.push(`formula ${i}: ${e.message}\n    ${it.tex}`);
    }
  });
  if (errors.length) {
    process.stderr.write(errors.join("\n") + "\n");
    process.exit(1);
  }
  process.stdout.write(JSON.stringify(out));
});
