// Copies the browser libraries Bybe serves from bybe/static/vendor/ (not committed, like the
// compiled JavaScript): Mermaid.js for Lino Tries It's flowcharts (DEC-042). Run by `npm run build`.
import { copyFileSync, mkdirSync } from "node:fs";

const target = "bybe/static/vendor/mermaid";
mkdirSync(target, { recursive: true });
copyFileSync("node_modules/mermaid/dist/mermaid.min.js", `${target}/mermaid.min.js`);
copyFileSync("node_modules/mermaid/LICENSE", `${target}/LICENSE`);
console.log(`Copied Mermaid to ${target}`);
