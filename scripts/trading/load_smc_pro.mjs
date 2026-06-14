import { readFileSync } from "fs";
import { setSource, compile, ensurePineEditorOpen } from "file:///C:/Users/lacab/claudeverstradingview/src/core/pine.js";

const code = readFileSync("C:/Users/lacab/claudeverstradingview/scripts/trading/smc_pro.pine", "utf8");
await ensurePineEditorOpen();
await setSource({ source: code });
const r = await compile();
console.log("Resultat:", JSON.stringify(r));
