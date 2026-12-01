import json
import os
from pathlib import Path
from typing import Any, Dict, List
from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse, JSONResponse, Response
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from dotenv import load_dotenv
from modules.db_connection import init_db, get_db_connection
from modules.hero_config import get_hero_layout_config
from admin_panel import router as admin_router
from modules.gestor_categoria import router as cat_router
from modules.gestor_tienda import router as store_router
from footer_dicentro import render_footer_dicentro, footer_html_response

load_dotenv()


def _require_env(name: str) -> str:
    value = os.getenv(name, "").strip()
    if not value:
        raise RuntimeError(f"Falta la variable de entorno obligatoria: {name}")
    return value


def _max_body_bytes() -> int:
    raw = _require_env("MAX_REQUEST_BODY_MB")
    try:
        mb = float(raw)
    except ValueError as exc:
        raise RuntimeError("MAX_REQUEST_BODY_MB debe ser numérico") from exc
    if mb <= 0:
        raise RuntimeError("MAX_REQUEST_BODY_MB debe ser mayor que 0")
    return int(mb * 1024 * 1024)


app_title = _require_env("APP_TITLE")
static_dir = _require_env("STATIC_DIR")
templates_dir = _require_env("TEMPLATES_DIR")
max_body = _max_body_bytes()

app = FastAPI(title=app_title)


@app.middleware("http")
async def security_and_size_middleware(request: Request, call_next):
    content_length = request.headers.get("content-length")
    if content_length:
        try:
            if int(content_length) > max_body:
                return JSONResponse(status_code=413, content={"detail": "Cuerpo de petición demasiado grande"})
        except ValueError:
            return JSONResponse(status_code=400, content={"detail": "Cabecera Content-Length inválida"})

    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "SAMEORIGIN"
    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    return response


app.include_router(cat_router)
app.include_router(store_router)
app.include_router(admin_router)

init_db()

app.mount("/static", StaticFiles(directory=static_dir), name="static")
templates = Jinja2Templates(directory=templates_dir)


@app.get("/favicon.ico", include_in_schema=False)
async def favicon():
    ico_path = Path(static_dir) / "favicon.ico"
    if ico_path.is_file():
        return Response(content=ico_path.read_bytes(), media_type="image/x-icon")
    return Response(status_code=204)


@app.get("/", response_class=HTMLResponse)
async def leer_raiz(request: Request):
    try:
        hero_cfg = get_hero_layout_config()
    except Exception as exc:
        print(f"Advertencia cargando hero_layout en /: {exc}")
        hero_cfg = {}

    try:
        footer_html = render_footer_dicentro()
    except Exception as exc:
        print(f"Advertencia cargando footer en /: {exc}")
        footer_html = ""

    return templates.TemplateResponse(
        request,
        "index.html",
        {
            "title": app_title,
            "hero_config": hero_cfg,
            "footer_html": footer_html,
        },
    )


@app.get("/api/web/footer/html", response_class=HTMLResponse)
async def api_footer_html():
    return await footer_html_response()


@app.get("/api/web/footer")
async def api_footer_data():
    conn = get_db_connection()
    if not conn:
        return await footer_html_response()
    try:
        with conn.cursor() as cur:
            cur.execute("SELECT key, value FROM site_config;")
            rows = cur.fetchall()
            cfg = {r["key"]: r["value"] for r in rows} if rows else {}
        if not cfg:
            return await footer_html_response()
        return cfg
    except Exception:
        return await footer_html_response()
    finally:
        conn.close()


@app.get("/api/web/auditorio")
async def api_obtener_auditorio():
    conn = get_db_connection()
    if not conn:
        return {}
    try:
        with conn.cursor() as cur:
            cur.execute("SELECT key, value FROM site_config WHERE key LIKE 'auditorio_%';")
            rows = cur.fetchall() or []
            if not rows:
                return {}
            data: Dict[str, Any] = {}
            for r in rows:
                k = str(r["key"]).removeprefix("auditorio_").strip()
                raw_val = "" if r["value"] is None else str(r["value"]).strip()
                if raw_val.startswith(("{", "[")):
                    try:
                        data[k] = json.loads(raw_val)
                        continue
                    except Exception:
                        pass
                data[k] = raw_val
            return data
    except Exception:
        return {}
    finally:
        conn.close()


@app.get("/api/web/auditorio/reservas")
async def api_obtener_reservas_auditorio():
    conn = get_db_connection()
    if not conn:
        return []
    try:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT id, title, organizer AS promoter, description, start_date, end_date,
                       start_time AS schedule, location AS space, image_url AS poster_url
                FROM events
                WHERE is_active = TRUE
                  AND (LOWER(COALESCE(location, '')) LIKE '%auditorio%' OR location IS NULL OR location = '')
                ORDER BY start_date ASC;
                """
            )
            rows = cur.fetchall() or []
            return [dict(r) for r in rows]
    except Exception:
        return []
    finally:
        conn.close()


@app.get("/api/web/hero-layout")
async def api_hero_layout():
    return get_hero_layout_config()


@app.get("/api/web/tiendas")
async def api_obtener_tiendas():
    conn = get_db_connection()
    if not conn:
        return []
    try:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT s.id, s.store_id, s.local_number, s.floor_level, s.name, s.description,
                       s.hours, s.phone, s.whatsapp, s.tags, s.logo_url,
                       s.photo_1, s.photo_2, s.photo_3, s.photo_4, s.photo_5, s.video_url,
                       c.slug AS category, c.name AS category_name
                FROM stores s
                LEFT JOIN categories c ON s.category_id = c.id
                WHERE s.is_active = TRUE
                ORDER BY s.local_number ASC;
                """
            )
            return cur.fetchall()
    except Exception:
        return []
    finally:
        conn.close()


@app.get("/api/web/categorias")
async def api_obtener_categorias():
    conn = get_db_connection()
    if not conn:
        return []
    try:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT id, name, slug, icon, description
                FROM categories
                WHERE is_active = TRUE
                ORDER BY display_order ASC;
                """
            )
            return cur.fetchall()
    except Exception:
        return []
    finally:
        conn.close()


@app.get("/api/web/config")
async def api_obtener_config():
    conn = get_db_connection()
    if not conn:
        return {}
    try:
        with conn.cursor() as cur:
            cur.execute("SELECT key, value FROM site_config;")
            rows = cur.fetchall()
            return {r["key"]: r["value"] for r in rows}
    except Exception:
        return {}
    finally:
        conn.close()


@app.get("/api/web/promociones")
async def api_obtener_promociones():
    conn = get_db_connection()
    if not conn:
        return []
    try:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT p.id, p.title, p.discount_tag, p.description, p.valid_until,
                       s.name AS store_name, s.local_number
                FROM promotions p
                LEFT JOIN stores s ON p.store_id = s.id
                WHERE p.is_active = TRUE
                ORDER BY p.id DESC;
                """
            )
            return cur.fetchall()
    except Exception:
        return []
    finally:
        conn.close()


@app.get("/api/web/eventos")
async def api_obtener_eventos():
    conn = get_db_connection()
    if not conn:
        return []
    try:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT id, title, organizer, description, start_date, end_date, start_time, location, image_url
                FROM events
                WHERE is_active = TRUE
                ORDER BY start_date ASC;
                """
            )
            return cur.fetchall()
    except Exception:
        return []
    finally:
        conn.close()