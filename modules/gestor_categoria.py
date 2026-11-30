import html
import json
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


@router.post("/update/{cat_id}")
async def update_category(
    cat_id: int,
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
    if not conn:
        return RedirectResponse(url="/admin?tab=categorias&error=Error+de+conexion+a+base+de+datos", status_code=303)

    try:
        with conn.cursor() as cur:
            cur.execute("SELECT id, icon FROM categories WHERE id = %s;", (cat_id,))
            existing = cur.fetchone()
            if not existing:
                return RedirectResponse(url="/admin?tab=categorias&error=Categoria+no+encontrada", status_code=303)

            final_icon = clean_icon if clean_icon is not None else (existing.get("icon") if isinstance(existing, dict) else None)
            cur.execute(
                """
                UPDATE categories
                SET name = %s,
                    slug = %s,
                    icon = %s,
                    description = %s,
                    display_order = %s
                WHERE id = %s;
                """,
                (
                    clean_name,
                    clean_slug,
                    final_icon,
                    (description or "").strip() or None,
                    display_order,
                    cat_id,
                ),
            )
        conn.commit()
        return RedirectResponse(url="/admin?tab=categorias&success=Categoria+actualizada", status_code=303)
    except Exception as e:
        conn.rollback()
        print(f"Error actualizando categoría: {e}")
        return RedirectResponse(url="/admin?tab=categorias&error=No+se+pudo+actualizar+la+categoria", status_code=303)
    finally:
        conn.close()


@router.post("/delete/{cat_id}")
async def delete_category(cat_id: int, request: Request):
    if not _is_authenticated(request):
        return RedirectResponse(url="/admin", status_code=303)

    conn = get_db_connection()
    if not conn:
        return RedirectResponse(url="/admin?tab=categorias&error=Error+de+conexion+a+base+de+datos", status_code=303)

    try:
        with conn.cursor() as cur:
            cur.execute("SELECT COUNT(*) AS total FROM stores WHERE category_id = %s;", (cat_id,))
            row = cur.fetchone()
            linked_stores = int(row["total"] if isinstance(row, dict) else row[0])
            if linked_stores > 0:
                return RedirectResponse(
                    url="/admin?tab=categorias&error=No+se+puede+eliminar:+hay+locales+asociados",
                    status_code=303,
                )

            cur.execute("DELETE FROM categories WHERE id = %s;", (cat_id,))
        conn.commit()
        return RedirectResponse(url="/admin?tab=categorias&success=Categoria+eliminada", status_code=303)
    except Exception as e:
        conn.rollback()
        print(f"Error eliminando categoría: {e}")
        return RedirectResponse(url="/admin?tab=categorias&error=No+se+pudo+eliminar+la+categoria", status_code=303)
    finally:
        conn.close()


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

    payload_list = []
    rows_html = []

    for c in categories:
        cid = int(c["id"])
        payload_list.append(
            {
                "id": cid,
                "name": c.get("name") or "",
                "slug": c.get("slug") or "",
                "icon": c.get("icon") or "",
                "description": c.get("description") or "",
                "display_order": int(c.get("display_order") or 1),
            }
        )

        safe_name = html.escape(str(c.get("name") or ""))
        safe_slug = html.escape(str(c.get("slug") or ""))
        safe_desc = html.escape(str(c.get("description") or ""))
        safe_icon = html.escape(str(c.get("icon") or ""))
        icon_html = f'<i class="fa-solid {safe_icon} text-amber-600 mr-2"></i>' if safe_icon else ""
        status_badge = (
            "<span class='px-2 py-0.5 rounded text-[10px] font-bold bg-emerald-100 text-emerald-800 whitespace-nowrap'>Activa</span>"
            if c.get("is_active")
            else "<span class='px-2 py-0.5 rounded text-[10px] font-bold bg-rose-100 text-rose-800 whitespace-nowrap'>Inactiva</span>"
        )

        rows_html.append(
            f"""
            <tr class="border-b border-slate-100 text-xs hover:bg-slate-50/70">
                <td class="p-3 font-bold text-slate-900">
                    {icon_html}{safe_name}
                </td>
                <td class="p-3 text-slate-500 font-mono">{safe_slug}</td>
                <td class="p-3 text-slate-600">{safe_desc}</td>
                <td class="p-3 text-center">{c.get('display_order')}</td>
                <td class="p-3">{status_badge}</td>
                <td class="p-3 text-right whitespace-nowrap">
                    <div class="inline-flex items-center justify-end gap-1.5">
                        <button type="button" onclick="openEditCategoryModal({cid})" title="Editar categoría"
                            class="w-7 h-7 rounded-lg bg-amber-50 text-amber-700 hover:bg-amber-600 hover:text-white transition inline-flex items-center justify-center">
                            <i class="fa-solid fa-pencil text-[11px]"></i>
                        </button>
                        <form action="/admin/categories/toggle/{cid}" method="POST" class="inline">
                            <button type="submit" title="Cambiar estado"
                                class="text-slate-500 hover:text-amber-700 text-[11px] font-semibold px-2 py-1 rounded-lg hover:bg-slate-100 transition">
                                Estado
                            </button>
                        </form>
                        <form action="/admin/categories/delete/{cid}" method="POST" class="inline" onsubmit="return confirm('¿Eliminar esta categoría?');">
                            <button type="submit" title="Eliminar categoría"
                                class="w-7 h-7 rounded-lg bg-rose-50 text-rose-600 hover:bg-rose-600 hover:text-white transition inline-flex items-center justify-center">
                                <i class="fa-solid fa-trash-can text-[11px]"></i>
                            </button>
                        </form>
                    </div>
                </td>
            </tr>
            """
        )

    categories_json = json.dumps(payload_list, ensure_ascii=False).replace("</", "<\\/")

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
                        <input type="text" name="icon" placeholder="fa-store" class="w-full bg-slate-50 border border-slate-200 rounded-xl px-3 py-2 text-xs outline-none">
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
            <p class="text-xs text-slate-500 mb-4">Edita o elimina categorías desde las acciones.</p>
            <div class="overflow-x-auto">
                <table class="w-full text-left border-collapse">
                    <thead>
                        <tr class="bg-slate-50 text-slate-500 text-[11px] uppercase font-bold border-b border-slate-200">
                            <th class="p-3">Categoría</th>
                            <th class="p-3">Slug</th>
                            <th class="p-3">Descripción</th>
                            <th class="p-3 text-center">Orden</th>
                            <th class="p-3">Estado</th>
                            <th class="p-3 text-right">Acciones</th>
                        </tr>
                    </thead>
                    <tbody>
                        {''.join(rows_html)}
                    </tbody>
                </table>
            </div>
        </div>
    </div>

    <div id="editCategoryModal" class="fixed inset-0 z-50 hidden bg-slate-950/60 backdrop-blur-xs items-center justify-center p-4 overflow-y-auto">
        <div class="bg-white rounded-2xl border border-slate-200 shadow-2xl w-full max-w-lg p-6 space-y-4">
            <div class="flex items-center justify-between border-b border-slate-100 pb-3">
                <div>
                    <h3 class="text-base font-extrabold text-slate-900">Editar Categoría</h3>
                    <p class="text-xs text-slate-500">Modifica nombre, slug, ícono, orden o descripción.</p>
                </div>
                <button type="button" onclick="closeEditCategoryModal()" class="w-8 h-8 rounded-lg text-slate-400 hover:bg-slate-100 hover:text-slate-700 flex items-center justify-center">
                    <i class="fa-solid fa-xmark"></i>
                </button>
            </div>

            <form id="editCategoryForm" method="POST" class="space-y-3">
                <div>
                    <label class="block text-xs font-bold text-slate-700 mb-1">Nombre</label>
                    <input type="text" id="edit_cat_name" name="name" required class="w-full bg-slate-50 border border-slate-200 rounded-xl px-3 py-2 text-xs outline-none">
                </div>
                <div>
                    <label class="block text-xs font-bold text-slate-700 mb-1">Slug</label>
                    <input type="text" id="edit_cat_slug" name="slug" required class="w-full bg-slate-50 border border-slate-200 rounded-xl px-3 py-2 text-xs outline-none">
                </div>
                <div class="grid grid-cols-2 gap-2">
                    <div>
                        <label class="block text-xs font-bold text-slate-700 mb-1">Icono (FontAwesome)</label>
                        <input type="text" id="edit_cat_icon" name="icon" placeholder="fa-store" class="w-full bg-slate-50 border border-slate-200 rounded-xl px-3 py-2 text-xs outline-none">
                    </div>
                    <div>
                        <label class="block text-xs font-bold text-slate-700 mb-1">Orden</label>
                        <input type="number" id="edit_cat_order" name="display_order" required class="w-full bg-slate-50 border border-slate-200 rounded-xl px-3 py-2 text-xs outline-none">
                    </div>
                </div>
                <div>
                    <label class="block text-xs font-bold text-slate-700 mb-1">Descripción</label>
                    <textarea id="edit_cat_desc" name="description" rows="2" class="w-full bg-slate-50 border border-slate-200 rounded-xl px-3 py-2 text-xs outline-none"></textarea>
                </div>

                <div class="flex items-center justify-end gap-2 pt-3 border-t border-slate-100">
                    <button type="button" onclick="closeEditCategoryModal()" class="px-4 py-2.5 rounded-xl border border-slate-200 text-xs font-bold text-slate-600 hover:bg-slate-50">
                        Cancelar
                    </button>
                    <button type="submit" class="px-5 py-2.5 rounded-xl bg-amber-600 hover:bg-amber-700 text-white text-xs font-bold shadow-md">
                        Guardar Cambios
                    </button>
                </div>
            </form>
        </div>
    </div>

    <script>
        const ADMIN_CATEGORIES_DATA = {categories_json};

        function openEditCategoryModal(catId) {{
            const cat = ADMIN_CATEGORIES_DATA.find(item => Number(item.id) === Number(catId));
            if (!cat) return;

            const modal = document.getElementById("editCategoryModal");
            const form = document.getElementById("editCategoryForm");
            form.action = `/admin/categories/update/${{cat.id}}`;

            document.getElementById("edit_cat_name").value = cat.name || "";
            document.getElementById("edit_cat_slug").value = cat.slug || "";
            document.getElementById("edit_cat_icon").value = cat.icon || "";
            document.getElementById("edit_cat_order").value = cat.display_order || 1;
            document.getElementById("edit_cat_desc").value = cat.description || "";

            modal.classList.remove("hidden");
            modal.classList.add("flex");
        }}

        function closeEditCategoryModal() {{
            const modal = document.getElementById("editCategoryModal");
            modal.classList.add("hidden");
            modal.classList.remove("flex");
        }}
    </script>
    """