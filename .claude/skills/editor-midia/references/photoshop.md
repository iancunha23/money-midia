# Photoshop — scripts .jsx

Use quando o resultado precisa ser um .psd editável (camadas, texto que o usuário
muda depois). Para edição simples, prefira Python/Pillow.

O usuário roda o script em **Arquivo > Scripts > Procurar...**. No Windows também
funciona arrastar o .jsx para cima da janela do Photoshop.

## Modelo: arte de story/post com foto + título + marca

Preencha as variáveis do topo. Use barras normais (`/`) nos caminhos do Windows.

```javascript
#target photoshop
app.preferences.rulerUnits = Units.PIXELS;

var LARGURA = 1080, ALTURA = 1920;              // story; post 1080x1350
var FOTO = "C:/Users/USUARIO/Projetos/brutos/foto.jpg";
var TITULO = "TEXTO DO TÍTULO";
var FONTE = "Montserrat-Bold";                  // nome PostScript da fonte
var COR_TITULO = [255, 255, 255];
var LOGO = "";                                  // opcional: caminho do PNG
var SAIDA = "C:/Users/USUARIO/Projetos/exportados/arte";  // sem extensão

var doc = app.documents.add(LARGURA, ALTURA, 72, "arte", NewDocumentMode.RGB, DocumentFill.WHITE);

// Foto preenchendo a tela
var f = app.open(new File(FOTO));
f.flatten(); f.selection.selectAll(); f.selection.copy(); f.close(SaveOptions.DONOTSAVECHANGES);
app.activeDocument = doc;
var foto = doc.paste(); foto.name = "Foto";
var b = foto.bounds, w = b[2].value - b[0].value, h = b[3].value - b[1].value;
var esc = Math.max(LARGURA / w, ALTURA / h) * 100;
foto.resize(esc, esc, AnchorPosition.MIDDLECENTER);
foto.translate(LARGURA/2 - (foto.bounds[0].value + foto.bounds[2].value)/2,
               ALTURA/2 - (foto.bounds[1].value + foto.bounds[3].value)/2);

// Degradê escuro embaixo para o texto ler bem
var grad = doc.artLayers.add(); grad.name = "Sombra";
doc.selection.select([[0, ALTURA*0.55],[LARGURA, ALTURA*0.55],[LARGURA, ALTURA],[0, ALTURA]]);
var preto = new SolidColor(); preto.rgb.red = preto.rgb.green = preto.rgb.blue = 0;
doc.selection.fill(preto); doc.selection.deselect(); grad.opacity = 55;

// Título (texto editável)
var t = doc.artLayers.add(); t.kind = LayerKind.TEXT; t.name = "Título";
var ti = t.textItem;
ti.kind = TextType.PARAGRAPHTEXT; ti.width = LARGURA - 160; ti.height = 500;
ti.position = [80, ALTURA - 250 - 500];        // respeita a área segura de baixo
ti.contents = TITULO; ti.font = FONTE; ti.size = 88; ti.justification = Justification.LEFT;
var c = new SolidColor(); c.rgb.red = COR_TITULO[0]; c.rgb.green = COR_TITULO[1]; c.rgb.blue = COR_TITULO[2];
ti.color = c;

if (LOGO) {
  var l = app.open(new File(LOGO)); l.selection.selectAll(); l.selection.copy(); l.close(SaveOptions.DONOTSAVECHANGES);
  app.activeDocument = doc; var logo = doc.paste(); logo.name = "Logo";
  logo.translate(80 - logo.bounds[0].value, 260 - logo.bounds[1].value);
}

doc.saveAs(new File(SAIDA + ".psd"), new PhotoshopSaveOptions(), true);
var jpg = new JPEGSaveOptions(); jpg.quality = 10;
doc.saveAs(new File(SAIDA + ".jpg"), jpg, true);
alert("Pronto! Salvo em " + SAIDA + ".psd e .jpg");
```

## Outras operações úteis (trechos)
- Remover fundo: `executeAction(stringIDToTypeID("autoCutout"), undefined, DialogModes.NO);` após selecionar a camada (Selecionar Assunto), depois `doc.selection.invert(); doc.selection.clear();`
- Ajuste automático: `layer.autoLevels(); layer.autoContrast();`
- Lote: percorrer `new Folder(PASTA).getFiles("*.jpg")` e aplicar o mesmo bloco.

Se o usuário relatar erro de fonte, peça o nome exato da fonte ou troque por `ArialMT`.
