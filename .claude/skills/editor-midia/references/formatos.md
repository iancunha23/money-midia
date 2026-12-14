# Formatos e presets de exportação

## Vídeo por destino

| Destino | Resolução | Proporção | FPS | Duração | Observação |
|---|---|---|---|---|---|
| Reels / TikTok / Shorts | 1080×1920 | 9:16 | 30 | até 90 s (Shorts até 3 min) | gancho em 2–3 s, legenda queimada |
| Stories | 1080×1920 | 9:16 | 30 | 15 s por story | área segura: 250 px em cima e embaixo |
| Feed Instagram | 1080×1350 | 4:5 | 30 | até 60 s ideal | |
| YouTube médio | 1920×1080 | 16:9 | 30 (ou 60 em jogos) | 90 s – 10 min | capítulos se passar de 3 min |
| YouTube longo | 1920×1080 ou 3840×2160 | 16:9 | 30 | > 10 min | capítulos, cartão final 20 s |

## Presets ffmpeg

Curto / vertical (enquadra e preenche, cortando as laterais):
```
ffmpeg -i entrada.mp4 -vf "scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,fps=30" \
  -c:v libx264 -preset slow -crf 18 -pix_fmt yuv420p -c:a aac -b:a 192k -ar 48000 -movflags +faststart saida.mp4
```

Vertical sem cortar (fundo desfocado):
```
ffmpeg -i entrada.mp4 -filter_complex "[0:v]scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,boxblur=20:2[bg];[0:v]scale=1080:-2[fg];[bg][fg]overlay=(W-w)/2:(H-h)/2,fps=30" \
  -c:v libx264 -preset slow -crf 18 -pix_fmt yuv420p -c:a aac -b:a 192k saida.mp4
```

Horizontal 1080p (médio/longo):
```
ffmpeg -i entrada.mp4 -vf "scale=1920:1080:force_original_aspect_ratio=decrease,pad=1920:1080:(ow-iw)/2:(oh-ih)/2,fps=30" \
  -c:v libx264 -preset slow -crf 18 -pix_fmt yuv420p -c:a aac -b:a 192k -movflags +faststart saida.mp4
```

Legenda queimada (a partir do .srt gerado):
```
-vf "...,subtitles=legendas.srt:force_style='FontName=Montserrat,FontSize=14,Bold=1,PrimaryColour=&H00FFFFFF,OutlineColour=&H00000000,Outline=3,Alignment=2,MarginV=120'"
```

Normalizar áudio (sempre em vídeo para rede social): `-af loudnorm=I=-14:TP=-1:LRA=11`

## Fotos

| Uso | Tamanho |
|---|---|
| Story | 1080×1920 |
| Post retrato | 1080×1350 |
| Post quadrado | 1080×1080 |
| Thumbnail YouTube | 1280×720 (máx. 2 MB, JPG) |
| Capa de Reels | 1080×1920, com o centro 1080×1440 legível |

Exportar JPG qualidade 90 para redes; PNG quando tiver transparência ou texto fino.
