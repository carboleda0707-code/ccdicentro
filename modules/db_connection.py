# modules/db_connection.py
import os
from urllib.parse import parse_qsl, urlencode, urlparse, urlunparse
import psycopg2
from psycopg2.extras import RealDictCursor
from dotenv import load_dotenv

load_dotenv()


def _normalize_db_url(raw_url: str) -> str:
    url = (raw_url or "").strip()
    if not url:
        raise RuntimeError("Falta DATABASE_URL o LOCAL_DATABASE_URL en el entorno")

    if "+asyncpg" in url:
        url = url.replace("+asyncpg", "")
    if "+psycopg2" in url:
        url = url.replace("+psycopg2", "")
    if url.startswith("postgres://"):
        url = url.replace("postgres://", "postgresql://", 1)

    parsed = urlparse(url)
    query = dict(parse_qsl(parsed.query))
    host = (parsed.hostname or "").lower()
    if host not in ("localhost", "127.0.0.1", "") and "sslmode" not in query:
        query["sslmode"] = "require"

    return urlunparse(parsed._replace(query=urlencode(query)))


def get_db_connection():
    raw_url = os.getenv("DATABASE_URL") or os.getenv("LOCAL_DATABASE_URL") or ""
    conn_str = _normalize_db_url(raw_url)
    try:
        return psycopg2.connect(conn_str, cursor_factory=RealDictCursor)
    except Exception as e:
        print(f"Error al conectar a la base de datos: {e}")
        return None


def init_db():
    conn = get_db_connection()
    if not conn:
        return

    try:
        with conn.cursor() as cur:
            cur.execute(
                """
                CREATE TABLE IF NOT EXISTS categories (
                    id SERIAL PRIMARY KEY,
                    name VARCHAR(100) NOT NULL,
                    slug VARCHAR(100) UNIQUE NOT NULL,
                    icon VARCHAR(50),
                    description TEXT,
                    parent_id INTEGER REFERENCES categories(id) ON DELETE SET NULL,
                    display_order INTEGER DEFAULT 0,
                    is_active BOOLEAN DEFAULT TRUE
                );
                """
            )

            cur.execute(
                """
                CREATE TABLE IF NOT EXISTS stores (
                    id SERIAL PRIMARY KEY,
                    store_id VARCHAR(50) UNIQUE,
                    name VARCHAR(150) NOT NULL,
                    local_number VARCHAR(50) NOT NULL,
                    floor_level VARCHAR(50) NOT NULL,
                    category_id INTEGER REFERENCES categories(id) ON DELETE SET NULL,
                    description TEXT,
                    hours VARCHAR(100),
                    phone VARCHAR(50),
                    whatsapp VARCHAR(50),
                    tags TEXT[],
                    logo_url TEXT,
                    banner_url TEXT,
                    photo_1 TEXT,
                    photo_2 TEXT,
                    photo_3 TEXT,
                    photo_4 TEXT,
                    photo_5 TEXT,
                    video_url TEXT,
                    is_active BOOLEAN DEFAULT TRUE,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                );
                """
            )

            cur.execute(
                """
                CREATE TABLE IF NOT EXISTS promotions (
                    id SERIAL PRIMARY KEY,
                    store_id INTEGER REFERENCES stores(id) ON DELETE CASCADE,
                    title VARCHAR(200) NOT NULL,
                    subtitle VARCHAR(150),
                    description TEXT NOT NULL,
                    discount_tag VARCHAR(50),
                    valid_until DATE,
                    is_active BOOLEAN DEFAULT TRUE,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                );
                """
            )

            cur.execute(
                """
                CREATE TABLE IF NOT EXISTS events (
                    id SERIAL PRIMARY KEY,
                    title VARCHAR(200) NOT NULL,
                    organizer VARCHAR(150) NOT NULL,
                    description TEXT NOT NULL,
                    start_date DATE NOT NULL,
                    end_date DATE NOT NULL,
                    start_time VARCHAR(50) NOT NULL,
                    location VARCHAR(150),
                    image_url TEXT,
                    event_type VARCHAR(50),
                    is_active BOOLEAN DEFAULT TRUE,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                );
                """
            )

            cur.execute(
                """
                CREATE TABLE IF NOT EXISTS site_config (
                    key VARCHAR(100) PRIMARY KEY,
                    value TEXT NOT NULL
                );
                """
            )

            cur.execute(
                """
                CREATE TABLE IF NOT EXISTS users (
                    id SERIAL PRIMARY KEY,
                    username VARCHAR(100) UNIQUE NOT NULL,
                    password_hash VARCHAR(255) NOT NULL,
                    full_name VARCHAR(150),
                    role VARCHAR(50) NOT NULL,
                    is_active BOOLEAN DEFAULT TRUE,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                );
                """
            )

        conn.commit()
        print("Base de datos inicializada correctamente.")
    finally:
        conn.close()