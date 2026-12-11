// static/js/auth.js

const API_BASE_URL = "/api"; // backend no mesmo domínio do Flask (troque para
                              // "http://localhost:5000/api" se o front rodar em outra origem

function showAlert(message, type = "error") {
  const box = document.getElementById("alertBox");
  if (!box) return;
  box.textContent = message;
  box.className = `alert alert-${type}`;
}

function hideAlert() {
  const box = document.getElementById("alertBox");
  if (box) box.className = "alert";
}

function setLoading(button, loading) {
  if (!button) return;
  button.disabled = loading;
  button.dataset.originalText = button.dataset.originalText || button.textContent;
  button.textContent = loading ? "Aguarde..." : button.dataset.originalText;
}

// ---- CADASTRO ----
const cadastroForm = document.getElementById("cadastroForm");
if (cadastroForm) {
  cadastroForm.addEventListener("submit", async (e) => {
    e.preventDefault();
    hideAlert();

    const nome = document.getElementById("nome").value.trim();
    const email = document.getElementById("email").value.trim();
    const senha = document.getElementById("senha").value;
    const confirmarSenha = document.getElementById("confirmarSenha").value;

    if (senha.length < 6) {
      showAlert("A senha deve ter no mínimo 6 caracteres.");
      return;
    }
    if (senha !== confirmarSenha) {
      showAlert("As senhas não coincidem.");
      return;
    }

    const submitBtn = document.getElementById("submitBtn");
    setLoading(submitBtn, true);

    try {
      const res = await fetch(`${API_BASE_URL}/register`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        // 'confirmarSenha' NÃO é enviado: o backend só espera nome, email e senha
        body: JSON.stringify({ nome, email, senha }),
      });

      const data = await res.json();

      if (!res.ok) {
        showAlert(data.message || "Não foi possível concluir o cadastro.");
        return;
      }

      // A conta já nasce logada (o /api/register agora devolve token +
      // usuario, igual ao /api/login) — guardamos a sessão de uma vez.
      if (data.data && data.data.token) {
        localStorage.setItem("token", data.data.token);
        localStorage.setItem("usuario", JSON.stringify(data.data.usuario));
      }

      hideAlert();

      // Se a página tiver o próximo passo do cadastro (questionário),
      // avança para ele em vez de redirecionar. Ver cadastro.js.
      if (typeof window.iniciarQuestionarioCadastro === "function") {
        window.iniciarQuestionarioCadastro();
      } else {
        showAlert("Cadastro realizado com sucesso! Redirecionando...", "success");
        setTimeout(() => (window.location.href = "/home"), 1200);
      }
    } catch (err) {
      showAlert("Erro de conexão com o servidor. Tente novamente.");
    } finally {
      setLoading(submitBtn, false);
    }
  });
}

// ---- LOGIN ----
const loginForm = document.getElementById("loginForm");
if (loginForm) {
  loginForm.addEventListener("submit", async (e) => {
    e.preventDefault();
    hideAlert();

    const email = document.getElementById("email").value.trim();
    const senha = document.getElementById("senha").value;

    const submitBtn = document.getElementById("submitBtn");
    setLoading(submitBtn, true);

    try {
      const res = await fetch(`${API_BASE_URL}/login`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ email, senha }),
      });

      const data = await res.json();

      if (!res.ok) {
        showAlert(data.message || "E-mail ou senha incorretos.");
        return;
      }

      // Guarda o token para autenticar as próximas requisições.
      // Use sessionStorage no lugar de localStorage se preferir que o
      // login não persista após fechar a aba.
      localStorage.setItem("token", data.data.token);
      localStorage.setItem("usuario", JSON.stringify(data.data.usuario));

      window.location.href = "/";
    } catch (err) {
      showAlert("Erro de conexão com o servidor. Tente novamente.");
    } finally {
      setLoading(submitBtn, false);
    }
  });
}

// ---- EXPORTAÇÃO DO QUESTIONÁRIO (ADMIN) ----
async function exportarQuestionarioExcel(button) {
  const token = localStorage.getItem("token");
  if (!token) return;

  setLoading(button, true);
  try {
    const res = await fetch(`${API_BASE_URL}/questionario/exportar`, {
      method: "GET",
      headers: {
        Authorization: `Bearer ${token}`,
      },
    });

    if (!res.ok) {
      const errData = await res.json().catch(() => ({}));
      alert(errData.message || "Não foi possível exportar a planilha.");
      return;
    }

    const blob = await res.blob();
    const disposition = res.headers.get("Content-Disposition") || "";
    const match = disposition.match(/filename="?([^"]+)"?/i);
    const filename = match ? match[1] : "respostas_questionario.xlsx";

    const url = window.URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = filename;
    document.body.appendChild(a);
    a.click();
    a.remove();
    window.URL.revokeObjectURL(url);
  } catch (err) {
    alert("Erro de conexão ao baixar a planilha.");
  } finally {
    setLoading(button, false);
  }
}

// ---- ESTADO DE LOGIN NA NAVBAR ----
// Troca "Entrar / Inscreva-se" por "Olá, <primeiro nome>" quando já
// existe um usuário logado (usado em home.html, materiais.html, etc.)
function logout() {
  localStorage.removeItem("token");
  localStorage.removeItem("usuario");
  window.location.href = "/";
}

function renderAuthNav() {
  const navActions = document.getElementById("navActions");
  if (!navActions) return;

  const usuarioRaw = localStorage.getItem("usuario");
  const token = localStorage.getItem("token");
  if (!usuarioRaw || !token) return; // mantém Entrar / Inscreva-se

  let usuario;
  try {
    usuario = JSON.parse(usuarioRaw);
  } catch (err) {
    return; // dado corrompido no localStorage, ignora
  }

  const primeiroNomeRaw = (usuario.nome || "").trim().split(" ")[0] || "usuário";
  const div = document.createElement("div");
  div.textContent = primeiroNomeRaw;
  const primeiroNome = div.innerHTML; // escapado

  const adminBtnHtml = usuario.isAdmin
    ? `<button type="button" class="btn-exportar-nav" id="exportarQuestionarioBtn" title="Baixar respostas do questionário (.xlsx)">
         <i class="fa-solid fa-file-excel" aria-hidden="true"></i>
         <span>Exportar .xlsx</span>
       </button>`
    : "";

  navActions.innerHTML = `
    ${adminBtnHtml}
    <span class="nav-greeting">Olá, ${primeiroNome}</span>
    <button type="button" class="btn-logout" id="logoutBtn">Sair</button>
  `;

  if (usuario.isAdmin) {
    const expBtn = document.getElementById("exportarQuestionarioBtn");
    expBtn.addEventListener("click", () => exportarQuestionarioExcel(expBtn));
  }

  document.getElementById("logoutBtn").addEventListener("click", logout);
}

document.addEventListener("DOMContentLoaded", renderAuthNav);