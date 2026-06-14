import { readFileSync } from "fs";
import { setSource, compile, save } from "file:///C:/Users/lacab/claudeverstradingview/src/core/pine.js";

const code = readFileSync("C:/Users/lacab/claudeverstradingview/scripts/trading/signal_buysell.pine", "utf8");
try {
  console.log("Chargement du script...");
  const r1 = await setSource({ source: code });
  console.log("Source chargee:", JSON.stringify(r1));
  const r2 = await compile();
  console.log("Compilation:", JSON.stringify(r2));
} catch(e) {
  console.log("Erreur:", e.message);
}
