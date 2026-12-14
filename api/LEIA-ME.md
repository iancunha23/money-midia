# Integração Money Mídia ⇄ Adobe Premiere

Duas peças trabalham juntas no seu PC:

```
Claude / você ──pedido──▶ API local (127.0.0.1:8765) ──gera──▶ timeline .xml + legendas .srt + vídeo .mp4 / fotos .jpg
                                   ▲                                          │
                                   └──── painel "Money Mídia" no Premiere ◀───┘  (importa sozinho no projeto aberto)
```

## 1. Instalar uma vez (no PC com Windows)

1. Baixe este repositório (`money-midia`) para o PC. No GitHub: botão verde **Code > Download ZIP**, e extraia numa pasta comum (ex.: `Documentos\money-midia`).
2. Dê dois cliques em **`instalar.bat`**. Ele instala sozinho o Python, o FFmpeg e o Pillow, confere tudo, cria o atalho **API Money Midia** na Área de Trabalho e já liga a API.
3. Se o Windows perguntar "Deseja permitir que este app faça alterações?", clique em **Sim**.
4. Se no fim aparecer um aviso amarelo sobre o FFmpeg, feche a janela e rode o `instalar.bat` de novo (é normal na primeira vez).

<details><summary>Fazer à mão, sem o instalador</summary>

```
winget install -e --id Python.Python.3.12
```
```
winget install -e --id Gyan.FFmpeg
```
```
py -3 -m pip install -r requirements.txt
```
</details>

## 2. Ligar a API

Dê dois cliques no atalho **API Money Midia** da Área de Trabalho (ou em `iniciar-api.bat`). Uma janela preta abre dizendo
`API Money Mídia rodando em http://127.0.0.1:8765`. Deixe-a aberta enquanto trabalha.

Os trabalhos ficam em `Vídeos\MoneyMidia\trabalhos\`.

## 3. Instalar o painel no Premiere (Premiere Pro 25.6 ou mais novo)

1. Instale o **UXP Developer Tool** pelo app Creative Cloud (aba Apps > procurar "UXP Developer Tool").
2. Abra o UXP Developer Tool > **Add Plugin** > escolha `premiere-plugin\manifest.json`.
3. Com o Premiere aberto, clique em **Load** ao lado do plugin.
4. No Premiere: **Janela > Extensões (UXP) > Money Mídia** (o nome do menu pode variar por versão).

O painel mostra se a API está ligada e importa as timelines prontas a cada 30 s (ou no botão).
Se a importação automática falhar, o caminho do `.xml` aparece no painel: use **Arquivo > Importar**.

## 4. Rotas da API (para o Claude ou outros programas)

| Método | Rota | Para quê |
|---|---|---|
| GET | `/saude` | ver se está ligada e se achou ffmpeg/Pillow |
| POST | `/videos` | lista de cortes → timeline Premiere (+ `.mp4` se `"renderizar": true`) |
| POST | `/fotos` | foto → `story` / `post` / `quadrado` / `thumb` |
| GET | `/trabalhos` e `/trabalhos/<id>` | acompanhar |
| GET | `/premiere/pendentes` | o que o painel ainda vai importar |
| POST | `/premiere/importado/<id>` | painel avisa que importou |

Exemplo de vídeo (PowerShell):
```
Invoke-RestMethod -Method Post http://127.0.0.1:8765/videos -ContentType "application/json" -Body '{
  "nome": "reels_dica_01", "formato": "curto", "renderizar": true,
  "pasta_base": "C:/Users/VOCE/Videos/brutos",
  "clipes": [ {"arquivo": "entrevista.mp4", "inicio": 12.5, "fim": 16}, {"arquivo": "broll.mp4", "inicio": 0, "fim": 3} ],
  "musica": {"arquivo": "trilha.mp3", "volume": 0.2},
  "legendas": [ {"inicio": 0, "fim": 3.5, "texto": "Você está perdendo dinheiro"} ]
}'
```

Exemplo de foto:
```
Invoke-RestMethod -Method Post http://127.0.0.1:8765/fotos -ContentType "application/json" -Body '{
  "arquivo": "C:/Users/VOCE/Pictures/foto.jpg", "formato": "story",
  "ajustes": {"auto": true, "brilho": 1.05, "contraste": 1.1, "saturacao": 1.1},
  "marca_dagua": "C:/Users/VOCE/Pictures/logo.png"
}'
```

`formato` do vídeo: `curto` (1080×1920), `medio` ou `longo` (1920×1080), ou `largura`/`altura` à mão.

## Segurança
A API só aceita conexões do próprio computador (127.0.0.1). Ela não apaga nada: só lê os
brutos que você indicar e escreve dentro de `Vídeos\MoneyMidia`.
