// Gera logo.png, banner-youtube.png e mascote.png (fundo transparente) em canais/por-tras-da-data/marca/.
import { writeFileSync } from "node:fs";
import { launchHeadlessBrowser } from "../../core/render/browser.mjs";
import { startStaticServer } from "../../core/render/server.mjs";
const b = await launchHeadlessBrowser(), s = await startStaticServer(), p = await b.newPage();
p.on("pageerror", (e) => console.error(e.message));
for (const [peca, arq] of [["logo", "logo"], ["banner", "banner-youtube"], ["mascote", "mascote"]]) {
  await p.goto(`${s.baseUrl}/videos/marca/index.html?peca=${peca}`);
  await p.waitForFunction(() => window.PRONTO === true, null, { timeout: 15000 });
  const url = await p.evaluate(() => document.getElementById("c").toDataURL("image/png"));
  writeFileSync(new URL(`../../canais/por-tras-da-data/marca/${arq}.png`, import.meta.url), Buffer.from(url.split(",")[1], "base64"));
}
await b.close(); await s.close();
