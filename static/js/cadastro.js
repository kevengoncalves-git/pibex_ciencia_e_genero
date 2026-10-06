// static/js/cadastro.js
// Conduz os passos do questionário que vêm depois da criação da conta.
// auth.js chama window.iniciarQuestionarioCadastro() assim que o
// POST /api/register tem sucesso.

const QUESTIONARIO_API_URL = "/api/questionario";

let respostasAbertas = null;

function mostrarPassoCadastro(id) {
  document.querySelectorAll(".cadastro-step").forEach((el) => {
    el.style.display = el.id === id ? "" : "none";
  });
}

window.iniciarQuestionarioCadastro = function () {
  mostrarPassoCadastro("questionarioAbertoForm");
};

function getTokenCadastro() {
  return localStorage.getItem("token");
}

function mostrarAlertaCadastro(boxId, message) {
  const box = document.getElementById(boxId);
  if (!box) return;
  box.textContent = message;
  box.className = "alert alert-error";
}

function ocultarAlertaCadastro(boxId) {
  const box = document.getElementById(boxId);
  if (!box) return;
  box.className = "alert";
  box.textContent = "";
}

document.addEventListener("DOMContentLoaded", () => {
  const formAberto = document.getElementById("questionarioAbertoForm");
  if (!formAberto) return; // página não tem o questionário (ex: outra tela)

  // ---- PASSO 2: perguntas abertas ----
  formAberto.addEventListener("submit", (e) => {
    e.preventDefault();
    ocultarAlertaCadastro("questionarioAlertBox");

    respostasAbertas = {
      mulheresCientistas: document.getElementById("q_mulheresCientistas").value.trim(),
      mudancasAmbienteEscolar: document.getElementById("q_mudancasAmbienteEscolar").value.trim(),
      comoCursoAjuda: document.getElementById("q_comoCursoAjuda").value.trim(),
      sugestoes: document.getElementById("q_sugestoes").value.trim(),
    };

    const algumaVazia = Object.values(respostasAbertas).some((valor) => !valor);
    if (algumaVazia) {
      mostrarAlertaCadastro("questionarioAlertBox", "Responda todas as perguntas para continuar.");
      return;
    }

    mostrarPassoCadastro("stepPerguntaExtra");
  });

  // ---- PASSO 3: sim/não para as perguntas extras ----
  document.getElementById("recusarExtrasBtn").addEventListener("click", () => {
    enviarQuestionario(null);
  });

  document.getElementById("aceitarExtrasBtn").addEventListener("click", () => {
    mostrarPassoCadastro("questionarioExtraForm");
  });

  // Libera o campo de texto "Outros" só quando o checkbox é marcado
  const outrosCheck = document.getElementById("barreirasOutrosCheck");
  const outrosTexto = document.getElementById("barreirasOutrosTexto");
  outrosCheck.addEventListener("change", () => {
    outrosTexto.disabled = !outrosCheck.checked;
    if (!outrosCheck.checked) outrosTexto.value = "";
  });

  // ---- PASSO 4: perguntas extras de múltipla escolha ----
  document.getElementById("questionarioExtraForm").addEventListener("submit", (e) => {
    e.preventDefault();
    ocultarAlertaCadastro("questionarioExtraAlertBox");

    const barreiras = Array.from(
      document.querySelectorAll('input[name="barreiras"]:checked')
    ).map((el) => el.value);

    if (outrosCheck.checked && outrosTexto.value.trim()) {
      barreiras.push(outrosTexto.value.trim());
    }

    const extras = {
      importancia: document.querySelector('input[name="importancia"]:checked')?.value || "",
      frequencia: document.querySelector('input[name="frequencia"]:checked')?.value || "",
      materiaisDidaticos:
        document.querySelector('input[name="materiaisDidaticos"]:checked')?.value || "",
      barreiras,
      nivelConhecimento:
        document.querySelector('input[name="nivelConhecimento"]:checked')?.value || "",
      necessidadeFormacao:
        document.querySelector('input[name="necessidadeFormacao"]:checked')?.value || "",
    };

    enviarQuestionario(extras);
  });
});

async function enviarQuestionario(respostasAdicionais) {
  const payload = { ...respostasAbertas };
  if (respostasAdicionais) payload.respostasAdicionais = respostasAdicionais;

  // Trava os botões da tela atual enquanto envia, pra evitar duplo clique
  document
    .querySelectorAll(".cadastro-step:not([style*='display: none']) button")
    .forEach((btn) => (btn.disabled = true));

  try {
    const res = await fetch(QUESTIONARIO_API_URL, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        Authorization: `Bearer ${getTokenCadastro()}`,
      },
      body: JSON.stringify(payload),
    });

    const data = await res.json();

    if (!res.ok) {
      mostrarPassoCadastro("stepPerguntaExtra");
      mostrarAlertaCadastro("questionarioExtraAlertBox", data.message || "Não foi possível enviar suas respostas.");
      mostrarAlertaCadastro("questionarioAlertBox", data.message || "Não foi possível enviar suas respostas.");
      return;
    }

    mostrarPassoCadastro("stepConcluido");
    setTimeout(() => (window.location.href = "/home"), 1800);
  } catch (err) {
    mostrarAlertaCadastro("questionarioExtraAlertBox", "Erro de conexão com o servidor.");
    mostrarAlertaCadastro("questionarioAlertBox", "Erro de conexão com o servidor.");
  } finally {
    document.querySelectorAll(".cadastro-step button").forEach((btn) => (btn.disabled = false));
  }
}