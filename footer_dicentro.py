import json
import os
from html import escape
from typing import Any, Dict, List
from fastapi.responses import HTMLResponse
from modules.db_connection import get_db_connection


def _load_db_config() -> Dict[str, str]:
    conn = get_db_connection()
    if not conn:
        return {}
    try:
        with conn.cursor() as cur:
            cur.execute("SELECT key, value FROM site_config;")
            rows = cur.fetchall() or []
            return {
                str(r["key"]).strip(): "" if r["value"] is None else str(r["value"]).strip()
                for r in rows
                if r.get("key")
            }
    except Exception:
        return {}
    finally:
        conn.close()


def _get_val(env_key: str, db_cfg: Dict[str, str], *alt_keys: str) -> str:
    env_val = os.getenv(env_key, "").strip()
    if env_val:
        return env_val
    for k in (env_key, *alt_keys):
        if k in db_cfg and db_cfg[k]:
            return db_cfg[k]
    return ""


def _parse_json_list(raw: str) -> List[Dict[str, Any]]:
    if not raw:
        return []
    try:
        parsed = json.loads(raw)
        if isinstance(parsed, list):
            return [item for item in parsed if isinstance(item, dict)]
    except Exception:
        pass
    return []


def get_footer_data() -> Dict[str, Any]:
    db_cfg = _load_db_config()

    nombre = _get_val("NOMBRE_EMPRESA", db_cfg, "nombre_empresa", "site_name")
    descripcion = _get_val("FOOTER_DESCRIPCION", db_cfg, "footer_descripcion", "about")
    direccion = _get_val("DIRECCION_EMPRESA", db_cfg, "direccion_empresa", "address")
    telefono = _get_val("TELEFONO_WHATSAPP", db_cfg, "telefono_whatsapp", "phone")
    correo = _get_val("CORREO_EMPRESA", db_cfg, "correo_empresa", "email")
    horario = _get_val("HORARIO_EMPRESA", db_cfg, "horario_empresa", "hours")
    copyright_text = _get_val("COPYRIGHT_TEXT", db_cfg, "copyright_text", "copyright")
    admin_url = _get_val("ADMIN_PANEL_URL", db_cfg, "admin_panel_url")

    instagram = _get_val("INSTAGRAM_URL", db_cfg, "instagram_url")
    facebook = _get_val("FACEBOOK_URL", db_cfg, "facebook_url")
    tiktok = _get_val("TIKTOK_URL", db_cfg, "tiktok_url")
    whatsapp = _get_val("WHATSAPP_LINK", db_cfg, "whatsapp_link")

    if not whatsapp and telefono:
        digits = "".join(ch for ch in telefono if ch.isdigit())
        if digits:
            whatsapp = f"https://wa.me/{digits}"

    socials: List[Dict[str, str]] = []
    if instagram:
        socials.append({"name": "Instagram", "url": instagram, "icon": "fa-instagram", "hover": "hover:bg-amber-600"})
    if facebook:
        socials.append({"name": "Facebook", "url": facebook, "icon": "fa-facebook-f", "hover": "hover:bg-amber-600"})
    if tiktok:
        socials.append({"name": "TikTok", "url": tiktok, "icon": "fa-tiktok", "hover": "hover:bg-amber-600"})
    if whatsapp:
        socials.append({"name": "WhatsApp", "url": whatsapp, "icon": "fa-whatsapp", "hover": "hover:bg-emerald-600"})

    col1_title = _get_val("FOOTER_COL_1_TITLE", db_cfg, "footer_col_1_title")
    col2_title = _get_val("FOOTER_COL_2_TITLE", db_cfg, "footer_col_2_title")
    col3_title = _get_val("FOOTER_COL_3_TITLE", db_cfg, "footer_col_3_title")
    col4_title = _get_val("FOOTER_COL_4_TITLE", db_cfg, "footer_col_4_title")
    admin_label = _get_val("ADMIN_PANEL_LABEL", db_cfg, "admin_panel_label")

    nav_links_raw = _get_val("FOOTER_NAV_LINKS", db_cfg, "footer_nav_links")
    legal_items_raw = _get_val("FOOTER_LEGAL_ITEMS", db_cfg, "footer_legal_items")

    nav_links = _parse_json_list(nav_links_raw)
    legal_items = _parse_json_list(legal_items_raw)

    tel_href = "".join(ch for ch in telefono if ch.isdigit() or ch == "+")
    badge_letter = nombre[0].upper() if nombre else ""

    return {
        "nombre": nombre,
        "badge_letter": badge_letter,
        "descripcion": descripcion,
        "direccion": direccion,
        "telefono": telefono,
        "tel_href": tel_href,
        "correo": correo,
        "horario": horario,
        "copyright": copyright_text,
        "admin_url": admin_url,
        "admin_label": admin_label,
        "col1_title": col1_title,
        "col2_title": col2_title,
        "col3_title": col3_title,
        "col4_title": col4_title,
        "socials": socials,
        "nav_links": nav_links,
        "legal_items": legal_items,
    }


def _col_heading(title: str) -> str:
    if not title:
        return ""
    return f"""
    <h3 class="text-sm font-extrabold uppercase tracking-wider text-white flex items-center gap-2">
        <span class="w-1 h-4 bg-rose-500 rounded-full inline-block"></span>
        <span>{escape(title)}</span>
    </h3>
    """


def render_footer_dicentro() -> str:
    data = get_footer_data()

    e_nombre = escape(data["nombre"])
    e_badge = escape(data["badge_letter"])
    e_desc = escape(data["descripcion"])
    e_dir = escape(data["direccion"])
    e_tel = escape(data["telefono"])
    e_tel_href = escape(data["tel_href"])
    e_correo = escape(data["correo"])
    e_horario = escape(data["horario"])
    e_copy = escape(data["copyright"])
    e_admin_url = escape(data["admin_url"])
    e_admin_label = escape(data["admin_label"])

    socials_html = "".join(
        f"""
        <a href="{escape(s['url'])}" target="_blank" rel="noopener noreferrer" aria-label="{escape(s['name'])}"
            class="w-9 h-9 rounded-full bg-slate-800/90 {escape(s['hover'])} text-white flex items-center justify-center transition">
            <i class="fa-brands {escape(s['icon'])} text-sm"></i>
        </a>
        """
        for s in data["socials"]
    )

    nav_items_html = "".join(
        f'<li><a href="{escape(str(item.get("url", "")))}" class="hover:text-amber-400 transition">{escape(str(item.get("label", "")))}</a></li>'
        for item in data["nav_links"]
        if item.get("label") and item.get("url")
    )

    legal_items = data["legal_items"]
    legal_list_html = "".join(
        f"""
        <li>
            <button type="button" onclick="openDicentroFooterModal({idx})" class="hover:text-amber-400 transition text-left cursor-pointer">
                {escape(str(item.get("title", "")))}
            </button>
        </li>
        """
        for idx, item in enumerate(legal_items)
        if item.get("title")
    )

    brand_block = ""
    if e_badge or e_nombre:
        badge_box = (
            f"""
            <div class="w-8 h-8 bg-amber-600 rounded-lg flex items-center justify-center text-white font-black text-lg leading-none shrink-0">
                {e_badge}
            </div>
            """
            if e_badge
            else ""
        )
        name_box = (
            f"""
            <span class="text-base sm:text-lg font-extrabold tracking-wide text-white uppercase">
                {e_nombre}
            </span>
            """
            if e_nombre
            else ""
        )
        brand_block = f"""
        <div class="flex items-center gap-3">
            {badge_box}
            {name_box}
        </div>
        """

    col1_parts = [p for p in [
        _col_heading(data["col1_title"]),
        brand_block,
        f'<p class="text-xs sm:text-sm text-slate-300/90 leading-relaxed">{e_desc}</p>' if e_desc else "",
        f'<div class="flex items-center gap-2.5 pt-1">{socials_html}</div>' if socials_html else "",
    ] if p]

    col2_parts = [p for p in [
        _col_heading(data["col2_title"]),
        f'<ul class="space-y-2.5 text-xs sm:text-sm text-slate-200">{nav_items_html}</ul>' if nav_items_html else "",
    ] if p]

    col3_parts = [p for p in [
        _col_heading(data["col3_title"]),
        f'<ul class="space-y-2.5 text-xs sm:text-sm text-slate-200">{legal_list_html}</ul>' if legal_list_html else "",
    ] if p]

    contact_rows = [r for r in [
        f'<p class="flex items-start gap-2.5"><i class="fa-solid fa-location-dot text-rose-500 mt-1 shrink-0"></i><span>{e_dir}</span></p>' if e_dir else "",
        f'<a href="tel:{e_tel_href}" class="flex items-center gap-2.5 hover:text-amber-400 transition"><i class="fa-solid fa-phone text-emerald-500 shrink-0"></i><span>{e_tel}</span></a>' if e_tel and e_tel_href else "",
        f'<a href="mailto:{e_correo}" class="flex items-center gap-2.5 hover:text-amber-400 transition break-all"><i class="fa-solid fa-envelope text-sky-400 shrink-0"></i><span>{e_correo}</span></a>' if e_correo else "",
        f'<p class="flex items-start gap-2.5 text-xs text-slate-400 pt-0.5"><i class="fa-regular fa-clock text-amber-400 mt-0.5 shrink-0"></i><span>{e_horario}</span></p>' if e_horario else "",
    ] if r]

    col4_parts = [p for p in [
        _col_heading(data["col4_title"]),
        f'<div class="space-y-2.5 text-xs sm:text-sm text-slate-200">{"".join(contact_rows)}</div>' if contact_rows else "",
    ] if p]

    columns = [
        f'<div class="space-y-4">{"".join(parts)}</div>'
        for parts in [col1_parts, col2_parts, col3_parts, col4_parts]
        if parts
    ]
    grid_html = f'<div class="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-10 items-start">{"".join(columns)}</div>' if columns else ""

    bottom_links: List[str] = []
    for idx, item in enumerate(legal_items[:2]):
        if item.get("title"):
            bottom_links.append(
                f'<button type="button" onclick="openDicentroFooterModal({idx})" class="hover:text-white transition cursor-pointer">{escape(str(item["title"]))}</button>'
            )
    if e_admin_url and e_admin_label:
        bottom_links.append(
            f'<a href="{e_admin_url}" class="text-amber-400 hover:text-amber-300 font-semibold transition">{e_admin_label}</a>'
        )

    bottom_right_html = f'<div class="flex items-center gap-4">{"<span>•</span>".join(bottom_links)}</div>' if bottom_links else ""
    copy_html = f"<p>{e_copy}</p>" if e_copy else ""

    bottom_bar_html = ""
    if copy_html or bottom_right_html:
        bottom_bar_html = f"""
        <div class="mt-10 pt-5 border-t border-slate-800/80 flex flex-col sm:flex-row items-center justify-between gap-3 text-xs text-slate-400">
            {copy_html}
            {bottom_right_html}
        </div>
        """

    serialized_legal = json.dumps(legal_items, ensure_ascii=False).replace("</", "<\\/")

    return f"""
    <footer id="contacto" class="bg-[#080d1a] text-slate-300 border-t border-slate-800/80 w-full mt-auto">
        <div class="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-12">
            {grid_html}
            {bottom_bar_html}
        </div>
    </footer>

    <div id="dicentroFooterModal" class="fixed inset-0 z-50 hidden bg-slate-950/75 items-center justify-center p-4 overflow-y-auto" onclick="if (event.target === this) closeDicentroFooterModal();">
        <div class="bg-white text-slate-800 rounded-2xl border border-slate-200 shadow-2xl w-full max-w-xl p-6 space-y-4">
            <div class="flex items-center justify-between gap-3 border-b border-slate-100 pb-3">
                <h3 id="dicentro-footer-modal-title" class="text-base sm:text-lg font-extrabold text-slate-900"></h3>
                <button type="button" onclick="closeDicentroFooterModal()" aria-label="Cerrar" class="w-8 h-8 rounded-lg bg-slate-100 hover:bg-slate-200 text-slate-600 flex items-center justify-center transition cursor-pointer">
                    <i class="fa-solid fa-xmark text-xs"></i>
                </button>
            </div>
            <div id="dicentro-footer-modal-body" class="text-xs sm:text-sm text-slate-600 space-y-2.5 leading-relaxed max-h-[60vh] overflow-y-auto"></div>
            <div class="flex justify-end pt-2">
                <button type="button" onclick="closeDicentroFooterModal()" class="bg-slate-900 hover:bg-amber-600 text-white font-bold text-xs px-5 py-2.5 rounded-xl transition cursor-pointer">Cerrar</button>
            </div>
        </div>
    </div>

    <script>
        window.__DICENTRO_FOOTER_LEGAL__ = {serialized_legal};

        function openDicentroFooterModal(index) {{
            const modal = document.getElementById("dicentroFooterModal");
            const titleEl = document.getElementById("dicentro-footer-modal-title");
            const bodyEl = document.getElementById("dicentro-footer-modal-body");
            const list = window.__DICENTRO_FOOTER_LEGAL__ || [];
            const item = list[index];
            if (!item || !modal || !titleEl || !bodyEl) return;

            titleEl.textContent = item.title || "";
            bodyEl.innerHTML = item.html || item.text || "";
            modal.classList.remove("hidden");
            modal.classList.add("flex");
        }}

        function closeDicentroFooterModal() {{
            const modal = document.getElementById("dicentroFooterModal");
            if (!modal) return;
            modal.classList.add("hidden");
            modal.classList.remove("flex");
        }}
    </script>
    """


async def footer_html_response() -> HTMLResponse:
    return HTMLResponse(content=render_footer_dicentro())
