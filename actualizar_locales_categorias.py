import os
from dotenv import load_dotenv
from modules.db_connection import get_db_connection

load_dotenv()

CATEGORIES_DATA = [
    {
        "name": "Acabados y Construcción",
        "slug": "acabados-construccion",
        "icon": "fa-hammer",
        "description": "Materiales de construcción, revestimientos, pisos, pinturas y acabados arquitectónicos.",
        "display_order": 1,
    },
    {
        "name": "Decoración y Hogar",
        "slug": "decoracion-hogar",
        "icon": "fa-couch",
        "description": "Diseño interior, cortinas, papel tapiz, mobiliario, iluminación y artículos del hogar.",
        "display_order": 2,
    },
    {
        "name": "Fotografía y Video",
        "slug": "fotografia-video",
        "icon": "fa-camera",
        "description": "Equipos, cámaras, iluminación y accesorios para fotografía y producción audiovisual.",
        "display_order": 3,
    },
    {
        "name": "Flores y Empaques",
        "slug": "flores-empaques",
        "icon": "fa-seedling",
        "description": "Florerías, arreglos florales y soluciones de empaque.",
        "display_order": 4,
    },
    {
        "name": "Salud, Inmobiliaria y Tecnología",
        "slug": "salud-inmobiliaria-tecnologia",
        "icon": "fa-building",
        "description": "Equipos médicos, servicios inmobiliarios, impresión 3D y soluciones comerciales.",
        "display_order": 5,
    },
    {
        "name": "Gastronomía y Cafetería",
        "slug": "gastronomia-cafeteria",
        "icon": "fa-mug-hot",
        "description": "Cafetería, bebidas y espacios gastronómicos.",
        "display_order": 6,
    },
]

LOCALES_DATA = [
    # Acabados y Construcción
    {
        "name": "Perficie",
        "local_number": "1, 2",
        "category_slug": "acabados-construccion",
        "floor_level": "Planta Baja",
        "description": "Especialidad no especificada en fuentes públicas consultadas.",
        "whatsapp": "",
        "phone": "",
        "hours": "Lun-Sáb 09:00-20:00 | Dom 10:00-18:00",
        "logo_url": "",
    },
    {
        "name": "Motoragsa CIA. LTDA.",
        "local_number": "5",
        "category_slug": "acabados-construccion",
        "floor_level": "Planta Baja",
        "description": "Comercio o suministros técnicos (especialidad no detallada en el directorio).",
        "whatsapp": "",
        "phone": "",
        "hours": "Lun-Sáb 09:00-20:00 | Dom 10:00-18:00",
        "logo_url": "",
    },
    {
        "name": "Edjor S.A.",
        "local_number": "11",
        "category_slug": "acabados-construccion",
        "floor_level": "Planta Baja",
        "description": "Especialidad no especificada en las fuentes consultadas.",
        "whatsapp": "",
        "phone": "",
        "hours": "Lun-Sáb 09:00-20:00 | Dom 10:00-18:00",
        "logo_url": "",
    },
    {
        "name": "Decorteja",
        "local_number": "12",
        "category_slug": "acabados-construccion",
        "floor_level": "Planta Baja",
        "description": "Tejas y cubiertas decorativas/arquitectónicas.",
        "whatsapp": "",
        "phone": "042922346",
        "hours": "Lun-Sáb 09:00-20:00 | Dom 10:00-18:00",
        "logo_url": "",
    },
    {
        "name": "Pedral",
        "local_number": "13, 14, 15",
        "category_slug": "acabados-construccion",
        "floor_level": "Planta Baja",
        "description": "Piedra natural y revestimientos arquitectónicos para construcción y diseño.",
        "whatsapp": "593992706095",
        "phone": "0992706095",
        "hours": "Lun-Sáb 09:00-20:00 | Dom 10:00-18:00",
        "logo_url": "",
    },
    {
        "name": "Decormetal",
        "local_number": "17",
        "category_slug": "acabados-construccion",
        "floor_level": "Planta Baja",
        "description": "Elementos metálicos decorativos para construcción y diseño interior.",
        "whatsapp": "",
        "phone": "",
        "hours": "Lun-Sáb 09:00-20:00 | Dom 10:00-18:00",
        "logo_url": "",
    },
    {
        "name": "Indumadera",
        "local_number": "20",
        "category_slug": "acabados-construccion",
        "floor_level": "Planta Baja",
        "description": "Pisos de madera, laminados y acabados para pisos.",
        "whatsapp": "593998050000",
        "phone": "0998050000",
        "hours": "Lun-Sáb 09:00-20:00 | Dom 10:00-18:00",
        "logo_url": "",
    },
    {
        "name": "Sherwin Williams",
        "local_number": "24",
        "category_slug": "acabados-construccion",
        "floor_level": "Planta Baja",
        "description": "Pinturas, recubrimientos y productos para acabados.",
        "whatsapp": "",
        "phone": "",
        "hours": "Lun-Sáb 09:00-20:00 | Dom 10:00-18:00",
        "logo_url": "",
    },
    {
        "name": "Alfadomus",
        "local_number": "27",
        "category_slug": "acabados-construccion",
        "floor_level": "Planta Baja",
        "description": "Productos de arcilla y materiales para la construcción.",
        "whatsapp": "",
        "phone": "",
        "hours": "Lun-Sáb 09:00-20:00 | Dom 10:00-18:00",
        "logo_url": "",
    },
    {
        "name": "Cerlux",
        "local_number": "32",
        "category_slug": "acabados-construccion",
        "floor_level": "Planta Baja",
        "description": "Cerámicas, porcelanatos, piedra sinterizada, griferías y acabados de baño y cocina.",
        "whatsapp": "",
        "phone": "",
        "hours": "Lun-Sáb 09:00-20:00 | Dom 10:00-18:00",
        "logo_url": "",
    },
    {
        "name": "Eurogres",
        "local_number": "33, 34",
        "category_slug": "acabados-construccion",
        "floor_level": "Planta Baja",
        "description": "Cerámicas, porcelanatos y revestimientos para pisos y paredes.",
        "whatsapp": "",
        "phone": "",
        "hours": "Lun-Sáb 09:00-20:00 | Dom 10:00-18:00",
        "logo_url": "",
    },
    {
        "name": "Duramas",
        "local_number": "35",
        "category_slug": "acabados-construccion",
        "floor_level": "Planta Baja",
        "description": "Porcelanatos, mármoles, granitos, cuarzos, piedras decorativas y pisos laminados o de ingeniería.",
        "whatsapp": "",
        "phone": "",
        "hours": "Lun-Sáb 09:00-20:00 | Dom 10:00-18:00",
        "logo_url": "",
    },
    {
        "name": "Practicasa",
        "local_number": "37",
        "category_slug": "acabados-construccion",
        "floor_level": "Planta Baja",
        "description": "Acabados de construcción, grifería, sanitarios y diseño interior.",
        "whatsapp": "593994139515",
        "phone": "0994139515",
        "hours": "Lun-Sáb 09:00-20:00 | Dom 10:00-18:00",
        "logo_url": "",
    },
    {
        "name": "Dolmen",
        "local_number": "38",
        "category_slug": "acabados-construccion",
        "floor_level": "Planta Baja",
        "description": "Materiales y soluciones de construcción, prefabricados y proyectos.",
        "whatsapp": "593986345325",
        "phone": "0986345325",
        "hours": "Lun-Sáb 09:00-20:00 | Dom 10:00-18:00",
        "logo_url": "",
    },
    {
        "name": "Conmaco",
        "local_number": "39",
        "category_slug": "acabados-construccion",
        "floor_level": "Planta Baja",
        "description": "Ferretería y materiales de construcción.",
        "whatsapp": "",
        "phone": "",
        "hours": "Lun-Sáb 09:00-20:00 | Dom 10:00-18:00",
        "logo_url": "",
    },
    {
        "name": "Practicasa Premium Outlet",
        "local_number": "49, 52",
        "category_slug": "acabados-construccion",
        "floor_level": "Planta Alta",
        "description": "Outlet de acabados de construcción y remodelación.",
        "whatsapp": "",
        "phone": "",
        "hours": "Lun-Sáb 09:00-20:00 | Dom 10:00-18:00",
        "logo_url": "",
    },
    {
        "name": "Comercial La Construcción",
        "local_number": "51, 53",
        "category_slug": "acabados-construccion",
        "floor_level": "Planta Alta",
        "description": "Materiales de construcción.",
        "whatsapp": "",
        "phone": "042922300",
        "hours": "Lun-Sáb 09:00-20:00 | Dom 10:00-18:00",
        "logo_url": "",
    },

    # Decoración y Hogar
    {
        "name": "Eurostylo",
        "local_number": "3",
        "category_slug": "decoracion-hogar",
        "floor_level": "Planta Baja",
        "description": "Acabados, grifería y decoración vinculada a diseño de espacios.",
        "whatsapp": "",
        "phone": "",
        "hours": "Lun-Sáb 09:00-20:00 | Dom 10:00-18:00",
        "logo_url": "",
    },
    {
        "name": "Smartdecor",
        "local_number": "7",
        "category_slug": "decoracion-hogar",
        "floor_level": "Planta Baja",
        "description": "Soluciones decorativas, diseño interior y proyectos arquitectónicos.",
        "whatsapp": "",
        "phone": "",
        "hours": "Lun-Sáb 09:00-20:00 | Dom 10:00-18:00",
        "logo_url": "",
    },
    {
        "name": "Galerías su casa",
        "local_number": "9",
        "category_slug": "decoracion-hogar",
        "floor_level": "Planta Baja",
        "description": "Decoración, arte, mobiliario y ambientación para el hogar.",
        "whatsapp": "",
        "phone": "",
        "hours": "Lun-Sáb 09:00-20:00 | Dom 10:00-18:00",
        "logo_url": "",
    },
    {
        "name": "Ambientes Design",
        "local_number": "10B",
        "category_slug": "decoracion-hogar",
        "floor_level": "Planta Baja",
        "description": "Papel tapiz, murales, telas y cortinas a medida para diseño interior.",
        "whatsapp": "593992009211",
        "phone": "0992009211",
        "hours": "Lun-Sáb 09:00-20:00 | Dom 10:00-18:00",
        "logo_url": "",
    },
    {
        "name": "Auron Mobiliario",
        "local_number": "31",
        "category_slug": "decoracion-hogar",
        "floor_level": "Planta Baja",
        "description": "Mobiliario de oficina, hogar y entornos educativos.",
        "whatsapp": "",
        "phone": "046048605",
        "hours": "Lun-Sáb 09:00-20:00 | Dom 10:00-18:00",
        "logo_url": "",
    },
    {
        "name": "Almacenes Marriott",
        "local_number": "43, 44, 45, 46, 47",
        "category_slug": "decoracion-hogar",
        "floor_level": "Planta Alta",
        "description": "Iluminación, muebles, decoración, LED y smart life.",
        "whatsapp": "593967488583",
        "phone": "0967488583",
        "hours": "Lun-Sáb 09:00-20:00 | Dom 10:00-18:00",
        "logo_url": "",
    },
    {
        "name": "Casa Guzmán",
        "local_number": "50",
        "category_slug": "decoracion-hogar",
        "floor_level": "Planta Alta",
        "description": "Artículos para el hogar, cocina y decoración.",
        "whatsapp": "",
        "phone": "",
        "hours": "Lun-Sáb 09:00-20:00 | Dom 10:00-18:00",
        "logo_url": "",
    },
    {
        "name": "EuroBlinds",
        "local_number": "55, 56",
        "category_slug": "decoracion-hogar",
        "floor_level": "Planta Alta",
        "description": "Cortinas, persianas y toldos.",
        "whatsapp": "",
        "phone": "",
        "hours": "Lun-Sáb 09:00-20:00 | Dom 10:00-18:00",
        "logo_url": "",
    },
    {
        "name": "Filtec",
        "local_number": "Isla 5",
        "category_slug": "decoracion-hogar",
        "floor_level": "Planta Baja",
        "description": "Sistemas y filtros de purificación de agua.",
        "whatsapp": "",
        "phone": "",
        "hours": "Lun-Sáb 09:00-20:00 | Dom 10:00-18:00",
        "logo_url": "",
    },

    # Fotografía y Video
    {
        "name": "Vasto Film",
        "local_number": "4",
        "category_slug": "fotografia-video",
        "floor_level": "Planta Baja",
        "description": "Equipos, iluminación, trípodes y accesorios para fotografía y video profesional.",
        "whatsapp": "593939686819",
        "phone": "0939686819",
        "hours": "Lun-Sáb 09:00-20:00 | Dom 10:00-18:00",
        "logo_url": "",
    },
    {
        "name": "Foto Acces",
        "local_number": "41, 42",
        "category_slug": "fotografia-video",
        "floor_level": "Planta Alta",
        "description": "Fotografía, cámaras y accesorios fotográficos.",
        "whatsapp": "",
        "phone": "",
        "hours": "Lun-Sáb 09:00-20:00 | Dom 10:00-18:00",
        "logo_url": "",
    },

    # Flores y Empaques
    {
        "name": "Florempaque",
        "local_number": "6",
        "category_slug": "flores-empaques",
        "floor_level": "Planta Baja",
        "description": "Empaques, fundas, capuchones y empaques al vacío para alimentos.",
        "whatsapp": "",
        "phone": "042103017",
        "hours": "Lun-Sáb 09:00-20:00 | Dom 10:00-18:00",
        "logo_url": "",
    },
    {
        "name": "Florigen",
        "local_number": "18",
        "category_slug": "flores-empaques",
        "floor_level": "Planta Baja",
        "description": "Distribución y venta de flores y arreglos florales.",
        "whatsapp": "593986831934",
        "phone": "0986831934",
        "hours": "Lun-Sáb 09:00-20:00 | Dom 10:00-18:00",
        "logo_url": "",
    },
    {
        "name": "Girasoles Guayaquil",
        "local_number": "48",
        "category_slug": "flores-empaques",
        "floor_level": "Planta Alta",
        "description": "Florería y arreglos florales.",
        "whatsapp": "",
        "phone": "",
        "hours": "Lun-Sáb 09:00-20:00 | Dom 10:00-18:00",
        "logo_url": "",
    },

    # Salud, Inmobiliaria y Tecnología
    {
        "name": "SM Ecuador",
        "local_number": "19A, 19B",
        "category_slug": "salud-inmobiliaria-tecnologia",
        "floor_level": "Planta Baja",
        "description": "Comercio y catálogo de productos generales.",
        "whatsapp": "",
        "phone": "",
        "hours": "Lun-Sáb 09:00-20:00 | Dom 10:00-18:00",
        "logo_url": "",
    },
    {
        "name": "INNOVA 3D Play & Learning",
        "local_number": "19A, 19B",
        "category_slug": "salud-inmobiliaria-tecnologia",
        "floor_level": "Planta Baja",
        "description": "Impresión/soluciones 3D y productos lúdicos/educativos.",
        "whatsapp": "",
        "phone": "",
        "hours": "Lun-Sáb 09:00-20:00 | Dom 10:00-18:00",
        "logo_url": "",
    },
    {
        "name": "Janomedical",
        "local_number": "21",
        "category_slug": "salud-inmobiliaria-tecnologia",
        "floor_level": "Planta Baja",
        "description": "Equipos y suministros médicos.",
        "whatsapp": "593979828580",
        "phone": "0979828580",
        "hours": "Lun-Sáb 09:00-20:00 | Dom 10:00-18:00",
        "logo_url": "",
    },
    {
        "name": "Century 21",
        "local_number": "28, 29",
        "category_slug": "salud-inmobiliaria-tecnologia",
        "floor_level": "Planta Baja",
        "description": "Servicios inmobiliarios: compra, venta y alquiler de propiedades.",
        "whatsapp": "",
        "phone": "",
        "hours": "Lun-Sáb 09:00-20:00 | Dom 10:00-18:00",
        "logo_url": "",
    },
    {
        "name": "Inacorp",
        "local_number": "30",
        "category_slug": "salud-inmobiliaria-tecnologia",
        "floor_level": "Planta Baja",
        "description": "Comercio y soluciones corporativas o de construcción.",
        "whatsapp": "",
        "phone": "",
        "hours": "Lun-Sáb 09:00-20:00 | Dom 10:00-18:00",
        "logo_url": "",
    },

    # Gastronomía y Cafetería
    {
        "name": "Coffee.ec",
        "local_number": "Isla Cafetería",
        "category_slug": "gastronomia-cafeteria",
        "floor_level": "Planta Baja",
        "description": "Cafetería y bebidas de café.",
        "whatsapp": "",
        "phone": "",
        "hours": "Lun-Sáb 09:00-20:00 | Dom 10:00-18:00",
        "logo_url": "",
    },
]


def _get_table_columns(cur, table_name: str) -> set[str]:
    cur.execute(
        """
        SELECT column_name
        FROM information_schema.columns
        WHERE table_schema = 'public' AND table_name = %s;
        """,
        (table_name,),
    )
    return {r["column_name"] if isinstance(r, dict) else r[0] for r in cur.fetchall()}


def upsert_categories(cur, cat_cols: set[str]) -> dict[str, int]:
    slug_to_id: dict[str, int] = {}
    for cat in CATEGORIES_DATA:
        cur.execute("SELECT id FROM categories WHERE LOWER(slug) = LOWER(%s) OR LOWER(name) = LOWER(%s) LIMIT 1;", (cat["slug"], cat["name"]))
        row = cur.fetchone()
        if row:
            cat_id = row["id"] if isinstance(row, dict) else row[0]
            updates = []
            params = []
            if "name" in cat_cols:
                updates.append("name = %s")
                params.append(cat["name"])
            if "slug" in cat_cols:
                updates.append("slug = %s")
                params.append(cat["slug"])
            if "icon" in cat_cols:
                updates.append("icon = %s")
                params.append(cat["icon"])
            if "description" in cat_cols:
                updates.append("description = %s")
                params.append(cat["description"])
            if "display_order" in cat_cols:
                updates.append("display_order = %s")
                params.append(cat["display_order"])
            if updates:
                params.append(cat_id)
                cur.execute(f"UPDATE categories SET {', '.join(updates)} WHERE id = %s;", params)
        else:
            cols = []
            vals = []
            params = []
            for field in ("name", "slug", "icon", "description", "display_order"):
                if field in cat_cols:
                    cols.append(field)
                    vals.append("%s")
                    params.append(cat[field])
            cur.execute(
                f"INSERT INTO categories ({', '.join(cols)}) VALUES ({', '.join(vals)}) RETURNING id;",
                params,
            )
            inserted = cur.fetchone()
            cat_id = inserted["id"] if isinstance(inserted, dict) else inserted[0]
        slug_to_id[cat["slug"]] = int(cat_id)
    return slug_to_id


def upsert_stores(cur, store_cols: set[str], slug_to_id: dict[str, int]) -> None:
    cat_name_by_slug = {c["slug"]: c["name"] for c in CATEGORIES_DATA}
    for store in LOCALES_DATA:
        cat_id = slug_to_id.get(store["category_slug"])
        cat_name = cat_name_by_slug.get(store["category_slug"], "")

        row = None
        if "local_number" in store_cols:
            cur.execute(
                "SELECT id FROM stores WHERE LOWER(name) = LOWER(%s) AND COALESCE(local_number, '') = %s LIMIT 1;",
                (store["name"], store["local_number"]),
            )
            row = cur.fetchone()
        if not row:
            cur.execute("SELECT id FROM stores WHERE LOWER(name) = LOWER(%s) LIMIT 1;", (store["name"],))
            row = cur.fetchone()

        values_map = {
            "name": store["name"],
            "local_number": store["local_number"],
            "category_id": cat_id,
            "category": store["category_slug"],
            "category_name": cat_name,
            "floor_level": store["floor_level"],
            "description": store["description"],
            "whatsapp": store["whatsapp"],
            "phone": store["phone"],
            "hours": store["hours"],
            "logo_url": store["logo_url"],
            "is_active": True,
        }

        if row:
            store_id = row["id"] if isinstance(row, dict) else row[0]
            updates = []
            params = []
            for k, v in values_map.items():
                if k in store_cols:
                    updates.append(f"{k} = %s")
                    params.append(v)
            if updates:
                params.append(store_id)
                cur.execute(f"UPDATE stores SET {', '.join(updates)} WHERE id = %s;", params)
        else:
            cols = []
            vals = []
            params = []
            for k, v in values_map.items():
                if k in store_cols:
                    cols.append(k)
                    vals.append("%s")
                    params.append(v)
            cur.execute(
                f"INSERT INTO stores ({', '.join(cols)}) VALUES ({', '.join(vals)});",
                params,
            )


def actualizar_categorias_y_locales() -> None:
    conn = get_db_connection()
    if not conn:
        raise RuntimeError("No se pudo establecer conexión con PostgreSQL.")
    try:
        with conn.cursor() as cur:
            cat_cols = _get_table_columns(cur, "categories")
            store_cols = _get_table_columns(cur, "stores")
            slug_to_id = upsert_categories(cur, cat_cols)
            upsert_stores(cur, store_cols, slug_to_id)
        conn.commit()
        print(f"Actualización completada: {len(CATEGORIES_DATA)} categorías y {len(LOCALES_DATA)} locales.")
    except Exception as exc:
        conn.rollback()
        raise RuntimeError(f"Error al actualizar categorías y locales: {exc}") from exc
    finally:
        conn.close()


if __name__ == "__main__":
    actualizar_categorias_y_locales()
