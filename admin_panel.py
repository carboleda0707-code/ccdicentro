import os
import re
from fastapi import APIRouter, Form, HTTPException, Request
from fastapi.responses import HTMLResponse, RedirectResponse
from itsdangerous import BadSignature, SignatureExpired, URLSafeTimedSerializer
from passlib.context import CryptContext
from dotenv import load_dotenv
from modules.db_connection import get_db_connection
from modules.gestor_tienda import render_tiendas_tab
from modules.gestor_categoria import render_categorias_tab
from modules.r2_manager import upload_to_r2, delete_from_r2

load_dotenv()

router = APIRouter(prefix="/admin", tags=["Admin Panel"])
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
SPECIAL_CHARS_PATTERN = r"[!@#$%^&*()\-_=+\[\]{};:,.<>?/~`|\\]"


def _require_env(name: str) -> str:
    val = os.getenv(name, "").strip()
    if not val:
        raise RuntimeError(f"Falta la variable de entorno obligatoria: {name}")
    return val


def _get_serializer() -> URLSafeTimedSerializer:
    secret = _require_env("ADMIN_SESSION_SECRET")
    salt = _require_env("ADMIN_SESSION_SALT")
    return URLSafeTimedSerializer(secret_key=secret, salt=salt)


def _get_session_max_age() -> int:
    raw_hours = _require_env("ADMIN_SESSION_HOURS")
    try:
        hours = float(raw_hours)
    except ValueError as exc:
        raise RuntimeError("ADMIN_SESSION_HOURS debe ser numérico") from exc
    if hours <= 0:
        raise RuntimeError("ADMIN_SESSION_HOURS debe ser mayor que 0")
    return int(hours * 3600)


def _cookie_name() -> str:
    return _require_env("ADMIN_COOKIE_NAME")


def _is_https_cookie() -> bool:
    return _require_env("ADMIN_COOKIE_SECURE").lower() in ("true", "1", "yes")


def _superadmin_role() -> str:
    return _require_env("SUPERADMIN_ROLE")


def _min_password_length() -> int:
    raw_len = _require_env("MIN_PASSWORD_LENGTH")
    try:
        val = int(raw_len)
    except ValueError as exc:
        raise RuntimeError("MIN_PASSWORD_LENGTH debe ser entero") from exc
    if val < 1:
        raise RuntimeError("MIN_PASSWORD_LENGTH debe ser mayor o igual a 1")
    return val


def _require_special_char() -> bool:
    return _require_env("REQUIRE_SPECIAL_CHAR").lower() in ("true", "1", "yes")


def _has_special_char(password: str) -> bool:
    return bool(re.search(SPECIAL_CHARS_PATTERN, password or ""))


def _sign_session(username: str) -> str:
    return _get_serializer().dumps({"u": username})


def _verify_session(request: Request) -> str | None:
    token = request.cookies.get(_cookie_name())
    if not token:
        return None
    try:
        payload = _get_serializer().loads(token, max_age=_get_session_max_age())
        user = payload.get("u")
        return user if isinstance(user, str) and user.strip() else None
    except (BadSignature, SignatureExpired):
        return None


def _users_count() -> int:
    conn = get_db_connection()
    if not conn:
        raise RuntimeError("No hay conexión disponible a PostgreSQL")
    try:
        with conn.cursor() as cur:
            cur.execute("SELECT COUNT(*) AS total FROM users;")
            row = cur.fetchone()
            if not row:
                return 0
            if isinstance(row, dict):
                return int(row.get("total", 0))
            return int(row[0])
    finally:
        conn.close()


def _read_config_or_env(key: str, config_map: dict[str, str]) -> str:
    if key in config_map and str(config_map[key]).strip():
        return str(config_map[key]).strip()
    return os.getenv(key, "").strip()


def _split_media_slots(raw_value: str, slot_count: int = 3) -> list[str]:
    items = [part.strip() for part in (raw_value or "").split(",") if part.strip()]
    slots = items[:slot_count]
    while len(slots) < slot_count:
        slots.append("")
    return slots


def _join_media_slots(*slots: str) -> str:
    return ", ".join([s.strip() for s in slots if s and s.strip()])


def _split_durations(raw_value: str, default_sec: str = "6", slot_count: int = 3) -> list[str]:
    items = [part.strip() for part in (raw_value or "").split(",") if part.strip()]
    slots = items[:slot_count]
    while len(slots) < slot_count:
        slots.append(default_sec)
    return slots


def _join_durations(*durations: str, default_sec: str = "6") -> str:
    cleaned = []
    for d in durations:
        val = (d or "").strip()
        cleaned.append(val if val.isdigit() and int(val) > 0 else default_sec)
    return ", ".join(cleaned)


def _render_media_slot_inputs(
    prefix: str,
    label_base: str,
    current_value: str,
    duration_value: str,
    required_first: bool = False,
) -> str:
    req_attr = "required" if required_first else ""
    preview_html = (
        f'<p class="text-[11px] text-slate-500 truncate mt-1">Actual en R2: <span class="font-semibold text-slate-700">{current_value}</span></p>'
        if current_value
        else ""
    )
    return f"""
    <div class="p-3 bg-slate-50 rounded-xl border border-slate-200 space-y-1.5">
        <label class="block text-[11px] font-bold text-slate-800">{label_base}</label>
        <div class="flex items-center gap-2">
            <input type="file" name="{prefix}_file" accept="image/*,video/mp4,video/webm,video/ogg" {req_attr}
                class="flex-1 min-w-0 bg-white border border-slate-200 rounded-lg px-2.5 py-1.5 text-[11px] text-slate-700 file:mr-2 file:py-1 file:px-2.5 file:rounded-md file:border-0 file:text-[11px] file:font-bold file:bg-amber-50 file:text-amber-700 hover:file:bg-amber-100">
            <input type="hidden" name="{prefix}_current" value="{current_value}">
            <div class="flex items-center gap-1 shrink-0">
                <input type="number" name="{prefix}_duration" min="1" max="300" value="{duration_value}" required title="Duración en segundos"
                    class="w-16 bg-white border border-slate-200 rounded-lg px-2 py-1.5 text-xs text-center font-semibold">
                <span class="text-[11px] font-bold text-slate-500">seg</span>
            </div>
        </div>
        {preview_html}
    </div>
    """


def _render_setup_view(
    error: str | None = None,
    min_pw_len: int = 8,
    require_special: bool = True,
) -> HTMLResponse:
    special_hint = ", carácter especial" if require_special else ""
    special_pattern = (
        r'pattern="(?=.*[!@#$%^&*()\-_=+\[\]{};:,.<>?/~`|\\]).+"'
        if require_special
        else ""
    )
    return HTMLResponse(
        content=f"""
        <!DOCTYPE html>
        <html lang="es">
        <head>
            <meta charset="UTF-8">
            <title>Inicializar Superadmin</title>
            <script src="https://cdn.tailwindcss.com"></script>
        </head>
        <body class="bg-slate-900 flex items-center justify-center min-h-screen p-4">
            <div class="bg-white rounded-3xl max-w-md w-full p-8 shadow-2xl space-y-6">
                <div class="text-center">
                    <div class="w-12 h-12 bg-amber-600 text-white font-black text-xl rounded-2xl mx-auto flex items-center justify-center shadow-md">S</div>
                    <h1 class="text-xl font-black text-slate-900 pt-3">Configuración Inicial</h1>
                    <p class="text-xs text-slate-500">No existen usuarios registrados. Crea el primer Superadmin.</p>
                </div>
                {f'<div class="p-3 bg-rose-50 text-rose-700 text-xs rounded-xl font-semibold">{error}</div>' if error else ''}
                <form action="/admin/setup-superadmin" method="POST" class="space-y-4">
                    <div>
                        <label class="block text-xs font-bold text-slate-700 mb-1">Usuario</label>
                        <input type="text" name="username" required pattern="[a-zA-Z0-9_.-]{{3,50}}" class="w-full bg-slate-50 border border-slate-200 rounded-xl px-4 py-3 text-xs outline-none focus:ring-2 focus:ring-amber-500">
                    </div>
                    <div>
                        <label class="block text-xs font-bold text-slate-700 mb-1">Nombre completo</label>
                        <input type="text" name="full_name" required class="w-full bg-slate-50 border border-slate-200 rounded-xl px-4 py-3 text-xs outline-none focus:ring-2 focus:ring-amber-500">
                    </div>
                    <div>
                        <label class="block text-xs font-bold text-slate-700 mb-1">Contraseña (mín. {min_pw_len} caracteres{special_hint})</label>
                        <input type="password" name="password" required minlength="{min_pw_len}" {special_pattern} class="w-full bg-slate-50 border border-slate-200 rounded-xl px-4 py-3 text-xs outline-none focus:ring-2 focus:ring-amber-500">
                    </div>
                    <div>
                        <label class="block text-xs font-bold text-slate-700 mb-1">Confirmar contraseña</label>
                        <input type="password" name="password_confirm" required minlength="{min_pw_len}" {special_pattern} class="w-full bg-slate-50 border border-slate-200 rounded-xl px-4 py-3 text-xs outline-none focus:ring-2 focus:ring-amber-500">
                    </div>
                    <button type="submit" class="w-full bg-amber-600 hover:bg-amber-700 text-white font-bold text-xs py-3 rounded-xl transition shadow-md">Crear Superadmin e Ingresar</button>
                </form>
            </div>
        </body>
        </html>
        """
    )


@router.post("/setup-superadmin")
async def setup_superadmin(
    username: str = Form(...),
    full_name: str = Form(...),
    password: str = Form(...),
    password_confirm: str = Form(...),
):
    min_pw_len = _min_password_length()
    require_special = _require_special_char()
    role = _superadmin_role()
    clean_user = (username or "").strip().lower()
    clean_name = (full_name or "").strip()

    if not re.fullmatch(r"[a-z0-9_.-]{3,50}", clean_user):
        return _render_setup_view(
            "Usuario inválido (usa 3-50 caracteres: a-z, 0-9, _, ., -).",
            min_pw_len,
            require_special,
        )

    if not clean_name:
        return _render_setup_view("El nombre completo es obligatorio.", min_pw_len, require_special)

    if len(password) < min_pw_len:
        return _render_setup_view(
            f"La contraseña debe tener al menos {min_pw_len} caracteres.",
            min_pw_len,
            require_special,
        )

    if require_special and not _has_special_char(password):
        return _render_setup_view(
            "La contraseña debe incluir al menos un carácter especial (ej. !@#$%&*).",
            min_pw_len,
            require_special,
        )

    if password != password_confirm:
        return _render_setup_view("Las contraseñas no coinciden.", min_pw_len, require_special)

    conn = get_db_connection()
    if not conn:
        return _render_setup_view("Error de conexión con la base de datos.", min_pw_len, require_special)

    try:
        with conn.cursor() as cur:
            cur.execute("LOCK TABLE users IN EXCLUSIVE MODE;")
            cur.execute("SELECT COUNT(*) AS total FROM users;")
            row = cur.fetchone()
            total_users = int(row["total"] if isinstance(row, dict) else row[0])
            if total_users > 0:
                conn.rollback()
                return RedirectResponse(url="/admin?error=Inicializacion+ya+completada", status_code=303)

            hashed_password = pwd_context.hash(password)
            cur.execute(
                """
                INSERT INTO users (username, password_hash, full_name, role, is_active)
                VALUES (%s, %s, %s, %s, TRUE);
                """,
                (clean_user, hashed_password, clean_name, role),
            )
        conn.commit()
    except Exception as e:
        conn.rollback()
        print(f"Error al crear superadmin inicial: {e}")
        return _render_setup_view("No se pudo registrar el usuario inicial.", min_pw_len, require_special)
    finally:
        conn.close()

    token = _sign_session(clean_name)
    response = RedirectResponse(url="/admin?tab=resumen&success=Superadmin+creado", status_code=303)
    response.set_cookie(
        key=_cookie_name(),
        value=token,
        max_age=_get_session_max_age(),
        httponly=True,
        samesite="lax",
        secure=_is_https_cookie(),
    )
    return response


@router.get("", response_class=HTMLResponse)
async def panel_admin(request: Request, tab: str = "resumen", error: str = None, success: str = None):
    if _users_count() == 0:
        return _render_setup_view(
            error=error,
            min_pw_len=_min_password_length(),
            require_special=_require_special_char(),
        )

    session_user = _verify_session(request)

    if not session_user:
        return HTMLResponse(
            content=f"""
        <!DOCTYPE html>
        <html lang="es">
        <head>
            <meta charset="UTF-8">
            <title>Login Admin</title>
            <script src="https://cdn.tailwindcss.com"></script>
        </head>
        <body class="bg-slate-900 flex items-center justify-center min-h-screen p-4">
            <div class="bg-white rounded-3xl max-w-md w-full p-8 shadow-2xl space-y-6">
                <div class="text-center">
                    <div class="w-12 h-12 bg-amber-600 text-white font-black text-xl rounded-2xl mx-auto flex items-center justify-center shadow-md">A</div>
                    <h1 class="text-xl font-black text-slate-900 pt-3">Acceso Administrativo</h1>
                </div>
                {f'<div class="p-3 bg-rose-50 text-rose-700 text-xs rounded-xl font-semibold">{error}</div>' if error else ''}
                <form action="/admin/login" method="POST" class="space-y-4">
                    <div>
                        <label class="block text-xs font-bold text-slate-700 mb-1">Usuario</label>
                        <input type="text" name="username" required class="w-full bg-slate-50 border border-slate-200 rounded-xl px-4 py-3 text-xs outline-none focus:ring-2 focus:ring-amber-500">
                    </div>
                    <div>
                        <label class="block text-xs font-bold text-slate-700 mb-1">Contraseña</label>
                        <input type="password" name="password" required class="w-full bg-slate-50 border border-slate-200 rounded-xl px-4 py-3 text-xs outline-none focus:ring-2 focus:ring-amber-500">
                    </div>
                    <button type="submit" class="w-full bg-amber-600 hover:bg-amber-700 text-white font-bold text-xs py-3 rounded-xl transition shadow-md">Ingresar al Panel</button>
                </form>
            </div>
        </body>
        </html>
        """
        )

    conn = get_db_connection()
    stores, categories, config, promos, events = [], [], {}, [], []
    if conn:
        try:
            with conn.cursor() as cur:
                cur.execute("SELECT s.*, c.name AS cat_name FROM stores s LEFT JOIN categories c ON s.category_id = c.id ORDER BY s.id DESC;")
                stores = cur.fetchall()
                cur.execute("SELECT * FROM categories ORDER BY display_order ASC;")
                categories = cur.fetchall()
                cur.execute("SELECT key, value FROM site_config;")
                config = {r["key"]: r["value"] for r in cur.fetchall()}
                cur.execute(
                    """
                    SELECT p.*, s.name AS store_name, s.local_number
                    FROM promotions p
                    LEFT JOIN stores s ON p.store_id = s.id
                    ORDER BY p.id DESC;
                    """
                )
                promos = cur.fetchall()
                cur.execute("SELECT * FROM events ORDER BY start_date ASC;")
                events = cur.fetchall()
        finally:
            conn.close()

    cfg_val = lambda k: _read_config_or_env(k, config)

    hero_m1, hero_m2, hero_m3 = _split_media_slots(cfg_val("HERO_SLIDER_PHOTOS"), 3)
    hero_d1, hero_d2, hero_d3 = _split_durations(cfg_val("HERO_SLIDER_DURATIONS"), "6", 3)

    b1_m1, b1_m2, b1_m3 = _split_media_slots(cfg_val("SIDE_BANNER_1_PHOTOS"), 3)
    b2_m1, b2_m2, b2_m3 = _split_media_slots(cfg_val("SIDE_BANNER_2_PHOTOS"), 3)
    b3_m1, b3_m2, b3_m3 = _split_media_slots(cfg_val("SIDE_BANNER_3_PHOTOS"), 3)
    b4_m1, b4_m2, b4_m3 = _split_media_slots(cfg_val("SIDE_BANNER_4_PHOTOS"), 3)

    b1_d1, b1_d2, b1_d3 = _split_durations(cfg_val("SIDE_BANNER_1_DURATIONS"), "6", 3)
    b2_d1, b2_d2, b2_d3 = _split_durations(cfg_val("SIDE_BANNER_2_DURATIONS"), "6", 3)
    b3_d1, b3_d2, b3_d3 = _split_durations(cfg_val("SIDE_BANNER_3_DURATIONS"), "6", 3)
    b4_d1, b4_d2, b4_d3 = _split_durations(cfg_val("SIDE_BANNER_4_DURATIONS"), "6", 3)

    inicio_html = f"""
    <div class="bg-white p-6 rounded-2xl shadow-sm border border-slate-200 max-w-4xl">
        <h2 class="text-lg font-bold mb-1 text-slate-900">Mantenimiento de Inicio (Banner Principal)</h2>
        <p class="text-xs text-slate-500 mb-6">Administra el banner principal y sube hasta 3 imágenes o videos a Cloudflare R2 con su duración en segundos.</p>

        <form action="/admin/update-inicio" method="POST" enctype="multipart/form-data" class="space-y-4">
            <div class="grid grid-cols-1 md:grid-cols-2 gap-3">
                <div>
                    <label class="block text-xs font-bold text-slate-700 mb-1">Etiqueta Superior (Badge)</label>
                    <input type="text" name="hero_badge_text" value="{cfg_val('HERO_BADGE_TEXT')}" required
                        class="w-full bg-slate-50 border border-slate-200 rounded-xl px-4 py-2.5 text-xs outline-none focus:ring-2 focus:ring-amber-500">
                </div>
                <div>
                    <label class="block text-xs font-bold text-slate-700 mb-1">Título Principal</label>
                    <input type="text" name="hero_title" value="{cfg_val('HERO_TITLE')}" required
                        class="w-full bg-slate-50 border border-slate-200 rounded-xl px-4 py-2.5 text-xs outline-none focus:ring-2 focus:ring-amber-500">
                </div>
            </div>

            <div>
                <label class="block text-xs font-bold text-slate-700 mb-1">Subtítulo Descriptivo</label>
                <textarea name="hero_subtitle" rows="2" required
                    class="w-full bg-slate-50 border border-slate-200 rounded-xl px-4 py-2.5 text-xs outline-none focus:ring-2 focus:ring-amber-500">{cfg_val('HERO_SUBTITLE')}</textarea>
            </div>

            <div class="grid grid-cols-1 md:grid-cols-2 gap-3">
                <div>
                    <label class="block text-xs font-bold text-slate-700 mb-1">Botón Principal - Texto</label>
                    <input type="text" name="hero_cta_primary_text" value="{cfg_val('HERO_CTA_PRIMARY_TEXT')}" required
                        class="w-full bg-slate-50 border border-slate-200 rounded-xl px-4 py-2.5 text-xs outline-none focus:ring-2 focus:ring-amber-500">
                </div>
                <div>
                    <label class="block text-xs font-bold text-slate-700 mb-1">Botón Principal - Enlace</label>
                    <input type="text" name="hero_cta_primary_url" value="{cfg_val('HERO_CTA_PRIMARY_URL')}" required
                        class="w-full bg-slate-50 border border-slate-200 rounded-xl px-4 py-2.5 text-xs outline-none focus:ring-2 focus:ring-amber-500">
                </div>
                <div>
                    <label class="block text-xs font-bold text-slate-700 mb-1">Botón Secundario - Texto</label>
                    <input type="text" name="hero_cta_secondary_text" value="{cfg_val('HERO_CTA_SECONDARY_TEXT')}" required
                        class="w-full bg-slate-50 border border-slate-200 rounded-xl px-4 py-2.5 text-xs outline-none focus:ring-2 focus:ring-amber-500">
                </div>
                <div>
                    <label class="block text-xs font-bold text-slate-700 mb-1">Botón Secundario - Enlace</label>
                    <input type="text" name="hero_cta_secondary_url" value="{cfg_val('HERO_CTA_SECONDARY_URL')}" required
                        class="w-full bg-slate-50 border border-slate-200 rounded-xl px-4 py-2.5 text-xs outline-none focus:ring-2 focus:ring-amber-500">
                </div>
            </div>

            <div class="space-y-3 pt-2">
                {_render_media_slot_inputs("hero_media_1", "Media 1 (imagen o video)", hero_m1, hero_d1, required_first=not bool(hero_m1))}
                {_render_media_slot_inputs("hero_media_2", "Media 2 (imagen o video)", hero_m2, hero_d2, required_first=False)}
                {_render_media_slot_inputs("hero_media_3", "Media 3 (imagen o video)", hero_m3, hero_d3, required_first=False)}
            </div>

            <button type="submit" class="bg-amber-600 hover:bg-amber-700 text-white font-bold text-xs px-6 py-3 rounded-xl transition shadow-md flex items-center gap-2">
                <i class="fa-solid fa-floppy-disk"></i> Guardar Cambios de Inicio
            </button>
        </form>
    </div>
    """

    banners_secciones_html = f"""
    <div class="bg-white p-6 rounded-2xl shadow-sm border border-slate-200 max-w-5xl space-y-6">
        <div>
            <h2 class="text-lg font-bold text-slate-900">Banners Secundarios (2x2) y Secciones</h2>
            <p class="text-xs text-slate-500">Configura layout, los 4 banners secundarios (hasta 3 archivos en R2 por banner con duración) y las secciones.</p>
        </div>

        <form action="/admin/save-banners-secciones" method="POST" enctype="multipart/form-data" class="space-y-6">
            <div class="border-t border-slate-100 pt-4">
                <h3 class="text-sm font-extrabold text-slate-900 mb-3">1. Layout y Tiempos de Transición</h3>
                <div class="grid grid-cols-2 md:grid-cols-4 gap-3">
                    <div>
                        <label class="block text-[11px] font-bold text-slate-700 mb-1">HERO_GRID_COLS</label>
                        <input type="number" name="hero_grid_cols" value="{cfg_val('HERO_GRID_COLS')}" required class="w-full bg-slate-50 border border-slate-200 rounded-xl px-3 py-2 text-xs">
                    </div>
                    <div>
                        <label class="block text-[11px] font-bold text-slate-700 mb-1">HERO_MAIN_COL_SPAN</label>
                        <input type="number" name="hero_main_col_span" value="{cfg_val('HERO_MAIN_COL_SPAN')}" required class="w-full bg-slate-50 border border-slate-200 rounded-xl px-3 py-2 text-xs">
                    </div>
                    <div>
                        <label class="block text-[11px] font-bold text-slate-700 mb-1">HERO_SIDE_COL_SPAN</label>
                        <input type="number" name="hero_side_col_span" value="{cfg_val('HERO_SIDE_COL_SPAN')}" required class="w-full bg-slate-50 border border-slate-200 rounded-xl px-3 py-2 text-xs">
                    </div>
                    <div>
                        <label class="block text-[11px] font-bold text-slate-700 mb-1">SLIDER_PHOTOS_PER_BANNER (máx 3)</label>
                        <input type="number" name="slider_photos_per_banner" min="1" max="3" value="{cfg_val('SLIDER_PHOTOS_PER_BANNER')}" required class="w-full bg-slate-50 border border-slate-200 rounded-xl px-3 py-2 text-xs">
                    </div>
                    <div>
                        <label class="block text-[11px] font-bold text-slate-700 mb-1">SIDE_BANNERS_GRID_COLS</label>
                        <input type="number" name="side_banners_grid_cols" value="{cfg_val('SIDE_BANNERS_GRID_COLS')}" required class="w-full bg-slate-50 border border-slate-200 rounded-xl px-3 py-2 text-xs">
                    </div>
                    <div>
                        <label class="block text-[11px] font-bold text-slate-700 mb-1">SIDE_BANNERS_GRID_ROWS</label>
                        <input type="number" name="side_banners_grid_rows" value="{cfg_val('SIDE_BANNERS_GRID_ROWS')}" required class="w-full bg-slate-50 border border-slate-200 rounded-xl px-3 py-2 text-xs">
                    </div>
                    <div>
                        <label class="block text-[11px] font-bold text-slate-700 mb-1">SLIDER_TRANSITION_MS</label>
                        <input type="number" name="slider_transition_ms" value="{cfg_val('SLIDER_TRANSITION_MS')}" required class="w-full bg-slate-50 border border-slate-200 rounded-xl px-3 py-2 text-xs">
                    </div>
                    <div>
                        <label class="block text-[11px] font-bold text-slate-700 mb-1">SLIDER_FADE_MS</label>
                        <input type="number" name="slider_fade_ms" value="{cfg_val('SLIDER_FADE_MS')}" required class="w-full bg-slate-50 border border-slate-200 rounded-xl px-3 py-2 text-xs">
                    </div>
                </div>
            </div>

            <div class="border-t border-slate-100 pt-4">
                <h3 class="text-sm font-extrabold text-slate-900 mb-3">2. Cuatro Banners Secundarios (Columna 2 - 2x2)</h3>
                <div class="grid grid-cols-1 md:grid-cols-2 gap-4">
                    <div class="p-4 bg-white rounded-2xl border border-slate-200 space-y-2.5">
                        <label class="block text-xs font-extrabold text-slate-800">Banner 1</label>
                        <input type="text" name="side_banner_1_title" value="{cfg_val('SIDE_BANNER_1_TITLE')}" required placeholder="Título" class="w-full bg-slate-50 border border-slate-200 rounded-xl px-3 py-2 text-xs">
                        {_render_media_slot_inputs("side_banner_1_media_1", "Media 1", b1_m1, b1_d1, required_first=not bool(b1_m1))}
                        {_render_media_slot_inputs("side_banner_1_media_2", "Media 2", b1_m2, b1_d2, required_first=False)}
                        {_render_media_slot_inputs("side_banner_1_media_3", "Media 3", b1_m3, b1_d3, required_first=False)}
                    </div>

                    <div class="p-4 bg-white rounded-2xl border border-slate-200 space-y-2.5">
                        <label class="block text-xs font-extrabold text-slate-800">Banner 2</label>
                        <input type="text" name="side_banner_2_title" value="{cfg_val('SIDE_BANNER_2_TITLE')}" required placeholder="Título" class="w-full bg-slate-50 border border-slate-200 rounded-xl px-3 py-2 text-xs">
                        {_render_media_slot_inputs("side_banner_2_media_1", "Media 1", b2_m1, b2_d1, required_first=not bool(b2_m1))}
                        {_render_media_slot_inputs("side_banner_2_media_2", "Media 2", b2_m2, b2_d2, required_first=False)}
                        {_render_media_slot_inputs("side_banner_2_media_3", "Media 3", b2_m3, b2_d3, required_first=False)}
                    </div>

                    <div class="p-4 bg-white rounded-2xl border border-slate-200 space-y-2.5">
                        <label class="block text-xs font-extrabold text-slate-800">Banner 3</label>
                        <input type="text" name="side_banner_3_title" value="{cfg_val('SIDE_BANNER_3_TITLE')}" required placeholder="Título" class="w-full bg-slate-50 border border-slate-200 rounded-xl px-3 py-2 text-xs">
                        {_render_media_slot_inputs("side_banner_3_media_1", "Media 1", b3_m1, b3_d1, required_first=not bool(b3_m1))}
                        {_render_media_slot_inputs("side_banner_3_media_2", "Media 2", b3_m2, b3_d2, required_first=False)}
                        {_render_media_slot_inputs("side_banner_3_media_3", "Media 3", b3_m3, b3_d3, required_first=False)}
                    </div>

                    <div class="p-4 bg-white rounded-2xl border border-slate-200 space-y-2.5">
                        <label class="block text-xs font-extrabold text-slate-800">Banner 4</label>
                        <input type="text" name="side_banner_4_title" value="{cfg_val('SIDE_BANNER_4_TITLE')}" required placeholder="Título" class="w-full bg-slate-50 border border-slate-200 rounded-xl px-3 py-2 text-xs">
                        {_render_media_slot_inputs("side_banner_4_media_1", "Media 1", b4_m1, b4_d1, required_first=not bool(b4_m1))}
                        {_render_media_slot_inputs("side_banner_4_media_2", "Media 2", b4_m2, b4_d2, required_first=False)}
                        {_render_media_slot_inputs("side_banner_4_media_3", "Media 3", b4_m3, b4_d3, required_first=False)}
                    </div>
                </div>
            </div>

            <div class="border-t border-slate-100 pt-4">
                <h3 class="text-sm font-extrabold text-slate-900 mb-3">3. Secciones de la Página</h3>
                <div class="grid grid-cols-1 md:grid-cols-4 gap-3">
                    <div>
                        <label class="block text-[11px] font-bold text-slate-700 mb-1">HOME_SECTIONS_ORDER</label>
                        <input type="text" name="home_sections_order" value="{cfg_val('HOME_SECTIONS_ORDER')}" required class="w-full bg-slate-50 border border-slate-200 rounded-xl px-3 py-2 text-xs">
                    </div>
                    <div>
                        <label class="block text-[11px] font-bold text-slate-700 mb-1">SHOW_SECTION_HERO</label>
                        <input type="text" name="show_section_hero" value="{cfg_val('SHOW_SECTION_HERO')}" required class="w-full bg-slate-50 border border-slate-200 rounded-xl px-3 py-2 text-xs">
                    </div>
                    <div>
                        <label class="block text-[11px] font-bold text-slate-700 mb-1">SHOW_SECTION_DIRECTORY</label>
                        <input type="text" name="show_section_directory" value="{cfg_val('SHOW_SECTION_DIRECTORY')}" required class="w-full bg-slate-50 border border-slate-200 rounded-xl px-3 py-2 text-xs">
                    </div>
                    <div>
                        <label class="block text-[11px] font-bold text-slate-700 mb-1">SHOW_SECTION_MAP</label>
                        <input type="text" name="show_section_map" value="{cfg_val('SHOW_SECTION_MAP')}" required class="w-full bg-slate-50 border border-slate-200 rounded-xl px-3 py-2 text-xs">
                    </div>
                </div>
            </div>

            <button type="submit" class="bg-amber-600 hover:bg-amber-700 text-white font-bold text-xs px-6 py-3 rounded-xl transition shadow-md">
                Guardar Banners y Secciones
            </button>
        </form>
    </div>
    """

    store_options = "".join([f'<option value="{s["id"]}">{s["name"]} ({s["local_number"]})</option>' for s in stores])
    promos_rows = "".join(
        [
            f"""
        <tr class="border-b border-slate-100 text-xs">
            <td class="p-3 font-bold text-slate-900">{p['title']}</td>
            <td class="p-3 text-slate-600">{p['store_name'] or ''} ({p['local_number'] or ''})</td>
            <td class="p-3"><span class="bg-amber-100 text-amber-800 font-bold px-2 py-0.5 rounded text-[10px]">{p['discount_tag']}</span></td>
            <td class="p-3 text-slate-500">{p['valid_until'] or ''}</td>
            <td class="p-3">
                <span class="px-2 py-0.5 rounded text-[10px] font-bold {'bg-emerald-100 text-emerald-800' if p['is_active'] else 'bg-rose-100 text-rose-800'}">
                    {'Activa' if p['is_active'] else 'Inactiva'}
                </span>
            </td>
        </tr>
    """
            for p in promos
        ]
    )

    promociones_html = f"""
    <div class="grid grid-cols-1 lg:grid-cols-3 gap-6">
        <div class="bg-white p-6 rounded-2xl shadow-sm border border-slate-200">
            <h2 class="text-base font-bold text-slate-900 mb-1">Nueva Promoción / Oferta</h2>
            <p class="text-xs text-slate-500 mb-4">Publica ofertas especiales de los locales.</p>

            <form action="/admin/save-promo" method="POST" class="space-y-3">
                <div>
                    <label class="block text-xs font-bold text-slate-700 mb-1">Tienda Asociada</label>
                    <select name="store_id" class="w-full bg-slate-50 border border-slate-200 rounded-xl px-3 py-2.5 text-xs outline-none">
                        <option value="">-- Seleccionar --</option>
                        {store_options}
                    </select>
                </div>
                <div>
                    <label class="block text-xs font-bold text-slate-700 mb-1">Título de la Promoción</label>
                    <input type="text" name="title" required class="w-full bg-slate-50 border border-slate-200 rounded-xl px-3 py-2.5 text-xs outline-none">
                </div>
                <div>
                    <label class="block text-xs font-bold text-slate-700 mb-1">Etiqueta de Descuento (Tag)</label>
                    <input type="text" name="discount_tag" required class="w-full bg-slate-50 border border-slate-200 rounded-xl px-3 py-2.5 text-xs outline-none">
                </div>
                <div>
                    <label class="block text-xs font-bold text-slate-700 mb-1">Descripción</label>
                    <textarea name="description" rows="2" required class="w-full bg-slate-50 border border-slate-200 rounded-xl px-3 py-2.5 text-xs outline-none"></textarea>
                </div>
                <div>
                    <label class="block text-xs font-bold text-slate-700 mb-1">Válido Hasta</label>
                    <input type="date" name="valid_until" class="w-full bg-slate-50 border border-slate-200 rounded-xl px-3 py-2.5 text-xs outline-none">
                </div>
                <button type="submit" class="w-full bg-amber-600 hover:bg-amber-700 text-white font-bold text-xs py-3 rounded-xl transition shadow-md">
                    <i class="fa-solid fa-plus mr-1"></i> Publicar Promoción
                </button>
            </form>
        </div>

        <div class="lg:col-span-2 bg-white p-6 rounded-2xl shadow-sm border border-slate-200">
            <h2 class="text-base font-bold text-slate-900 mb-1">Promociones Publicadas</h2>
            <p class="text-xs text-slate-500 mb-4">Listado de ofertas activas para el home.</p>

            <div class="overflow-x-auto">
                <table class="w-full text-left border-collapse">
                    <thead>
                        <tr class="bg-slate-50 text-slate-500 text-[11px] uppercase font-bold border-b border-slate-200">
                            <th class="p-3">Título</th>
                            <th class="p-3">Local</th>
                            <th class="p-3">Tag</th>
                            <th class="p-3">Vigencia</th>
                            <th class="p-3">Estado</th>
                        </tr>
                    </thead>
                    <tbody>
                        {promos_rows}
                    </tbody>
                </table>
            </div>
        </div>
    </div>
    """

    events_rows = "".join(
        [
            f"""
        <tr class="border-b border-slate-100 text-xs">
            <td class="p-3">
                {f'<img src="{e["image_url"]}" class="w-12 h-12 object-cover rounded-lg">' if e.get("image_url") else '<div class="w-12 h-12 bg-slate-100 rounded-lg"></div>'}
            </td>
            <td class="p-3 font-bold text-slate-900">
                <div>{e['title']}</div>
                <div class="text-[10px] text-amber-700 font-semibold">{e['organizer']}</div>
            </td>
            <td class="p-3 text-slate-700 font-medium">
                <div>{e['start_date']} - {e['end_date']}</div>
                <div class="text-[10px] text-slate-500">{e['start_time']}</div>
            </td>
            <td class="p-3">
                <span class="bg-rose-100 text-rose-800 font-bold px-2.5 py-1 rounded-full text-[10px]">Ocupado</span>
            </td>
        </tr>
    """
            for e in events
        ]
    )

    auditorio_html = f"""
    <div class="space-y-6">
        <div class="p-4 bg-emerald-50 border border-emerald-200 rounded-2xl flex items-center justify-between">
            <div class="flex items-center space-x-3">
                <div class="w-10 h-10 bg-emerald-600 text-white rounded-xl flex items-center justify-center font-bold"><i class="fa-solid fa-calendar-days"></i></div>
                <div>
                    <h4 class="font-bold text-emerald-900 text-sm">Estado del Auditorio</h4>
                    <p class="text-xs text-emerald-700">Control de reservas y calendario de ocupación.</p>
                </div>
            </div>
        </div>

        <div class="grid grid-cols-1 lg:grid-cols-3 gap-6">
            <div class="bg-white p-6 rounded-2xl shadow-sm border border-slate-200">
                <h2 class="text-base font-bold text-slate-900 mb-1">Nueva Reserva de Auditorio</h2>
                <p class="text-xs text-slate-500 mb-4">Bloquear fechas de alquiler.</p>

                <form action="/admin/save-event" method="POST" class="space-y-3">
                    <div>
                        <label class="block text-xs font-bold text-slate-700 mb-1">Título del Evento</label>
                        <input type="text" name="title" required class="w-full bg-slate-50 border border-slate-200 rounded-xl px-3 py-2 text-xs outline-none">
                    </div>
                    <div>
                        <label class="block text-xs font-bold text-slate-700 mb-1">Promotor / Empresa Arrendataria</label>
                        <input type="text" name="organizer" required class="w-full bg-slate-50 border border-slate-200 rounded-xl px-3 py-2 text-xs outline-none">
                    </div>
                    <div>
                        <label class="block text-xs font-bold text-slate-700 mb-1">Espacio / Ubicación</label>
                        <input type="text" name="location" required class="w-full bg-slate-50 border border-slate-200 rounded-xl px-3 py-2 text-xs outline-none">
                    </div>
                    <div class="grid grid-cols-2 gap-2">
                        <div>
                            <label class="block text-xs font-bold text-slate-700 mb-1">Fecha Inicio</label>
                            <input type="date" name="start_date" required class="w-full bg-slate-50 border border-slate-200 rounded-xl px-3 py-2 text-xs outline-none">
                        </div>
                        <div>
                            <label class="block text-xs font-bold text-slate-700 mb-1">Fecha Fin</label>
                            <input type="date" name="end_date" required class="w-full bg-slate-50 border border-slate-200 rounded-xl px-3 py-2 text-xs outline-none">
                        </div>
                    </div>
                    <div>
                        <label class="block text-xs font-bold text-slate-700 mb-1">Hora de Inicio / Horario</label>
                        <input type="text" name="start_time" required class="w-full bg-slate-50 border border-slate-200 rounded-xl px-3 py-2 text-xs outline-none">
                    </div>
                    <div>
                        <label class="block text-xs font-bold text-slate-700 mb-1">URL de la Foto / Afiche</label>
                        <input type="text" name="image_url" class="w-full bg-slate-50 border border-slate-200 rounded-xl px-3 py-2 text-xs outline-none">
                    </div>
                    <div>
                        <label class="block text-xs font-bold text-slate-700 mb-1">Descripción</label>
                        <textarea name="description" rows="2" required class="w-full bg-slate-50 border border-slate-200 rounded-xl px-3 py-2 text-xs outline-none"></textarea>
                    </div>
                    <button type="submit" class="w-full bg-slate-900 hover:bg-slate-800 text-white font-bold text-xs py-3 rounded-xl transition">Confirmar Reserva</button>
                </form>
            </div>

            <div class="lg:col-span-2 bg-white p-6 rounded-2xl shadow-sm border border-slate-200">
                <h2 class="text-base font-bold text-slate-900 mb-1">Calendario de Ocupación</h2>
                <p class="text-xs text-slate-500 mb-4">Listado oficial de fechas ocupadas.</p>

                <div class="overflow-x-auto">
                    <table class="w-full text-left border-collapse">
                        <thead>
                            <tr class="bg-slate-50 text-slate-500 text-[11px] uppercase font-bold border-b border-slate-200">
                                <th class="p-3">Afiche</th>
                                <th class="p-3">Evento & Promotor</th>
                                <th class="p-3">Fechas & Hora</th>
                                <th class="p-3">Estado</th>
                            </tr>
                        </thead>
                        <tbody>
                            {events_rows}
                        </tbody>
                    </table>
                </div>
            </div>
        </div>
    </div>
    """

    return HTMLResponse(
        content=f"""
    <!DOCTYPE html>
    <html lang="es">
    <head>
        <meta charset="UTF-8">
        <title>Panel de Administración</title>
        <script src="https://cdn.tailwindcss.com"></script>
        <link rel="stylesheet" href="https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.4.0/css/all.min.css">
    </head>
    <body class="bg-slate-100 min-h-screen flex text-slate-800 font-sans">

        <aside class="w-64 bg-slate-900 text-white min-h-screen p-6 flex flex-col justify-between">
            <div>
                <div class="flex items-center space-x-3 mb-8">
                    <div class="w-9 h-9 bg-amber-600 font-black text-xl rounded-xl flex items-center justify-center">A</div>
                    <span class="font-extrabold text-lg tracking-tight">Panel Admin</span>
                </div>

                <nav class="space-y-2 text-xs font-semibold">
                    <a href="/admin?tab=resumen" class="flex items-center space-x-3 p-3 rounded-xl {'bg-amber-600 text-white' if tab=='resumen' else 'text-slate-400 hover:bg-slate-800 hover:text-white'}">
                        <i class="fa-solid fa-chart-pie w-5"></i> <span>Resumen General</span>
                    </a>
                    <a href="/admin?tab=inicio" class="flex items-center space-x-3 p-3 rounded-xl {'bg-amber-600 text-white' if tab=='inicio' else 'text-slate-400 hover:bg-slate-800 hover:text-white'}">
                        <i class="fa-solid fa-house w-5"></i> <span>Mantenimiento Inicio</span>
                    </a>
                    <a href="/admin?tab=banners" class="flex items-center space-x-3 p-3 rounded-xl {'bg-amber-600 text-white' if tab=='banners' else 'text-slate-400 hover:bg-slate-800 hover:text-white'}">
                        <i class="fa-solid fa-images w-5"></i> <span>Banners y Secciones</span>
                    </a>
                    <a href="/admin?tab=tiendas" class="flex items-center space-x-3 p-3 rounded-xl {'bg-amber-600 text-white' if tab=='tiendas' else 'text-slate-400 hover:bg-slate-800 hover:text-white'}">
                        <i class="fa-solid fa-store w-5"></i> <span>Gestión de Tiendas</span>
                    </a>
                    <a href="/admin?tab=categorias" class="flex items-center space-x-3 p-3 rounded-xl {'bg-amber-600 text-white' if tab=='categorias' else 'text-slate-400 hover:bg-slate-800 hover:text-white'}">
                        <i class="fa-solid fa-layer-group w-5"></i> <span>Categorías</span>
                    </a>
                    <a href="/admin?tab=mapa" class="flex items-center space-x-3 p-3 rounded-xl {'bg-amber-600 text-white' if tab=='mapa' else 'text-slate-400 hover:bg-slate-800 hover:text-white'}">
                        <i class="fa-solid fa-map-location-dot w-5"></i> <span>Mapa Interactivo</span>
                    </a>
                    <a href="/admin?tab=promociones" class="flex items-center space-x-3 p-3 rounded-xl {'bg-amber-600 text-white' if tab=='promociones' else 'text-slate-400 hover:bg-slate-800 hover:text-white'}">
                        <i class="fa-solid fa-tags w-5"></i> <span>Promociones & Ofertas</span>
                    </a>
                    <a href="/admin?tab=auditorio" class="flex items-center space-x-3 p-3 rounded-xl {'bg-amber-600 text-white' if tab=='auditorio' else 'text-slate-400 hover:bg-slate-800 hover:text-white'}">
                        <i class="fa-solid fa-calendar-check w-5"></i> <span>Auditorio & Ocupación</span>
                    </a>
                    <a href="/admin?tab=footer" class="flex items-center space-x-3 p-3 rounded-xl {'bg-amber-600 text-white' if tab=='footer' else 'text-slate-400 hover:bg-slate-800 hover:text-white'}">
                        <i class="fa-solid fa-shoe-prints w-5"></i> <span>Pie de Página & Contacto</span>
                    </a>
                </nav>
            </div>

            <div class="pt-6 border-t border-slate-800 flex justify-between items-center text-xs">
                <a href="/" target="_blank" class="text-slate-400 hover:text-white"><i class="fa-solid fa-arrow-up-right-from-square"></i> Ver Web</a>
                <a href="/admin/logout" class="text-rose-400 hover:text-rose-300 font-bold"><i class="fa-solid fa-power-off"></i> Salir</a>
            </div>
        </aside>

        <main class="flex-1 p-8">
            <div class="flex justify-between items-center mb-6">
                <div>
                    <h1 class="text-2xl font-black text-slate-900 uppercase">{tab}</h1>
                    <p class="text-xs text-slate-500">{session_user}</p>
                </div>
            </div>

            {f'<div class="mb-4 p-4 bg-emerald-50 text-emerald-800 border border-emerald-200 text-xs rounded-xl font-bold">{success}</div>' if success else ''}
            {f'<div class="mb-4 p-4 bg-rose-50 text-rose-800 border border-rose-200 text-xs rounded-xl font-bold">{error}</div>' if error else ''}

            {render_tiendas_tab() if tab=='tiendas' else ''}
            {inicio_html if tab=='inicio' else ''}
            {banners_secciones_html if tab=='banners' else ''}
            {render_categorias_tab() if tab=='categorias' else ''}
            {'<div class="bg-white p-6 rounded-2xl shadow-sm border border-slate-200"><h2 class="text-lg font-bold mb-4">Mapa Interactivo</h2></div>' if tab=='mapa' else ''}
            {promociones_html if tab=='promociones' else ''}
            {auditorio_html if tab=='auditorio' else ''}
            {'<div class="bg-white p-6 rounded-2xl shadow-sm border border-slate-200"><h2 class="text-lg font-bold mb-4">Pie de Página</h2></div>' if tab=='footer' else ''}

            {'<div class="grid grid-cols-3 gap-6"><div class="bg-white p-6 rounded-2xl shadow-sm border border-slate-200"><h3 class="text-xs font-bold uppercase text-slate-400">Locales</h3><p class="text-3xl font-black text-slate-900 mt-2">' + str(len(stores)) + '</p></div><div class="bg-white p-6 rounded-2xl shadow-sm border border-slate-200"><h3 class="text-xs font-bold uppercase text-slate-400">Categorías</h3><p class="text-3xl font-black text-slate-900 mt-2">' + str(len(categories)) + '</p></div></div>' if tab=='resumen' else ''}
        </main>
    </body>
    </html>
    """
    )


@router.post("/update-inicio")
async def update_inicio(
    request: Request,
    hero_badge_text: str = Form(...),
    hero_title: str = Form(...),
    hero_subtitle: str = Form(...),
    hero_cta_primary_text: str = Form(...),
    hero_cta_primary_url: str = Form(...),
    hero_cta_secondary_text: str = Form(...),
    hero_cta_secondary_url: str = Form(...),
    hero_media_1_current: str = Form(""),
    hero_media_2_current: str = Form(""),
    hero_media_3_current: str = Form(""),
    hero_media_1_duration: str = Form("6"),
    hero_media_2_duration: str = Form("6"),
    hero_media_3_duration: str = Form("6"),
):
    if not _verify_session(request):
        return RedirectResponse(url="/admin", status_code=303)

    form = await request.form()
    current_slots = [
        (hero_media_1_current or "").strip(),
        (hero_media_2_current or "").strip(),
        (hero_media_3_current or "").strip(),
    ]
    resolved_slots: list[str] = []
    upload_errors: list[str] = []

    for idx in (1, 2, 3):
        clean_current = current_slots[idx - 1]
        upload = form.get(f"hero_media_{idx}_file")
        if upload is not None and getattr(upload, "filename", ""):
            try:
                uploaded_url = await upload_to_r2(upload, folder="hero")
                if uploaded_url:
                    if clean_current and clean_current != uploaded_url:
                        delete_from_r2(clean_current)
                    resolved_slots.append(uploaded_url)
                elif clean_current:
                    resolved_slots.append(clean_current)
            except HTTPException as exc:
                upload_errors.append(f"Media {idx}: {exc.detail}")
                if clean_current:
                    resolved_slots.append(clean_current)
            except Exception as exc:
                print(f"Error subiendo hero_media_{idx} a R2: {exc}")
                upload_errors.append(f"Media {idx}: error al subir a R2")
                if clean_current:
                    resolved_slots.append(clean_current)

    combined_media = _join_media_slots(*resolved_slots)
    combined_durations = _join_durations(
        hero_media_1_duration,
        hero_media_2_duration,
        hero_media_3_duration,
    )

    conn = get_db_connection()
    if not conn:
        return RedirectResponse(url="/admin?tab=inicio&error=Error+de+conexion+a+DB", status_code=303)

    try:
        with conn.cursor() as cur:
            configs = [
                ("HERO_BADGE_TEXT", hero_badge_text.strip()),
                ("HERO_TITLE", hero_title.strip()),
                ("HERO_SUBTITLE", hero_subtitle.strip()),
                ("HERO_CTA_PRIMARY_TEXT", hero_cta_primary_text.strip()),
                ("HERO_CTA_PRIMARY_URL", hero_cta_primary_url.strip()),
                ("HERO_CTA_SECONDARY_TEXT", hero_cta_secondary_text.strip()),
                ("HERO_CTA_SECONDARY_URL", hero_cta_secondary_url.strip()),
                ("HERO_SLIDER_PHOTOS", combined_media),
                ("HERO_SLIDER_DURATIONS", combined_durations),
            ]
            for key, val in configs:
                cur.execute(
                    """
                    INSERT INTO site_config (key, value)
                    VALUES (%s, %s)
                    ON CONFLICT (key) DO UPDATE SET value = EXCLUDED.value;
                    """,
                    (key, val),
                )
        conn.commit()
    except Exception as exc:
        conn.rollback()
        print(f"Error guardando site_config en update-inicio: {exc}")
        return RedirectResponse(url="/admin?tab=inicio&error=Error+al+guardar+en+DB", status_code=303)
    finally:
        conn.close()

    if upload_errors:
        detalle = " | ".join(upload_errors).replace(" ", "+")
        return RedirectResponse(
            url=f"/admin?tab=inicio&error=Textos+guardados,+pero+fallo+R2:+{detalle}",
            status_code=303,
        )

    return RedirectResponse(url="/admin?tab=inicio&success=Inicio+actualizado", status_code=303)


@router.post("/save-banners-secciones")
async def save_banners_secciones(
    request: Request,
    hero_grid_cols: str = Form(...),
    hero_main_col_span: str = Form(...),
    hero_side_col_span: str = Form(...),
    side_banners_grid_cols: str = Form(...),
    side_banners_grid_rows: str = Form(...),
    slider_photos_per_banner: str = Form(...),
    slider_transition_ms: str = Form(...),
    slider_fade_ms: str = Form(...),
    side_banner_1_title: str = Form(...),
    side_banner_1_media_1_duration: str = Form("6"),
    side_banner_1_media_2_duration: str = Form("6"),
    side_banner_1_media_3_duration: str = Form("6"),
    side_banner_2_title: str = Form(...),
    side_banner_2_media_1_duration: str = Form("6"),
    side_banner_2_media_2_duration: str = Form("6"),
    side_banner_2_media_3_duration: str = Form("6"),
    side_banner_3_title: str = Form(...),
    side_banner_3_media_1_duration: str = Form("6"),
    side_banner_3_media_2_duration: str = Form("6"),
    side_banner_3_media_3_duration: str = Form("6"),
    side_banner_4_title: str = Form(...),
    side_banner_4_media_1_duration: str = Form("6"),
    side_banner_4_media_2_duration: str = Form("6"),
    side_banner_4_media_3_duration: str = Form("6"),
    home_sections_order: str = Form(...),
    show_section_hero: str = Form(...),
    show_section_directory: str = Form(...),
    show_section_map: str = Form(...),
):
    if not _verify_session(request):
        return RedirectResponse(url="/admin", status_code=303)

    conn = get_db_connection()
    if not conn:
        return RedirectResponse(url="/admin?tab=banners&error=Error+de+conexion", status_code=303)

    form = await request.form()
    upload_errors: list[str] = []

    async def _collect_banner_media(banner_prefix: str) -> str:
        collected: list[str] = []
        for idx in (1, 2, 3):
            field_base = f"{banner_prefix}_media_{idx}"
            clean_current = (form.get(f"{field_base}_current") or "").strip()
            upload = form.get(f"{field_base}_file")
            if upload is not None and getattr(upload, "filename", ""):
                try:
                    uploaded_url = await upload_to_r2(upload, folder=banner_prefix)
                    if uploaded_url:
                        if clean_current and clean_current != uploaded_url:
                            delete_from_r2(clean_current)
                        collected.append(uploaded_url)
                    elif clean_current:
                        collected.append(clean_current)
                except HTTPException as exc:
                    upload_errors.append(f"{banner_prefix} #{idx}: {exc.detail}")
                    if clean_current:
                        collected.append(clean_current)
                except Exception as exc:
                    print(f"Error subiendo {field_base} a R2: {exc}")
                    upload_errors.append(f"{banner_prefix} #{idx}: error al subir a R2")
                    if clean_current:
                        collected.append(clean_current)
            elif clean_current:
                collected.append(clean_current)
        return _join_media_slots(*collected)

    b1_media = await _collect_banner_media("side_banner_1")
    b2_media = await _collect_banner_media("side_banner_2")
    b3_media = await _collect_banner_media("side_banner_3")
    b4_media = await _collect_banner_media("side_banner_4")

    pairs = [
        ("HERO_GRID_COLS", hero_grid_cols.strip()),
        ("HERO_MAIN_COL_SPAN", hero_main_col_span.strip()),
        ("HERO_SIDE_COL_SPAN", hero_side_col_span.strip()),
        ("SIDE_BANNERS_GRID_COLS", side_banners_grid_cols.strip()),
        ("SIDE_BANNERS_GRID_ROWS", side_banners_grid_rows.strip()),
        ("SLIDER_PHOTOS_PER_BANNER", slider_photos_per_banner.strip()),
        ("SLIDER_TRANSITION_MS", slider_transition_ms.strip()),
        ("SLIDER_FADE_MS", slider_fade_ms.strip()),
        ("SIDE_BANNER_1_TITLE", side_banner_1_title.strip()),
        ("SIDE_BANNER_1_PHOTOS", b1_media),
        ("SIDE_BANNER_1_DURATIONS", _join_durations(side_banner_1_media_1_duration, side_banner_1_media_2_duration, side_banner_1_media_3_duration)),
        ("SIDE_BANNER_2_TITLE", side_banner_2_title.strip()),
        ("SIDE_BANNER_2_PHOTOS", b2_media),
        ("SIDE_BANNER_2_DURATIONS", _join_durations(side_banner_2_media_1_duration, side_banner_2_media_2_duration, side_banner_2_media_3_duration)),
        ("SIDE_BANNER_3_TITLE", side_banner_3_title.strip()),
        ("SIDE_BANNER_3_PHOTOS", b3_media),
        ("SIDE_BANNER_3_DURATIONS", _join_durations(side_banner_3_media_1_duration, side_banner_3_media_2_duration, side_banner_3_media_3_duration)),
        ("SIDE_BANNER_4_TITLE", side_banner_4_title.strip()),
        ("SIDE_BANNER_4_PHOTOS", b4_media),
        ("SIDE_BANNER_4_DURATIONS", _join_durations(side_banner_4_media_1_duration, side_banner_4_media_2_duration, side_banner_4_media_3_duration)),
        ("HOME_SECTIONS_ORDER", home_sections_order.strip()),
        ("SHOW_SECTION_HERO", show_section_hero.strip()),
        ("SHOW_SECTION_DIRECTORY", show_section_directory.strip()),
        ("SHOW_SECTION_MAP", show_section_map.strip()),
    ]

    try:
        with conn.cursor() as cur:
            for key, val in pairs:
                cur.execute(
                    """
                    INSERT INTO site_config (key, value)
                    VALUES (%s, %s)
                    ON CONFLICT (key) DO UPDATE SET value = EXCLUDED.value;
                    """,
                    (key, val),
                )
        conn.commit()
    except Exception as exc:
        conn.rollback()
        print(f"Error al guardar banners y secciones: {exc}")
        return RedirectResponse(url="/admin?tab=banners&error=No+se+pudo+guardar", status_code=303)
    finally:
        conn.close()

    if upload_errors:
        detalle = " | ".join(upload_errors).replace(" ", "+")
        return RedirectResponse(
            url=f"/admin?tab=banners&error=Config+guardada,+pero+fallo+R2:+{detalle}",
            status_code=303,
        )

    return RedirectResponse(url="/admin?tab=banners&success=Banners+y+secciones+guardados", status_code=303)


@router.post("/save-promo")
async def save_promo(
    request: Request,
    title: str = Form(...),
    discount_tag: str = Form(...),
    description: str = Form(...),
    store_id: str = Form(None),
    valid_until: str = Form(None),
):
    if not _verify_session(request):
        return RedirectResponse(url="/admin", status_code=303)
    conn = get_db_connection()
    if conn:
        try:
            with conn.cursor() as cur:
                store_val = int(store_id) if store_id and store_id.isdigit() else None
                until_val = valid_until if valid_until else None
                cur.execute(
                    "INSERT INTO promotions (store_id, title, discount_tag, description, valid_until, is_active) VALUES (%s, %s, %s, %s, %s, TRUE);",
                    (store_val, title.strip(), discount_tag.strip(), description.strip(), until_val),
                )
                conn.commit()
            return RedirectResponse(url="/admin?tab=promociones&success=Promocion+publicada", status_code=303)
        except Exception:
            conn.rollback()
        finally:
            conn.close()
    return RedirectResponse(url="/admin?tab=promociones&error=Error+al+guardar", status_code=303)


@router.post("/save-event")
async def save_event(
    request: Request,
    title: str = Form(...),
    organizer: str = Form(...),
    location: str = Form(...),
    start_date: str = Form(...),
    end_date: str = Form(...),
    start_time: str = Form(...),
    image_url: str = Form(None),
    description: str = Form(...),
):
    if not _verify_session(request):
        return RedirectResponse(url="/admin", status_code=303)
    conn = get_db_connection()
    if conn:
        try:
            with conn.cursor() as cur:
                cur.execute(
                    "INSERT INTO events (title, organizer, start_date, end_date, start_time, image_url, location, description, is_active) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, TRUE);",
                    (
                        title.strip(),
                        organizer.strip(),
                        start_date,
                        end_date,
                        start_time.strip(),
                        (image_url or "").strip() or None,
                        location.strip(),
                        description.strip(),
                    ),
                )
                conn.commit()
            return RedirectResponse(url="/admin?tab=auditorio&success=Reserva+registrada", status_code=303)
        except Exception as e:
            conn.rollback()
            print(f"Error al registrar evento: {e}")
        finally:
            conn.close()
    return RedirectResponse(url="/admin?tab=auditorio&error=Error+al+reservar", status_code=303)


@router.post("/login")
async def admin_login(username: str = Form(...), password: str = Form(...)):
    clean_user = (username or "").strip().lower()
    if not clean_user or not password:
        return RedirectResponse(url="/admin?error=Credenciales+incorrectas", status_code=303)

    conn = get_db_connection()
    user = None
    if conn:
        try:
            with conn.cursor() as cur:
                cur.execute(
                    "SELECT password_hash, full_name, username, is_active FROM users WHERE LOWER(username) = %s",
                    (clean_user,),
                )
                user = cur.fetchone()
        finally:
            conn.close()

    if user and user["is_active"] and pwd_context.verify(password, user["password_hash"]):
        display_name = user["full_name"] or user["username"]
        token = _sign_session(display_name)
        response = RedirectResponse(url="/admin", status_code=303)
        response.set_cookie(
            key=_cookie_name(),
            value=token,
            max_age=_get_session_max_age(),
            httponly=True,
            samesite="lax",
            secure=_is_https_cookie(),
        )
        return response
    return RedirectResponse(url="/admin?error=Credenciales+incorrectas", status_code=303)


@router.get("/logout")
async def admin_logout():
    response = RedirectResponse(url="/admin", status_code=303)
    response.delete_cookie(key=_cookie_name())
    return response