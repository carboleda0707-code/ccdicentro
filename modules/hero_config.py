import os
from dotenv import load_dotenv
from modules.db_connection import get_db_connection

load_dotenv()

VIDEO_EXTENSIONS = (".mp4", ".webm", ".ogg", ".mov", ".m4v")


def _require_env(name: str) -> str:
    value = os.getenv(name, "").strip()
    if not value:
        raise RuntimeError(f"Falta la variable de entorno obligatoria: {name}")
    return value


def _get_db_config_map() -> dict[str, str]:
    conn = get_db_connection()
    if not conn:
        return {}
    try:
        with conn.cursor() as cur:
            cur.execute("SELECT key, value FROM site_config;")
            rows = cur.fetchall()
            cfg: dict[str, str] = {}
            for r in rows:
                if isinstance(r, dict):
                    k, v = r.get("key"), r.get("value")
                else:
                    k, v = r[0], r[1]
                if k is not None and v is not None and str(v).strip() != "":
                    cfg[str(k)] = str(v).strip()
            return cfg
    except Exception:
        return {}
    finally:
        conn.close()


def _resolve_value(name: str, db_map: dict[str, str]) -> str:
    if name in db_map and db_map[name].strip():
        return db_map[name].strip()
    return _require_env(name)


def _resolve_int(name: str, db_map: dict[str, str], min_value: int = 1) -> int:
    raw = _resolve_value(name, db_map)
    try:
        parsed = int(raw)
    except ValueError as exc:
        raise RuntimeError(f"{name} debe ser un número entero") from exc
    if parsed < min_value:
        raise RuntimeError(f"{name} debe ser mayor o igual a {min_value}")
    return parsed


def _resolve_bool(name: str, db_map: dict[str, str]) -> bool:
    raw = _resolve_value(name, db_map).lower()
    return raw in ("true", "1", "yes", "on")


def _detect_media_type(url: str) -> str:
    clean_url = url.split("?", 1)[0].split("#", 1)[0].lower()
    if clean_url.endswith(VIDEO_EXTENSIONS) or "/video/" in clean_url:
        return "video"
    return "image"


def _parse_media_list(name: str, db_map: dict[str, str], max_items: int) -> list[dict[str, str]]:
    raw = _resolve_value(name, db_map)
    urls = [item.strip() for item in raw.split(",") if item.strip()]
    if max_items > 0 and len(urls) > max_items:
        urls = urls[:max_items]
    return [{"url": url, "type": _detect_media_type(url)} for url in urls]


def get_hero_layout_config() -> dict:
    db_map = _get_db_config_map()

    grid_cols = _resolve_int("HERO_GRID_COLS", db_map, min_value=2)
    main_span = _resolve_int("HERO_MAIN_COL_SPAN", db_map, min_value=1)
    side_span = _resolve_int("HERO_SIDE_COL_SPAN", db_map, min_value=1)
    if main_span + side_span > grid_cols:
        raise RuntimeError("HERO_MAIN_COL_SPAN + HERO_SIDE_COL_SPAN no puede superar HERO_GRID_COLS")

    side_cols = _resolve_int("SIDE_BANNERS_GRID_COLS", db_map, min_value=1)
    side_rows = _resolve_int("SIDE_BANNERS_GRID_ROWS", db_map, min_value=1)
    total_side_banners = side_cols * side_rows
    media_per_banner = _resolve_int("SLIDER_PHOTOS_PER_BANNER", db_map, min_value=1)
    transition_ms = _resolve_int("SLIDER_TRANSITION_MS", db_map, min_value=200)
    fade_ms = _resolve_int("SLIDER_FADE_MS", db_map, min_value=50)

    side_banners = []
    for idx in range(1, total_side_banners + 1):
        title = _resolve_value(f"SIDE_BANNER_{idx}_TITLE", db_map)
        media_items = _parse_media_list(f"SIDE_BANNER_{idx}_PHOTOS", db_map, media_per_banner)
        side_banners.append({
            "id": idx,
            "title": title,
            "photos": [m["url"] for m in media_items],
            "media": media_items,
        })

    sections_raw = _resolve_value("HOME_SECTIONS_ORDER", db_map)
    sections_order = [s.strip() for s in sections_raw.split(",") if s.strip()]
    hero_media = _parse_media_list("HERO_SLIDER_PHOTOS", db_map, media_per_banner)

    return {
        "grid_cols": grid_cols,
        "main_col_span": main_span,
        "side_col_span": side_span,
        "side_cols": side_cols,
        "side_rows": side_rows,
        "photos_per_banner": media_per_banner,
        "media_per_banner": media_per_banner,
        "transition_ms": transition_ms,
        "fade_ms": fade_ms,
        "sections": {
            "order": sections_order,
            "show_hero": _resolve_bool("SHOW_SECTION_HERO", db_map),
            "show_directory": _resolve_bool("SHOW_SECTION_DIRECTORY", db_map),
            "show_map": _resolve_bool("SHOW_SECTION_MAP", db_map),
        },
        "hero": {
            "badge_text": _resolve_value("HERO_BADGE_TEXT", db_map),
            "title": _resolve_value("HERO_TITLE", db_map),
            "subtitle": _resolve_value("HERO_SUBTITLE", db_map),
            "cta_primary_text": _resolve_value("HERO_CTA_PRIMARY_TEXT", db_map),
            "cta_primary_url": _resolve_value("HERO_CTA_PRIMARY_URL", db_map),
            "cta_secondary_text": _resolve_value("HERO_CTA_SECONDARY_TEXT", db_map),
            "cta_secondary_url": _resolve_value("HERO_CTA_SECONDARY_URL", db_map),
            "photos": [m["url"] for m in hero_media],
            "media": hero_media,
        },
        "side_banners": side_banners,
    }
