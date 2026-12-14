#!/usr/bin/env python3
"""Detecta onde a sessão roda e quais apps de mídia existem.

Saída: JSON com sistema, Premiere/Photoshop/Media Encoder (caminhos), ffmpeg, Pillow.
"""
import glob
import json
import os
import platform
import shutil


def achar_adobe(padrao_pasta, exe):
    bases = [os.environ.get("ProgramFiles", r"C:\Program Files"),
             os.environ.get("ProgramW6432", r"C:\Program Files")]
    achados = []
    for base in set(bases):
        for pasta in glob.glob(os.path.join(base, "Adobe", padrao_pasta)):
            caminho = os.path.join(pasta, exe)
            if os.path.exists(caminho):
                achados.append(caminho)
    return sorted(achados)[-1] if achados else None


def main():
    sistema = platform.system()
    info = {"sistema": sistema, "no_pc_do_usuario": sistema == "Windows"}
    if sistema == "Windows":
        info["premiere"] = achar_adobe("Adobe Premiere Pro*", "Adobe Premiere Pro.exe")
        info["photoshop"] = achar_adobe("Adobe Photoshop*", "Photoshop.exe")
        info["media_encoder"] = achar_adobe("Adobe Media Encoder*", "Adobe Media Encoder.exe")
    elif sistema == "Darwin":
        info["no_pc_do_usuario"] = True
        info["premiere"] = (glob.glob("/Applications/Adobe Premiere Pro*/*.app") or [None])[-1]
        info["photoshop"] = (glob.glob("/Applications/Adobe Photoshop*/*.app") or [None])[-1]
        info["media_encoder"] = (glob.glob("/Applications/Adobe Media Encoder*/*.app") or [None])[-1]
    else:
        info.update(premiere=None, photoshop=None, media_encoder=None,
                    obs="Linux: provavelmente sessão na nuvem; Adobe do usuário fora de alcance.")
    info["ffmpeg"] = shutil.which("ffmpeg")
    info["ffprobe"] = shutil.which("ffprobe")
    try:
        import PIL  # noqa: F401
        info["pillow"] = True
    except ImportError:
        info["pillow"] = False
    print(json.dumps(info, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
