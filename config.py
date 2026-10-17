import os
from dotenv import load_dotenv

load_dotenv()

def _normalizar_database_url(url):
    """Normaliza a URL do Postgres para usar sempre o driver psycopg2 (o que
    está no requirements.txt), independente do prefixo que o provedor
    fornecer: 'postgres://' (antigo, não aceito pelo SQLAlchemy 1.4+),
    'postgresql://' ou 'postgresql+psycopg://' (driver psycopg v3, que
    não está instalado)."""
    if not url:
        return url
    for prefixo in ("postgres://", "postgresql+psycopg://", "postgresql://"):
        if url.startswith(prefixo):
            return "postgresql+psycopg2://" + url[len(prefixo):]
    return url


class Config:
    SECRET_KEY = os.getenv("SECRET_KEY", "troque-esta-chave-em-producao")
    SQLALCHEMY_DATABASE_URI = _normalizar_database_url(
        os.getenv("DATABASE_URL", "sqlite:///database.db")
    )
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    JWT_EXP_HOURS = int(os.getenv("JWT_EXP_HOURS", 24))

    # E-mails autorizados a administrar os materiais (separados por vírgula no .env)
    ADMIN_EMAILS = [
        e.strip().lower()
        for e in os.getenv("ADMIN_EMAILS", "").split(",")
        if e.strip()
    ]

    # Limite de tamanho para uploads (imagens/PDFs), padrão 15 MB
    MAX_CONTENT_LENGTH = int(os.getenv("MAX_UPLOAD_MB", 15)) * 1024 * 1024

    # Cloudinary (armazenamento externo dos uploads). Opcional: se essas
    # três variáveis não estiverem definidas, o sistema salva os arquivos
    # localmente em static/uploads/ (bom para desenvolvimento; em produção
    # com disco temporário, os arquivos locais são perdidos a cada deploy).
    CLOUDINARY_CLOUD_NAME = os.getenv("CLOUDINARY_CLOUD_NAME")
    CLOUDINARY_API_KEY = os.getenv("CLOUDINARY_API_KEY")
    CLOUDINARY_API_SECRET = os.getenv("CLOUDINARY_API_SECRET")