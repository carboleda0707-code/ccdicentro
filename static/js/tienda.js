const API_TIENDAS = "/api/web/tiendas";
const API_CATEGORIAS = "/api/web/categorias";
const API_PROMOS = "/api/web/promociones";
const API_HERO_LAYOUT = "/api/web/hero-layout";
const API_AUDITORIO = "/api/web/auditorio";
const API_AUDITORIO_RESERVAS = "/api/web/auditorio/reservas";

let tiendas = [];
let categorias = [];
let promociones = [];
let auditorioInfo = null;
let reservasAuditorio = [];
let fechaCalendarioAuditorio = new Date();
let auditorioAbierto = false;
let plantaActual = "Planta Baja";
const sliderTimers = [];
let modalMediaItems = [];
let modalMediaIndex = 0;

document.addEventListener("DOMContentLoaded", () => {
    inicializarDicentro();
    document.addEventListener("keydown", (e) => {
        if (e.key === "Escape") cerrarModalLocal();
    });
});

async function inicializarDicentro() {
    await cargarHeroDesdeEntorno();
    await cargarDatos();
    await cargarAuditorioPublico();
    irAInicio();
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

function limpiarSliders() {
    while (sliderTimers.length > 0) {
        const timerId = sliderTimers.pop();
        clearInterval(timerId);
    }
}

function montarSlider(containerEl, dotsEl, photos, intervalMs, fadeMs, pauseEl) {
    if (!containerEl) return;
    containerEl.innerHTML = "";
    if (dotsEl) dotsEl.innerHTML = "";

    const validPhotos = Array.isArray(photos) ? photos.filter(Boolean) : [];
    if (validPhotos.length === 0) return;

    const ms = Number(intervalMs) > 0 ? Number(intervalMs) : 4500;
    const fade = Number(fadeMs) > 0 ? Number(fadeMs) : 600;

    const slides = validPhotos.map((url, idx) => {
        const img = document.createElement("img");
        img.src = url;
        img.alt = `Slide ${idx + 1}`;
        img.className = "slider-frame";
        img.style.transitionDuration = `${fade}ms`;
        img.style.opacity = idx === 0 ? "1" : "0";
        containerEl.appendChild(img);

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
        return { img, dot };
    });

    let current = 0;
    let timerId = null;

    function goTo(nextIdx) {
        slides[current].img.style.opacity = "0";
        if (slides[current].dot) {
            slides[current].dot.className = "h-2.5 w-2.5 rounded-full bg-white/50 hover:bg-white/80 transition-all cursor-pointer";
        }
        current = (nextIdx + slides.length) % slides.length;
        slides[current].img.style.opacity = "1";
        if (slides[current].dot) {
            slides[current].dot.className = "h-2.5 w-6 rounded-full bg-amber-500 transition-all cursor-pointer";
        }
    }

    function startAutoplay() {
        if (slides.length <= 1 || timerId) return;
        timerId = setInterval(() => goTo(current + 1), ms);
        sliderTimers.push(timerId);
    }

    function stopAutoplay() {
        if (timerId) {
            clearInterval(timerId);
            const idx = sliderTimers.indexOf(timerId);
            if (idx !== -1) sliderTimers.splice(idx, 1);
            timerId = null;
        }
    }

    if (pauseEl && slides.length > 1) {
        pauseEl.addEventListener("mouseenter", stopAutoplay);
        pauseEl.addEventListener("mouseleave", startAutoplay);
    }

    startAutoplay();
}

async function cargarHeroDesdeEntorno() {
    try {
        limpiarSliders();
        const res = await fetch(API_HERO_LAYOUT);
        if (!res.ok) return;
        const cfg = await res.json();

        const mainGrid = document.getElementById("hero-main-grid");
        const primaryCol = document.getElementById("hero-primary-col");
        const sideCol = document.getElementById("hero-side-col");

        if (mainGrid) {
            if (cfg.grid_cols) mainGrid.style.setProperty("--hero-grid-cols", cfg.grid_cols);
            if (cfg.main_col_span) mainGrid.style.setProperty("--hero-main-span", cfg.main_col_span);
            if (cfg.side_col_span) mainGrid.style.setProperty("--hero-side-span", cfg.side_col_span);
            if (cfg.side_cols) mainGrid.style.setProperty("--side-grid-cols", cfg.side_cols);
            if (cfg.side_rows) mainGrid.style.setProperty("--side-grid-rows", cfg.side_rows);
        }

        const badgeEl = document.getElementById("hero-badge");
        const titleEl = document.getElementById("hero-title");
        const descEl = document.getElementById("hero-subtitle") || document.getElementById("hero-desc");
        const cta1El = document.getElementById("hero-cta-primary");
        const cta1TextEl = document.getElementById("hero-cta-primary-text");
        const cta2El = document.getElementById("hero-cta-secondary");
        const cta2TextEl = document.getElementById("hero-cta-secondary-text");

        if (badgeEl && cfg.hero?.badge_text) {
            badgeEl.innerHTML = `<i class="fa-solid fa-house-chimney-window mr-1.5"></i> ${escaparHtml(cfg.hero.badge_text)}`;
        }
        if (titleEl && cfg.hero?.title) {
            titleEl.textContent = cfg.hero.title;
        }
        if (descEl && cfg.hero?.subtitle) {
            descEl.textContent = cfg.hero.subtitle;
        }
        if (cta1El && cfg.hero?.cta_primary_url) {
            cta1El.href = cfg.hero.cta_primary_url;
        }
        if (cta1TextEl && cfg.hero?.cta_primary_text) {
            cta1TextEl.textContent = cfg.hero.cta_primary_text;
        }
        if (cta2El && cfg.hero?.cta_secondary_url) {
            cta2El.href = cfg.hero.cta_secondary_url;
        }
        if (cta2TextEl && cfg.hero?.cta_secondary_text) {
            cta2TextEl.textContent = cfg.hero.cta_secondary_text;
        }

        montarSlider(
            document.getElementById("hero-primary-slides"),
            document.getElementById("hero-primary-dots"),
            cfg.hero?.photos || [],
            cfg.transition_ms,
            cfg.fade_ms,
            primaryCol
        );

        if (sideCol && Array.isArray(cfg.side_banners)) {
            sideCol.innerHTML = "";
            cfg.side_banners.forEach((banner) => {
                const card = document.createElement("div");
                card.className = "relative overflow-hidden rounded-2xl min-h-[210px] bg-slate-900 text-white flex flex-col justify-between p-4 shadow-md border border-slate-700/60 group";

                const slidesWrap = document.createElement("div");
                slidesWrap.className = "absolute inset-0 z-0";

                const overlay = document.createElement("div");
                overlay.className = "absolute inset-0 z-0 bg-gradient-to-t from-slate-950/80 via-slate-950/20 to-transparent";

                const dotsWrap = document.createElement("div");
                dotsWrap.className = "relative z-10 flex items-center justify-end gap-1.5";

                const label = document.createElement("span");
                label.className = "relative z-10 text-xs sm:text-sm font-extrabold tracking-tight drop-shadow";
                label.textContent = banner.title || "";

                card.appendChild(slidesWrap);
                card.appendChild(overlay);
                card.appendChild(dotsWrap);
                card.appendChild(label);
                sideCol.appendChild(card);

                montarSlider(slidesWrap, dotsWrap, banner.photos || [], cfg.transition_ms, cfg.fade_ms, card);
            });
        }
    } catch (e) {
        console.error("Error cargando hero desde entorno:", e);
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

        renderizarCategoriasHome();
        renderizarBarraCategorias();
        poblarSelectorSubcategorias();
        filtrarDirectorioSubcategoria();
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
    const barra = document.getElementById("categorias-scroll");
    if (!barra) return;

    if (!Array.isArray(categorias) || categorias.length === 0) {
        barra.innerHTML = `<span class="text-xs text-slate-400">No hay categorías configuradas.</span>`;
        return;
    }

    barra.innerHTML = categorias.map((c, idx) => {
        const cls = idx === 0
            ? "cat-btn active bg-slate-900 text-white px-4 py-2 rounded-xl text-xs font-semibold shadow-2xs transition shrink-0 cursor-pointer"
            : "cat-btn bg-slate-100 hover:bg-slate-200/80 text-slate-700 px-4 py-2 rounded-xl text-xs font-semibold transition shrink-0 cursor-pointer";
        return `
            <button type="button" onclick="filtrarCategoria('${escaparHtml(c.name)}', this)" class="${cls}">
                <i class="fa-solid ${escaparHtml(c.icon || "fa-store")} mr-1.5"></i> ${escaparHtml(c.name)}
            </button>
        `;
    }).join("");
}

function renderizarCategoriasHome() {
    const grid = document.getElementById("categorias-grid-home");
    if (!grid) return;

    if (categorias.length === 0) {
        grid.innerHTML = `<div class="col-span-full text-center py-6 text-slate-400 text-xs">Sin categorías disponibles.</div>`;
        return;
    }

    grid.innerHTML = categorias.map((c) => `
        <div onclick="filtrarCategoria('${escaparHtml(c.name)}')" class="bg-slate-50 border border-slate-100 rounded-2xl p-4 text-center cursor-pointer hover:bg-slate-900 hover:text-white transition-all group shadow-xs">
            <div class="w-12 h-12 bg-amber-100 text-amber-700 rounded-xl flex items-center justify-center text-xl mx-auto mb-2 group-hover:bg-amber-600 group-hover:text-white transition"><i class="fa-solid ${escaparHtml(c.icon || "fa-store")}"></i></div>
            <h3 class="text-xs font-bold text-slate-900 group-hover:text-white">${escaparHtml(c.name)}</h3>
            <p class="text-[10px] text-slate-500 group-hover:text-slate-300 mt-1">${escaparHtml(c.description || "")}</p>
        </div>
    `).join("");
}

function renderizarDirectorio(lista, mostrarCategoriaTag = false) {
    const container = document.getElementById("catalog-container");
    if (!container) return;

    container.className = "grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4 gap-5 bg-slate-100/90 border border-slate-200/90 rounded-3xl p-4 sm:p-6";

    if (lista.length === 0) {
        container.innerHTML = `<div class="col-span-full text-center py-10 text-slate-400 text-xs bg-white rounded-2xl border border-slate-200">No se encontraron locales comerciales.</div>`;
        return;
    }

    container.innerHTML = lista.map((t) => {
        const descLimpia = escaparHtml(limpiarDescripcion(t.description, t.category_name));
        const badgeCat = mostrarCategoriaTag
            ? `<span class="inline-block text-[10px] font-bold bg-amber-50 text-amber-800 px-2 py-0.5 rounded-md uppercase mb-1.5">${escaparHtml(t.category_name || "")}</span>`
            : "";
        return `
            <div class="bg-white border border-slate-200/90 rounded-2xl p-4 shadow-2xs hover:shadow-md transition flex flex-col justify-between min-w-0">
                <div>
                    <div class="flex items-start justify-between gap-2 mb-1.5">
                        <h3 class="text-sm font-extrabold text-slate-900 line-clamp-1">${escaparHtml(t.name)}</h3>
                        <span class="text-[11px] font-bold text-slate-600 bg-slate-100 px-2 py-0.5 rounded shrink-0">Local ${escaparHtml(t.local_number)}</span>
                    </div>
                    ${badgeCat}
                    <p class="text-xs text-slate-600 line-clamp-2 mb-3">${descLimpia}</p>
                </div>
                <div class="pt-2.5 border-t border-slate-100 flex items-center justify-between gap-2 text-xs">
                    <span class="text-slate-500 truncate text-[11px]">${escaparHtml(t.hours || "")}</span>
                    <button type="button" onclick="abrirModalLocalPorId(${Number(t.id)})" class="bg-slate-900 hover:bg-amber-600 text-white font-bold px-2.5 py-1.5 rounded-xl transition cursor-pointer shrink-0 text-[11px]">Ver Info &gt;</button>
                </div>
            </div>
        `;
    }).join("");
}

function poblarSelectorSubcategorias() {
    const select = document.getElementById("filtro-subcategoria");
    if (!select) return;

    if (!Array.isArray(categorias) || categorias.length === 0) {
        select.innerHTML = `<option value="">Sin categorías</option>`;
        return;
    }

    select.innerHTML = categorias.map((c) => (
        `<option value="${escaparHtml(c.name)}">${escaparHtml(c.name)}</option>`
    )).join("");
}

function filtrarDirectorioSubcategoria() {
    const select = document.getElementById("filtro-subcategoria");
    if (!select) return;
    const val = select.value || (categorias[0]?.name ?? "");
    if (!val) {
        renderizarDirectorio([], false);
        return;
    }
    const filtradas = tiendas.filter((t) => (t.category_name || "").toLowerCase() === val.toLowerCase());
    renderizarDirectorio(filtradas, false);
}

function filtrarCategoria(cat, botonEl = null) {
    const intro = document.getElementById("secciones-intro-container");
    const vista = document.getElementById("vista-dinamica");
    const barra = document.getElementById("barra-categorias-container");
    if (intro) intro.style.display = "block";
    if (vista) vista.style.display = "none";
    if (barra) barra.style.display = "block";

    const select = document.getElementById("filtro-subcategoria");
    const match = categorias.find((c) => (c.name || "").toLowerCase().includes(String(cat || "").toLowerCase()));
    if (select && match) {
        select.value = match.name;
    }

    document.querySelectorAll(".cat-btn").forEach((btn) => {
        btn.className = "cat-btn bg-slate-100 hover:bg-slate-200/80 text-slate-700 px-4 py-2 rounded-xl text-xs font-semibold transition shrink-0 cursor-pointer";
    });
    if (botonEl) {
        botonEl.className = "cat-btn active bg-slate-900 text-white px-4 py-2 rounded-xl text-xs font-semibold shadow-2xs transition shrink-0 cursor-pointer";
    }

    const filtradas = tiendas.filter((t) => (t.category_name || "").toLowerCase().includes(String(cat || "").toLowerCase()));
    renderizarDirectorio(filtradas, false);

    const dir = document.getElementById("directorio");
    if (dir) dir.scrollIntoView({ behavior: "smooth" });
}

function seleccionarPlanta(planta) {
    plantaActual = planta;
    const btnBaja = document.getElementById("btn-planta-baja");
    const btnAlta = document.getElementById("btn-planta-alta");

    if (btnBaja && btnAlta) {
        if (planta === "Planta Baja") {
            btnBaja.className = "bg-amber-600 text-white px-5 py-2 rounded-xl text-xs font-bold transition shadow-md cursor-pointer";
            btnAlta.className = "bg-slate-800 text-slate-300 px-5 py-2 rounded-xl text-xs font-bold transition shadow-md cursor-pointer";
        } else {
            btnAlta.className = "bg-amber-600 text-white px-5 py-2 rounded-xl text-xs font-bold transition shadow-md cursor-pointer";
            btnBaja.className = "bg-slate-800 text-slate-300 px-5 py-2 rounded-xl text-xs font-bold transition shadow-md cursor-pointer";
        }
    }

    renderizarPlanoMapa(planta);
}

function renderizarPlanoMapa(planta) {
    const container = document.getElementById("plano-locales-container");
    if (!container) return;

    const localesPiso = tiendas.filter((t) => (t.floor_level || "").toLowerCase() === String(planta || "").toLowerCase());
    if (localesPiso.length === 0) {
        container.innerHTML = `<div class="col-span-full text-center py-8 text-slate-400 text-xs">No hay locales registrados en ${escaparHtml(planta)}.</div>`;
        return;
    }

    container.innerHTML = localesPiso.map((t) => `
        <div onclick="abrirModalLocalPorId(${Number(t.id)})" class="bg-slate-800 border border-slate-700 rounded-2xl p-4 text-white hover:border-amber-500 transition cursor-pointer">
            <div class="flex justify-between text-xs font-extrabold text-amber-500 mb-1">
                <span>LOCAL ${escaparHtml(t.local_number)}</span>
                <span>${escaparHtml(t.category_name || "")}</span>
            </div>
            <h4 class="text-sm font-bold text-white mb-1">${escaparHtml(t.name)}</h4>
            <p class="text-[11px] text-slate-400">${escaparHtml(t.phone || "")}</p>
        </div>
    `).join("");
}

function irAInicio() {
    const intro = document.getElementById("secciones-intro-container");
    const vista = document.getElementById("vista-dinamica");
    const barra = document.getElementById("barra-categorias-container");
    if (intro) intro.style.display = "block";
    if (vista) vista.style.display = "none";
    if (barra) barra.style.display = "none";
    window.scrollTo({ top: 0, behavior: "smooth" });
}

function irAMapa() {
    const intro = document.getElementById("secciones-intro-container");
    const vista = document.getElementById("vista-dinamica");
    if (intro) intro.style.display = "block";
    if (vista) vista.style.display = "none";
    const mapa = document.getElementById("mapa");
    if (mapa) mapa.scrollIntoView({ behavior: "smooth" });
}

async function filtrarPromociones() {
    const intro = document.getElementById("secciones-intro-container");
    const vista = document.getElementById("vista-dinamica");
    if (intro) intro.style.display = "none";
    if (!vista) return;
    vista.style.display = "block";

    const cardsHtml = promociones.length > 0
        ? promociones.map((p) => `
            <div class="bg-white border border-slate-200 rounded-2xl p-5 shadow-sm text-left">
                <span class="bg-amber-100 text-amber-800 text-[10px] font-extrabold px-2 py-0.5 rounded uppercase">${escaparHtml(p.discount_tag || "")}</span>
                <h3 class="text-base font-black text-slate-900 mt-2">${escaparHtml(p.title)}</h3>
                <p class="text-xs text-slate-600 mt-1">${escaparHtml(p.description || "")}</p>
            </div>
        `).join("")
        : `<div class="col-span-full text-center py-8 text-slate-400 text-xs">No hay promociones activas.</div>`;

    vista.innerHTML = `
        <div class="text-center py-10">
            <h2 class="text-2xl font-black text-slate-900 mb-6">Promociones &amp; Ofertas</h2>
            <div class="grid grid-cols-1 md:grid-cols-3 gap-6">${cardsHtml}</div>
            <button type="button" onclick="irAInicio()" class="mt-8 bg-slate-900 text-white font-bold text-xs px-6 py-3 rounded-xl cursor-pointer">Volver al Inicio</button>
        </div>
    `;
    vista.scrollIntoView({ behavior: "smooth" });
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
        ? "border-amber-600 ring-2 ring-amber-500/25 bg-amber-50/50"
        : "border-slate-200 hover:border-slate-300 bg-white";

    const thumbVisual = item.type === "video"
        ? `
            <div class="relative w-full h-14 rounded-lg overflow-hidden bg-slate-900 flex items-center justify-center text-white">
                <video src="${escaparHtml(item.url)}#t=0.5" muted preload="metadata" class="max-w-full max-h-full w-full h-full object-cover opacity-75"></video>
                <span class="w-6 h-6 rounded-full bg-amber-600 text-white flex items-center justify-center shadow absolute">
                    <i class="fa-solid fa-play text-[9px] ml-0.5"></i>
                </span>
            </div>
        `
        : `
            <div class="w-full h-14 rounded-lg overflow-hidden bg-slate-100">
                <img src="${escaparHtml(item.url)}" alt="${escaparHtml(item.caption)}" class="max-w-full max-h-full w-full h-full object-cover">
            </div>
        `;

    return `
        <button type="button" data-thumb-index="${idx}" onclick="seleccionarMedioModal(${idx})"
            class="w-24 lg:w-full shrink-0 text-left p-1.5 rounded-xl border ${borderCls} transition cursor-pointer space-y-1">
            ${thumbVisual}
            <p class="text-[10px] font-semibold text-slate-700 line-clamp-1">${escaparHtml(item.caption)}</p>
        </button>
    `;
}

function actualizarEstadoMiniaturasModal() {
    const thumbsEl = document.getElementById("modal-local-thumbs");
    if (!thumbsEl) return;
    thumbsEl.querySelectorAll("[data-thumb-index]").forEach((btn) => {
        const idx = Number(btn.getAttribute("data-thumb-index"));
        const isSelected = idx === modalMediaIndex;
        btn.className = `w-24 lg:w-full shrink-0 text-left p-1.5 rounded-xl border ${
            isSelected
                ? "border-amber-600 ring-2 ring-amber-500/25 bg-amber-50/50"
                : "border-slate-200 hover:border-slate-300 bg-white"
        } transition cursor-pointer space-y-1`;
    });
}

function renderizarEscenarioMedioModal() {
    const thumbsEl = document.getElementById("modal-local-thumbs");
    const visorWrapEl = document.getElementById("modal-local-visor-wrap");
    const visorEl = document.getElementById("modal-local-visor-principal");
    const captionEl = document.getElementById("modal-local-medio-caption");
    const counterEl = document.getElementById("modal-local-medio-counter");
    if (!visorEl || !modalMediaItems.length) return;

    const actual = modalMediaItems[modalMediaIndex] || modalMediaItems[0];

    if (actual.type === "video") {
        if (visorWrapEl) visorWrapEl.className = "lg:col-span-6 min-w-0 min-h-0 h-[280px] sm:h-[400px] rounded-2xl border border-slate-200 bg-slate-950 overflow-hidden flex items-center justify-center p-2";
        visorEl.innerHTML = `<video id="modal-local-video-activo" src="${escaparHtml(actual.url)}" controls autoplay playsinline class="max-w-full max-h-full w-auto h-auto object-contain rounded-xl"></video>`;
    } else {
        if (visorWrapEl) visorWrapEl.className = "lg:col-span-6 min-w-0 min-h-0 h-[280px] sm:h-[400px] rounded-2xl border border-slate-200 bg-slate-50 overflow-hidden flex items-center justify-center p-2";
        visorEl.innerHTML = `<img src="${escaparHtml(actual.url)}" alt="${escaparHtml(actual.caption)}" class="max-w-full max-h-full w-auto h-auto object-contain rounded-xl">`;
    }

    if (captionEl) captionEl.textContent = actual.caption;
    if (counterEl) counterEl.textContent = `${modalMediaIndex + 1} / ${modalMediaItems.length}`;

    if (thumbsEl) {
        if (!thumbsEl.children.length) {
            thumbsEl.innerHTML = modalMediaItems
                .map((item, idx) => renderizarMiniaturaLocal(item, idx, idx === modalMediaIndex))
                .join("");
        } else {
            actualizarEstadoMiniaturasModal();
        }
    }
}

function seleccionarMedioModal(indice) {
    if (!modalMediaItems.length) return;
    const vid = document.getElementById("modal-local-video-activo");
    if (vid) vid.pause();
    modalMediaIndex = Math.max(0, Math.min(indice, modalMediaItems.length - 1));
    renderizarEscenarioMedioModal();
}

function abrirModalLocalPorId(id) {
    const t = tiendas.find((x) => Number(x.id) === Number(id));
    if (!t) return;

    modalMediaItems = construirMediosLocal(t);
    modalMediaIndex = 0;

    const waDigits = formatearWhatsappEc(t.whatsapp);
    const wappLink = waDigits ? `https://wa.me/${waDigits}` : "#";
    const descLimpia = escaparHtml(limpiarDescripcion(t.description, t.category_name));

    const bloqueGaleria = modalMediaItems.length
        ? `
            <div class="grid grid-cols-1 lg:grid-cols-12 gap-4 items-stretch min-w-0">
                <div id="modal-local-thumbs" class="lg:col-span-2 min-w-0 flex lg:flex-col gap-2 overflow-x-auto lg:overflow-y-auto lg:h-[400px] pb-1 lg:pb-0"></div>

                <div id="modal-local-visor-wrap" class="lg:col-span-6 min-w-0 min-h-0 h-[280px] sm:h-[400px] rounded-2xl border border-slate-200 bg-slate-50 overflow-hidden flex items-center justify-center p-2">
                    <div id="modal-local-visor-principal" class="w-full h-full min-w-0 min-h-0 flex items-center justify-center overflow-hidden"></div>
                </div>

                <div class="lg:col-span-4 min-w-0 min-h-0 lg:h-[400px] flex flex-col justify-between gap-3">
                    <div class="space-y-2.5 overflow-y-auto pr-1">
                        <div class="flex flex-wrap justify-between gap-2 bg-slate-50 p-3 rounded-xl border border-slate-100 text-[11px]">
                            <span><b>Horario:</b> ${escaparHtml(t.hours || "")}</span>
                            <span><b>Tel:</b> ${escaparHtml(t.phone || "")}</span>
                        </div>
                        <div class="bg-slate-50/90 p-3.5 rounded-xl border border-slate-100">
                            <b class="text-slate-900 block mb-1 text-xs">Descripción del Local</b>
                            <p class="text-slate-600 leading-relaxed text-xs">${descLimpia}</p>
                        </div>
                    </div>

                    <div class="bg-amber-50/70 border border-amber-200/70 rounded-xl p-3 shrink-0">
                        <div class="flex items-center justify-between gap-2 mb-1">
                            <span class="text-[10px] font-extrabold uppercase tracking-wider text-amber-800">Descripción de la Foto / Video</span>
                            <span id="modal-local-medio-counter" class="text-[11px] font-bold text-amber-800"></span>
                        </div>
                        <p id="modal-local-medio-caption" class="text-xs font-semibold text-slate-800 line-clamp-2"></p>
                    </div>
                </div>
            </div>
        `
        : `
            <div class="space-y-3 text-xs text-slate-700">
                <div class="flex flex-wrap justify-between gap-2 bg-slate-50 p-3 rounded-xl border border-slate-100">
                    <span><b>Horario:</b> ${escaparHtml(t.hours || "")}</span>
                    <span><b>Teléfono:</b> ${escaparHtml(t.phone || "")}</span>
                </div>
                <div>
                    <b class="text-slate-900 block mb-1">Descripción y Productos:</b>
                    <p class="text-slate-600 leading-relaxed">${descLimpia}</p>
                </div>
            </div>
        `;

    const contenido = `
        <div class="bg-slate-900 text-white p-5 rounded-2xl -mt-6 -mx-6 mb-4">
            <span class="bg-amber-600 text-white text-[10px] font-extrabold px-2.5 py-0.5 rounded uppercase">Local ${escaparHtml(t.local_number)}</span>
            <h3 class="text-xl font-black text-white mt-1">${escaparHtml(t.name)}</h3>
            <p class="text-xs text-slate-300 mt-0.5">${escaparHtml(t.category_name || "")}</p>
        </div>
        <div class="max-h-[70vh] overflow-y-auto pr-1">
            ${bloqueGaleria}
        </div>
        <div class="mt-5 pt-4 border-t border-slate-100 flex gap-2">
            ${waDigits ? `<a href="${escaparHtml(wappLink)}" target="_blank" rel="noopener noreferrer" class="flex-1 bg-emerald-600 hover:bg-emerald-700 text-white font-bold text-xs py-3 rounded-xl text-center transition">WhatsApp</a>` : ""}
            <button type="button" onclick="cerrarModalLocal()" class="bg-slate-100 hover:bg-slate-200 text-slate-700 font-bold text-xs px-5 py-3 rounded-xl transition cursor-pointer">Cerrar</button>
        </div>
    `;

    const modalContent = document.getElementById("modal-local-contenido");
    const modal = document.getElementById("modal-local");
    if (modalContent) modalContent.innerHTML = contenido;
    if (modal) {
        modal.classList.remove("hidden");
        modal.onclick = (event) => {
            if (event.target === modal) cerrarModalLocal();
        };
    }
    renderizarEscenarioMedioModal();
}

function cerrarModalLocal() {
    const modal = document.getElementById("modal-local");
    if (modal) {
        const videos = modal.querySelectorAll("video");
        videos.forEach((v) => v.pause());
        modal.classList.add("hidden");
    }
}

function buscarLocal() {
    const input = document.getElementById("input-busqueda");
    if (!input) return;
    const q = input.value.toLowerCase();

    if (!q.trim()) {
        filtrarDirectorioSubcategoria();
        return;
    }

    const filtrados = tiendas.filter((t) =>
        (t.name || "").toLowerCase().includes(q) ||
        (t.description || "").toLowerCase().includes(q) ||
        (t.category_name || "").toLowerCase().includes(q) ||
        (t.local_number || "").toLowerCase().includes(q)
    );
    renderizarDirectorio(filtrados, true);
}

function scrollCategorias(distancia) {
    const c = document.getElementById("categorias-scroll");
    if (c) c.scrollBy({ left: distancia, behavior: "smooth" });
}