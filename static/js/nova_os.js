const lista = document.getElementById("lista-itens");
const desconto = document.getElementById("desconto");

function moeda(valor) {
  return valor.toLocaleString("pt-BR", { style: "currency", currency: "BRL" });
}

function calcular() {
  let subtotal = 0;
  lista.querySelectorAll('input[name="item_valor"]').forEach(function (campo) {
    subtotal += parseFloat(campo.value) || 0;
  });

  const desc = parseFloat(desconto.value) || 0;
  const total = Math.max(0, subtotal - desc);

  document.getElementById("subtotal").textContent = moeda(subtotal);
  document.getElementById("desc-exibe").textContent = moeda(desc);
  document.getElementById("total").textContent = moeda(total);
}

function adicionarLinha() {
  const linha = document.createElement("div");
  linha.className = "item";
  linha.innerHTML =
    '<input type="text" name="item_descricao" placeholder="Descrição do serviço ou peça">' +
    '<input type="number" name="item_valor" min="0" step="0.01" placeholder="R$ 0,00">' +
    '<button type="button" class="btn-remover" title="Remover item">✕</button>';
  lista.appendChild(linha);
  linha.querySelector("input").focus();
}

document.getElementById("btn-add-item").addEventListener("click", adicionarLinha);

// Remover: um único "ouvinte" cuida de todas as linhas, inclusive as novas
lista.addEventListener("click", function (evento) {
  if (!evento.target.classList.contains("btn-remover")) return;

  const linhas = lista.querySelectorAll(".item");
  if (linhas.length === 1) {
    // última linha: só limpa, para o formulário nunca ficar sem nenhuma
    linhas[0].querySelectorAll("input").forEach(function (i) { i.value = ""; });
  } else {
    evento.target.closest(".item").remove();
  }
  calcular();
});

// Recalcula a cada digitação
lista.addEventListener("input", calcular);
desconto.addEventListener("input", calcular);

calcular();

// ---------- Fotos: acumula as escolhas e mostra prévia ----------
const inputFotos = document.getElementById("fotos");
const previa = document.getElementById("previa-fotos");
const contador = document.getElementById("contador-fotos");
const LIMITE_FOTOS = 10;
let selecionadas = new DataTransfer();   // guarda as fotos acumuladas

function chave(arquivo) {
  return arquivo.name + "|" + arquivo.size + "|" + arquivo.lastModified;
}

function atualizarPrevia() {
  previa.innerHTML = "";

  Array.from(selecionadas.files).forEach(function (arquivo, indice) {
    const caixa = document.createElement("div");
    caixa.className = "foto-previa";

    const img = document.createElement("img");
    img.src = URL.createObjectURL(arquivo);
    img.onload = function () { URL.revokeObjectURL(img.src); };

    const remover = document.createElement("button");
    remover.type = "button";
    remover.textContent = "✕";
    remover.title = "Remover foto";
    remover.addEventListener("click", function () { removerFoto(indice); });

    caixa.appendChild(img);
    caixa.appendChild(remover);
    previa.appendChild(caixa);
  });

  const total = selecionadas.files.length;
  contador.textContent = total ? total + " foto(s) selecionada(s)" : "";
  inputFotos.files = selecionadas.files;   // é isso que vai para o servidor
}

function removerFoto(indice) {
  const novo = new DataTransfer();
  Array.from(selecionadas.files).forEach(function (arquivo, i) {
    if (i !== indice) novo.items.add(arquivo);
  });
  selecionadas = novo;
  atualizarPrevia();
}

inputFotos.addEventListener("change", function () {
  const jaTem = new Set(Array.from(selecionadas.files).map(chave));

  Array.from(inputFotos.files).forEach(function (arquivo) {
    if (!arquivo.type.startsWith("image/")) return;
    if (jaTem.has(chave(arquivo))) return;                        // evita repetida
    if (selecionadas.files.length >= LIMITE_FOTOS) return;        // respeita o limite
    selecionadas.items.add(arquivo);
  });

  atualizarPrevia();
});