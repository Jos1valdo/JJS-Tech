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

