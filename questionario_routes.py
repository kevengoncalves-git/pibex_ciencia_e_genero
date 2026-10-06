from flask import Blueprint, request

from extensions import db
from models import QuestionarioResposta
from utils import response
from auth_utils import login_required, get_token_payload

questionario_bp = Blueprint("questionario", __name__, url_prefix="/api")

CAMPOS_OBRIGATORIOS = [
    "mulheresCientistas",
    "mudancasAmbienteEscolar",
    "comoCursoAjuda",
    "sugestoes",
]


@questionario_bp.route("/questionario", methods=["POST"])
@login_required
def responder_questionario():
    payload = request.get_json(silent=True) or {}

    faltando = [
        campo for campo in CAMPOS_OBRIGATORIOS if not str(payload.get(campo) or "").strip()
    ]
    if faltando:
        return response(
            "error",
            f"Campos obrigatórios não preenchidos: {', '.join(faltando)}.",
            http_code=400,
        )

    token_payload = get_token_payload()
    usuario_id = token_payload.get("sub")

    if QuestionarioResposta.query.filter_by(usuario_id=usuario_id).first():
        return response("error", "Este usuário já respondeu o questionário.", http_code=409)

    extras = payload.get("respostasAdicionais") or {}

    barreiras = extras.get("barreiras") or []
    if isinstance(barreiras, str):
        barreiras = [b.strip() for b in barreiras.split(",") if b.strip()]

    nova_resposta = QuestionarioResposta(
        usuario_id=usuario_id,
        mulheres_cientistas=payload["mulheresCientistas"].strip(),
        mudancas_ambiente_escolar=payload["mudancasAmbienteEscolar"].strip(),
        como_curso_ajuda=payload["comoCursoAjuda"].strip(),
        sugestoes=payload["sugestoes"].strip(),
        importancia_representatividade=(extras.get("importancia") or "").strip() or None,
        frequencia_discussao=(extras.get("frequencia") or "").strip() or None,
        materiais_didaticos_adequados=(extras.get("materiaisDidaticos") or "").strip() or None,
        barreiras=", ".join(barreiras) if barreiras else None,
        nivel_conhecimento=(extras.get("nivelConhecimento") or "").strip() or None,
        necessidade_formacao=(extras.get("necessidadeFormacao") or "").strip() or None,
    )

    db.session.add(nova_resposta)
    db.session.commit()

    return response(
        "success",
        "Respostas registradas com sucesso.",
        data=nova_resposta.to_dict(),
        http_code=201,
    )