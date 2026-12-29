// Gera logo.png, banner-youtube.png e mascote.png (fundo transparente) em canais/<canal>/marca/.
import { writeFileSync } from "node:fs";
import { launchHeadlessBrowser } from "../../core/render/browser.mjs";
import { startStaticServer } from "../../core/render/server.mjs";
const b = await launchHeadlessBrowser(), s = await startStaticServer(), p = await b.newPage();
p.on("pageerror", (e) => console.error(e.message));
for (const canal of ["exageropolis", "casa-do-troco"]) for (const [peca, arq] of [["logo", "logo"], ["banner", "banner-youtube"], ["mascote", "mascote"]]) {
  await p.goto(`${s.baseUrl}/canais/comum/marca.html?canal=${canal}&peca=${peca}`);
  await p.waitForFunction(() => window.PRONTO === true, null, { timeout: 20000 });
  const url = await p.evaluate(() => document.getElementById("c").toDataURL("image/png"));
  writeFileSync(new URL(`../${canal}/marca/${arq}.png`, import.meta.url), Buffer.from(url.split(",")[1], "base64"));
}
await b.close(); await s.close();
