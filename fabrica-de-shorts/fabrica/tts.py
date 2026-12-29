"""Narracao (texto -> voz). Motores trocaveis por configuracao:

- kokoro : local, gratis, offline, boa qualidade (pt-BR, en, es, fr, it, hi, ja, zh).
           Precisa dos arquivos em modelos/ (python -m fabrica baixar-modelos).
- edge   : gratis, online (vozes neurais da Microsoft via pacote edge-tts).
           Mais idiomas e vozes. Nao oficial: pode parar de funcionar.
- espeak : fallback offline robotico (so para testar o fluxo).
- elevenlabs : online, pago por credito (vozes mais naturais). Chave ELEVENLABS_API_KEY no .env,
           id da voz em 'voz_elevenlabs' no canal. Sem chave, avisa e usa o Kokoro no video inteiro.
           Cada fala fica guardada em cache_voz/ para re-render nao gastar credito de novo.
- chatterbox : local, gratis, licenca MIT (Resemble AI, github.com/resemble-ai/chatterbox), fala portugues.
           Imita a voz de um audio curto em 'voz_referencia' no canal (de alguem que autorizou); sem ele usa a voz padrao.
           Instale com: pip install -r requirements-chatterbox.txt. Melhor com placa NVIDIA; no processador fica lento.
           Se nao estiver instalado, avisa e usa o Kokoro no video inteiro. Tambem usa o cache_voz/.
- voxcpm : local, gratis, licenca Apache 2.0 (OpenBMB, github.com/OpenBMB/VoxCPM), fala portugues. Imita o wav de 'voz_referencia'
           (obrigatorio). Instale com: pip install -r requirements-voxcpm.txt. Sem placa NVIDIA leva uns 7 s por segundo de fala.
           Se faltar, para com erro (nunca troca a voz em silencio). Tambem usa o cache_voz/.

Cada fala e sintetizada separadamente, assim sabemos o tempo exato de cada
cena sem precisar de alinhamento por IA.
"""
from __future__ import annotations

import asyncio
import shutil
import subprocess
import wave
from pathlib import Path

import numpy as np

from .config import RAIZ, segredo

TAXA = 24000
_kokoro = None

# idioma do canal -> codigo do kokoro e vozes sugeridas
KOKORO_IDIOMAS = {
    "pt-br": ("pt-br", ["pm_alex", "pf_dora", "pm_santa"]),
    "en-us": ("en-us", ["am_michael", "af_heart", "am_fenrir", "af_bella", "am_puck"]),
    "en-gb": ("en-gb", ["bm_george", "bf_emma", "bm_lewis"]),
    "es":    ("es", ["em_alex", "ef_dora"]),
    "fr":    ("fr-fr", ["ff_siwis"]),
    "it":    ("it", ["im_nicola", "if_sara"]),
    "hi":    ("hi", ["hm_omega", "hf_alpha"]),
    "ja":    ("ja", ["jm_kumo", "jf_alpha"]),
}

EDGE_VOZES = {
    "pt-br": "pt-BR-AntonioNeural", "en-us": "en-US-AndrewNeural", "en-gb": "en-GB-RyanNeural",
    "es": "es-MX-JorgeNeural", "fr": "fr-FR-HenriNeural", "it": "it-IT-DiegoNeural",
    "de": "de-DE-ConradNeural", "hi": "hi-IN-MadhurNeural", "ja": "ja-JP-KeitaNeural",
    "id": "id-ID-ArdiNeural", "pt-pt": "pt-PT-DuarteNeural",
}


def _carregar_kokoro():
    global _kokoro
    if _kokoro is None:
        from kokoro_onnx import Kokoro
        m = RAIZ / "modelos" / "kokoro-v1.0.onnx"
        v = RAIZ / "modelos" / "voices-v1.0.bin"
        if not m.exists() or not v.exists():
            raise FileNotFoundError("Modelos do Kokoro nao encontrados. Rode: python -m fabrica baixar-modelos")
        _kokoro = Kokoro(str(m), str(v))
    return _kokoro


def _kokoro_fala(texto: str, idioma: str, voz: str | None, velocidade: float) -> np.ndarray:
    k = _carregar_kokoro()
    lang, vozes = KOKORO_IDIOMAS.get(idioma, KOKORO_IDIOMAS["en-us"])
    amostras, taxa = k.create(texto, voice=voz or vozes[0], speed=velocidade, lang=lang)
    if taxa != TAXA:
        raise RuntimeError(f"taxa inesperada {taxa}")
    return np.asarray(amostras, dtype=np.float32)


def _via_arquivo(gerar, destino_tmp: Path) -> np.ndarray:
    """Roda um gerador externo que escreve audio e converte para float32 24 kHz mono com ffmpeg."""
    gerar(destino_tmp)
    bruto = subprocess.run(["ffmpeg", "-v", "error", "-i", str(destino_tmp), "-f", "f32le", "-ac", "1", "-ar", str(TAXA), "-"],
                           check=True, capture_output=True).stdout
    destino_tmp.unlink(missing_ok=True)
    return np.frombuffer(bruto, dtype=np.float32)


def _edge_fala(texto, idioma, voz, velocidade, tmp: Path):
    import edge_tts
    voz = voz or EDGE_VOZES.get(idioma, "en-US-AndrewNeural")
    pct = int(round((velocidade - 1) * 100))
    rate = f"{pct:+d}%"

    def gerar(dest):
        asyncio.run(edge_tts.Communicate(texto, voz, rate=rate).save(str(dest)))
    return _via_arquivo(gerar, tmp.with_suffix(".mp3"))


def _espeak_fala(texto, idioma, voz, velocidade, tmp: Path):
    exe = shutil.which("espeak-ng") or shutil.which("espeak")
    if not exe:
        raise RuntimeError("espeak-ng nao instalado")
    v = {"pt-br": "pt-br", "en-us": "en-us", "es": "es"}.get(idioma, "en-us")

    def gerar(dest):
        subprocess.run([exe, "-v", v, "-s", str(int(165 * velocidade)), "-w", str(dest), texto], check=True)
    return _via_arquivo(gerar, tmp.with_suffix(".wav"))


ELEVEN_MODELO = "eleven_multilingual_v2"
ELEVEN_VOZ_PADRAO = "pqHfZKP75CvOlQylNhV4"   # "Bill", voz padrao masculina (descrita como confiavel)
_avisou_sem_chave = False


def _eleven_fala(texto: str, voz: str | None, velocidade: float) -> np.ndarray:
    """ElevenLabs: PCM 16 bits 24 kHz mono. Erros param o video (nao mistura vozes)."""
    import hashlib
    import requests
    voz = voz or ELEVEN_VOZ_PADRAO
    vel = max(0.7, min(1.2, float(velocidade)))
    chave_cache = hashlib.sha1(f"{voz}|{ELEVEN_MODELO}|{vel:.2f}|{texto}".encode("utf-8")).hexdigest()
    cache = RAIZ / "cache_voz" / f"{chave_cache}.npy"
    if cache.exists():
        return np.load(cache)
    r = requests.post(
        f"https://api.elevenlabs.io/v1/text-to-speech/{voz}",
        params={"output_format": "pcm_24000"},
        headers={"xi-api-key": segredo("ELEVENLABS_API_KEY") or "", "Content-Type": "application/json"},
        json={"text": texto, "model_id": ELEVEN_MODELO,
              "voice_settings": {"stability": 0.5, "similarity_boost": 0.75, "style": 0.0,
                                 "use_speaker_boost": True, "speed": vel}},
        timeout=120)
    if r.status_code != 200:
        raise RuntimeError(f"ElevenLabs respondeu {r.status_code}: {r.text[:300]}")
    a = np.frombuffer(r.content, dtype="<i2").astype(np.float32) / 32768.0
    cache.parent.mkdir(exist_ok=True)
    np.save(cache, a)
    return a


_chatterbox = None
_avisou_sem_chatterbox = False


def _carregar_chatterbox():
    global _chatterbox
    if _chatterbox is None:
        import torch
        from chatterbox.mtl_tts import ChatterboxMultilingualTTS
        dev = "cuda" if torch.cuda.is_available() else ("mps" if torch.backends.mps.is_available() else "cpu")
        print(f"  carregando Chatterbox ({dev}); a primeira vez baixa o modelo (~3 GB)")
        _chatterbox = ChatterboxMultilingualTTS.from_pretrained(device=dev)
    return _chatterbox


def _chatterbox_fala(texto: str, idioma: str, referencia: str | None, exagero: float) -> np.ndarray:
    import hashlib
    ref = (RAIZ / referencia) if referencia else None
    if ref is not None and not ref.exists():
        raise FileNotFoundError(f"voz_referencia nao encontrada: {ref}")
    marca_ref = hashlib.sha1(ref.read_bytes()).hexdigest()[:12] if ref else "padrao"
    chave = hashlib.sha1(f"chatterbox|{marca_ref}|{exagero:.2f}|{idioma}|{texto}".encode("utf-8")).hexdigest()
    cache = RAIZ / "cache_voz" / f"{chave}.npy"
    if cache.exists():
        return np.load(cache)
    m = _carregar_chatterbox()
    lang = (idioma or "pt").split("-")[0]
    wav = m.generate(texto, language_id=lang, audio_prompt_path=str(ref) if ref else None, exaggeration=exagero)
    a = wav.squeeze().detach().cpu().numpy().astype(np.float32)
    if m.sr != TAXA:
        from scipy.signal import resample_poly
        a = resample_poly(a, TAXA, m.sr).astype(np.float32)
    cache.parent.mkdir(exist_ok=True)
    np.save(cache, a)
    return a


_voxcpm = None
_voxcpm_refs = {}


def cache_voxcpm(texto: str, referencia: str) -> Path:
    import hashlib
    marca = hashlib.sha1((RAIZ / referencia).read_bytes()).hexdigest()[:12]
    return RAIZ / "cache_voz" / (hashlib.sha1(f"voxcpm2|{marca}|{texto}".encode("utf-8")).hexdigest() + ".npy")


def _voxcpm_fala(texto: str, referencia: str | None, semente: int = 0) -> np.ndarray:
    global _voxcpm
    if not referencia or not (RAIZ / referencia).exists():
        raise FileNotFoundError(f"voxcpm precisa de voz_referencia no canal (nao achei: {referencia!r})")
    cache = cache_voxcpm(texto, referencia)
    if cache.exists():
        return np.load(cache)
    import torch
    from scipy.signal import resample_poly
    if _voxcpm is None:
        from voxcpm import VoxCPM
        _voxcpm = VoxCPM.from_pretrained("openbmb/VoxCPM2", load_denoiser=False, optimize=torch.cuda.is_available())
        if not torch.cuda.is_available():   # memoria menor: no processador cada passo percorre o cache inteiro
            t = _voxcpm.tts_model
            for lm in (t.base_lm, t.residual_lm):
                lm.setup_cache(1, 1024, t.device, t._dtype())
    modelo = _voxcpm.tts_model
    if referencia not in _voxcpm_refs:
        _voxcpm_refs[referencia] = modelo.build_prompt_cache(prompt_text=None, prompt_wav_path=None,
                                                             reference_wav_path=str(RAIZ / referencia))
    import zlib
    torch.manual_seed(zlib.crc32(texto.encode("utf-8")) + semente)
    wav = next(iter(modelo._generate_with_prompt_cache(
        target_text=" ".join(texto.split()), prompt_cache=_voxcpm_refs[referencia], inference_timesteps=10, cfg_value=2.0,
        max_len=400, retry_badcase=True, retry_badcase_max_times=2, retry_badcase_ratio_threshold=6.0, streaming=False)))[0]
    a = wav.squeeze().detach().float().cpu().numpy()
    a = resample_poly(a, 1, modelo.sample_rate // TAXA).astype(np.float32)
    cache.parent.mkdir(exist_ok=True)
    np.save(cache, a)
    return a


def sintetizar(texto: str, idioma: str, motor: str = "kokoro", voz: str | None = None,
               velocidade: float = 1.05, tmp_dir: Path | None = None, voz_reserva: str | None = None) -> np.ndarray:
    global _avisou_sem_chave, _avisou_sem_chatterbox
    tmp = (tmp_dir or Path("/tmp")) / "fala_tmp"
    if motor == "voxcpm":
        return _voxcpm_fala(texto, voz)   # sem fallback: um video, uma voz
    if motor == "chatterbox":
        try:
            import chatterbox  # noqa: F401
        except ImportError:
            if not _avisou_sem_chatterbox:
                print("  aviso: Chatterbox nao instalado (pip install -r requirements-chatterbox.txt); usando o Kokoro neste video")
                _avisou_sem_chatterbox = True
            motor, voz = "kokoro", voz_reserva
        else:
            ref, exagero = (voz or "|0.5").split("|")
            return _chatterbox_fala(texto, idioma, ref or None, float(exagero))   # sem fallback: um video, uma voz
    if motor == "elevenlabs":
        if segredo("ELEVENLABS_API_KEY"):
            return _eleven_fala(texto, voz, velocidade)   # sem fallback: um video nunca mistura duas vozes
        if not _avisou_sem_chave:
            print("  aviso: ELEVENLABS_API_KEY nao esta no .env; usando o Kokoro neste video")
            _avisou_sem_chave = True
        motor, voz = "kokoro", voz_reserva
    ordem = [motor] + [m for m in ("kokoro", "edge", "espeak") if m != motor]
    erros = []
    for m in ordem:
        try:
            if m == "kokoro":
                return _kokoro_fala(texto, idioma, voz if motor == "kokoro" else None, velocidade)
            if m == "edge":
                return _edge_fala(texto, idioma, voz if motor == "edge" else None, velocidade, tmp)
            if m == "espeak":
                return _espeak_fala(texto, idioma, None, velocidade, tmp)
        except Exception as e:  # tenta o proximo motor
            erros.append(f"{m}: {e}")
    raise RuntimeError("Nenhum motor de voz funcionou:\n" + "\n".join(erros))


def aparar(a: np.ndarray, limiar=0.01) -> np.ndarray:
    idx = np.where(np.abs(a) > limiar)[0]
    if len(idx) == 0:
        return a
    ini = max(0, idx[0] - int(0.03 * TAXA))
    fim = min(len(a), idx[-1] + int(0.06 * TAXA))
    return a[ini:fim]


def salvar_wav(a: np.ndarray, caminho: Path):
    a = np.clip(a, -1, 1)
    with wave.open(str(caminho), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(TAXA)
        w.writeframes((a * 32767).astype("<i2").tobytes())
