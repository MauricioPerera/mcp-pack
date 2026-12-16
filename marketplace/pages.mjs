// Prepare a fresh Pages deployment. Keep worker modules out of the static asset tree.
import {copyFileSync, cpSync, mkdirSync, mkdtempSync} from "node:fs";
import {resolve, join} from "node:path";

const root = resolve(import.meta.dirname, "..");
mkdirSync(join(root, ".work"), {recursive:true});
const dest = mkdtempSync(join(root, ".work", "pages-"));
cpSync(join(root, "site"), dest, {recursive:true});
const modules = join(dest, "_worker.js");
mkdirSync(modules);
for (const file of ["worker.mjs", "processor.mjs", "picker.mjs"]) {
  copyFileSync(join(import.meta.dirname, file), join(modules, file === "worker.mjs" ? "index.js" : file));
}
console.log(dest);
