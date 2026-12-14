// Painel Money Mídia para Premiere Pro (UXP, Premiere 25.6+).
// Busca na API local as timelines prontas e importa no projeto aberto.
const ppro = require("premierepro");

const API = "http://127.0.0.1:8765";
const $ = (id) => document.getElementById(id);

function status(msg, classe = "") {
  $("status").textContent = msg;
  $("status").className = classe;
}

async function pendentes() {
  const r = await fetch(`${API}/premiere/pendentes`);
  if (!r.ok) throw new Error(`API respondeu ${r.status}`);
  return r.json();
}

async function contarItens(projeto) {
  const raiz = await projeto.getRootItem();
  const itens = await raiz.getItems();
  return itens.length;
}

async function importar() {
  const projeto = await ppro.Project.getActiveProject();
  if (!projeto) { status("Abra (ou crie) um projeto no Premiere primeiro.", "erro"); return; }
  const lista = await pendentes();
  if (!lista.length) { status("Nada novo para importar.", "ok"); return; }

  let feitos = 0;
  for (const t of lista) {
    const arquivos = [t.arquivos.timeline_xml, t.arquivos.legendas_srt, t.arquivos.video_mp4]
      .filter(Boolean); // a API só lista arquivos que já existem
    if (!arquivos.length) continue;
    const antes = await contarItens(projeto);
    const raiz = await projeto.getRootItem();
    await projeto.importFiles(arquivos, true, raiz, false);
    // importFiles pode dizer "true" mesmo sem importar: conferimos o projeto.
    const depois = await contarItens(projeto);
    if (depois > antes) {
      await fetch(`${API}/premiere/importado/${t.id}`, { method: "POST" });
      feitos++;
    }
  }
  status(feitos ? `${feitos} trabalho(s) importado(s). Procure no painel Projeto.`
                : "Não consegui importar. Use Arquivo > Importar no XML (veja a lista).",
         feitos ? "ok" : "erro");
  await mostrar();
}

async function mostrar() {
  try {
    const lista = await pendentes();
    $("lista").innerHTML = lista.length
      ? lista.map((t) => `<li><b>${t.nome}</b> — ${t.status}<br><small>${t.arquivos.timeline_xml}</small></li>`).join("")
      : "<li>Nenhuma timeline pendente.</li>";
    status(`Conectado à API (${lista.length} pendente(s)).`, "ok");
  } catch (e) {
    status("API desligada. Abra 'iniciar-api' no PC.", "erro");
  }
}

$("importar").addEventListener("click", () => importar().catch((e) => status(e.message, "erro")));
$("atualizar").addEventListener("click", mostrar);
setInterval(() => {
  if ($("auto").checked) importar().catch(() => mostrar());
}, 30000);
mostrar();
