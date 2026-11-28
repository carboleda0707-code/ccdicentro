import os
import re
from urllib.parse import parse_qsl, urlencode, urlparse, urlunparse
import psycopg2
from passlib.context import CryptContext
from dotenv import load_dotenv

load_dotenv()

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


def _require_env(name: str) -> str:
    val = os.getenv(name, "").strip()
    if not val:
        raise RuntimeError(f"Falta la variable de entorno obligatoria: {name}")
    return val


def _resolve_db_url() -> str:
    raw = (os.getenv("DATABASE_URL") or os.getenv("LOCAL_DATABASE_URL") or "").strip()
    if not raw:
        raise RuntimeError("Falta DATABASE_URL o LOCAL_DATABASE_URL en el entorno")

    if "+asyncpg" in raw:
        raw = raw.replace("+asyncpg", "")
    if "+psycopg2" in raw:
        raw = raw.replace("+psycopg2", "")
    if raw.startswith("postgres://"):
        raw = raw.replace("postgres://", "postgresql://", 1)

    parsed = urlparse(raw)
    query = dict(parse_qsl(parsed.query))
    host = (parsed.hostname or "").lower()
    if host not in ("localhost", "127.0.0.1", "") and "sslmode" not in query:
        query["sslmode"] = "require"

    return urlunparse(parsed._replace(query=urlencode(query)))


def create_superadmin():
    admin_role = _require_env("SUPERADMIN_ROLE").strip()
    min_pw_len = int(_require_env("MIN_PASSWORD_LENGTH"))

    username = input("Usuario administrador: ").strip().lower()
    password = input("Contraseña: ").strip()
    full_name = input("Nombre completo: ").strip()

    if not re.fullmatch(r"[a-z0-9_.-]{3,50}", username):
        print("Usuario inválido (usa 3-50 caracteres: a-z, 0-9, _, ., -).")
        return

    if len(password) < min_pw_len:
        print(f"La contraseña debe tener al menos {min_pw_len} caracteres.")
        return

    hashed_password = pwd_context.hash(password)
    conn_str = _resolve_db_url()

    try:
        conn = psycopg2.connect(conn_str)
        try:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    INSERT INTO users (username, password_hash, full_name, role, is_active)
                    VALUES (%s, %s, %s, %s, TRUE)
                    ON CONFLICT (username) DO UPDATE
                    SET password_hash = EXCLUDED.password_hash,
                        full_name = EXCLUDED.full_name,
                        role = EXCLUDED.role,
                        is_active = TRUE;
                    """,
                    (username, hashed_password, full_name or None, admin_role),
                )
            conn.commit()
            print(f"Usuario '{username}' registrado con rol '{admin_role}'.")
        finally:
            conn.close()
    except Exception as e:
        print(f"Error en base de datos: {e}")


if __name__ == "__main__":
    create_superadmin()