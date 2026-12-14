#!/usr/bin/env python3
"""Teste automático: gera clipes de exemplo, sobe a API e confere vídeo, foto e XML.

Uso:  python testes/teste_completo.py
Precisa de ffmpeg, ffprobe e Pillow. Não usa nada do Premiere.
"""
import json
import os
import socket
import subprocess
import sys
import tempfile
import time
import urllib.request
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
SCRIPTS = RAIZ / ".claude" / "skills" / "editor-midia" / "scripts"
sys.path.insert(0, str(SCRIPTS))
import lista_cortes_para_premiere as lc  # noqa: E402

falhas = []


def confere(cond, msg):
    print(("OK   " if cond else "FALHA") + "  " + msg)
    if not cond:
        falhas.append(msg)


def ffmpeg(*args):
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", *args], check=True)


def sonda(arq):
    out = subprocess.run(["ffprobe", "-v", "error", "-show_entries",
                          "stream=codec_type,width,height:format=duration",
                          "-of", "json", str(arq)], capture_output=True, text=True, check=True)
    return json.loads(out.stdout)


def porta_livre():
    s = socket.socket()
    s.bind(("127.0.0.1", 0))
    p = s.getsockname()[1]
    s.close()
    return p


def pedir(url, dados=None):
    corpo = json.dumps(dados).encode() if dados is not None else None
    req = urllib.request.Request(url, data=corpo, method="POST" if corpo else "GET",
                                 headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=10) as r:
            return r.status, json.loads(r.read())
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read())


def esperar(url, tid, limite=180):
    fim = time.time() + limite
    while time.time() < fim:
        _, t = pedir(f"{url}/trabalhos/{tid}")
        if t.get("status") in ("pronto", "erro"):
            return t
        time.sleep(1)
    return {"status": "tempo esgotado"}


def main():
    tmp = Path(tempfile.mkdtemp(prefix="money_midia_teste_"))
    brutos = tmp / "brutos"
    brutos.mkdir()
    ffmpeg("-f", "lavfi", "-i", "testsrc=size=1920x1080:rate=30", "-f", "lavfi",
           "-i", "sine=frequency=440", "-t", "4", "-shortest", str(brutos / "a.mp4"))
    ffmpeg("-f", "lavfi", "-i", "testsrc2=size=1280x720:rate=30", "-t", "3",
           str(brutos / "b com espaço.mp4"))  # sem áudio, nome com espaço e acento
    ffmpeg("-f", "lavfi", "-i", "sine=frequency=220", "-t", "8", str(brutos / "trilha.mp3"))
    from PIL import Image
    Image.new("RGB", (3000, 2000), (40, 120, 200)).save(brutos / "foto.jpg")
    Image.new("RGBA", (400, 200), (255, 255, 255, 180)).save(brutos / "logo.png")

    cfg = {"nome": "teste", "formato": "curto", "fps": 30,
           "clipes": [{"arquivo": "brutos/a.mp4", "inicio": 0.5, "fim": 3.5},
                      {"arquivo": "brutos/b com espaço.mp4", "inicio": 0, "fim": 2}],
           "musica": {"arquivo": "brutos/trilha.mp3", "inicio": 0, "volume": 0.3},
           "legendas": [{"inicio": 0, "fim": 2, "texto": "Você está perdendo dinheiro"}]}

    # 1) Script da skill: XML + SRT
    nome, xml, srt, dur = lc.gerar(cfg, str(tmp))
    confere(abs(dur - 5.0) < 0.05, f"duração da timeline = 5s (deu {dur})")
    confere("<xmeml" in xml and "b%20com%20espa%C3%A7o.mp4" in xml, "XML do Premiere com caminho codificado")
    confere("Você está perdendo dinheiro" in srt, "SRT com a legenda")
    confere(lc.pathurl("C:/Users/eu/a b.mp4") == "file://localhost/C:/Users/eu/a%20b.mp4",
            "caminho do Windows convertido")

    # 2) API
    porta = porta_livre()
    env = dict(os.environ, MONEY_MIDIA_PASTA=str(tmp / "saida"))
    srv = subprocess.Popen([sys.executable, str(RAIZ / "api" / "servidor.py"), "--porta", str(porta)],
                           env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    url = f"http://127.0.0.1:{porta}"
    try:
        for _ in range(50):
            try:
                pedir(f"{url}/saude")
                break
            except OSError:
                time.sleep(0.2)
        cod, saude = pedir(f"{url}/saude")
        confere(cod == 200 and saude.get("ok"), "API responde em /saude")

        cfg_api = dict(cfg, pasta_base=str(tmp), renderizar=True)
        cod, r = pedir(f"{url}/videos", cfg_api)
        confere(cod == 202, f"POST /videos aceito (código {cod})")
        t = esperar(url, r.get("id"))
        confere(t.get("status") == "pronto", f"vídeo renderizado (status {t.get('status')}, erro {t.get('erro')})")
        mp4 = (t.get("arquivos") or {}).get("video_mp4")
        if mp4 and Path(mp4).exists():
            info = sonda(mp4)
            v = [s for s in info["streams"] if s["codec_type"] == "video"][0]
            tipos = {s["codec_type"] for s in info["streams"]}
            confere((v["width"], v["height"]) == (1080, 1920), "vídeo vertical 1080x1920")
            confere("audio" in tipos, "vídeo tem áudio")
            confere(abs(float(info["format"]["duration"]) - 5.0) < 0.3, "vídeo com ~5s")
        else:
            confere(False, "arquivo mp4 existe")

        cod, r = pedir(f"{url}/fotos", {"arquivo": str(brutos / "foto.jpg"), "formato": "story",
                                        "ajustes": {"auto": True},
                                        "marca_dagua": str(brutos / "logo.png")})
        confere(cod == 202, f"POST /fotos aceito (código {cod})")
        t = esperar(url, r.get("id"))
        confere(t.get("status") == "pronto", f"foto pronta (status {t.get('status')}, erro {t.get('erro')})")
        saida = (t.get("arquivos") or {}).get("foto_jpg")
        if saida and Path(saida).exists():
            confere(Image.open(saida).size == (1080, 1920), "foto no tamanho de story 1080x1920")
        else:
            confere(False, "arquivo da foto existe")

        cod, _ = pedir(f"{url}/videos", {"clipes": [{"arquivo": "nao_existe.mp4", "inicio": 0, "fim": 1}]})
        confere(cod == 400, "arquivo inexistente devolve erro 400")

        _, pend = pedir(f"{url}/premiere/pendentes")
        confere(isinstance(pend, list) or isinstance(pend, dict), "lista de pendentes do Premiere responde")
    finally:
        srv.terminate()
        try:
            srv.wait(timeout=5)
        except subprocess.TimeoutExpired:
            srv.kill()

    print()
    if falhas:
        print(f"{len(falhas)} falha(s).")
        sys.exit(1)
    print("Tudo certo.")


if __name__ == "__main__":
    main()
