#!/usr/bin/env python3
"""Converte uma lista de cortes (JSON) numa sequência do Premiere (FCP7 XML) + legendas .srt.

Uso:
  python lista_cortes_para_premiere.py cortes.json [--saida PASTA]
  python lista_cortes_para_premiere.py --ajuda

Formato do JSON:
{
  "nome": "reels_dica_01",
  "formato": "curto",            # curto (1080x1920) | medio | longo (1920x1080) | ou "largura"/"altura"
  "fps": 30,
  "clipes": [                    # entram na timeline em sequência, na ordem
    {"arquivo": "C:/Users/eu/Projetos/brutos/a.mp4", "inicio": 3.2, "fim": 7.9},
    {"arquivo": "brutos/b.mp4", "inicio": 0, "fim": 4}       # relativo à pasta do JSON
  ],
  "musica": {"arquivo": "brutos/trilha.mp3", "inicio": 0},  # opcional, faixa A2
  "legendas": [                  # opcional, tempos na timeline final, em segundos
    {"inicio": 0, "fim": 2.5, "texto": "Você está perdendo dinheiro"}
  ]
}
O Premiere importa com Arquivo > Importar > NOME.xml.
"""
import json
import os
import subprocess
import sys
from urllib.parse import quote
from xml.sax.saxutils import escape

TAMANHOS = {"curto": (1080, 1920), "medio": (1920, 1080), "médio": (1920, 1080),
            "longo": (1920, 1080)}


def duracao_arquivo(caminho):
    try:
        out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                              "-of", "default=nw=1:nk=1", caminho],
                             capture_output=True, text=True, timeout=30)
        return float(out.stdout.strip())
    except Exception:
        return None


def pathurl(caminho):
    p = caminho.replace("\\", "/")
    if len(p) > 1 and p[1] == ":":           # C:/...
        return "file://localhost/" + p[0] + ":" + quote(p[2:])
    return "file://localhost" + quote(os.path.abspath(p).replace("\\", "/"))


def rate(fps):
    return f"<rate><timebase>{fps}</timebase><ntsc>FALSE</ntsc></rate>"


def bloco_file(fid, caminho, fps, dur_frames, w, h, ja_definido):
    if ja_definido:
        return f'<file id="{fid}"/>'
    nome = escape(os.path.basename(caminho))
    return (f'<file id="{fid}"><name>{nome}</name><pathurl>{escape(pathurl(caminho))}</pathurl>'
            f'{rate(fps)}<duration>{dur_frames}</duration>'
            f'<media><video><samplecharacteristics>{rate(fps)}<width>{w}</width><height>{h}</height>'
            f'</samplecharacteristics></video><audio><channelcount>2</channelcount></audio></media></file>')


def tempo_srt(s):
    ms = int(round(s * 1000))
    h, ms = divmod(ms, 3600000)
    m, ms = divmod(ms, 60000)
    seg, ms = divmod(ms, 1000)
    return f"{h:02}:{m:02}:{seg:02},{ms:03}"


def gerar(cfg, base_dir):
    fps = int(cfg.get("fps", 30))
    w, h = TAMANHOS.get(str(cfg.get("formato", "")).lower(), (1920, 1080))
    w, h = int(cfg.get("largura", w)), int(cfg.get("altura", h))
    nome = cfg.get("nome", "sequencia")

    def resolver(a):
        if len(a) > 1 and a[1] == ":":
            return a
        return a if os.path.isabs(a) else os.path.normpath(os.path.join(base_dir, a))

    ids_arquivo, video, audio = {}, [], []
    pos = 0
    for i, c in enumerate(cfg["clipes"], 1):
        arq = resolver(c["arquivo"])
        ini, fim = round(c["inicio"] * fps), round(c["fim"] * fps)
        if fim <= ini:
            raise ValueError(f"clipe {i}: 'fim' precisa ser maior que 'inicio'")
        dur_src = duracao_arquivo(arq)
        dur_frames = round(dur_src * fps) if dur_src else fim
        novo = arq not in ids_arquivo
        fid = ids_arquivo.setdefault(arq, f"file-{len(ids_arquivo) + 1}")
        nome_clip = escape(os.path.basename(arq))
        comum = (f"<name>{nome_clip}</name><enabled>TRUE</enabled><duration>{dur_frames}</duration>{rate(fps)}"
                 f"<start>{pos}</start><end>{pos + fim - ini}</end><in>{ini}</in><out>{fim}</out>")
        link = (f'<link><linkclipref>v{i}</linkclipref><mediatype>video</mediatype><trackindex>1</trackindex><clipindex>{i}</clipindex></link>'
                f'<link><linkclipref>a{i}</linkclipref><mediatype>audio</mediatype><trackindex>1</trackindex><clipindex>{i}</clipindex></link>')
        video.append(f'<clipitem id="v{i}">{comum}{bloco_file(fid, arq, fps, dur_frames, w, h, not novo)}{link}</clipitem>')
        audio.append(f'<clipitem id="a{i}">{comum}<file id="{fid}"/>'
                     f'<sourcetrack><mediatype>audio</mediatype><trackindex>1</trackindex></sourcetrack>{link}</clipitem>')
        pos += fim - ini

    faixa_musica = ""
    if cfg.get("musica"):
        m = cfg["musica"]
        arq = resolver(m["arquivo"])
        dur_src = duracao_arquivo(arq)
        dur_frames = round(dur_src * fps) if dur_src else pos
        ini = round(m.get("inicio", 0) * fps)
        out = min(ini + pos, dur_frames) if dur_src else ini + pos
        fid = f"file-{len(ids_arquivo) + 1}"
        faixa_musica = (f'<track><clipitem id="musica"><name>{escape(os.path.basename(arq))}</name><enabled>TRUE</enabled>'
                        f'<duration>{dur_frames}</duration>{rate(fps)}<start>0</start><end>{out - ini}</end>'
                        f'<in>{ini}</in><out>{out}</out>'
                        f'<file id="{fid}"><name>{escape(os.path.basename(arq))}</name><pathurl>{escape(pathurl(arq))}</pathurl>'
                        f'{rate(fps)}<duration>{dur_frames}</duration><media><audio><channelcount>2</channelcount></audio></media></file>'
                        f'<sourcetrack><mediatype>audio</mediatype><trackindex>1</trackindex></sourcetrack></clipitem></track>')

    xml = ('<?xml version="1.0" encoding="UTF-8"?>\n<!DOCTYPE xmeml>\n<xmeml version="4">'
           f'<sequence id="seq-1"><name>{escape(nome)}</name><duration>{pos}</duration>{rate(fps)}'
           '<timecode><string>00:00:00:00</string><frame>0</frame><displayformat>NDF</displayformat></timecode>'
           '<media><video><format><samplecharacteristics>'
           f'{rate(fps)}<width>{w}</width><height>{h}</height><pixelaspectratio>square</pixelaspectratio>'
           '<fielddominance>none</fielddominance></samplecharacteristics></format>'
           f'<track>{"".join(video)}</track></video>'
           f'<audio><track>{"".join(audio)}</track>{faixa_musica}</audio></media></sequence></xmeml>\n')

    srt = ""
    for n, leg in enumerate(cfg.get("legendas", []), 1):
        srt += f"{n}\n{tempo_srt(leg['inicio'])} --> {tempo_srt(leg['fim'])}\n{leg['texto']}\n\n"
    return nome, xml, srt, pos / fps


def main(argv):
    if len(argv) < 2 or argv[1] in ("--ajuda", "-h", "--help"):
        print(__doc__)
        return 0
    caminho = argv[1]
    saida = argv[argv.index("--saida") + 1] if "--saida" in argv else os.path.dirname(os.path.abspath(caminho))
    with open(caminho, encoding="utf-8") as f:
        cfg = json.load(f)
    nome, xml, srt, dur = gerar(cfg, os.path.dirname(os.path.abspath(caminho)))
    os.makedirs(saida, exist_ok=True)
    arq_xml = os.path.join(saida, nome + ".xml")
    with open(arq_xml, "w", encoding="utf-8") as f:
        f.write(xml)
    print(f"Timeline: {arq_xml} ({dur:.1f} s)")
    if srt:
        arq_srt = os.path.join(saida, nome + ".srt")
        with open(arq_srt, "w", encoding="utf-8") as f:
            f.write(srt)
        print(f"Legendas: {arq_srt}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
