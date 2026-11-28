import os
from fastapi import APIRouter, File, Form, UploadFile
from fastapi.responses import RedirectResponse
from modules.db_connection import get_db_connection
from modules.r2_manager import delete_from_r2, upload_to_r2

router = APIRouter(prefix="/admin/stores", tags=["Gestión de Tiendas"])


def _get_folder(env_key: str) -> str:
    folder = os.getenv(env_key, "").strip()
    if not folder:
        raise RuntimeError(f"Falta la variable de entorno obligatoria: {env_key}")
    return folder


def _get_floor_levels() -> list[str]:
    raw = os.getenv("STORE_FLOOR_LEVELS", "").strip()
    if not raw:
        return []
    return [item.strip() for item in raw.split(",") if item.strip()]


@router.post("/save")
async def save_store(
    store_id: str = Form(...),
    name: str = Form(...),
    local_number: str = Form(...),
    floor_level: str = Form(...),
    category_id: str = Form(None),
    description: str = Form(None),
    hours: str = Form(""),
    whatsapp: str = Form(None),
    main_photo: UploadFile = File(None),
    photo_1: UploadFile = File(None),
    photo_2: UploadFile = File(None),
    photo_3: UploadFile = File(None),
    photo_4: UploadFile = File(None),
    photo_5: UploadFile = File(None),
    video_file: UploadFile = File(None),
):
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

    try:
        with conn.cursor() as cur:
            cat_val = int(category_id) if category_id and category_id.isdigit() else None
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
                    description = COALESCE(EXCLUDED.description, stores.description),
                    hours = COALESCE(NULLIF(EXCLUDED.hours, ''), stores.hours),
                    whatsapp = EXCLUDED.whatsapp,
                    logo_url = COALESCE(EXCLUDED.logo_url, stores.logo_url),
                    photo_1 = COALESCE(EXCLUDED.photo_1, stores.photo_1),
                    photo_2 = COALESCE(EXCLUDED.photo_2, stores.photo_2),
                    photo_3 = COALESCE(EXCLUDED.photo_3, stores.photo_3),
                    photo_4 = COALESCE(EXCLUDED.photo_4, stores.photo_4),
                    photo_5 = COALESCE(EXCLUDED.photo_5, stores.photo_5),
                    video_url = COALESCE(EXCLUDED.video_url, stores.video_url);
                """,
                (
                    store_id.strip(),
                    name.strip(),
                    local_number.strip(),
                    floor_level.strip(),
                    cat_val,
                    description,
                    hours.strip(),
                    whatsapp.strip() if whatsapp else None,
                    main_url,
                    p1_url,
                    p2_url,
                    p3_url,
                    p4_url,
                    p5_url,
                    vid_url,
                ),
            )
            conn.commit()
        return RedirectResponse(url="/admin?tab=tiendas&success=Tienda+multimedia+guardada", status_code=303)
    except Exception as e:
        conn.rollback()
        for url in uploaded_urls:
            delete_from_r2(url)
        print(f"ERROR AL GUARDAR TIENDA: {e}")
        return RedirectResponse(url="/admin?tab=tiendas&error=No+se+pudo+guardar+la+tienda", status_code=303)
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


def render_tiendas_tab():
    conn = get_db_connection()
    stores, categories = [], []
    if conn:
        try:
            with conn.cursor() as cur:
                cur.execute(
                    "SELECT s.*, c.name AS cat_name FROM stores s LEFT JOIN categories c ON s.category_id = c.id ORDER BY s.id DESC;"
                )
                stores = cur.fetchall()
                cur.execute("SELECT id, name FROM categories WHERE is_active = TRUE ORDER BY name ASC;")
                categories = cur.fetchall()
        finally:
            conn.close()

    cat_options = "".join([f'<option value="{c["id"]}">{c["name"]}</option>' for c in categories])
    floor_levels = _get_floor_levels()
    floor_options = "".join([f'<option value="{lvl}">{lvl}</option>' for lvl in floor_levels])

    rows = "".join(
        [
            f"""
        <tr class="border-b border-slate-100 text-xs">
            <td class="p-3">
                <div class="flex items-center gap-2">
                    {f'<img src="{s["logo_url"]}" class="w-9 h-9 rounded-lg object-cover border" alt="Logo">' if s.get("logo_url") else '<div class="w-9 h-9 rounded-lg bg-slate-100 border"></div>'}
                    <div>
                        <div class="font-bold text-slate-900">{s['name']}</div>
                        <div class="text-[10px] text-slate-500">Local {s['local_number']} | {s['floor_level']}</div>
                    </div>
                </div>
            </td>
            <td class="p-3"><span class="bg-slate-100 text-slate-700 px-2 py-0.5 rounded text-[10px] font-semibold">{s['cat_name'] or ''}</span></td>
            <td class="p-3 text-slate-600">{s['whatsapp'] or ''}</td>
            <td class="p-3">
                <span class="px-2 py-0.5 rounded text-[10px] font-bold {'bg-emerald-100 text-emerald-800' if s['is_active'] else 'bg-rose-100 text-rose-800'}">
                    {'Activa' if s['is_active'] else 'Inactiva'}
                </span>
            </td>
            <td class="p-3 text-right">
                <form action="/admin/stores/toggle/{s['id']}" method="POST" class="inline">
                    <button type="submit" class="text-slate-400 hover:text-amber-600 text-xs px-2 py-1 rounded transition">Cambiar Estado</button>
                </form>
            </td>
        </tr>
    """
            for s in stores
        ]
    )

    return f"""
    <div class="grid grid-cols-1 lg:grid-cols-3 gap-6">
        <div class="bg-white p-6 rounded-2xl shadow-sm border border-slate-200">
            <h2 class="text-base font-bold text-slate-900 mb-1">Registrar Tienda (Multimedia)</h2>
            <p class="text-xs text-slate-500 mb-4">Logo principal, galería de 5 fotos y video.</p>
            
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
                    <label class="block text-xs font-bold text-slate-700 mb-1">WhatsApp</label>
                    <input type="text" name="whatsapp" class="w-full bg-slate-50 border border-slate-200 rounded-xl px-3 py-2 text-xs outline-none">
                </div>
                
                <hr class="border-slate-100 my-2">
                
                <div>
                    <label class="block text-xs font-bold text-amber-700 mb-1">Foto Principal</label>
                    <input type="file" name="main_photo" accept="image/*" class="w-full bg-slate-50 border border-slate-200 rounded-xl px-3 py-1.5 text-xs">
                </div>
                
                <div class="grid grid-cols-2 gap-2">
                    <div>
                        <label class="block text-[10px] font-bold text-slate-600">Foto Adicional 1</label>
                        <input type="file" name="photo_1" accept="image/*" class="w-full bg-slate-50 border border-slate-200 rounded-lg px-2 py-1 text-[10px]">
                    </div>
                    <div>
                        <label class="block text-[10px] font-bold text-slate-600">Foto Adicional 2</label>
                        <input type="file" name="photo_2" accept="image/*" class="w-full bg-slate-50 border border-slate-200 rounded-lg px-2 py-1 text-[10px]">
                    </div>
                    <div>
                        <label class="block text-[10px] font-bold text-slate-600">Foto Adicional 3</label>
                        <input type="file" name="photo_3" accept="image/*" class="w-full bg-slate-50 border border-slate-200 rounded-lg px-2 py-1 text-[10px]">
                    </div>
                    <div>
                        <label class="block text-[10px] font-bold text-slate-600">Foto Adicional 4</label>
                        <input type="file" name="photo_4" accept="image/*" class="w-full bg-slate-50 border border-slate-200 rounded-lg px-2 py-1 text-[10px]">
                    </div>
                </div>
                <div>
                    <label class="block text-[10px] font-bold text-slate-600">Foto Adicional 5</label>
                    <input type="file" name="photo_5" accept="image/*" class="w-full bg-slate-50 border border-slate-200 rounded-lg px-2 py-1 text-[10px]">
                </div>

                <div>
                    <label class="block text-xs font-bold text-amber-800 mb-1">Video Institucional</label>
                    <input type="file" name="video_file" accept="video/*" class="w-full bg-slate-50 border border-slate-200 rounded-xl px-3 py-1.5 text-xs">
                </div>

                <button type="submit" class="w-full bg-amber-600 hover:bg-amber-700 text-white font-bold text-xs py-3 rounded-xl transition shadow-md">
                    Guardar Tienda con Galería y Video
                </button>
            </form>
        </div>

        <div class="lg:col-span-2 bg-white p-6 rounded-2xl shadow-sm border border-slate-200">
            <h2 class="text-base font-bold text-slate-900 mb-1">Directorio de Locales</h2>
            <p class="text-xs text-slate-500 mb-4">Listado con previsualización del logo principal.</p>
            <div class="overflow-x-auto">
                <table class="w-full text-left border-collapse">
                    <thead>
                        <tr class="bg-slate-50 text-slate-500 text-[11px] uppercase font-bold border-b border-slate-200">
                            <th class="p-3">Local & Marca</th>
                            <th class="p-3">Categoría</th>
                            <th class="p-3">WhatsApp</th>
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