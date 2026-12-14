#!/usr/bin/env python3
"""API local do Money Mídia — integra pedidos de vídeo/foto ao Adobe Premiere.

Roda só no seu computador (127.0.0.1), sem dependências além do Python 3.9+,
ffmpeg (para render) e Pillow (para fotos).

    python api/servidor.py            # porta 8765
    python api/servidor.py --porta 9000

Pasta de trabalho: ~/Videos/MoneyMidia  (mude com a variável MONEY_MIDIA_PASTA)

Rotas:
  GET  /saude                         status e ferramentas encontradas
  POST /videos                        lista de cortes -> timeline Premiere (.xml/.srt) [+ render .mp4]
  POST /fotos                         foto -> story/post/quadrado/thumb com ajustes e marca d'água
  GET  /trabalhos                     todos os trabalhos
  GET  /trabalhos/<id>                um trabalho
  GET  /premiere/pendentes            timelines ainda não importadas no Premiere (usado pelo plugin)
  POST /premiere/importado/<id>       plugin avisa que importou
"""
import argparse
import json
import os
import shutil
import subprocess
import sys
import threading
import time
import uuid
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ / ".claude" / "skills" / "editor-midia" / "scripts"))
import lista_cortes_para_premiere as timeline  # noqa: E402

PASTA = Path(os.environ.get("MONEY_MIDIA_PASTA", Path.home() / "Videos" / "MoneyMidia"))
ARQ_TRABALHOS = PASTA / "trabalhos.json"
TRAVA = threading.Lock()
FORMATOS_FOTO = {"story": (1080, 1920), "post": (1080, 1350), "quadrado": (1080, 1080),
                 "thumb": (1280, 720)}


# ---------------------------------------------------------------- trabalhos
def carregar():
    if ARQ_TRABALHOS.exists():
        return json.loads(ARQ_TRABALHOS.read_text(encoding="utf-8"))
    return {}


def salvar(trabalhos):
    PASTA.mkdir(parents=True, exist_ok=True)
    tmp = ARQ_TRABALHOS.with_suffix(".tmp")
    tmp.write_text(json.dumps(trabalhos, ensure_ascii=False, indent=2), encoding="utf-8")
    tmp.replace(ARQ_TRABALHOS)


def atualizar(tid, **campos):
    with TRAVA:
        t = carregar()
        t[tid].update(campos, atualizado=time.strftime("%Y-%m-%dT%H:%M:%S"))
        salvar(t)
        return t[tid]


def novo_trabalho(tipo, nome, pedido):
    tid = time.strftime("%Y%m%d-%H%M%S-") + uuid.uuid4().hex[:6]
    pasta = PASTA / "trabalhos" / f"{tid}_{nome}"
    pasta.mkdir(parents=True, exist_ok=True)
    reg = {"id": tid, "tipo": tipo, "nome": nome, "status": "na_fila", "pasta": str(pasta),
           "pedido": pedido, "arquivos": {}, "importado_premiere": False,
           "criado": time.strftime("%Y-%m-%dT%H:%M:%S")}
    with TRAVA:
        t = carregar()
        t[tid] = reg
        salvar(t)
    return reg


# ---------------------------------------------------------------- vídeo
def tem_audio(arq):
    r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "a", "-show_entries",
                        "stream=index", "-of", "csv=p=0", arq], capture_output=True, text=True)
    return bool(r.stdout.strip())


def renderizar(cfg, base_dir, pasta, nome, tem_srt):
    fps = int(cfg.get("fps", 30))
    w, h = timeline.TAMANHOS.get(str(cfg.get("formato", "")).lower(), (1920, 1080))
    w, h = int(cfg.get("largura", w)), int(cfg.get("altura", h))
    entradas, filtros, pares = [], [], []
    n = 0
    for i, c in enumerate(cfg["clipes"]):
        arq = c["arquivo"] if os.path.isabs(c["arquivo"]) or c["arquivo"][1:2] == ":" \
            else os.path.join(base_dir, c["arquivo"])
        dur = c["fim"] - c["inicio"]
        entradas += ["-ss", str(c["inicio"]), "-t", str(dur), "-i", arq]
        vi = n
        n += 1
        filtros.append(f"[{vi}:v]scale={w}:{h}:force_original_aspect_ratio=increase,"
                       f"crop={w}:{h},fps={fps},setsar=1,format=yuv420p[v{i}]")
        if tem_audio(arq):
            filtros.append(f"[{vi}:a]aresample=48000,aformat=channel_layouts=stereo[a{i}]")
        else:
            entradas += ["-f", "lavfi", "-t", str(dur), "-i", "anullsrc=r=48000:cl=stereo"]
            filtros.append(f"[{n}:a]anull[a{i}]")
            n += 1
        pares.append(f"[v{i}][a{i}]")
    k = len(cfg["clipes"])
    filtros.append(f"{''.join(pares)}concat=n={k}:v=1:a=1[vc][ac]")
    if tem_srt:
        filtros.append(f"[vc]subtitles={nome}.srt:force_style='FontName=Montserrat,FontSize=14,"
                       "Bold=1,Outline=3,Alignment=2,MarginV=60'[vf]")
    else:
        filtros.append("[vc]null[vf]")
    if cfg.get("musica"):
        m = cfg["musica"]
        arq = m["arquivo"] if os.path.isabs(m["arquivo"]) or m["arquivo"][1:2] == ":" \
            else os.path.join(base_dir, m["arquivo"])
        entradas += ["-ss", str(m.get("inicio", 0)), "-i", arq]
        vol = m.get("volume", 0.25)
        filtros.append(f"[{n}:a]volume={vol}[mus];[ac][mus]amix=inputs=2:duration=first:"
                       "dropout_transition=0,loudnorm=I=-14:TP=-1:LRA=11[af]")
    else:
        filtros.append("[ac]loudnorm=I=-14:TP=-1:LRA=11[af]")
    saida = f"{nome}.mp4"
    cmd = ["ffmpeg", "-y", "-loglevel", "error", *entradas, "-filter_complex", ";".join(filtros),
           "-map", "[vf]", "-map", "[af]", "-c:v", "libx264", "-preset", "medium", "-crf", "18",
           "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-movflags", "+faststart", saida]
    r = subprocess.run(cmd, cwd=pasta, capture_output=True, text=True)
    if r.returncode != 0:
        raise RuntimeError(r.stderr.strip()[-1500:] or "ffmpeg falhou")
    return str(Path(pasta) / saida)


def processar_video(tid, cfg, base_dir, renderizar_mp4):
    reg = atualizar(tid, status="processando")
    pasta = reg["pasta"]
    try:
        nome, xml, srt, dur = timeline.gerar(cfg, base_dir)
        arquivos = {"timeline_xml": str(Path(pasta) / f"{nome}.xml")}
        Path(arquivos["timeline_xml"]).write_text(xml, encoding="utf-8")
        if srt:
            arquivos["legendas_srt"] = str(Path(pasta) / f"{nome}.srt")
            Path(arquivos["legendas_srt"]).write_text(srt, encoding="utf-8")
        atualizar(tid, arquivos=arquivos, duracao_s=round(dur, 2),
                  status="renderizando" if renderizar_mp4 else "pronto")
        if renderizar_mp4:
            arquivos["video_mp4"] = renderizar(cfg, base_dir, pasta, nome, bool(srt))
            atualizar(tid, arquivos=arquivos, status="pronto")
    except Exception as e:  # registra o erro no trabalho em vez de derrubar a API
        atualizar(tid, status="erro", erro=str(e))


# ---------------------------------------------------------------- foto
def processar_foto(tid, p):
    atualizar(tid, status="processando")
    try:
        from PIL import Image, ImageEnhance, ImageOps
        img = ImageOps.exif_transpose(Image.open(p["arquivo"])).convert("RGB")
        formato = p.get("formato", "story")
        if formato not in FORMATOS_FOTO:
            raise ValueError(f"formato '{formato}' inválido; use {', '.join(FORMATOS_FOTO)}")
        img = ImageOps.fit(img, FORMATOS_FOTO[formato], Image.LANCZOS)
        aj = p.get("ajustes", {})
        if aj.get("auto"):
            img = ImageOps.autocontrast(img, cutoff=1)
        for chave, classe in (("brilho", ImageEnhance.Brightness), ("contraste", ImageEnhance.Contrast),
                              ("saturacao", ImageEnhance.Color), ("nitidez", ImageEnhance.Sharpness)):
            if chave in aj:
                img = classe(img).enhance(float(aj[chave]))
        if p.get("marca_dagua"):
            logo = Image.open(p["marca_dagua"]).convert("RGBA")
            larg = int(img.width * p.get("tamanho_marca", 0.18))
            logo = logo.resize((larg, int(logo.height * larg / logo.width)), Image.LANCZOS)
            margem = int(img.width * 0.05)
            topo = 260 if formato == "story" else margem  # fora da área coberta pelo app
            img.paste(logo, (img.width - logo.width - margem, topo), logo)
        reg = carregar()[tid]
        saida = Path(reg["pasta"]) / f"{reg['nome']}.jpg"
        img.save(saida, quality=90, optimize=True)
        atualizar(tid, status="pronto", arquivos={"foto_jpg": str(saida)})
    except Exception as e:
        atualizar(tid, status="erro", erro=str(e))


# ---------------------------------------------------------------- HTTP
class Handler(BaseHTTPRequestHandler):
    server_version = "MoneyMidiaAPI/1.0"

    def _json(self, codigo, dados):
        corpo = json.dumps(dados, ensure_ascii=False).encode("utf-8")
        self.send_response(codigo)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(corpo)))
        self.send_header("Access-Control-Allow-Origin", "*")
        self.end_headers()
        self.wfile.write(corpo)

    def _corpo(self):
        n = int(self.headers.get("Content-Length") or 0)
        return json.loads(self.rfile.read(n) or b"{}")

    def log_message(self, fmt, *args):
        sys.stderr.write("[api] " + fmt % args + "\n")

    def do_OPTIONS(self):
        self.send_response(204)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.end_headers()

    def do_GET(self):
        partes = [p for p in self.path.split("?")[0].split("/") if p]
        if partes == ["saude"]:
            return self._json(200, {"ok": True, "pasta": str(PASTA), "ffmpeg": shutil.which("ffmpeg"),
                                    "pillow": _tem_pillow()})
        if partes == ["trabalhos"]:
            return self._json(200, sorted(carregar().values(), key=lambda t: t["criado"], reverse=True))
        if len(partes) == 2 and partes[0] == "trabalhos":
            t = carregar().get(partes[1])
            return self._json(200, t) if t else self._json(404, {"erro": "trabalho não encontrado"})
        if partes == ["premiere", "pendentes"]:
            pend = [t for t in carregar().values()
                    if t["tipo"] == "video" and t["status"] == "pronto"
                    and not t["importado_premiere"] and t["arquivos"].get("timeline_xml")]
            return self._json(200, pend)
        return self._json(404, {"erro": "rota não existe", "rotas": __doc__.split("Rotas:")[1].strip()})

    def do_POST(self):
        partes = [p for p in self.path.split("?")[0].split("/") if p]
        try:
            p = self._corpo()
        except json.JSONDecodeError:
            return self._json(400, {"erro": "corpo precisa ser JSON"})
        if partes == ["videos"]:
            if not p.get("clipes"):
                return self._json(400, {"erro": "informe 'clipes': [{arquivo, inicio, fim}]"})
            for c in p["clipes"]:
                if not os.path.exists(_resolver(c.get("arquivo", ""), p.get("pasta_base"))):
                    return self._json(400, {"erro": f"arquivo não encontrado: {c.get('arquivo')}"})
            nome = _nome_seguro(p.get("nome", "video"))
            p["nome"] = nome
            reg = novo_trabalho("video", nome, p)
            base = p.get("pasta_base") or str(Path(reg["pasta"]))
            threading.Thread(target=processar_video, daemon=True,
                             args=(reg["id"], p, base, bool(p.get("renderizar")))).start()
            return self._json(202, reg)
        if partes == ["fotos"]:
            if not p.get("arquivo") or not os.path.exists(p["arquivo"]):
                return self._json(400, {"erro": "informe 'arquivo' com o caminho de uma foto existente"})
            reg = novo_trabalho("foto", _nome_seguro(p.get("nome", Path(p["arquivo"]).stem)), p)
            threading.Thread(target=processar_foto, daemon=True, args=(reg["id"], p)).start()
            return self._json(202, reg)
        if len(partes) == 3 and partes[:2] == ["premiere", "importado"]:
            if partes[2] not in carregar():
                return self._json(404, {"erro": "trabalho não encontrado"})
            return self._json(200, atualizar(partes[2], importado_premiere=True))
        return self._json(404, {"erro": "rota não existe"})


def _resolver(arq, base):
    if os.path.isabs(arq) or arq[1:2] == ":" or not base:
        return arq
    return os.path.join(base, arq)


def _nome_seguro(n):
    return "".join(ch if ch.isalnum() or ch in "-_" else "_" for ch in str(n))[:60] or "trabalho"


def _tem_pillow():
    try:
        import PIL  # noqa: F401
        return True
    except ImportError:
        return False


def main():
    ap = argparse.ArgumentParser(description="API local do Money Mídia")
    ap.add_argument("--porta", type=int, default=8765)
    a = ap.parse_args()
    PASTA.mkdir(parents=True, exist_ok=True)
    srv = ThreadingHTTPServer(("127.0.0.1", a.porta), Handler)
    print(f"API Money Mídia rodando em http://127.0.0.1:{a.porta}  (pasta: {PASTA})")
    print("Deixe esta janela aberta. Ctrl+C para parar.")
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
