import os
import re
from fastapi import APIRouter, Form, Request
from fastapi.responses import RedirectResponse
from itsdangerous import BadSignature, SignatureExpired, URLSafeTimedSerializer
from dotenv import load_dotenv
from modules.db_connection import get_db_connection

load_dotenv()

router = APIRouter(prefix="/admin/categories", tags=["Gestión de Categorías"])


def _require_env(name: str) -> str:
    val = os.getenv(name, "").strip()
    if not val:
        raise RuntimeError(f"Falta la variable de entorno obligatoria: {name}")
    return val


def _is_authenticated(request: Request) -> bool:
    cookie_name = _require_env("ADMIN_COOKIE_NAME")
    token = request.cookies.get(cookie_name)
    if not token:
        return False
    secret = _require_env("ADMIN_SESSION_SECRET")
    salt = _require_env("ADMIN_SESSION_SALT")
    max_age = int(float(_require_env("ADMIN_SESSION_HOURS")) * 3600)
    try:
        serializer = URLSafeTimedSerializer(secret_key=secret, salt=salt)
        payload = serializer.loads(token, max_age=max_age)
        return bool(payload.get("u"))
    except (BadSignature, SignatureExpired, ValueError):
        return False


def _sanitize_slug(raw_slug: str) -> str | None:
    cleaned = (raw_slug or "").strip().lower()
    if not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", cleaned):
        return None
    return cleaned


def _sanitize_icon(raw_icon: str | None) -> str | None:
    cleaned = (raw_icon or "").strip()
    if not cleaned:
        return None
    if not re.fullmatch(r"fa-[a-z0-9-]+", cleaned):
        return None
    return cleaned


@router.post("/save")
async def save_category(
    request: Request,
    name: str = Form(...),
    slug: str = Form(...),
    icon: str = Form(""),
    description: str = Form(None),
    display_order: int = Form(...),
):
    if not _is_authenticated(request):
        return RedirectResponse(url="/admin", status_code=303)

    clean_name = (name or "").strip()
    clean_slug = _sanitize_slug(slug)
    clean_icon = _sanitize_icon(icon)

    if not clean_name or not clean_slug:
        return RedirectResponse(url="/admin?tab=categorias&error=Datos+de+categoria+invalidos", status_code=303)

    conn = get_db_connection()
    if conn:
        try:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    INSERT INTO categories (name, slug, icon, description, display_order, is_active)
                    VALUES (%s, %s, %s, %s, %s, TRUE)
                    ON CONFLICT (slug) DO UPDATE SET
                        name = EXCLUDED.name,
                        icon = COALESCE(EXCLUDED.icon, categories.icon),
                        description = EXCLUDED.description,
                        display_order = EXCLUDED.display_order;
                    """,
                    (
                        clean_name,
                        clean_slug,
                        clean_icon,
                        (description or "").strip() or None,
                        display_order,
                    ),
                )
            conn.commit()
            return RedirectResponse(url="/admin?tab=categorias&success=Categoria+guardada", status_code=303)
        except Exception as e:
            conn.rollback()
            print(f"Error en categoría: {e}")
        finally:
            conn.close()
    return RedirectResponse(url="/admin?tab=categorias&error=Error+al+guardar", status_code=303)


@router.post("/toggle/{cat_id}")
async def toggle_category(request: Request, cat_id: int):
    if not _is_authenticated(request):
        return RedirectResponse(url="/admin", status_code=303)

    conn = get_db_connection()
    if conn:
        try:
            with conn.cursor() as cur:
                cur.execute("UPDATE categories SET is_active = NOT is_active WHERE id = %s;", (cat_id,))
            conn.commit()
        finally:
            conn.close()
    return RedirectResponse(url="/admin?tab=categorias", status_code=303)


def render_categorias_tab():
    conn = get_db_connection()
    categories = []
    if conn:
        try:
            with conn.cursor() as cur:
                cur.execute("SELECT * FROM categories ORDER BY display_order ASC;")
                categories = cur.fetchall()
        finally:
            conn.close()

    rows = "".join(
        [
            f"""
        <tr class="border-b border-slate-100 text-xs">
            <td class="p-3 font-bold text-slate-900">
                {f'<i class="fa-solid {c["icon"]} text-amber-600 mr-2"></i>' if c.get("icon") else ''}
                {c['name']}
            </td>
            <td class="p-3 text-slate-500 font-mono">{c['slug']}</td>
            <td class="p-3 text-slate-600">{c['description'] or ''}</td>
            <td class="p-3 text-center">{c['display_order']}</td>
            <td class="p-3">
                <span class="px-2 py-0.5 rounded text-[10px] font-bold {'bg-emerald-100 text-emerald-800' if c['is_active'] else 'bg-rose-100 text-rose-800'}">
                    {'Activa' if c['is_active'] else 'Inactiva'}
                </span>
            </td>
            <td class="p-3 text-right">
                <form action="/admin/categories/toggle/{c['id']}" method="POST" class="inline">
                    <button type="submit" class="text-slate-400 hover:text-amber-600 text-xs px-2 py-1 rounded transition">Cambiar Estado</button>
                </form>
            </td>
        </tr>
    """
            for c in categories
        ]
    )

    return f"""
    <div class="grid grid-cols-1 lg:grid-cols-3 gap-6">
        <div class="bg-white p-6 rounded-2xl shadow-sm border border-slate-200">
            <h2 class="text-base font-bold text-slate-900 mb-1">Nueva Categoría</h2>
            <p class="text-xs text-slate-500 mb-4">Organiza los sectores del centro comercial.</p>
            <form action="/admin/categories/save" method="POST" class="space-y-3">
                <div>
                    <label class="block text-xs font-bold text-slate-700 mb-1">Nombre</label>
                    <input type="text" name="name" required class="w-full bg-slate-50 border border-slate-200 rounded-xl px-3 py-2 text-xs outline-none">
                </div>
                <div>
                    <label class="block text-xs font-bold text-slate-700 mb-1">Slug</label>
                    <input type="text" name="slug" required class="w-full bg-slate-50 border border-slate-200 rounded-xl px-3 py-2 text-xs outline-none">
                </div>
                <div class="grid grid-cols-2 gap-2">
                    <div>
                        <label class="block text-xs font-bold text-slate-700 mb-1">Icono (FontAwesome)</label>
                        <input type="text" name="icon" class="w-full bg-slate-50 border border-slate-200 rounded-xl px-3 py-2 text-xs outline-none">
                    </div>
                    <div>
                        <label class="block text-xs font-bold text-slate-700 mb-1">Orden</label>
                        <input type="number" name="display_order" required class="w-full bg-slate-50 border border-slate-200 rounded-xl px-3 py-2 text-xs outline-none">
                    </div>
                </div>
                <div>
                    <label class="block text-xs font-bold text-slate-700 mb-1">Descripción</label>
                    <textarea name="description" rows="2" class="w-full bg-slate-50 border border-slate-200 rounded-xl px-3 py-2 text-xs outline-none"></textarea>
                </div>
                <button type="submit" class="w-full bg-amber-600 hover:bg-amber-700 text-white font-bold text-xs py-3 rounded-xl transition shadow-md">
                    Guardar Categoría
                </button>
            </form>
        </div>
        <div class="lg:col-span-2 bg-white p-6 rounded-2xl shadow-sm border border-slate-200">
            <h2 class="text-base font-bold text-slate-900 mb-1">Listado de Categorías</h2>
            <p class="text-xs text-slate-500 mb-4">Estructura general de rubros.</p>
            <div class="overflow-x-auto">
                <table class="w-full text-left border-collapse">
                    <thead>
                        <tr class="bg-slate-50 text-slate-500 text-[11px] uppercase font-bold border-b border-slate-200">
                            <th class="p-3">Categoría</th>
                            <th class="p-3">Slug</th>
                            <th class="p-3">Descripción</th>
                            <th class="p-3 text-center">Orden</th>
                            <th class="p-3">Estado</th>
                            <th class="p-3 text-right">Acción</th>
                        </tr>
                    </thead>
                    <tbody>
                        {rows}
                    </tbody>
                </table>
            </div>
        </div>
    </div>
    """