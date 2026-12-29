"""Envio OPCIONAL para o YouTube pela API oficial (YouTube Data API v3).

Desligado por padrao. So use depois de ler docs/PLATAFORMAS.md.
Requisitos (voce faz, uma vez):
  1. Projeto no Google Cloud com a YouTube Data API v3 ativada.
  2. Tela de consentimento OAuth (modo teste, com seu e-mail como testador).
  3. Credencial "App para computador" baixada como config/client_secret.json.
  4. pip install google-api-python-client google-auth-oauthlib

Por seguranca o video sobe como PRIVADO, ou AGENDADO se voce passar --quando.
Nada vai a publico sem voce mandar.
Observacao: este modulo nao pode ser testado na nuvem onde foi escrito (sem
acesso ao YouTube); teste primeiro com um video qualquer em privado.
"""
from __future__ import annotations

import json
from pathlib import Path

from .config import RAIZ

ESCOPOS = ["https://www.googleapis.com/auth/youtube.upload"]


def _servico():
    from google.auth.transport.requests import Request
    from google.oauth2.credentials import Credentials
    from google_auth_oauthlib.flow import InstalledAppFlow
    from googleapiclient.discovery import build

    token = RAIZ / "config" / "youtube_token.json"
    creds = Credentials.from_authorized_user_file(str(token), ESCOPOS) if token.exists() else None
    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            flow = InstalledAppFlow.from_client_secrets_file(str(RAIZ / "config" / "client_secret.json"), ESCOPOS)
            creds = flow.run_local_server(port=0)
        token.write_text(creds.to_json(), encoding="utf-8")
    return build("youtube", "v3", credentials=creds)


def enviar(pasta: Path, quando: str | None = None) -> str:
    """quando: data ISO 8601 em UTC, ex. 2026-12-26T14:00:00Z (agenda; exige privado)."""
    from googleapiclient.http import MediaFileUpload

    r = json.loads((pasta / "roteiro.json").read_text(encoding="utf-8"))
    yt = r.get("metadados", {}).get("youtube", {})
    corpo = {
        "snippet": {"title": yt.get("titulo", r["titulo"])[:100], "description": yt.get("descricao", ""),
                    "tags": yt.get("tags", []), "categoryId": str(yt.get("categoria", 27)),
                    "defaultLanguage": r.get("idioma", "pt-br")},
        "status": {"privacyStatus": "private", "selfDeclaredMadeForKids": False,
                   "containsSyntheticMedia": bool(yt.get("midia_sintetica", False))},
    }
    if quando:
        corpo["status"]["publishAt"] = quando
    req = _servico().videos().insert(part="snippet,status", body=corpo,
                                     media_body=MediaFileUpload(str(pasta / "video.mp4"), chunksize=-1, resumable=True))
    resp = None
    while resp is None:
        _, resp = req.next_chunk()
    return f"https://youtube.com/shorts/{resp['id']}"
