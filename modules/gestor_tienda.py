import html
import json
import os
from fastapi import APIRouter, File, Form, Request, UploadFile
from fastapi.responses import RedirectResponse
from modules.db_connection import get_db_connection
from modules.r2_manager import delete_from_r2, upload_to_r2

router = APIRouter(prefix="/admin/stores", tags=["Gestión de Tiendas"])

MEDIA_KEYS = ("main_photo", "photo_1", "photo_2", "photo_3", "photo_4", "photo_5", "video_file")
MEDIA_LABELS = {
    "main_photo": "Foto Principal",
    "photo_1": "Foto Adicional 1",
    "photo_2": "Foto Adicional 2",
    "photo_3": "Foto Adicional 3",
    "photo_4": "Foto Adicional 4",
    "photo_5": "Foto Adicional 5",
    "video_file": "Video Institucional",
}


def _get_folder(env_key: str) -> str:
    folder = os.getenv(env_key, "").strip()
    if not folder:
        raise RuntimeError(f"Falta la variable de entorno obligatoria: {env_key}")
    return folder


def _get_floor_levels() -> list[str]:
    raw = os.getenv("STORE_FLOOR_LEVELS", "").strip()
    if not raw:
        return ["Planta Baja", "Planta Alta"]
    return [item.strip() for item in raw.split(",") if item.strip()]


def _ensure_media_captions_table(cur) -> None:
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS store_media_captions (
            id SERIAL PRIMARY KEY,
            store_id INTEGER NOT NULL REFERENCES stores(id) ON DELETE CASCADE,
            media_key VARCHAR(32) NOT NULL,
            caption TEXT NOT NULL DEFAULT '',
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            UNIQUE (store_id, media_key)
        );
        """
    )


def _upsert_captions(cur, store_db_id: int, captions_map: dict[str, str]) -> None:
    _ensure_media_captions_table(cur)
    for key in MEDIA_KEYS:
        text_val = (captions_map.get(key) or "").strip()
        cur.execute(
            """
            INSERT INTO store_media_captions (store_id, media_key, caption, updated_at)
            VALUES (%s, %s, %s, CURRENT_TIMESTAMP)
            ON CONFLICT (store_id, media_key) DO UPDATE SET
                caption = EXCLUDED.caption,
                updated_at = CURRENT_TIMESTAMP;
            """,
            (store_db_id, key, text_val),
        )


def _load_all_captions(cur) -> dict[int, dict[str, str]]:
    _ensure_media_captions_table(cur)
    cur.execute("SELECT store_id, media_key, caption FROM store_media_captions;")
    result: dict[int, dict[str, str]] = {}
    for row in cur.fetchall():
        sid = row["store_id"] if isinstance(row, dict) else row[0]
        mkey = row["media_key"] if isinstance(row, dict) else row[1]
        cap = row["caption"] if isinstance(row, dict) else row[2]
        result.setdefault(int(sid), {})[str(mkey)] = str(cap or "")
    return result


def _extract_captions_from_form(form) -> dict[str, str]:
    captions: dict[str, str] = {}
    for key in MEDIA_KEYS:
        raw = form.get(f"{key}_caption")
        captions[key] = raw.strip() if isinstance(raw, str) else ""
    return captions


def _es_oficina_admin(row: dict) -> bool:
    slug = str(row.get("cat_slug") or "").strip().lower()
    cat_name = str(row.get("cat_name") or "").strip().lower()
    local_num = str(row.get("local_number") or "").strip().lower()
    sid_slug = str(row.get("store_id") or "").strip().lower()
    return (
        slug in ("oficina", "oficinas")
        or cat_name in ("oficina", "oficinas")
        or local_num.startswith("oficina")
        or sid_slug.startswith("oficina-")
    )


@router.post("/save")
async def save_store(
    request: Request,
    store_id: str = Form(...),
    name: str = Form(...),
    local_number: str = Form(...),
    floor_level: str = Form(...),
    category_id: str = Form(None),
    description: str = Form(""),
    hours: str = Form("Lun-Sáb 09:00-20:00 | Dom 10:00-18:00"),
    whatsapp: str = Form(""),
    main_photo: UploadFile = File(None),
    photo_1: UploadFile = File(None),
    photo_2: UploadFile = File(None),
    photo_3: UploadFile = File(None),
    photo_4: UploadFile = File(None),
    photo_5: UploadFile = File(None),
    video_file: UploadFile = File(None),
):
    form = await request.form()
    captions_map = _extract_captions_from_form(form)

    logos_folder = _get_folder("R2_FOLDER_STORE_LOGOS")
    gallery_folder = _get_folder("R2_FOLDER_STORE_GALLERY")
    videos_folder = _get_folder("R2_FOLDER_STORE_VIDEOS")

    main_url = await upload_to_r2(main_photo, folder=logos_folder)
    p1_url = await upload_to_r2(photo_1, folder=gallery_folder)
    p2_url = await upload_to_r2(photo_2, folder=gallery_folder)
    p3_url = await upload_to_r2(photo_3, folder=gallery_folder)
    p4_url = await upload_to_r2(photo_4, folder=gallery_folder)
    p5_url = await upload_to_r2(photo_5, folder=gallery_folder)
    vid_url = await upload_to_r2(video_file, folder=videos_folder)

    uploaded_urls = [u for u in (main_url, p1_url, p2_url, p3_url, p4_url, p5_url, vid_url) if u]

    conn = get_db_connection()
    if not conn:
        for url in uploaded_urls:
            delete_from_r2(url)
        return RedirectResponse(url="/admin?tab=tiendas&error=Error+de+conexion+a+base+de+datos", status_code=303)

    clean_slug = (store_id or "").strip()
    clean_name = (name or "").strip()
    clean_local = (local_number or "").strip()
    clean_floor = (floor_level or "").strip()
    clean_desc = (description or "").strip()
    clean_hours = (hours or "").strip() or "Lun-Sáb 09:00-20:00 | Dom 10:00-18:00"
    clean_wa = (whatsapp or "").strip() or None
    cat_val = int(category_id) if category_id and category_id.isdigit() else None

    try:
        with conn.cursor() as cur:
            cur.execute(
                """
                INSERT INTO stores (
                    store_id, name, local_number, floor_level, category_id, description,
                    hours, whatsapp, logo_url, photo_1, photo_2, photo_3, photo_4, photo_5, video_url, is_active
                )
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, TRUE)
                ON CONFLICT (store_id) DO UPDATE SET
                    name = EXCLUDED.name,
                    local_number = EXCLUDED.local_number,
                    floor_level = EXCLUDED.floor_level,
                    category_id = EXCLUDED.category_id,
                    description = EXCLUDED.description,
                    hours = COALESCE(NULLIF(EXCLUDED.hours, ''), stores.hours),
                    whatsapp = EXCLUDED.whatsapp,
                    logo_url = COALESCE(EXCLUDED.logo_url, stores.logo_url),
                    photo_1 = COALESCE(EXCLUDED.photo_1, stores.photo_1),
                    photo_2 = COALESCE(EXCLUDED.photo_2, stores.photo_2),
                    photo_3 = COALESCE(EXCLUDED.photo_3, stores.photo_3),
                    photo_4 = COALESCE(EXCLUDED.photo_4, stores.photo_4),
                    photo_5 = COALESCE(EXCLUDED.photo_5, stores.photo_5),
                    video_url = COALESCE(EXCLUDED.video_url, stores.video_url)
                RETURNING id;
                """,
                (
                    clean_slug,
                    clean_name,
                    clean_local,
                    clean_floor,
                    cat_val,
                    clean_desc,
                    clean_hours,
                    clean_wa,
                    main_url,
                    p1_url,
                    p2_url,
                    p3_url,
                    p4_url,
                    p5_url,
                    vid_url,
                ),
            )
            row = cur.fetchone()
            db_id = row["id"] if isinstance(row, dict) else row[0]
            _upsert_captions(cur, int(db_id), captions_map)
        conn.commit()
        return RedirectResponse(url="/admin?tab=tiendas&success=Tienda+guardada+correctamente", status_code=303)
    except Exception as e:
        conn.rollback()
        for url in uploaded_urls:
            delete_from_r2(url)
        print(f"ERROR AL GUARDAR TIENDA: {e}")
        return RedirectResponse(url="/admin?tab=tiendas&error=No+se+pudo+guardar+la+tienda", status_code=303)
    finally:
        conn.close()


@router.post("/update/{store_db_id}")
async def update_store(
    store_db_id: int,
    request: Request,
    store_id: str = Form(""),
    name: str = Form(...),
    local_number: str = Form(...),
    floor_level: str = Form(...),
    category_id: str = Form(None),
    description: str = Form(""),
    hours: str = Form("Lun-Sáb 09:00-20:00 | Dom 10:00-18:00"),
    whatsapp: str = Form(""),
    main_photo: UploadFile = File(None),
    photo_1: UploadFile = File(None),
    photo_2: UploadFile = File(None),
    photo_3: UploadFile = File(None),
    photo_4: UploadFile = File(None),
    photo_5: UploadFile = File(None),
    video_file: UploadFile = File(None),
):
    form = await request.form()
    captions_map = _extract_captions_from_form(form)

    conn = get_db_connection()
    if not conn:
        return RedirectResponse(url="/admin?tab=tiendas&error=Error+de+conexion+a+base+de+datos", status_code=303)

    try:
        with conn.cursor() as cur:
            cur.execute("SELECT * FROM stores WHERE id = %s;", (store_db_id,))
            existing = cur.fetchone()
            if not existing:
                return RedirectResponse(url="/admin?tab=tiendas&error=Tienda+no+encontrada", status_code=303)

        logos_folder = _get_folder("R2_FOLDER_STORE_LOGOS")
        gallery_folder = _get_folder("R2_FOLDER_STORE_GALLERY")
        videos_folder = _get_folder("R2_FOLDER_STORE_VIDEOS")

        uploads_spec = [
            ("main_photo", "logo_url", main_photo, logos_folder),
            ("photo_1", "photo_1", photo_1, gallery_folder),
            ("photo_2", "photo_2", photo_2, gallery_folder),
            ("photo_3", "photo_3", photo_3, gallery_folder),
            ("photo_4", "photo_4", photo_4, gallery_folder),
            ("photo_5", "photo_5", photo_5, gallery_folder),
            ("video_file", "video_url", video_file, videos_folder),
        ]

        resolved_urls: dict[str, str | None] = {}
        newly_uploaded: list[str] = []
        old_to_delete: list[str] = []

        for field_key, db_col, file_obj, folder_name in uploads_spec:
            prev_url = (existing.get(db_col) or "").strip() if isinstance(existing, dict) else ""
            remove_flag = str(form.get(f"remove_{field_key}") or "").lower() in ("1", "true", "on", "yes")
            new_url = await upload_to_r2(file_obj, folder=folder_name)

            if new_url:
                resolved_urls[db_col] = new_url
                newly_uploaded.append(new_url)
                if prev_url and prev_url != new_url:
                    old_to_delete.append(prev_url)
            elif remove_flag:
                resolved_urls[db_col] = None
                if prev_url:
                    old_to_delete.append(prev_url)
            else:
                resolved_urls[db_col] = prev_url or None

        clean_slug = (store_id or existing.get("store_id") or "").strip() or None
        clean_name = (name or "").strip()
        clean_local = (local_number or "").strip()
        clean_floor = (floor_level or "").strip()
        clean_desc = (description or "").strip()
        clean_hours = (hours or "").strip() or "Lun-Sáb 09:00-20:00 | Dom 10:00-18:00"
        clean_wa = (whatsapp or "").strip() or None
        cat_val = int(category_id) if category_id and category_id.isdigit() else None

        with conn.cursor() as cur:
            cur.execute(
                """
                UPDATE stores SET
                    store_id = COALESCE(%s, store_id),
                    name = %s,
                    local_number = %s,
                    floor_level = %s,
                    category_id = %s,
                    description = %s,
                    hours = %s,
                    whatsapp = %s,
                    logo_url = %s,
                    photo_1 = %s,
                    photo_2 = %s,
                    photo_3 = %s,
                    photo_4 = %s,
                    photo_5 = %s,
                    video_url = %s
                WHERE id = %s;
                """,
                (
                    clean_slug,
                    clean_name,
                    clean_local,
                    clean_floor,
                    cat_val,
                    clean_desc,
                    clean_hours,
                    clean_wa,
                    resolved_urls["logo_url"],
                    resolved_urls["photo_1"],
                    resolved_urls["photo_2"],
                    resolved_urls["photo_3"],
                    resolved_urls["photo_4"],
                    resolved_urls["photo_5"],
                    resolved_urls["video_url"],
                    store_db_id,
                ),
            )
            _upsert_captions(cur, store_db_id, captions_map)
        conn.commit()

        for old_url in old_to_delete:
            delete_from_r2(old_url)

        return RedirectResponse(url="/admin?tab=tiendas&success=Tienda+actualizada", status_code=303)
    except Exception as e:
        conn.rollback()
        for u in locals().get("newly_uploaded", []):
            delete_from_r2(u)
        print(f"ERROR AL ACTUALIZAR TIENDA: {e}")
        return RedirectResponse(url="/admin?tab=tiendas&error=No+se+pudo+actualizar+la+tienda", status_code=303)
    finally:
        conn.close()


@router.post("/delete/{store_db_id}")
async def delete_store(store_db_id: int):
    conn = get_db_connection()
    if not conn:
        return RedirectResponse(url="/admin?tab=tiendas&error=Error+de+conexion+a+base+de+datos", status_code=303)

    media_to_clean: list[str] = []
    try:
        with conn.cursor() as cur:
            cur.execute(
                "SELECT logo_url, photo_1, photo_2, photo_3, photo_4, photo_5, video_url FROM stores WHERE id = %s;",
                (store_db_id,),
            )
            row = cur.fetchone()
            if not row:
                return RedirectResponse(url="/admin?tab=tiendas&error=Tienda+no+encontrada", status_code=303)

            for col in ("logo_url", "photo_1", "photo_2", "photo_3", "photo_4", "photo_5", "video_url"):
                val = (row.get(col) if isinstance(row, dict) else None) or ""
                if val.strip():
                    media_to_clean.append(val.strip())

            cur.execute("DELETE FROM stores WHERE id = %s;", (store_db_id,))
        conn.commit()

        for url in media_to_clean:
            delete_from_r2(url)

        return RedirectResponse(url="/admin?tab=tiendas&success=Tienda+eliminada", status_code=303)
    except Exception as e:
        conn.rollback()
        print(f"ERROR AL ELIMINAR TIENDA: {e}")
        return RedirectResponse(url="/admin?tab=tiendas&error=No+se+pudo+eliminar+la+tienda", status_code=303)
    finally:
        conn.close()


@router.post("/toggle/{store_id}")
async def toggle_store(store_id: int):
    conn = get_db_connection()
    if conn:
        try:
            with conn.cursor() as cur:
                cur.execute("UPDATE stores SET is_active = NOT is_active WHERE id = %s;", (store_id,))
                conn.commit()
        finally:
            conn.close()
    return RedirectResponse(url="/admin?tab=tiendas", status_code=303)


def _render_create_media_inputs() -> str:
    blocks = []
    for key in MEDIA_KEYS:
        label = MEDIA_LABELS[key]
        accept = "video/*" if key == "video_file" else "image/*"
        is_main = key == "main_photo"
        label_cls = (
            "block text-xs font-bold text-amber-800 mb-1"
            if is_main or key == "video_file"
            else "block text-[11px] font-bold text-slate-700 mb-1"
        )
        blocks.append(
            f"""
            <div class="p-2.5 bg-slate-50 rounded-xl border border-slate-200 space-y-1.5">
                <label class="{label_cls}">{label}</label>
                <input type="file" name="{key}" accept="{accept}" class="w-full bg-white border border-slate-200 rounded-lg px-2 py-1 text-[11px]">
                <input type="text" name="{key}_caption" placeholder="Título o descripción de {label.lower()}..."
                    class="w-full bg-white border border-slate-200 rounded-lg px-2.5 py-1.5 text-[11px] outline-none focus:ring-2 focus:ring-amber-500">
            </div>
            """
        )
    return "\n".join(blocks)


def render_tiendas_tab():
    conn = get_db_connection()
    stores, categories = [], []
    captions_by_store: dict[int, dict[str, str]] = {}
    if conn:
        try:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    SELECT s.*, c.name AS cat_name, c.slug AS cat_slug
                    FROM stores s
                    LEFT JOIN categories c ON s.category_id = c.id
                    ORDER BY LOWER(TRIM(s.name)) ASC, s.id ASC;
                    """
                )
                stores = cur.fetchall()
                cur.execute("SELECT id, name FROM categories WHERE is_active = TRUE ORDER BY name ASC;")
                categories = cur.fetchall()
                captions_by_store = _load_all_captions(cur)
        finally:
            conn.close()

    cat_options = "".join([f'<option value="{c["id"]}">{html.escape(str(c["name"]))}</option>' for c in categories])
    floor_levels = _get_floor_levels()
    floor_options = "".join([f'<option value="{html.escape(lvl)}">{html.escape(lvl)}</option>' for lvl in floor_levels])

    payload_list = []
    for s in stores:
        sid = int(s["id"])
        scaps = captions_by_store.get(sid, {})
        is_office = _es_oficina_admin(s)
        payload_list.append(
            {
                "id": sid,
                "kind": "office" if is_office else "store",
                "store_id": s.get("store_id") or "",
                "name": s.get("name") or "",
                "local_number": s.get("local_number") or "",
                "floor_level": s.get("floor_level") or "",
                "category_id": s.get("category_id"),
                "cat_name": s.get("cat_name") or "",
                "cat_slug": s.get("cat_slug") or "",
                "description": s.get("description") or "",
                "hours": s.get("hours") or "Lun-Sáb 09:00-20:00 | Dom 10:00-18:00",
                "whatsapp": s.get("whatsapp") or "",
                "is_active": bool(s.get("is_active")),
                "logo_url": s.get("logo_url") or "",
                "photo_1": s.get("photo_1") or "",
                "photo_2": s.get("photo_2") or "",
                "photo_3": s.get("photo_3") or "",
                "photo_4": s.get("photo_4") or "",
                "photo_5": s.get("photo_5") or "",
                "video_url": s.get("video_url") or "",
                "captions": {k: scaps.get(k, "") for k in MEDIA_KEYS},
            }
        )

    stores_json = json.dumps(payload_list, ensure_ascii=False).replace("</", "<\\/")

    edit_media_fields_html = "\n".join(
        [
            f"""
            <div class="p-3 bg-slate-50 rounded-xl border border-slate-200 space-y-1.5">
                <div class="flex items-center justify-between gap-2">
                    <label class="text-xs font-bold text-slate-800">{MEDIA_LABELS[k]}</label>
                    <label class="inline-flex items-center gap-1 text-[11px] text-rose-600 font-semibold cursor-pointer">
                        <input type="checkbox" id="edit_remove_{k}" name="remove_{k}" value="1"> Quitar actual
                    </label>
                </div>
                <p id="edit_current_{k}" class="text-[11px] text-slate-500 truncate"></p>
                <input type="file" name="{k}" accept="{'video/*' if k == 'video_file' else 'image/*'}"
                    class="w-full bg-white border border-slate-200 rounded-lg px-2.5 py-1.5 text-xs">
                <input type="text" id="edit_caption_{k}" name="{k}_caption" placeholder="Título o descripción de {MEDIA_LABELS[k].lower()}..."
                    class="w-full bg-white border border-slate-200 rounded-lg px-3 py-1.5 text-xs outline-none focus:ring-2 focus:ring-amber-500">
            </div>
            """
            for k in MEDIA_KEYS
        ]
    )

    return f"""
    <div class="grid grid-cols-1 lg:grid-cols-3 gap-6">
        <div class="bg-white p-6 rounded-2xl shadow-sm border border-slate-200">
            <h2 class="text-base font-bold text-slate-900 mb-1">Registrar Tienda (Multimedia)</h2>
            <p class="text-xs text-slate-500 mb-4">Descripción del local, galería, video y título/descripción por medio.</p>

            <form action="/admin/stores/save" method="POST" enctype="multipart/form-data" class="space-y-3">
                <div class="grid grid-cols-2 gap-2">
                    <div>
                        <label class="block text-xs font-bold text-slate-700 mb-1">ID (Slug)</label>
                        <input type="text" name="store_id" required class="w-full bg-slate-50 border border-slate-200 rounded-xl px-3 py-2 text-xs outline-none">
                    </div>
                    <div>
                        <label class="block text-xs font-bold text-slate-700 mb-1">Nº Local</label>
                        <input type="text" name="local_number" required class="w-full bg-slate-50 border border-slate-200 rounded-xl px-3 py-2 text-xs outline-none">
                    </div>
                </div>
                <div>
                    <label class="block text-xs font-bold text-slate-700 mb-1">Nombre Comercial</label>
                    <input type="text" name="name" required class="w-full bg-slate-50 border border-slate-200 rounded-xl px-3 py-2 text-xs outline-none">
                </div>
                <div class="grid grid-cols-2 gap-2">
                    <div>
                        <label class="block text-xs font-bold text-slate-700 mb-1">Nivel</label>
                        <select name="floor_level" class="w-full bg-slate-50 border border-slate-200 rounded-xl px-3 py-2 text-xs outline-none">
                            {floor_options}
                        </select>
                    </div>
                    <div>
                        <label class="block text-xs font-bold text-slate-700 mb-1">Categoría</label>
                        <select name="category_id" class="w-full bg-slate-50 border border-slate-200 rounded-xl px-3 py-2 text-xs outline-none">
                            <option value="">-- Seleccionar --</option>
                            {cat_options}
                        </select>
                    </div>
                </div>
                <div>
                    <label class="block text-xs font-bold text-slate-700 mb-1">Descripción del Local</label>
                    <textarea name="description" rows="2" placeholder="Productos, servicios y especialidad del local..."
                        class="w-full bg-slate-50 border border-slate-200 rounded-xl px-3 py-2 text-xs outline-none focus:ring-2 focus:ring-amber-500"></textarea>
                </div>
                <div class="grid grid-cols-2 gap-2">
                    <div>
                        <label class="block text-xs font-bold text-slate-700 mb-1">WhatsApp</label>
                        <input type="text" name="whatsapp" placeholder="5939..." class="w-full bg-slate-50 border border-slate-200 rounded-xl px-3 py-2 text-xs outline-none">
                    </div>
                    <div>
                        <label class="block text-xs font-bold text-slate-700 mb-1">Horario</label>
                        <input type="text" name="hours" value="Lun-Sáb 09:00-20:00 | Dom 10:00-18:00" class="w-full bg-slate-50 border border-slate-200 rounded-xl px-3 py-2 text-xs outline-none">
                    </div>
                </div>

                <hr class="border-slate-100 my-2">

                <div class="space-y-2.5 max-h-[420px] overflow-y-auto pr-1">
                    {_render_create_media_inputs()}
                </div>

                <button type="submit" class="w-full bg-amber-600 hover:bg-amber-700 text-white font-bold text-xs py-3 rounded-xl transition shadow-md">
                    Guardar Tienda con Galería y Video
                </button>
            </form>
        </div>

        <div class="lg:col-span-2 bg-white p-6 rounded-2xl shadow-sm border border-slate-200">
            <div class="flex flex-col sm:flex-row sm:items-center justify-between gap-3 mb-4">
                <div>
                    <h2 class="text-base font-bold text-slate-900 mb-0.5">Directorio de Locales (A - Z)</h2>
                    <p class="text-xs text-slate-500">Filtra por tipo y edita o elimina registros directamente desde las acciones.</p>
                </div>
                <div class="flex flex-col sm:flex-row items-stretch sm:items-center gap-2">
                    <select id="admin-type-filter" onchange="filterAdminDirectory()"
                        class="bg-slate-50 border border-slate-200 rounded-xl px-3 py-2 text-xs font-bold text-slate-800 outline-none focus:ring-2 focus:ring-amber-500 cursor-pointer">
                        <option value="all" selected>Todos (A - Z)</option>
                        <option value="stores">Tiendas / Locales</option>
                        <option value="offices">Oficinas</option>
                    </select>
                    <input type="text" id="admin-directory-search" oninput="filterAdminDirectory()" placeholder="Buscar nombre o local..."
                        class="bg-slate-50 border border-slate-200 rounded-xl px-3 py-2 text-xs text-slate-800 outline-none focus:ring-2 focus:ring-amber-500 sm:w-44">
                </div>
            </div>

            <div class="overflow-x-auto">
                <table class="w-full text-left border-collapse">
                    <thead>
                        <tr class="bg-slate-50 text-slate-500 text-[11px] uppercase font-bold border-b border-slate-200">
                            <th class="p-3">Local & Marca</th>
                            <th class="p-3">Categoría</th>
                            <th class="p-3 w-28 max-w-[7rem]">WhatsApp</th>
                            <th class="p-3">Estado</th>
                            <th class="p-3 text-right">Acciones</th>
                        </tr>
                    </thead>
                    <tbody id="admin-directory-tbody"></tbody>
                </table>
                <div id="admin-directory-empty" class="hidden text-center py-8 text-xs text-slate-400">
                    No hay registros que coincidan con el filtro actual.
                </div>
            </div>
        </div>
    </div>

    <div id="editStoreModal" class="fixed inset-0 z-50 hidden bg-slate-950/60 backdrop-blur-xs items-center justify-center p-4 overflow-y-auto">
        <div class="bg-white rounded-2xl border border-slate-200 shadow-2xl w-full max-w-2xl max-h-[90vh] overflow-y-auto p-6 space-y-4">
            <div class="flex items-center justify-between border-b border-slate-100 pb-3">
                <div>
                    <h3 class="text-base font-extrabold text-slate-900">Editar Local</h3>
                    <p class="text-xs text-slate-500">Actualiza datos, descripción del local y títulos/descripciones de cada medio.</p>
                </div>
                <button type="button" onclick="closeEditStoreModal()" class="w-8 h-8 rounded-lg text-slate-400 hover:bg-slate-100 hover:text-slate-700 flex items-center justify-center">
                    <i class="fa-solid fa-xmark"></i>
                </button>
            </div>

            <form id="editStoreForm" method="POST" enctype="multipart/form-data" class="space-y-3">
                <div class="grid grid-cols-1 sm:grid-cols-3 gap-2.5">
                    <div>
                        <label class="block text-xs font-bold text-slate-700 mb-1">ID (Slug)</label>
                        <input type="text" id="edit_store_id" name="store_id" class="w-full bg-slate-50 border border-slate-200 rounded-xl px-3 py-2 text-xs outline-none">
                    </div>
                    <div>
                        <label class="block text-xs font-bold text-slate-700 mb-1">Nº Local</label>
                        <input type="text" id="edit_local_number" name="local_number" required class="w-full bg-slate-50 border border-slate-200 rounded-xl px-3 py-2 text-xs outline-none">
                    </div>
                    <div>
                        <label class="block text-xs font-bold text-slate-700 mb-1">Nombre Comercial</label>
                        <input type="text" id="edit_name" name="name" required class="w-full bg-slate-50 border border-slate-200 rounded-xl px-3 py-2 text-xs outline-none">
                    </div>
                </div>

                <div class="grid grid-cols-1 sm:grid-cols-2 gap-2.5">
                    <div>
                        <label class="block text-xs font-bold text-slate-700 mb-1">Nivel</label>
                        <select id="edit_floor_level" name="floor_level" class="w-full bg-slate-50 border border-slate-200 rounded-xl px-3 py-2 text-xs outline-none">
                            {floor_options}
                        </select>
                    </div>
                    <div>
                        <label class="block text-xs font-bold text-slate-700 mb-1">Categoría</label>
                        <select id="edit_category_id" name="category_id" class="w-full bg-slate-50 border border-slate-200 rounded-xl px-3 py-2 text-xs outline-none">
                            <option value="">-- Seleccionar --</option>
                            {cat_options}
                        </select>
                    </div>
                </div>

                <div>
                    <label class="block text-xs font-bold text-slate-700 mb-1">Descripción del Local</label>
                    <textarea id="edit_description" name="description" rows="2" class="w-full bg-slate-50 border border-slate-200 rounded-xl px-3 py-2 text-xs outline-none focus:ring-2 focus:ring-amber-500"></textarea>
                </div>

                <div class="grid grid-cols-1 sm:grid-cols-2 gap-2.5">
                    <div>
                        <label class="block text-xs font-bold text-slate-700 mb-1">WhatsApp</label>
                        <input type="text" id="edit_whatsapp" name="whatsapp" class="w-full bg-slate-50 border border-slate-200 rounded-xl px-3 py-2 text-xs outline-none">
                    </div>
                    <div>
                        <label class="block text-xs font-bold text-slate-700 mb-1">Horario</label>
                        <input type="text" id="edit_hours" name="hours" class="w-full bg-slate-50 border border-slate-200 rounded-xl px-3 py-2 text-xs outline-none">
                    </div>
                </div>

                <div class="space-y-2.5 pt-1">
                    {edit_media_fields_html}
                </div>

                <div class="flex items-center justify-end gap-2 pt-3 border-t border-slate-100">
                    <button type="button" onclick="closeEditStoreModal()" class="px-4 py-2.5 rounded-xl border border-slate-200 text-xs font-bold text-slate-600 hover:bg-slate-50">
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
        const ADMIN_STORES_DATA = {stores_json};
        const STORE_MEDIA_URL_MAP = {{
            main_photo: "logo_url",
            photo_1: "photo_1",
            photo_2: "photo_2",
            photo_3: "photo_3",
            photo_4: "photo_4",
            photo_5: "photo_5",
            video_file: "video_url"
        }};

        function escapeAdminHtml(val) {{
            return String(val ?? "")
                .replace(/&/g, "&amp;")
                .replace(/</g, "&lt;")
                .replace(/>/g, "&gt;")
                .replace(/"/g, "&quot;")
                .replace(/'/g, "&#39;");
        }}

        function renderAdminDirectoryRows(items) {{
            const tbody = document.getElementById("admin-directory-tbody");
            const emptyEl = document.getElementById("admin-directory-empty");
            if (!tbody) return;

            if (!Array.isArray(items) || items.length === 0) {{
                tbody.innerHTML = "";
                if (emptyEl) emptyEl.classList.remove("hidden");
                return;
            }}

            if (emptyEl) emptyEl.classList.add("hidden");

            const sorted = [...items].sort((a, b) => {{
                const nA = String(a.name || "").trim();
                const nB = String(b.name || "").trim();
                const cmp = nA.localeCompare(nB, "es", {{ sensitivity: "base" }});
                return cmp !== 0 ? cmp : Number(a.id || 0) - Number(b.id || 0);
            }});

            tbody.innerHTML = sorted.map(s => {{
                const sid = Number(s.id);
                const isOffice = s.kind === "office";
                const safeName = escapeAdminHtml(s.name || "");
                const safeLocal = escapeAdminHtml(s.local_number || "");
                const safeFloor = escapeAdminHtml(s.floor_level || "");
                const safeCat = escapeAdminHtml(s.cat_name || "");
                const safeWa = escapeAdminHtml(s.whatsapp || "—");
                const safeDesc = escapeAdminHtml(s.description || "");
                const logoUrl = String(s.logo_url || "").trim();
                const iconCls = isOffice ? "fa-building" : "fa-store";

                const thumbHtml = logoUrl
                    ? `<img src="${{escapeAdminHtml(logoUrl)}}" class="w-9 h-9 rounded-lg object-cover border shrink-0" alt="${{safeName}}">`
                    : `<div class="w-9 h-9 rounded-lg bg-slate-100 border flex items-center justify-center text-slate-400 shrink-0"><i class="fa-solid ${{iconCls}} text-xs"></i></div>`;

                const statusBadge = s.is_active
                    ? "<span class='px-2 py-0.5 rounded text-[10px] font-bold bg-emerald-100 text-emerald-800 whitespace-nowrap'>Activa</span>"
                    : "<span class='px-2 py-0.5 rounded text-[10px] font-bold bg-rose-100 text-rose-800 whitespace-nowrap'>Inactiva</span>";

                const descHtml = safeDesc
                    ? `<div class="text-[11px] text-slate-500 line-clamp-1 mt-0.5">${{safeDesc}}</div>`
                    : "";

                return `
                    <tr class="border-b border-slate-100 text-xs hover:bg-slate-50/70">
                        <td class="p-3">
                            <div class="flex items-center gap-2.5">
                                ${{thumbHtml}}
                                <div class="min-w-0">
                                    <div class="font-bold text-slate-900 truncate">${{safeName}}</div>
                                    <div class="text-[10px] text-slate-500">Local ${{safeLocal}} | ${{safeFloor}}</div>
                                    ${{descHtml}}
                                </div>
                            </div>
                        </td>
                        <td class="p-3"><span class="bg-slate-100 text-slate-700 px-2 py-0.5 rounded text-[10px] font-semibold whitespace-nowrap">${{safeCat}}</span></td>
                        <td class="p-3 w-28 max-w-[7rem] text-slate-600 whitespace-nowrap overflow-hidden text-ellipsis" title="${{safeWa}}">${{safeWa}}</td>
                        <td class="p-3 whitespace-nowrap">${{statusBadge}}</td>
                        <td class="p-3 text-right whitespace-nowrap">
                            <div class="inline-flex items-center justify-end gap-1.5">
                                <button type="button" onclick="openEditStoreModal(${{sid}})" title="Editar tienda"
                                    class="w-7 h-7 rounded-lg bg-amber-50 text-amber-700 hover:bg-amber-600 hover:text-white transition inline-flex items-center justify-center cursor-pointer">
                                    <i class="fa-solid fa-pencil text-[11px]"></i>
                                </button>
                                <form action="/admin/stores/toggle/${{sid}}" method="POST" class="inline">
                                    <button type="submit" title="Cambiar estado"
                                        class="text-slate-500 hover:text-amber-700 text-[11px] font-semibold px-2 py-1 rounded-lg hover:bg-slate-100 transition cursor-pointer">
                                        Estado
                                    </button>
                                </form>
                                <form action="/admin/stores/delete/${{sid}}" method="POST" class="inline" onsubmit="return confirm('¿Eliminar esta tienda y sus archivos multimedia?');">
                                    <button type="submit" title="Eliminar tienda"
                                        class="w-7 h-7 rounded-lg bg-rose-50 text-rose-600 hover:bg-rose-600 hover:text-white transition inline-flex items-center justify-center cursor-pointer">
                                        <i class="fa-solid fa-trash-can text-[11px]"></i>
                                    </button>
                                </form>
                            </div>
                        </td>
                    </tr>
                `;
            }}).join("");
        }}

        function filterAdminDirectory() {{
            const typeSel = document.getElementById("admin-type-filter");
            const searchInp = document.getElementById("admin-directory-search");
            const selectedKind = typeSel ? typeSel.value : "all";
            const query = (searchInp ? searchInp.value : "").toLowerCase().trim();

            const filtered = ADMIN_STORES_DATA.filter(s => {{
                const kindMatch = selectedKind === "all" || s.kind === selectedKind;
                if (!kindMatch) return false;
                if (!query) return true;
                const haystack = `${{s.name || ""}} ${{s.local_number || ""}} ${{s.cat_name || ""}} ${{s.whatsapp || ""}}`.toLowerCase();
                return haystack.includes(query);
            }});

            renderAdminDirectoryRows(filtered);
        }}

        filterAdminDirectory();

        function openEditStoreModal(storeId) {{
            const store = ADMIN_STORES_DATA.find(item => Number(item.id) === Number(storeId));
            if (!store) return;

            const modal = document.getElementById("editStoreModal");
            const form = document.getElementById("editStoreForm");
            form.action = `/admin/stores/update/${{store.id}}`;

            document.getElementById("edit_store_id").value = store.store_id || "";
            document.getElementById("edit_local_number").value = store.local_number || "";
            document.getElementById("edit_name").value = store.name || "";
            document.getElementById("edit_floor_level").value = store.floor_level || "";
            document.getElementById("edit_category_id").value = store.category_id ? String(store.category_id) : "";
            document.getElementById("edit_description").value = store.description || "";
            document.getElementById("edit_whatsapp").value = store.whatsapp || "";
            document.getElementById("edit_hours").value = store.hours || "Lun-Sáb 09:00-20:00 | Dom 10:00-18:00";

            Object.keys(STORE_MEDIA_URL_MAP).forEach(mediaKey => {{
                const urlField = STORE_MEDIA_URL_MAP[mediaKey];
                const currentUrl = store[urlField] || "";
                const curEl = document.getElementById(`edit_current_${{mediaKey}}`);
                const capEl = document.getElementById(`edit_caption_${{mediaKey}}`);
                const remEl = document.getElementById(`edit_remove_${{mediaKey}}`);

                if (curEl) {{
                    curEl.textContent = currentUrl ? `Actual: ${{currentUrl}}` : "Sin archivo cargado actualmente";
                }}
                if (capEl) {{
                    capEl.value = (store.captions && store.captions[mediaKey]) ? store.captions[mediaKey] : "";
                }}
                if (remEl) {{
                    remEl.checked = false;
                }}
            }});

            modal.classList.remove("hidden");
            modal.classList.add("flex");
        }}

        function closeEditStoreModal() {{
            const modal = document.getElementById("editStoreModal");
            modal.classList.add("hidden");
            modal.classList.remove("flex");
        }}
    </script>
    """