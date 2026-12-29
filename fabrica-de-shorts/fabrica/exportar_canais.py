"""Copia os videos do Tico e da Casa Achada para ../canais/<canal>/prontos/NN-nome/ (video, capa.jpg, legenda.txt, POSTAR.md).
Rode na pasta fabrica-de-shorts:  python -m fabrica.exportar_canais"""
from __future__ import annotations
import json
import shutil
import subprocess
from pathlib import Path
from PIL import Image

RAIZ = Path(__file__).resolve().parents[1]
CANAIS = {"historinhas-br": "historinhas-do-tico", "achados-br": "casa-achada"}


def main():
    for canal, pasta in CANAIS.items():
        destino = RAIZ.parent / "canais" / pasta / "prontos"
        itens = sorted(p for p in (RAIZ / "fila" / "pendentes").glob(f"*_{canal}_*") if p.is_dir())
        for n, d in enumerate(itens, 1):
            if not (d / "video.mp4").exists():
                print(f"  sem video, pulei: {d.name}")
                continue
            r = json.loads((d / "roteiro.json").read_text(encoding="utf-8"))
            slug = f"{n:02d}-" + r["id"].split(f"_{canal}_")[1]
            dst = destino / slug
            dst.mkdir(parents=True, exist_ok=True)
            # imagem intacta; so o volume sobe para o padrao das redes (perto de -14 LUFS)
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(d / "video.mp4"), "-c:v", "copy", "-af", "loudnorm=I=-14:TP=-1.5:LRA=11",
                            "-ar", "48000", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", str(dst / f"{slug}.mp4")], check=True)
            Image.open(d / "capa.png").convert("RGB").save(dst / "capa.jpg", quality=90)
            tk = r["metadados"]["tiktok"]
            (dst / "legenda.txt").write_text(tk["legenda"] + "\n\n" + " ".join("#" + h.lstrip("#") for h in tk["hashtags"]) + "\n", encoding="utf-8")
            shutil.copy(d / "POSTAR.md", dst / "POSTAR.md")
        print(f"{pasta}: {len(itens)} videos em {destino}")


if __name__ == "__main__":
    main()
