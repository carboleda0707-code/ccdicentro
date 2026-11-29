import os
from dotenv import load_dotenv
from modules.db_connection import get_db_connection

load_dotenv()

VIDEO_EXTENSIONS = (".mp4", ".webm", ".ogg", ".mov", ".m4v")
DEFAULT_DURATION_SEC = 6
DEFAULT_FADE_MS = 600
DEFAULT_MEDIA_PER_BANNER = 3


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


def _resolve_value(name: str, db_map: dict[str, str], default: str = "", required: bool = False) -> str:
    if name in db_map and db_map[name].strip():
        return db_map[name].strip()
    env_val = os.getenv(name, "").strip()
    if env_val:
        return env_val
    if required:
        raise RuntimeError(f"Falta la variable de entorno obligatoria: {name}")
    return default


def _resolve_int(name: str, db_map: dict[str, str], default: int, min_value: int = 1) -> int:
    raw = _resolve_value(name, db_map, default=str(default), required=False)
    try:
        parsed = int(raw)
    except ValueError:
        return default
    return max(parsed, min_value)


def _resolve_bool(name: str, db_map: dict[str, str], default: bool = True) -> bool:
    raw = _resolve_value(name, db_map, default="true" if default else "false", required=False).lower()
    if raw in ("true", "1", "yes", "on"):
        return True
    if raw in ("false", "0", "no", "off"):
        return False
    return default


def _detect_media_type(url: str) -> str:
    clean_url = url.split("?", 1)[0].split("#", 1)[0].lower()
    if clean_url.endswith(VIDEO_EXTENSIONS) or "/video/" in clean_url:
        return "video"
    return "image"


def _parse_durations(durations_key: str, db_map: dict[str, str], count: int) -> list[int]:
    raw_durations = _resolve_value(durations_key, db_map, default="", required=False)
    parts = [p.strip() for p in raw_durations.split(",") if p.strip()]
    durations: list[int] = []
    for idx in range(count):
        if idx < len(parts) and parts[idx].isdigit() and int(parts[idx]) > 0:
            durations.append(int(parts[idx]))
        else:
            durations.append(DEFAULT_DURATION_SEC)
    return durations


def _parse_media_list(
    photos_key: str,
    durations_key: str,
    db_map: dict[str, str],
    max_items: int,
) -> list[dict]:
    raw = _resolve_value(photos_key, db_map, default="", required=False)
    urls = [item.strip() for item in raw.split(",") if item.strip()]
    if max_items > 0 and len(urls) > max_items:
        urls = urls[:max_items]
    durations = _parse_durations(durations_key, db_map, len(urls))
    return [
        {
            "url": url,
            "type": _detect_media_type(url),
            "duration_sec": durations[idx],
        }
        for idx, url in enumerate(urls)
    ]


def get_hero_layout_config() -> dict:
    db_map = _get_db_config_map()

    grid_cols = _resolve_int("HERO_GRID_COLS", db_map, default=12, min_value=2)
    main_span = _resolve_int("HERO_MAIN_COL_SPAN", db_map, default=8, min_value=1)
    side_span = _resolve_int("HERO_SIDE_COL_SPAN", db_map, default=4, min_value=1)
    if main_span + side_span > grid_cols:
        main_span = max(1, grid_cols - side_span)

    side_cols = _resolve_int("SIDE_BANNERS_GRID_COLS", db_map, default=2, min_value=1)
    side_rows = _resolve_int("SIDE_BANNERS_GRID_ROWS", db_map, default=2, min_value=1)
    total_side_banners = side_cols * side_rows
    media_per_banner = _resolve_int("SLIDER_PHOTOS_PER_BANNER", db_map, default=DEFAULT_MEDIA_PER_BANNER, min_value=1)
    fade_ms = _resolve_int("SLIDER_FADE_MS", db_map, default=DEFAULT_FADE_MS, min_value=50)

    side_banners = []
    for idx in range(1, total_side_banners + 1):
        title = _resolve_value(f"SIDE_BANNER_{idx}_TITLE", db_map, default=f"Banner {idx}", required=False)
        media_items = _parse_media_list(
            f"SIDE_BANNER_{idx}_PHOTOS",
            f"SIDE_BANNER_{idx}_DURATIONS",
            db_map,
            media_per_banner,
        )
        first_sec = media_items[0]["duration_sec"] if media_items else DEFAULT_DURATION_SEC
        side_banners.append({
            "id": idx,
            "title": title,
            "photos": [m["url"] for m in media_items],
            "durations": [m["duration_sec"] for m in media_items],
            "media": media_items,
            "transition_ms": first_sec * 1000,
        })

    sections_raw = _resolve_value("HOME_SECTIONS_ORDER", db_map, default="inicio,directorio,mapa", required=False)
    sections_order = [s.strip() for s in sections_raw.split(",") if s.strip()] or ["inicio", "directorio", "mapa"]
    hero_media = _parse_media_list(
        "HERO_SLIDER_PHOTOS",
        "HERO_SLIDER_DURATIONS",
        db_map,
        media_per_banner,
    )
    hero_first_sec = hero_media[0]["duration_sec"] if hero_media else DEFAULT_DURATION_SEC

    return {
        "grid_cols": grid_cols,
        "main_col_span": main_span,
        "side_col_span": side_span,
        "side_cols": side_cols,
        "side_rows": side_rows,
        "photos_per_banner": media_per_banner,
        "media_per_banner": media_per_banner,
        "transition_ms": hero_first_sec * 1000,
        "fade_ms": fade_ms,
        "sections": {
            "order": sections_order,
            "show_hero": _resolve_bool("SHOW_SECTION_HERO", db_map, default=True),
            "show_directory": _resolve_bool("SHOW_SECTION_DIRECTORY", db_map, default=True),
            "show_map": _resolve_bool("SHOW_SECTION_MAP", db_map, default=True),
        },
        "hero": {
            "badge_text": _resolve_value("HERO_BADGE_TEXT", db_map, default="Centro Comercial Dicentro", required=False),
            "title": _resolve_value("HERO_TITLE", db_map, default="Todo para tu hogar, remodelación y diseño", required=False),
            "subtitle": _resolve_value("HERO_SUBTITLE", db_map, default="Encuentra locales especializados en acabados, decoración, iluminación y más en Guayaquil.", required=False),
            "cta_primary_text": _resolve_value("HERO_CTA_PRIMARY_TEXT", db_map, default="Explorar Tiendas", required=False),
            "cta_primary_url": _resolve_value("HERO_CTA_PRIMARY_URL", db_map, default="#directorio", required=False),
            "cta_secondary_text": _resolve_value("HERO_CTA_SECONDARY_TEXT", db_map, default="Ver Plano", required=False),
            "cta_secondary_url": _resolve_value("HERO_CTA_SECONDARY_URL", db_map, default="#mapa", required=False),
            "photos": [m["url"] for m in hero_media],
            "durations": [m["duration_sec"] for m in hero_media],
            "media": hero_media,
        },
        "side_banners": side_banners,
    }