import { readFileSync } from "fs";
import { setSource, compile, ensurePineEditorOpen } from "file:///C:/Users/lacab/claudeverstradingview/src/core/pine.js";

const code = readFileSync("C:/Users/lacab/claudeverstradingview/scripts/trading/smc_indicator.pine", "utf8");

console.log("Ouverture Pine Editor...");
await ensurePineEditorOpen();

console.log("Chargement du script SMC...");
const r1 = await setSource({ source: code });
console.log("Source chargee:", JSON.stringify(r1));

console.log("Compilation...");
const r2 = await compile();
console.log("Resultat:", JSON.stringify(r2));
