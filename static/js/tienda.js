const API_TIENDAS = "/api/web/tiendas";
const API_CATEGORIAS = "/api/web/categorias";
const API_PROMOS = "/api/web/promociones";
const API_HERO_LAYOUT = "/api/web/hero-layout";
const API_AUDITORIO = "/api/web/auditorio";
const API_AUDITORIO_RESERVAS = "/api/web/auditorio/reservas";
const API_FOOTER_HTML = "/api/web/footer/html";

let tiendas = [];
let categorias = [];
let promociones = [];
let auditorioInfo = null;
let reservasAuditorio = [];
let fechaCalendarioAuditorio = new Date();
let auditorioAbierto = false;
let plantaActual = "Planta Baja";
let categoriaActiva = "";
let consultaBusqueda = "";
const sliderTimers = [];
let modalMediaItems = [];
let modalMediaIndex = 0;

const DEFAULT_HERO_CFG = {
    side_cols: 2,
    side_rows: 2,
    transition_ms: 4500,
    fade_ms: 600,
    sections: {
        order: ["inicio", "directorio", "auditorio", "mapa"],
        show_hero: true,
        show_directory: true,
        show_auditorio: true,
        show_map: true
    },
    hero: {
        badge_text: "Centro Comercial Dicentro",
        title: "Todo para tu hogar, remodelación y diseño",
        subtitle: "Encuentra locales especializados en acabados, decoración, iluminación y más en Guayaquil.",
        cta_primary_text: "Explorar Tiendas",
        cta_primary_url: "#directorio",
        cta_secondary_text: "Ver Plano",
        cta_secondary_url: "#mapa",
        media: [],
        photos: []
    },
    side_banners: [
        { id: 1, title: "Acabados y Pisos", media: [], photos: [] },
        { id: 2, title: "Decoración y Hogar", media: [], photos: [] },
        { id: 3, title: "Iluminación", media: [], photos: [] },
        { id: 4, title: "Proyectos y Diseño", media: [], photos: [] }
    ]
};

document.addEventListener("DOMContentLoaded", () => {
    inicializarDicentro();
    document.addEventListener("keydown", (e) => {
        if (e.key === "Escape") cerrarModalLocal();
    });
});

async function inicializarDicentro() {
    cargarFooterDinamico();
    await cargarHeroDesdeEntorno();
    await cargarDatos();
    await cargarAuditorioPublico();
    configurarBuscador();
}

function escaparHtml(valor) {
    return String(valor ?? "")
        .replace(/&/g, "&amp;")
        .replace(/</g, "&lt;")
        .replace(/>/g, "&gt;")
        .replace(/"/g, "&quot;")
        .replace(/'/g, "&#39;");
}

function formatearWhatsappEc(rawPhone) {
    const digits = String(rawPhone || "").replace(/\D/g, "");
    if (!digits) return "";
    if (digits.startsWith("593")) return digits;
    if (digits.startsWith("0")) return `593${digits.slice(1)}`;
    return `593${digits}`;
}

function limpiarDescripcion(desc, categoryName) {
    const raw = String(desc || "").trim();
    if (!raw || /no especificada en las fuentes/i.test(raw)) {
        return categoryName
            ? `Local especializado en ${categoryName} en Centro Comercial Dicentro.`
            : "Local comercial en Centro Comercial Dicentro.";
    }
    return raw;
}

function esVideoUrl(url) {
    return /\.(mp4|webm|ogg|mov|m4v)(\?.*)?$/i.test(String(url || ""));
}

function limpiarSliders() {
    while (sliderTimers.length > 0) {
        const timerId = sliderTimers.pop();
        clearTimeout(timerId);
        clearInterval(timerId);
    }
}

function ejecutarScriptsInyectados(contenedor) {
    if (!contenedor) return;
    const scripts = contenedor.querySelectorAll("script");
    scripts.forEach((oldScript) => {
        const nuevoScript = document.createElement("script");
        Array.from(oldScript.attributes).forEach((attr) => {
            nuevoScript.setAttribute(attr.name, attr.value);
        });
        nuevoScript.textContent = oldScript.textContent;
        oldScript.parentNode.replaceChild(nuevoScript, oldScript);
    });
}

async function cargarFooterDinamico() {
    const host = document.getElementById("dicentro-footer-host");
    if (!host) return;
    try {
        const res = await fetch(API_FOOTER_HTML);
        if (!res.ok) return;
        const htmlText = await res.text();
        if (htmlText && htmlText.trim()) {
            host.innerHTML = htmlText;
            ejecutarScriptsInyectados(host);
        }
    } catch (e) {
        console.error("Error cargando footer dinámico:", e);
    }
}

function normalizarListaMedios(mediaList, fallbackPhotos, defaultSec = 6) {
    if (Array.isArray(mediaList) && mediaList.length > 0) {
        return mediaList
            .filter((item) => item && item.url)
            .map((item) => ({
                url: item.url,
                type: item.type || (esVideoUrl(item.url) ? "video" : "image"),
                duration_sec: Number(item.duration_sec) > 0 ? Number(item.duration_sec) : defaultSec
            }));
    }
    const urls = Array.isArray(fallbackPhotos) ? fallbackPhotos.filter(Boolean) : [];
    return urls.map((url) => ({
        url,
        type: esVideoUrl(url) ? "video" : "image",
        duration_sec: defaultSec
    }));
}

function montarSlider(containerEl, dotsEl, mediaItems, fallbackIntervalMs, fadeMs, pauseEl) {
    if (!containerEl) return;
    containerEl.innerHTML = "";
    if (dotsEl) dotsEl.innerHTML = "";

    const validItems = Array.isArray(mediaItems) ? mediaItems.filter((m) => m && m.url) : [];
    if (validItems.length === 0) return;

    const ms = Number(fallbackIntervalMs) > 0 ? Number(fallbackIntervalMs) : 4500;
    const fade = Number(fadeMs) > 0 ? Number(fadeMs) : 600;

    const slides = validItems.map((item, idx) => {
        const isVideo = item.type === "video";
        const el = document.createElement(isVideo ? "video" : "img");
        el.src = item.url;
        el.className = "slider-frame";
        el.style.transitionDuration = `${fade}ms`;
        el.style.opacity = idx === 0 ? "1" : "0";

        if (isVideo) {
            el.autoplay = true;
            el.muted = true;
            el.loop = true;
            el.playsInline = true;
        } else {
            el.alt = `Slide ${idx + 1}`;
        }

        containerEl.appendChild(el);

        let dot = null;
        if (dotsEl) {
            dot = document.createElement("button");
            dot.type = "button";
            dot.setAttribute("aria-label", `Ir a slide ${idx + 1}`);
            dot.className = idx === 0
                ? "h-2.5 w-6 rounded-full bg-amber-500 transition-all cursor-pointer"
                : "h-2.5 w-2.5 rounded-full bg-white/50 hover:bg-white/80 transition-all cursor-pointer";
            dot.addEventListener("click", () => goTo(idx));
            dotsEl.appendChild(dot);
        }

        return {
            el,
            dot,
            durationMs: Number(item.duration_sec) > 0 ? Number(item.duration_sec) * 1000 : ms
        };
    });

    let current = 0;
    let timerId = null;

    function clearTimer() {
        if (timerId) {
            clearTimeout(timerId);
            const idx = sliderTimers.indexOf(timerId);
            if (idx !== -1) sliderTimers.splice(idx, 1);
            timerId = null;
        }
    }

    function scheduleNext() {
        clearTimer();
        if (slides.length <= 1) return;
        const delay = slides[current].durationMs || ms;
        timerId = setTimeout(() => goTo(current + 1), delay);
        sliderTimers.push(timerId);
    }

    function goTo(nextIdx) {
        slides[current].el.style.opacity = "0";
        if (slides[current].dot) {
            slides[current].dot.className = "h-2.5 w-2.5 rounded-full bg-white/50 hover:bg-white/80 transition-all cursor-pointer";
        }
        current = (nextIdx + slides.length) % slides.length;
        slides[current].el.style.opacity = "1";
        if (slides[current].el.tagName === "VIDEO") {
            slides[current].el.currentTime = 0;
            slides[current].el.play().catch(() => {});
        }
        if (slides[current].dot) {
            slides[current].dot.className = "h-2.5 w-6 rounded-full bg-amber-500 transition-all cursor-pointer";
        }
        scheduleNext();
    }

    if (pauseEl && slides.length > 1) {
        pauseEl.addEventListener("mouseenter", clearTimer);
        pauseEl.addEventListener("mouseleave", scheduleNext);
    }

    scheduleNext();
}

function resolverOrdenSecciones(rawOrder) {
    const validSections = ["inicio", "directorio", "auditorio", "mapa"];
    const list = Array.isArray(rawOrder)
        ? rawOrder.filter((id) => validSections.includes(id))
        : [];
    validSections.forEach((sec) => {
        if (!list.includes(sec)) list.push(sec);
    });
    return list;
}

async function cargarHeroDesdeEntorno() {
    let cfg = DEFAULT_HERO_CFG;
    try {
        limpiarSliders();
        const res = await fetch(API_HERO_LAYOUT);
        if (res.ok) {
            const apiCfg = await res.json();
            cfg = {
                ...DEFAULT_HERO_CFG,
                ...apiCfg,
                sections: { ...DEFAULT_HERO_CFG.sections, ...(apiCfg.sections || {}) },
                hero: { ...DEFAULT_HERO_CFG.hero, ...(apiCfg.hero || {}) },
                side_banners: Array.isArray(apiCfg.side_banners) && apiCfg.side_banners.length
                    ? apiCfg.side_banners
                    : DEFAULT_HERO_CFG.side_banners
            };
        }
    } catch (e) {
        console.error("Error cargando hero desde entorno:", e);
    }

    const sideCol = document.getElementById("hero-side-col");
    const sideCols = Number(cfg.side_cols) || 2;
    const sideRows = Number(cfg.side_rows) || 2;

    if (sideCol) {
        sideCol.style.gridTemplateColumns = `repeat(${sideCols}, minmax(0, 1fr))`;
        sideCol.style.gridTemplateRows = `repeat(${sideRows}, minmax(222px, 1fr))`;
    }

    if (cfg.sections) {
        const mainEl = document.querySelector("main");
        const visibilityMap = {
            inicio: cfg.sections.show_hero !== false,
            directorio: cfg.sections.show_directory !== false,
            auditorio: cfg.sections.show_auditorio !== false,
            mapa: cfg.sections.show_map !== false
        };

        Object.entries(visibilityMap).forEach(([id, visible]) => {
            const node = document.getElementById(id);
            if (node) node.style.display = visible ? "" : "none";
        });

        if (mainEl) {
            resolverOrdenSecciones(cfg.sections.order).forEach((sectionId) => {
                const node = document.getElementById(sectionId);
                if (node && node.tagName === "SECTION") mainEl.appendChild(node);
            });
        }
    }

    const badgeEl = document.getElementById("hero-badge");
    const titleEl = document.getElementById("hero-title");
    const descEl = document.getElementById("hero-subtitle") || document.getElementById("hero-desc");
    const cta1El = document.getElementById("hero-cta-primary");
    const cta1TextEl = document.getElementById("hero-cta-primary-text");
    const cta2El = document.getElementById("hero-cta-secondary");
    const cta2TextEl = document.getElementById("hero-cta-secondary-text");

    if (badgeEl) {
        badgeEl.innerHTML = `<i class="fa-solid fa-house-chimney-window mr-1.5"></i> ${escaparHtml(cfg.hero?.badge_text || DEFAULT_HERO_CFG.hero.badge_text)}`;
    }
    if (titleEl) titleEl.textContent = cfg.hero?.title || DEFAULT_HERO_CFG.hero.title;
    if (descEl) descEl.textContent = cfg.hero?.subtitle || DEFAULT_HERO_CFG.hero.subtitle;
    if (cta1El && cfg.hero?.cta_primary_url) cta1El.href = cfg.hero.cta_primary_url;
    if (cta1TextEl) cta1TextEl.textContent = cfg.hero?.cta_primary_text || DEFAULT_HERO_CFG.hero.cta_primary_text;
    if (cta2El && cfg.hero?.cta_secondary_url) cta2El.href = cfg.hero.cta_secondary_url;
    if (cta2TextEl) cta2TextEl.textContent = cfg.hero?.cta_secondary_text || DEFAULT_HERO_CFG.hero.cta_secondary_text;

    const intervalMs = Number(cfg.transition_ms) || 4500;
    const fadeMs = Number(cfg.fade_ms) || 600;
    const defaultSec = Math.max(1, Math.round(intervalMs / 1000));

    const heroItems = normalizarListaMedios(cfg.hero?.media, cfg.hero?.photos, defaultSec);
    montarSlider(
        document.getElementById("hero-primary-slides"),
        document.getElementById("hero-primary-dots"),
        heroItems,
        intervalMs,
        fadeMs,
        document.getElementById("hero-primary-col")
    );

    if (sideCol) {
        sideCol.innerHTML = "";
        const totalSlots = Math.max(sideCols * sideRows, cfg.side_banners.length);
        for (let i = 0; i < totalSlots; i++) {
            const banner = cfg.side_banners[i] || { id: i + 1, title: `Banner ${i + 1}`, media: [], photos: [] };
            const card = document.createElement("div");
            card.className = "relative overflow-hidden rounded-2xl min-h-[222px] bg-slate-900 text-white flex flex-col justify-between p-4 shadow-md border border-slate-700/60 group";

            const slidesWrap = document.createElement("div");
            slidesWrap.className = "absolute inset-0 z-0";

            const overlay = document.createElement("div");
            overlay.className = "absolute inset-0 z-10 bg-gradient-to-t from-slate-950/85 via-slate-950/25 to-transparent pointer-events-none";

            const dotsWrap = document.createElement("div");
            dotsWrap.className = "relative z-20 flex items-center justify-end gap-1.5";

            const label = document.createElement("span");
            label.className = "relative z-20 text-xs sm:text-sm font-extrabold tracking-tight text-white drop-shadow";
            label.textContent = banner.title || `Banner ${i + 1}`;

            card.appendChild(slidesWrap);
            card.appendChild(overlay);
            card.appendChild(dotsWrap);
            card.appendChild(label);
            sideCol.appendChild(card);

            const bannerItems = normalizarListaMedios(banner.media, banner.photos, defaultSec);
            montarSlider(slidesWrap, dotsWrap, bannerItems, intervalMs, fadeMs, card);
        }
    }
}

async function cargarDatos() {
    try {
        const [resTiendas, resCats, resPromos] = await Promise.allSettled([
            fetch(API_TIENDAS),
            fetch(API_CATEGORIAS),
            fetch(API_PROMOS)
        ]);

        tiendas = resTiendas.status === "fulfilled" && resTiendas.value.ok
            ? await resTiendas.value.json()
            : [];

        categorias = resCats.status === "fulfilled" && resCats.value.ok
            ? await resCats.value.json()
            : [];

        promociones = resPromos.status === "fulfilled" && resPromos.value.ok
            ? await resPromos.value.json()
            : [];

        renderizarBarraCategorias();
        renderizarDirectorio();
        renderizarPlanoMapa(plantaActual);
    } catch (e) {
        console.error("Error cargando datos:", e);
    }
}

function normalizarDiaIso(valor) {
    if (!valor) return "";
    const match = String(valor).trim().match(/^(\d{4}-\d{2}-\d{2})/);
    if (match) return match[1];
    const d = new Date(valor);
    if (Number.isNaN(d.getTime())) return "";
    return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-${String(d.getDate()).padStart(2, "0")}`;
}

function expandirDiasEvento(inicioStr, finStr) {
    const inicio = normalizarDiaIso(inicioStr);
    const fin = normalizarDiaIso(finStr || inicioStr);
    if (!inicio) return [];
    const dias = [];
    const cursor = new Date(`${inicio}T00:00:00`);
    const limite = new Date(`${fin || inicio}T00:00:00`);
    if (Number.isNaN(cursor.getTime()) || Number.isNaN(limite.getTime())) return [inicio];
    let guard = 0;
    while (cursor <= limite && guard < 366) {
        dias.push(`${cursor.getFullYear()}-${String(cursor.getMonth() + 1).padStart(2, "0")}-${String(cursor.getDate()).padStart(2, "0")}`);
        cursor.setDate(cursor.getDate() + 1);
        guard += 1;
    }
    return dias;
}

async function cargarAuditorioPublico() {
    try {
        const [resInfo, resReservas] = await Promise.allSettled([
            fetch(API_AUDITORIO),
            fetch(API_AUDITORIO_RESERVAS)
        ]);

        auditorioInfo = resInfo.status === "fulfilled" && resInfo.value.ok
            ? await resInfo.value.json()
            : null;

        const rawReservas = resReservas.status === "fulfilled" && resReservas.value.ok
            ? await resReservas.value.json()
            : [];

        reservasAuditorio = Array.isArray(rawReservas)
            ? rawReservas
            : (Array.isArray(rawReservas?.items) ? rawReservas.items : []);

        renderizarInfoAuditorio();
        if (auditorioAbierto) {
            renderizarCalendarioAuditorio();
            renderizarEventosAuditorio();
        }
    } catch (e) {
        console.error("Error cargando auditorio:", e);
    }
}

function toggleCalendarioAuditorio(forzarEstado) {
    auditorioAbierto = typeof forzarEstado === "boolean" ? forzarEstado : !auditorioAbierto;
    const panel = document.getElementById("auditorio-panel");
    const btn = document.getElementById("btn-toggle-auditorio");
    const btnText = document.getElementById("btn-toggle-auditorio-text");
    const icon = document.getElementById("btn-toggle-auditorio-icon");

    if (panel) panel.classList.toggle("hidden", !auditorioAbierto);
    if (btn) btn.setAttribute("aria-expanded", String(auditorioAbierto));
    if (btnText) btnText.textContent = auditorioAbierto ? "Ocultar Calendario" : "Ver Calendario";
    if (icon) icon.classList.toggle("rotate-180", auditorioAbierto);

    if (auditorioAbierto) {
        renderizarCalendarioAuditorio();
        renderizarEventosAuditorio();
    }
}

function renderizarInfoAuditorio() {
    if (!auditorioInfo) return;
    const badgeEl = document.getElementById("auditorio-badge");
    const titleEl = document.getElementById("auditorio-title");
    const subEl = document.getElementById("auditorio-subtitle");
    const specsEl = document.getElementById("auditorio-specs");

    if (badgeEl && auditorioInfo.badge_text) badgeEl.textContent = auditorioInfo.badge_text;
    if (titleEl && (auditorioInfo.title || auditorioInfo.name)) {
        titleEl.textContent = auditorioInfo.title || auditorioInfo.name;
    }
    if (subEl && (auditorioInfo.description || auditorioInfo.subtitle)) {
        subEl.textContent = auditorioInfo.description || auditorioInfo.subtitle;
    }

    const specs = Array.isArray(auditorioInfo.amenities)
        ? auditorioInfo.amenities
        : (Array.isArray(auditorioInfo.features) ? auditorioInfo.features : []);

    if (specsEl && specs.length > 0) {
        specsEl.innerHTML = specs.map((item) => {
            const label = typeof item === "string" ? item : (item?.label || item?.name || "");
            const icon = typeof item === "object" && item?.icon
                ? `<i class="fa-solid ${escaparHtml(item.icon)} text-amber-200"></i>`
                : "";
            return `<span class="inline-flex items-center gap-1.5 text-xs font-semibold bg-white/15 text-white border border-white/25 px-3 py-1 rounded-xl">${icon}<span>${escaparHtml(label)}</span></span>`;
        }).join("");
    }
}

function cambiarMesAuditorio(delta) {
    fechaCalendarioAuditorio = new Date(
        fechaCalendarioAuditorio.getFullYear(),
        fechaCalendarioAuditorio.getMonth() + delta,
        1
    );
    renderizarCalendarioAuditorio();
    renderizarEventosAuditorio();
}

function renderizarCalendarioAuditorio() {
    const monthLabel = document.getElementById("auditorio-cal-month-label");
    const weekdaysEl = document.getElementById("auditorio-weekdays");
    const gridEl = document.getElementById("auditorio-calendar-grid");
    if (!gridEl) return;

    const year = fechaCalendarioAuditorio.getFullYear();
    const month = fechaCalendarioAuditorio.getMonth();

    if (monthLabel) {
        monthLabel.textContent = fechaCalendarioAuditorio.toLocaleDateString("es-EC", {
            month: "long",
            year: "numeric"
        });
    }

    if (weekdaysEl && !weekdaysEl.children.length) {
        const days = ["Dom", "Lun", "Mar", "Mié", "Jue", "Vie", "Sáb"];
        weekdaysEl.innerHTML = days.map((d) => `<div>${d}</div>`).join("");
    }

    const mapaOcupacion = new Map();
    reservasAuditorio.forEach((ev) => {
        const start = ev.start_date || ev.fecha_inicio || ev.date || ev.fecha;
        const end = ev.end_date || ev.fecha_fin || start;
        expandirDiasEvento(start, end).forEach((dia) => {
            if (!mapaOcupacion.has(dia)) mapaOcupacion.set(dia, []);
            mapaOcupacion.get(dia).push(ev);
        });
    });

    const firstDayIdx = new Date(year, month, 1).getDay();
    const daysInMonth = new Date(year, month + 1, 0).getDate();

    let html = Array.from({ length: firstDayIdx }, () => `<div class="h-14 rounded-xl bg-transparent"></div>`).join("");
    for (let day = 1; day <= daysInMonth; day++) {
        const iso = `${year}-${String(month + 1).padStart(2, "0")}-${String(day).padStart(2, "0")}`;
        const eventosDia = mapaOcupacion.get(iso) || [];
        const ocupado = eventosDia.length > 0;
        const cls = ocupado
            ? "bg-amber-500/15 border-amber-500/60 text-amber-950 font-extrabold"
            : "bg-emerald-500/10 border-emerald-500/40 text-emerald-900 font-semibold";
        const resumen = ocupado
            ? escaparHtml(eventosDia.map((e) => e.title || e.titulo_evento || "Reservado").join(" / "))
            : "Disponible";

        html += `
            <div class="h-14 rounded-xl border ${cls} p-1.5 flex flex-col justify-between text-left transition">
                <div class="flex items-center justify-between text-xs">
                    <span>${day}</span>
                    <span class="w-1.5 h-1.5 rounded-full ${ocupado ? "bg-amber-600" : "bg-emerald-600"}"></span>
                </div>
                <span class="text-[9px] leading-tight line-clamp-1 ${ocupado ? "text-amber-900" : "text-emerald-800/80"}">${resumen}</span>
            </div>
        `;
    }
    gridEl.innerHTML = html;
}

function renderizarEventosAuditorio() {
    const listEl = document.getElementById("auditorio-events-list");
    const countEl = document.getElementById("auditorio-events-count");
    if (!listEl) return;

    const year = fechaCalendarioAuditorio.getFullYear();
    const month = fechaCalendarioAuditorio.getMonth();
    const prefix = `${year}-${String(month + 1).padStart(2, "0")}`;

    const eventosMes = reservasAuditorio.filter((ev) => {
        const start = normalizarDiaIso(ev.start_date || ev.fecha_inicio || ev.date || ev.fecha);
        const end = normalizarDiaIso(ev.end_date || ev.fecha_fin || start);
        return (start && start.startsWith(prefix)) || (end && end.startsWith(prefix));
    });

    if (countEl) countEl.textContent = String(eventosMes.length);

    if (eventosMes.length === 0) {
        listEl.innerHTML = `<div class="bg-slate-50 border border-slate-200/80 rounded-2xl p-6 text-center text-xs text-slate-400">No hay eventos registrados en este mes.</div>`;
        return;
    }

    listEl.innerHTML = eventosMes.map((ev) => {
        const titulo = escaparHtml(ev.title || ev.titulo_evento || "Evento");
        const promotor = escaparHtml(ev.promoter || ev.company || ev.promotor || "");
        const espacio = escaparHtml(ev.space || ev.location || ev.espacio || "");
        const fechaInicio = escaparHtml(ev.start_date || ev.fecha_inicio || ev.date || "");
        const fechaFin = escaparHtml(ev.end_date || ev.fecha_fin || "");
        const horario = escaparHtml(ev.schedule || ev.time_range || ev.hora_inicio || "");
        const estado = escaparHtml(ev.status || ev.estado || "");
        const afiche = (ev.poster_url || ev.image_url || ev.foto_afiche || "").trim();
        const rango = fechaFin && fechaFin !== fechaInicio ? `${fechaInicio} - ${fechaFin}` : fechaInicio;

        return `
            <article class="bg-slate-50 border border-slate-200/90 rounded-2xl p-3.5 shadow-2xs flex gap-3.5 items-start">
                ${afiche ? `<img src="${escaparHtml(afiche)}" alt="${titulo}" class="w-16 h-20 rounded-xl object-cover shrink-0 bg-slate-100 border border-slate-200">` : ""}
                <div class="min-w-0 flex-1 space-y-1">
                    <div class="flex items-center justify-between gap-2">
                        ${rango ? `<span class="text-[10px] font-bold text-amber-800 bg-amber-50 border border-amber-200/70 px-2 py-0.5 rounded">${rango}</span>` : "<span></span>"}
                        ${estado ? `<span class="text-[10px] font-bold text-slate-600 bg-slate-100 px-2 py-0.5 rounded">${estado}</span>` : ""}
                    </div>
                    <h4 class="text-sm font-extrabold text-slate-900 line-clamp-1">${titulo}</h4>
                    ${promotor ? `<p class="text-xs text-slate-600 line-clamp-1">${promotor}</p>` : ""}
                    <div class="flex flex-wrap gap-x-3 gap-y-0.5 text-[11px] text-slate-500 pt-0.5">
                        ${horario ? `<span><i class="fa-regular fa-clock text-amber-600 mr-1"></i>${horario}</span>` : ""}
                        ${espacio ? `<span><i class="fa-solid fa-location-dot text-amber-600 mr-1"></i>${espacio}</span>` : ""}
                    </div>
                </div>
            </article>
        `;
    }).join("");
}

function renderizarBarraCategorias() {
    const barra = document.getElementById("contenedor-categorias") || document.getElementById("categorias-scroll");
    if (!barra) return;

    if (!Array.isArray(categorias) || categorias.length === 0) {
        categoriaActiva = "";
        barra.innerHTML = `<span class="text-xs text-slate-400">No hay categorías configuradas.</span>`;
        return;
    }

    if (!categoriaActiva) {
        categoriaActiva = categorias[0].slug || categorias[0].name || "";
    }

    barra.innerHTML = categorias.map((c, idx) => {
        const valorFiltro = c.slug || c.name || "";
        const esActiva = categoriaActiva ? valorFiltro === categoriaActiva : idx === 0;
        const cls = esActiva
            ? "cat-btn active bg-slate-900 text-white px-4 py-2 rounded-xl text-xs font-semibold shadow-2xs transition shrink-0 cursor-pointer"
            : "cat-btn bg-slate-100 hover:bg-slate-200/80 text-slate-700 px-4 py-2 rounded-xl text-xs font-semibold transition shrink-0 cursor-pointer";
        return `
            <button type="button" onclick="filtrarPorCategoria('${escaparHtml(valorFiltro)}', this)" class="${cls}">
                <i class="fa-solid ${escaparHtml(c.icon || "fa-store")} mr-1.5"></i> ${escaparHtml(c.name)}
            </button>
        `;
    }).join("");
}

function obtenerFotoPrincipalTienda(t) {
    return (
        (t.logo_url || "").trim() ||
        (t.photo_1 || "").trim() ||
        (t.photo_2 || "").trim() ||
        (t.photo_3 || "").trim() ||
        ""
    );
}

function renderStoreMediaPlaceholder(storeName) {
    const safeName = escaparHtml(storeName || "Local");
    return `
        <div class="w-full h-full flex flex-col items-center justify-center text-slate-400 gap-1.5 px-3 text-center bg-gradient-to-br from-slate-100 to-slate-200/70">
            <div class="w-9 h-9 rounded-lg bg-white/90 border border-slate-200 flex items-center justify-center text-amber-600">
                <i class="fa-solid fa-store text-sm"></i>
            </div>
            <span class="text-[11px] font-semibold text-slate-600 line-clamp-1">${safeName}</span>
        </div>
    `;
}

function renderizarDirectorio() {
    const grid = document.getElementById("stores-grid") || document.getElementById("catalog-container");
    const headingEl = document.getElementById("active-category-heading");
    const countEl = document.getElementById("active-category-count");
    if (!grid) return;

    const catObj = categorias.find((c) => (c.slug || c.name) === categoriaActiva);
    const catLabel = catObj ? catObj.name : "Locales";

    const filtradas = tiendas.filter((store) => {
        if (consultaBusqueda) {
            return (
                (store.name || "").toLowerCase().includes(consultaBusqueda) ||
                (store.local_number || "").toLowerCase().includes(consultaBusqueda) ||
                (store.category_name || "").toLowerCase().includes(consultaBusqueda) ||
                (store.description || "").toLowerCase().includes(consultaBusqueda)
            );
        }
        if (!categoriaActiva) return true;
        return (
            (store.category || "").toLowerCase() === categoriaActiva.toLowerCase() ||
            (store.category_name || "").toLowerCase() === catLabel.toLowerCase()
        );
    });

    if (headingEl) {
        headingEl.textContent = consultaBusqueda
            ? `Resultados para "${consultaBusqueda}"`
            : catLabel;
    }
    if (countEl) {
        countEl.textContent = `${filtradas.length} ${filtradas.length === 1 ? "local" : "locales"}`;
    }

    if (filtradas.length === 0) {
        grid.innerHTML = `<div class="col-span-full text-center py-12 text-slate-500 text-xs bg-white rounded-2xl border border-slate-200">No se encontraron locales comerciales.</div>`;
        return;
    }

    grid.innerHTML = filtradas.map((store) => {
        const safeName = escaparHtml(store.name);
        const safeLocal = escaparHtml(store.local_number);
        const safeCategory = escaparHtml(store.category_name || "General");
        const safeDescription = escaparHtml(limpiarDescripcion(store.description, store.category_name));
        const safeHours = escaparHtml(store.hours || "Horario habitual");
        const fotoUrl = obtenerFotoPrincipalTienda(store);
        const waDigits = formatearWhatsappEc(store.whatsapp);

        const mediaHtml = fotoUrl
            ? `<img src="${escaparHtml(fotoUrl)}" alt="${safeName}" class="w-full h-full object-cover" onerror="this.parentElement.innerHTML = renderStoreMediaPlaceholder(${JSON.stringify(store.name || "")});">`
            : renderStoreMediaPlaceholder(store.name);

        const badgeCat = consultaBusqueda || !categoriaActiva
            ? `<span class="inline-block text-[10px] font-bold bg-slate-100 text-slate-600 px-2 py-0.5 rounded-md mb-1.5">${safeCategory}</span>`
            : "";

        const waBtn = waDigits
            ? `<a href="https://wa.me/${escaparHtml(waDigits)}" target="_blank" rel="noopener noreferrer" class="font-bold text-emerald-600 hover:underline flex items-center gap-1"><i class="fa-brands fa-whatsapp"></i> WhatsApp</a>`
            : "";

        return `
            <div class="bg-white rounded-2xl border border-slate-200/90 overflow-hidden flex flex-col justify-between shadow-2xs hover:shadow-md transition min-w-0">
                <div>
                    <div class="h-36 bg-slate-100 overflow-hidden">
                        ${mediaHtml}
                    </div>
                    <div class="p-4">
                        <div class="flex items-start justify-between gap-2 mb-1">
                            <h3 class="text-sm font-bold text-slate-900 leading-snug line-clamp-1">${safeName}</h3>
                            <span class="shrink-0 text-[10px] font-bold text-amber-800 bg-amber-50 border border-amber-200/60 px-2 py-0.5 rounded">Local ${safeLocal}</span>
                        </div>
                        ${badgeCat}
                        <p class="text-xs text-slate-500 line-clamp-2">${safeDescription}</p>
                    </div>
                </div>
                <div class="px-4 pb-4 pt-2.5 border-t border-slate-100 flex items-center justify-between gap-2 text-xs">
                    <span class="text-slate-400 truncate text-[11px]"><i class="fa-regular fa-clock text-amber-600 mr-1"></i> ${safeHours}</span>
                    <div class="flex items-center gap-2.5 shrink-0">
                        <button type="button" onclick="abrirModalLocalPorId(${Number(store.id)})"
                            class="font-bold text-slate-900 hover:text-amber-600 transition inline-flex items-center gap-1 cursor-pointer">
                            <span>Ver más</span>
                            <i class="fa-solid fa-arrow-up-right-from-square text-[10px]"></i>
                        </button>
                        ${waBtn}
                    </div>
                </div>
            </div>
        `;
    }).join("");
}

function filtrarPorCategoria(valor, botonEl = null) {
    categoriaActiva = valor || "";
    document.querySelectorAll(".cat-btn").forEach((btn) => {
        btn.className = "cat-btn bg-slate-100 hover:bg-slate-200/80 text-slate-700 px-4 py-2 rounded-xl text-xs font-semibold transition shrink-0 cursor-pointer";
    });
    if (botonEl) {
        botonEl.className = "cat-btn active bg-slate-900 text-white px-4 py-2 rounded-xl text-xs font-semibold shadow-2xs transition shrink-0 cursor-pointer";
    }
    renderizarDirectorio();
}

function configurarBuscador() {
    const input = document.getElementById("store-search-input") || document.getElementById("input-busqueda");
    if (!input) return;
    input.addEventListener("input", (e) => {
        consultaBusqueda = e.target.value.toLowerCase().trim();
        renderizarDirectorio();
    });
}

function focusSearch() {
    setTimeout(() => {
        const input = document.getElementById("store-search-input") || document.getElementById("input-busqueda");
        if (input) input.focus();
    }, 250);
}

function scrollCategorias(distancia) {
    const c = document.getElementById("contenedor-categorias") || document.getElementById("categorias-scroll");
    if (c) c.scrollBy({ left: distancia, behavior: "smooth" });
}

function construirMediosLocal(t) {
    const captions = t.media_captions || t.captions || {};
    const items = [];

    const fotoDefs = [
        { key: "main_photo", url: (t.logo_url || "").trim(), fallback: "Foto Principal" },
        { key: "photo_1", url: (t.photo_1 || "").trim(), fallback: "Foto 1" },
        { key: "photo_2", url: (t.photo_2 || "").trim(), fallback: "Foto 2" },
        { key: "photo_3", url: (t.photo_3 || "").trim(), fallback: "Foto 3" },
        { key: "photo_4", url: (t.photo_4 || "").trim(), fallback: "Foto 4" },
        { key: "photo_5", url: (t.photo_5 || "").trim(), fallback: "Foto 5" }
    ];

    fotoDefs.forEach((def) => {
        if (def.url) {
            items.push({
                type: "image",
                url: def.url,
                caption: (captions[def.key] || "").trim() || def.fallback
            });
        }
    });

    const videoUrl = (t.video_url || "").trim();
    if (videoUrl) {
        items.push({
            type: "video",
            url: videoUrl,
            caption: (captions.video_file || "").trim() || "Video del Local"
        });
    }

    return items;
}

function renderizarMiniaturaLocal(item, idx, isSelected) {
    const borderCls = isSelected
        ? "border-amber-600 ring-2 ring-amber-500/30 bg-amber-50/50"
        : "border-slate-200 hover:border-slate-300 bg-white";

    const thumbVisual = item.type === "video"
        ? `
            <div class="relative w-full h-14 rounded-lg overflow-hidden bg-slate-900 flex items-center justify-center text-white">
                <video src="${escaparHtml(item.url)}#t=0.5" muted preload="metadata" class="max-w-full max-h-full w-full h-full object-cover opacity-75"></video>
                <span class="absolute inset-0 flex items-center justify-center bg-slate-950/35">
                    <span class="w-6 h-6 rounded-full bg-amber-600 text-white flex items-center justify-center shadow">
                        <i class="fa-solid fa-play text-[10px] ml-0.5"></i>
                    </span>
                </span>
            </div>
        `
        : `
            <div class="w-full h-14 rounded-lg overflow-hidden bg-slate-100">
                <img src="${escaparHtml(item.url)}" alt="${escaparHtml(item.caption)}" class="max-w-full max-h-full w-full h-full object-cover">
            </div>
        `;

    return `
        <button type="button" onclick="seleccionarMedioModal(${idx})"
            class="w-24 lg:w-full shrink-0 text-left p-1.5 rounded-xl border ${borderCls} transition cursor-pointer space-y-1">
            ${thumbVisual}
            <p class="text-[10px] font-semibold text-slate-700 line-clamp-1">${escaparHtml(item.caption)}</p>
        </button>
    `;
}

function renderizarEscenarioMedioModal() {
    const thumbsCol = document.getElementById("modal-media-thumbs-col");
    const centerCol = document.getElementById("modal-center-viewer-col");
    const viewerEl = document.getElementById("modal-main-viewer");
    const captionBox = document.getElementById("modal-photo-caption-box");
    const captionEl = document.getElementById("modal-active-media-caption");
    const counterEl = document.getElementById("modal-media-counter");

    if (!thumbsCol || !centerCol || !viewerEl) return;

    if (!modalMediaItems.length) {
        thumbsCol.classList.add("hidden");
        centerCol.className = "lg:col-span-8 min-w-0 min-h-0 h-[280px] rounded-2xl border border-slate-200 bg-slate-50 overflow-hidden flex items-center justify-center p-4";
        viewerEl.innerHTML = `<div class="text-center text-slate-400 text-xs px-4">Este local no tiene fotos ni video cargados.</div>`;
        if (captionBox) captionBox.classList.add("hidden");
        return;
    }

    thumbsCol.classList.remove("hidden");
    if (captionBox) captionBox.classList.remove("hidden");

    const actual = modalMediaItems[modalMediaIndex] || modalMediaItems[0];

    if (actual.type === "video") {
        centerCol.className = "lg:col-span-6 min-w-0 min-h-0 h-[320px] sm:h-[420px] lg:h-[460px] rounded-2xl border border-slate-200 bg-slate-950 overflow-hidden flex items-center justify-center p-2";
        viewerEl.innerHTML = `<video id="modal-active-video" src="${escaparHtml(actual.url)}" controls autoplay playsinline class="max-w-full max-h-full w-auto h-auto object-contain rounded-xl"></video>`;
    } else {
        centerCol.className = "lg:col-span-6 min-w-0 min-h-0 h-[320px] sm:h-[420px] lg:h-[460px] rounded-2xl border border-slate-200 bg-slate-50 overflow-hidden flex items-center justify-center p-2";
        viewerEl.innerHTML = `<img src="${escaparHtml(actual.url)}" alt="${escaparHtml(actual.caption)}" class="max-w-full max-h-full w-auto h-auto object-contain rounded-xl">`;
    }

    if (captionEl) captionEl.textContent = actual.caption;
    if (counterEl) counterEl.textContent = `${modalMediaIndex + 1} / ${modalMediaItems.length}`;

    thumbsCol.innerHTML = modalMediaItems
        .map((item, idx) => renderizarMiniaturaLocal(item, idx, idx === modalMediaIndex))
        .join("");
}

function seleccionarMedioModal(indice) {
    if (!modalMediaItems.length) return;
    const prevVideo = document.getElementById("modal-active-video");
    if (prevVideo) prevVideo.pause();
    modalMediaIndex = Math.max(0, Math.min(indice, modalMediaItems.length - 1));
    renderizarEscenarioMedioModal();
}

function abrirModalLocalPorId(id) {
    const store = tiendas.find((x) => Number(x.id) === Number(id));
    if (!store) return;

    const modal = document.getElementById("storeDetailModal");
    if (!modal) return;

    document.getElementById("modal-store-name").textContent = store.name || "Local";
    document.getElementById("modal-store-category").textContent = store.category_name || store.category || "General";
    document.getElementById("modal-store-local").textContent = store.local_number ? `Local ${store.local_number}` : "Local";
    document.getElementById("modal-store-floor").textContent = store.floor_level || "Planta Baja";
    document.getElementById("modal-store-hours").innerHTML = store.hours
        ? `<i class="fa-regular fa-clock text-amber-600 mr-1"></i> ${escaparHtml(store.hours)}`
        : "";
    document.getElementById("modal-store-description").textContent = limpiarDescripcion(store.description, store.category_name);

    const waLink = document.getElementById("modal-store-whatsapp");
    const waDigits = formatearWhatsappEc(store.whatsapp);
    if (waLink) {
        if (waDigits) {
            waLink.href = `https://wa.me/${waDigits}`;
            waLink.classList.remove("pointer-events-none", "opacity-50");
        } else {
            waLink.href = "#";
            waLink.classList.add("pointer-events-none", "opacity-50");
        }
    }

    modalMediaItems = construirMediosLocal(store);
    modalMediaIndex = 0;
    renderizarEscenarioMedioModal();

    modal.classList.remove("hidden");
    modal.classList.add("flex");
}

function cerrarModalLocal() {
    const modal = document.getElementById("storeDetailModal");
    if (!modal) return;
    const videos = modal.querySelectorAll("video");
    videos.forEach((v) => v.pause());
    modal.classList.add("hidden");
    modal.classList.remove("flex");
}

function switchFloor(floor) {
    plantaActual = floor;
    const btnPb = document.getElementById("btn-floor-pb");
    const btnPa = document.getElementById("btn-floor-pa");
    if (btnPb) {
        btnPb.className = floor === "PB"
            ? "px-6 py-2.5 rounded-xl font-bold text-sm bg-amber-600 text-white shadow-lg transition cursor-pointer"
            : "px-6 py-2.5 rounded-xl font-bold text-sm bg-slate-800 text-slate-300 border border-slate-700 hover:bg-slate-700 transition cursor-pointer";
    }
    if (btnPa) {
        btnPa.className = floor === "PA"
            ? "px-6 py-2.5 rounded-xl font-bold text-sm bg-amber-600 text-white shadow-lg transition cursor-pointer"
            : "px-6 py-2.5 rounded-xl font-bold text-sm bg-slate-800 text-slate-300 border border-slate-700 hover:bg-slate-700 transition cursor-pointer";
    }
    renderizarPlanoMapa(floor);
}

function renderizarPlanoMapa(floor) {
    const container = document.getElementById("map-slots-container");
    if (!container) return;

    const floorName = floor === "PA" ? "Planta Alta" : "Planta Baja";
    const localesPiso = tiendas.filter((t) => (t.floor_level || "").toLowerCase() === floorName.toLowerCase());

    if (localesPiso.length === 0) {
        container.innerHTML = `<div class="col-span-full text-center py-12 text-slate-400 text-xs">No hay locales registrados en ${escaparHtml(floorName)}.</div>`;
        return;
    }

    container.innerHTML = localesPiso.map((store) => `
        <button type="button" onclick="seleccionarLocalMapa(${Number(store.id)})"
            class="store-map-slot border rounded-xl p-3 cursor-pointer flex flex-col justify-between text-left bg-amber-500/10 border-amber-500/30 hover:border-amber-400 text-amber-300 transition">
            <div class="flex justify-between items-center text-[10px] font-bold">
                <span>Local ${escaparHtml(store.local_number)}</span>
            </div>
            <div class="my-2 font-semibold text-xs text-white truncate">${escaparHtml(store.name)}</div>
        </button>
    `).join("");
}

function seleccionarLocalMapa(storeId) {
    const store = tiendas.find((x) => Number(x.id) === Number(storeId));
    if (!store) return;

    const codeEl = document.getElementById("map-detail-code");
    const nameEl = document.getElementById("map-detail-name");
    const catEl = document.getElementById("map-detail-cat");
    const btn = document.getElementById("map-detail-action-btn");

    if (codeEl) codeEl.textContent = `LOCAL ${store.local_number || ""}`;
    if (nameEl) nameEl.textContent = store.name || "Local";
    if (catEl) catEl.textContent = store.category_name || store.category || "General";
    if (btn) {
        btn.disabled = false;
        btn.className = "w-full bg-amber-600 hover:bg-amber-700 text-white py-2.5 rounded-xl text-xs font-bold transition cursor-pointer";
        btn.textContent = "Ver Detalles del Local";
        btn.onclick = () => abrirModalLocalPorId(store.id);
    }
}