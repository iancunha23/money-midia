# Caminho nuvem

Quando a sessão roda na nuvem, o Premiere/Photoshop do usuário não está ao alcance.
Ainda dá para entregar muito. Use o que estiver conectado na sessão (procure com
ToolSearch: "adobe video", "adobe image", "generate video", "transcribe").

## Receber os arquivos do usuário
- Pelo repositório (ele sobe em uma pasta e você puxa com git), pelo Google Drive
  conectado, ou pelo seletor de upload da ferramenta que for usar.

## Ferramentas por tarefa
| Tarefa | Ferramenta preferida | Custa créditos? |
|---|---|---|
| Cortar, juntar, redimensionar, legendar | ffmpeg no container | não |
| Transcrever para legenda | ferramenta de transcrição conectada | geralmente sim |
| Redimensionar vídeo / corte rápido | Adobe `video_resize`, `video_create_quick_cut` | conta Adobe |
| Melhorar voz | Adobe `media_enhance_speech` | conta Adobe |
| Remover fundo, recortar, ajustes de foto | Adobe `image_*` | conta Adobe |
| Gerar imagem do zero | geradores de imagem conectados | sim |
| Gerar vídeo/clipe por IA | geradores de vídeo conectados | sim (caro) |
| Música / efeito sonoro / locução | geradores de áudio conectados | sim |

Regras:
- Ferramentas Adobe pedem `adobe_mandatory_init` antes da primeira chamada.
- Antes de gerar qualquer coisa paga, dê o preço (use a cotação da ferramenta) e espere o "sim".
- Entregue também o XML + SRT para o usuário refinar no Premiere quando voltar ao PC.

## Para liberar o PC para a nuvem (explicar ao usuário se ele quiser)
App Claude para desktop > Configurações > Claude Code > Remote Control > adicionar
uma pasta comum (ex.: `C:\Users\NOME\Videos\Projetos`, não oculta). Ou abrir o
Claude Code direto no PC, dentro do repositório `money-midia`.
