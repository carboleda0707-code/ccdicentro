from fastapi import FastAPI, Request
from fastapi.staticfiles import StaticFiles
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates
from modules.db_connection import get_db_connection

app = FastAPI(title="Centro Comercial Dicentro - Web App", version="1.0.0")

app.mount("/static", StaticFiles(directory="app_ccdicentro/static"), name="static")
templates = Jinja2Templates(directory="app_ccdicentro/templates")

@app.get("/", response_class=HTMLResponse)
async def leer_raiz(request: Request):
    return templates.TemplateResponse("index.html", {"request": request})

@app.get("/api/web/tiendas")
async def api_obtener_tiendas():
    conn = get_db_connection()
    stores = []
    if conn:
        with conn.cursor() as cur:
            cur.execute("""
                SELECT s.*, c.name as category_name, c.slug as category_slug 
                FROM stores s 
                LEFT JOIN categories c ON s.category_id = c.id 
                WHERE s.is_active = TRUE 
                ORDER BY s.id DESC;
            """)
            rows = cur.fetchall()
            for r in rows:
                stores.append({
                    "id": r["id"],
                    "store_id": r.get("store_id"),
                    "name": r["name"],
                    "local_number": r["local_number"],
                    "floor_level": r["floor_level"],
                    "category_name": r["category_name"] or "General",
                    "category_slug": r.get("category_slug") or "general",
                    "description": r.get("description") or "",
                    "hours": r.get("hours") or "09:00 - 19:00",
                    "phone": r.get("phone") or "",
                    "whatsapp": r.get("whatsapp") or "",
                    "logo_url": r.get("logo_url") or "",
                    "banner_url": r.get("banner_url") or "",
                    "photo_1": r.get("photo_1"),
                    "photo_2": r.get("photo_2"),
                    "photo_3": r.get("photo_3"),
                    "photo_4": r.get("photo_4"),
                    "photo_5": r.get("photo_5"),
                    "video_url": r.get("video_url"),
                    "is_active": r["is_active"]
                })
        conn.close()
    return stores

@app.get("/api/web/categorias")
async def api_obtener_categorias():
    conn = get_db_connection()
    categories = []
    if conn:
        with conn.cursor() as cur:
            cur.execute("""
                SELECT id, name, slug, icon, description, display_order 
                FROM categories 
                WHERE is_active = TRUE 
                ORDER BY display_order ASC;
            """)
            categories = cur.fetchall()
        conn.close()
    return categories

@app.get("/api/web/promociones")
async def api_obtener_promociones():
    conn = get_db_connection()
    promos = []
    if conn:
        with conn.cursor() as cur:
            cur.execute("SELECT * FROM promotions WHERE is_active = TRUE ORDER BY id DESC;")
            promos = cur.fetchall()
        conn.close()
    return promos

@app.get("/api/web/eventos")
async def api_obtener_eventos():
    conn = get_db_connection()
    events = []
    if conn:
        with conn.cursor() as cur:
            cur.execute("SELECT * FROM events WHERE is_active = TRUE ORDER BY start_date ASC;")
            rows = cur.fetchall()
            for r in rows:
                events.append({
                    "id": r["id"],
                    "title": r["title"],
                    "organizer": r["organizer"],
                    "description": r["description"],
                    "start": str(r.get("start_date")) if r.get("start_date") else "",
                    "start_date": str(r.get("start_date")) if r.get("start_date") else "",
                    "end_date": str(r.get("end_date")) if r.get("end_date") else "",
                    "start_time": r.get("start_time"),
                    "location": r.get("location"),
                    "image_url": r.get("image_url")
                })
        conn.close()
    return events

@app.get("/admin", response_class=HTMLResponse)
async def panel_admin(request: Request):
    return HTMLResponse(content="""<!DOCTYPE html>
<html lang="es">
<head>
    <meta charset="UTF-8">
    <title>Panel de Administración - CC Dicentro</title>
    <script src="https://cdn.tailwindcss.com"></script>
</head>
<body class="bg-slate-100 p-8">
    <div class="max-w-4xl mx-auto bg-white rounded-3xl p-8 shadow-md">
        <h1 class="text-2xl font-black text-slate-900 mb-2">Panel Administrativo - CC Dicentro</h1>
        <p class="text-xs text-slate-500 mb-6">Gestión de locales comerciales, mapas interactivos y solicitudes de alquiler.</p>
        <div class="p-6 bg-amber-50 border border-amber-200 rounded-2xl mb-6">
            <h3 class="font-bold text-amber-900 text-sm">Estado del Sistema: Operativo</h3>
            <p class="text-xs text-amber-700 mt-1">Conectado al motor FastAPI y renderizando plantillas HTML estáticas.</p>
        </div>
        <a href="/" class="inline-block bg-slate-900 text-white font-bold text-xs px-5 py-2.5 rounded-xl">← Volver a la Tienda Web</a>
    </div>
</body>
</html>""")