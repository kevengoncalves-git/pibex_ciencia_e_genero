"""Geração da planilha Excel com as respostas do questionário de pesquisa.

Módulo independente de Flask e do banco: recebe objetos com os atributos de
QuestionarioResposta e devolve um arquivo .xlsx em memória. A planilha NÃO
inclui nome, e-mail nem o id da conta (apenas o id da própria resposta),
conforme o princípio de necessidade da LGPD.
"""

from datetime import datetime
from io import BytesIO

from openpyxl import Workbook
from openpyxl.cell.cell import ILLEGAL_CHARACTERS_RE
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

COR_CABECALHO = "7B2CBF"   # roxo principal do site
COR_TITULO_BLOCO = "E9D5FF"  # lilás claro
LIMITE_CELULA = 32000        # o Excel aceita no máximo 32.767 caracteres por célula

# Opções das questões fechadas — iguais às do formulário (cadastro.html)
OPC_Q1 = ["Muito importante", "Importante", "Moderadamente importante",
          "Pouco importante", "Sem importância"]
OPC_Q2 = ["Sempre", "Frequentemente", "Ocasionalmente", "Raramente", "Nunca"]
OPC_Q3 = ["Sim, de forma adequada", "Em partes", "Não, é pouco abordado",
          "Não sei avaliar"]
OPC_Q4 = ["Estereótipos de gênero", "Falta de incentivo e apoio nas escolas",
          "Ausência de modelos e referências femininas",
          "Expectativas sociais e culturais", "Desigualdade de oportunidades"]
OPC_Q7 = ["Avançado", "Intermediário", "Básico", "Necessito de mais conhecimento"]
OPC_Q8 = ["Sim, muito", "Sim, um pouco", "Não, consigo abordar o tema sozinho(a)",
          "Não considero necessário"]

# (atributo do modelo, título da coluna, largura) — na ordem do instrumento
COLUNAS = [
    ("id", "ID da resposta", 10),
    ("criado_em", "Data/hora (UTC)", 18),
    ("importancia_representatividade",
     "Q1 - Importância de abordar a representatividade feminina nas ciências", 30),
    ("frequencia_discussao", "Q2 - Frequência com que o tema é discutido nas aulas", 24),
    ("materiais_didaticos_adequados",
     "Q3 - Representação do tema nos materiais didáticos", 26),
    ("barreiras", "Q4 - Barreiras à participação feminina", 42),
    ("mulheres_cientistas", "Q5 - Exemplos de mulheres cientistas", 46),
    ("mudancas_ambiente_escolar", "Q6 - Mudanças sugeridas no ambiente escolar", 46),
    ("nivel_conhecimento", "Q7 - Nível de conhecimento sobre a história do tema", 26),
    ("necessidade_formacao", "Q8 - Necessidade de formação ou apoio", 30),
    ("como_curso_ajuda", "Q9 - Como o curso pode ajudar", 46),
    ("sugestoes", "Q10 - Sugestões, dúvidas ou comentários", 46),
]

# (atributo, título, opções, permite várias marcações?) — usado no resumo
FECHADAS = [
    ("importancia_representatividade",
     "Q1 - Importância de abordar a representatividade feminina nas ciências", OPC_Q1, False),
    ("frequencia_discussao", "Q2 - Frequência com que o tema é discutido nas aulas", OPC_Q2, False),
    ("materiais_didaticos_adequados",
     "Q3 - Representação do tema nos materiais didáticos", OPC_Q3, False),
    ("barreiras",
     "Q4 - Barreiras à participação feminina (várias marcações possíveis)", OPC_Q4, True),
    ("nivel_conhecimento", "Q7 - Nível de conhecimento sobre a história do tema", OPC_Q7, False),
    ("necessidade_formacao", "Q8 - Necessidade de formação ou apoio", OPC_Q8, False),
]


def _limpar(valor):
    """Remove caracteres de controle (que o Excel não aceita) e limita o tamanho."""
    if isinstance(valor, str):
        return ILLEGAL_CHARACTERS_RE.sub("", valor)[:LIMITE_CELULA]
    return valor


def _celula_texto(ws, linha, coluna, valor):
    """Grava o valor como TEXTO, nunca como fórmula. Sem isso, uma resposta
    iniciada por '=' (ex.: '=HYPERLINK(...)') seria executada pelo Excel de
    quem abrir a planilha ('injeção de fórmula')."""
    celula = ws.cell(row=linha, column=coluna, value=_limpar(valor))
    if isinstance(celula.value, str):
        celula.data_type = "s"
    return celula


def _montar_aba_respostas(wb, respostas):
    ws = wb.active
    ws.title = "Respostas"

    fonte = Font(bold=True, color="FFFFFF")
    fundo = PatternFill("solid", fgColor=COR_CABECALHO)
    for col, (_, titulo, largura) in enumerate(COLUNAS, start=1):
        c = ws.cell(row=1, column=col, value=titulo)
        c.font = fonte
        c.fill = fundo
        c.alignment = Alignment(wrap_text=True, vertical="center", horizontal="center")
        ws.column_dimensions[get_column_letter(col)].width = largura
    ws.row_dimensions[1].height = 52

    for linha, resposta in enumerate(respostas, start=2):
        for col, (atributo, _, _) in enumerate(COLUNAS, start=1):
            valor = getattr(resposta, atributo, None)
            if atributo == "criado_em":
                if valor is not None and getattr(valor, "tzinfo", None):
                    valor = valor.replace(tzinfo=None)
                c = ws.cell(row=linha, column=col, value=valor)
                c.number_format = "dd/mm/yyyy hh:mm"
            else:
                c = _celula_texto(ws, linha, col, valor)
            c.alignment = Alignment(wrap_text=True, vertical="top")

    ws.freeze_panes = "C2"
    ultima_linha = max(len(respostas) + 1, 1)
    ws.auto_filter.ref = f"A1:{get_column_letter(len(COLUNAS))}{ultima_linha}"


def _contar(valores, opcoes, multipla):
    """Conta quantas respostas marcaram cada opção. Devolve
    (contagem por opção, respondentes com resposta fora da lista,
     respondentes que responderam, respondentes que não responderam)."""
    contagem = {opcao: 0 for opcao in opcoes}
    outros = 0
    n_respondeu = 0

    for valor in valores:
        if valor is None or not str(valor).strip():
            continue
        n_respondeu += 1
        if multipla:
            itens = [i.strip() for i in str(valor).split(",") if i.strip()]
            fora_da_lista = False
            for item in itens:
                if item in contagem:
                    contagem[item] += 1
                else:
                    fora_da_lista = True  # texto livre de "Outros"
            if fora_da_lista:
                outros += 1  # conta 1 por respondente, mesmo com várias vírgulas
        else:
            texto = str(valor).strip()
            if texto in contagem:
                contagem[texto] += 1
            else:
                outros += 1

    return contagem, outros, n_respondeu, len(valores) - n_respondeu


def _montar_aba_resumo(wb, respostas):
    ws = wb.create_sheet("Resumo")
    ws.column_dimensions["A"].width = 64
    ws.column_dimensions["B"].width = 12
    ws.column_dimensions["C"].width = 14

    ws["A1"] = "Resumo das respostas - Pesquisa Ciência e Gênero"
    ws["A1"].font = Font(bold=True, size=14)
    ws["A2"] = f"Total de respostas: {len(respostas)}"
    ws["A3"] = f"Gerado em: {datetime.utcnow():%d/%m/%Y %H:%M} (UTC)"
    ws["A4"] = "Percentuais calculados sobre quem respondeu à questão."
    ws["A4"].font = Font(italic=True, color="666666")

    linha = 6
    for atributo, titulo, opcoes, multipla in FECHADAS:
        valores = [getattr(r, atributo, None) for r in respostas]
        contagem, outros, n_respondeu, n_sem = _contar(valores, opcoes, multipla)

        # título do bloco
        for col in (1, 2, 3):
            ws.cell(row=linha, column=col).fill = PatternFill("solid", fgColor=COR_TITULO_BLOCO)
        ws.cell(row=linha, column=1, value=titulo).font = Font(bold=True)
        linha += 1

        # cabeçalho da tabela
        for col, texto in enumerate(("Opção", "Respostas", "%"), start=1):
            ws.cell(row=linha, column=col, value=texto).font = Font(bold=True)
        linha += 1

        def escrever(rotulo, quantidade, com_percentual=True):
            nonlocal linha
            ws.cell(row=linha, column=1, value=rotulo)
            ws.cell(row=linha, column=2, value=quantidade)
            if com_percentual:
                c = ws.cell(row=linha, column=3,
                            value=(quantidade / n_respondeu) if n_respondeu else 0)
                c.number_format = "0.0%"
            linha += 1

        for opcao in opcoes:
            escrever(opcao, contagem[opcao])
        if outros:
            escrever("Outros (texto livre)" if multipla else "Outra resposta", outros)
        escrever("(não respondeu)", n_sem, com_percentual=False)
        linha += 1  # linha em branco entre os blocos


def gerar_planilha_respostas(respostas):
    """Recebe uma lista de respostas e devolve um BytesIO com o .xlsx pronto."""
    respostas = list(respostas)
    wb = Workbook()
    _montar_aba_respostas(wb, respostas)
    _montar_aba_resumo(wb, respostas)

    buffer = BytesIO()
    wb.save(buffer)
    buffer.seek(0)
    return buffer