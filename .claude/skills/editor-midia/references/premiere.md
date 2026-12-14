# Premiere Pro — como entregar trabalho para o usuário abrir

Você não controla a janela do Premiere. Você entrega arquivos que ele importa.

## Abrir a timeline gerada
1. Premiere > **Arquivo > Importar...** (Ctrl+I) > escolher `NOME.xml`.
2. Aparece uma pasta no painel Projeto com a sequência dentro. Clique duas vezes nela.
3. Se aparecer "mídia off-line", clique com o direito no clipe > **Vincular mídia** e aponte a pasta `brutos/`.

## Importar legendas
**Arquivo > Importar** > `NOME.srt` > arrastar para a timeline acima do vídeo.
Para estilizar todas de uma vez: painel **Texto > Legendas**, selecionar todas, mudar no painel **Propriedades**.

## Exportar (Ctrl+M)
| Tipo | Formato | Predefinição | Ajuste |
|---|---|---|---|
| Curto 9:16 | H.264 | Alta taxa de bits (High Bitrate) | Tamanho 1080×1920, 30 fps, VBR 2 passagens, 16 Mbps |
| Médio/Longo 1080p | H.264 | YouTube 1080p Full HD | |
| Longo 4K | H.264 | YouTube 2160p 4K Ultra HD | |

Marcar **Usar qualidade máxima de renderização** só se houver redimensionamento forte.
Para exportar vários de uma vez: botão **Enviar para o Media Encoder**.

## Dicas para o usuário (dizer só se fizer sentido)
- Vídeo pesado travando: clique direito nos clipes > **Proxy > Criar proxies**.
- Áudio de voz ruim: painel **Som Essencial > Diálogo > Aprimorar fala**.
- Legenda automática: **Texto > Transcrever sequência > Criar legendas**.
- Reenquadrar horizontal para vertical: **Sequência > Reenquadramento automático**.
