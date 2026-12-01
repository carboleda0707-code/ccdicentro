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
let plantaActual = "Planta Baja";
let currentCategory = "";
let currentSearchQuery = "";
const sliderTimers = [];
let modalMediaItems = [];
let modalMediaIndex = 0;

document.addEventListener("DOMContentLoaded", () => {
    inicializarDicentro();
});

async function inicializarDicentro() {
    setupSearchInput();
    await cargarHeroDesdeEntorno();
    await cargarDatos();
    await cargarAuditorioPublico();
}

function escaparHtml(valor) {
    return String(valor ?? "")
        .replace(/&/g, "&amp;")
        .replace(/</g, "&lt;")
        .replace(/>/g, "&gt;")
        .replace(/"/g, "&quot;")
        .replace(/'/g, "&#39;");
}

function focusSearch() {
    setTimeout(() => {
        const input = document.getElementById("store-search-input");
        if (input) input.focus();
    }, 200);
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

    const slides = validPhotos.map((url, idx) => {
        const img = document.createElement("img");
        img.src = url;
        img.alt = "";
        img.className = "slider-frame";
        img.style.transitionDuration = `${fadeMs}ms`;
        img.style.opacity = idx === 0 ? "1" : "0";
        containerEl.appendChild(img);

        let dot = null;
        if (dotsEl) {
            dot = document.createElement("button");
            dot.type = "button";
            dot.setAttribute("aria-label", `${idx + 1}`);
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
        timerId = setInterval(() => goTo(current + 1), Number(intervalMs) || 4500);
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

        const topLoc = document.getElementById("topbar-location");
        const topHrs = document.getElementById("topbar-hours");
        const topPh = document.getElementById("topbar-phone");
        const brandName = document.getElementById("brand-name");
        const brandTagline = document.getElementById("brand-tagline");

        if (topLoc && cfg.site?.location) topLoc.textContent = cfg.site.location;
        if (topHrs && cfg.site?.hours) topHrs.textContent = cfg.site.hours;
        if (topPh && cfg.site?.phone) {
            topPh.textContent = cfg.site.phone;
            topPh.href = `tel:${String(cfg.site.phone).replace(/[^\d+]/g, "")}`;
        }
        if (brandName && cfg.site?.brand_name) brandName.textContent = cfg.site.brand_name;
        if (brandTagline && cfg.site?.brand_tagline) brandTagline.textContent = cfg.site.brand_tagline;

        const badgeEl = document.getElementById("hero-badge");
        const titleEl = document.getElementById("hero-title");
        const descEl = document.getElementById("hero-subtitle") || document.getElementById("hero-desc");
        const cta1El = document.getElementById("hero-cta-primary");
        const cta1TextEl = document.getElementById("hero-cta-primary-text");
        const cta2El = document.getElementById("hero-cta-secondary");
        const cta2TextEl = document.getElementById("hero-cta-secondary-text");

        if (badgeEl) badgeEl.textContent = cfg.hero?.badge_text || "";
        if (titleEl) titleEl.textContent = cfg.hero?.title || "";
        if (descEl) descEl.textContent = cfg.hero?.subtitle || "";
        if (cta1El && cfg.hero?.cta_primary_url) cta1El.href = cfg.hero.cta_primary_url;
        if (cta1TextEl) cta1TextEl.textContent = cfg.hero?.cta_primary_text || "";
        if (cta2El && cfg.hero?.cta_secondary_url) cta2El.href = cfg.hero.cta_secondary_url;
        if (cta2TextEl) cta2TextEl.textContent = cfg.hero?.cta_secondary_text || "";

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

        renderizarCategoriasBarra();
        renderizarDirectorio();
        renderizarPlanoMapa(plantaActual);
    } catch (e) {
        console.error("Error cargando datos:", e);
    }
}

function setupSearchInput() {
    const input = document.getElementById("store-search-input");
    if (!input) return;
    input.addEventListener("input", (e) => {
        currentSearchQuery = e.target.value.toLowerCase().trim();
        renderizarDirectorio();
    });
}

function renderizarCategoriasBarra() {
    const contenedor = document.getElementById("contenedor-categorias");
    if (!contenedor) return;

    if (!Array.isArray(categorias) || categorias.length === 0) {
        currentCategory = "";
        contenedor.innerHTML = "";
        return;
    }

    if (!currentCategory) {
        currentCategory = categorias[0].slug || categorias[0].name || "";
    }

    contenedor.innerHTML = categorias.map((cat) => {
        const keyVal = cat.slug || cat.name || "";
        const isActive = keyVal === currentCategory && !currentSearchQuery;
        const cls = isActive
            ? "cat-btn active bg-brand-navy text-white px-4 py-2 rounded-xl text-xs font-semibold shadow-2xs transition shrink-0 cursor-pointer"
            : "cat-btn bg-slate-100 hover:bg-slate-200/80 text-slate-700 px-4 py-2 rounded-xl text-xs font-semibold transition shrink-0 cursor-pointer";
        return `
            <button type="button" onclick="filtrarPorCategoria('${escaparHtml(keyVal)}', this)" class="${cls}">
                ${cat.icon ? `<i class="fa-solid ${escaparHtml(cat.icon)} mr-1.5"></i>` : ""}<span>${escaparHtml(cat.name || "")}</span>
            </button>
        `;
    }).join("");
}

function filtrarPorCategoria(keyVal, elemento) {
    currentCategory = keyVal;
    currentSearchQuery = "";
    const searchInput = document.getElementById("store-search-input");
    if (searchInput) searchInput.value = "";

    document.querySelectorAll(".cat-btn").forEach((btn) => {
        btn.className = "cat-btn bg-slate-100 hover:bg-slate-200/80 text-slate-700 px-4 py-2 rounded-xl text-xs font-semibold transition shrink-0 cursor-pointer";
    });
    if (elemento) {
        elemento.className = "cat-btn active bg-brand-navy text-white px-4 py-2 rounded-xl text-xs font-semibold shadow-2xs transition shrink-0 cursor-pointer";
    }
    renderizarDirectorio();
}

function renderizarDirectorio() {
    const grid = document.getElementById("stores-grid");
    const headingEl = document.getElementById("active-category-heading");
    const countEl = document.getElementById("active-category-count");
    if (!grid) return;

    const activeCatObj = categorias.find((c) => (c.slug || c.name) === currentCategory);
    const activeCatLabel = activeCatObj?.name || "";

    const filtradas = tiendas.filter((store) => {
        if (currentSearchQuery) {
            return (
                (store.name || "").toLowerCase().includes(currentSearchQuery) ||
                (store.local_number || "").toLowerCase().includes(currentSearchQuery) ||
                (store.category_name || "").toLowerCase().includes(currentSearchQuery) ||
                (store.description || "").toLowerCase().includes(currentSearchQuery)
            );
        }
        if (!currentCategory) return true;
        return (
            store.category === currentCategory ||
            (store.category_name || "").toLowerCase() === currentCategory.toLowerCase()
        );
    });

    if (headingEl) headingEl.textContent = currentSearchQuery ? currentSearchQuery : activeCatLabel;
    if (countEl) countEl.textContent = `${filtradas.length}`;

    if (filtradas.length === 0) {
        grid.innerHTML = `<div class="col-span-full py-8"></div>`;
        return;
    }

    grid.innerHTML = filtradas.map((store) => {
        const safeName = escaparHtml(store.name || "");
        const safeLocal = escaparHtml(store.local_number || "");
        const safeCategory = escaparHtml(store.category_name || store.category || "");
        const safeDescription = escaparHtml(store.description || "");
        const safeHours = escaparHtml(store.hours || "");
        const safeLogoUrl = (store.logo_url || "").trim();
        const cleanWa = String(store.whatsapp || "").replace(/\D/g, "");

        const mediaHtml = safeLogoUrl
            ? `<img src="${escaparHtml(safeLogoUrl)}" alt="${safeName}" class="w-full h-full object-cover">`
            : `<div class="w-full h-full bg-slate-100"></div>`;

        return `
            <div class="bg-white rounded-2xl border border-slate-200/90 overflow-hidden flex flex-col justify-between shadow-2xs hover:shadow-md transition min-w-0">
                <div>
                    <div class="h-36 bg-slate-100 overflow-hidden">
                        ${mediaHtml}
                    </div>
                    <div class="p-4">
                        <div class="flex items-start justify-between gap-2 mb-1">
                            <h3 class="text-sm font-bold text-brand-navy leading-snug line-clamp-1">${safeName}</h3>
                            ${safeLocal ? `<span class="shrink-0 text-[10px] font-bold text-amber-800 bg-amber-50 border border-amber-200/60 px-2 py-0.5 rounded">${safeLocal}</span>` : ""}
                        </div>
                        ${safeCategory ? `<span class="inline-block text-[10px] font-bold bg-slate-100 text-slate-600 px-2 py-0.5 rounded-md mb-1.5">${safeCategory}</span>` : ""}
                        <p class="text-xs text-slate-500 line-clamp-2">${safeDescription}</p>
                    </div>
                </div>
                <div class="px-4 pb-4 pt-2.5 border-t border-slate-100 flex items-center justify-between gap-2 text-xs">
                    <span class="text-slate-400 truncate text-[11px]">${safeHours}</span>
                    <div class="flex items-center gap-2.5 shrink-0">
                        <button type="button" onclick="abrirModalLocalPorId(${escaparHtml(JSON.stringify(store.id))})"
                            class="font-bold text-brand-navy hover:text-brand-gold transition inline-flex items-center gap-1 cursor-pointer">
                            <i class="fa-solid fa-arrow-up-right-from-square text-[10px]"></i>
                        </button>
                        ${cleanWa ? `<a href="https://wa.me/${cleanWa}" target="_blank" class="font-bold text-emerald-600 hover:underline flex items-center gap-1"><i class="fa-brands fa-whatsapp"></i></a>` : ""}
                    </div>
                </div>
            </div>
        `;
    }).join("");
}

function switchFloor(floor) {
    plantaActual = floor;
    const btnPb = document.getElementById("btn-floor-pb");
    const btnPa = document.getElementById("btn-floor-pa");
    if (btnPb) {
        btnPb.className = floor === "PB"
            ? "px-6 py-2.5 rounded-xl font-bold text-sm bg-brand-gold text-white shadow-lg transition cursor-pointer"
            : "px-6 py-2.5 rounded-xl font-bold text-sm bg-slate-800 text-slate-300 border border-slate-700 hover:bg-slate-700 transition cursor-pointer";
    }
    if (btnPa) {
        btnPa.className = floor === "PA"
            ? "px-6 py-2.5 rounded-xl font-bold text-sm bg-brand-gold text-white shadow-lg transition cursor-pointer"
            : "px-6 py-2.5 rounded-xl font-bold text-sm bg-slate-800 text-slate-300 border border-slate-700 hover:bg-slate-700 transition cursor-pointer";
    }
    renderizarPlanoMapa(floor);
}

function renderizarPlanoMapa(floor) {
    const container = document.getElementById("map-slots-container");
    if (!container) return;

    const target = String(floor || "").toLowerCase();
    const localesPiso = tiendas.filter((t) => {
        const lvl = String(t.floor_level || "").toLowerCase();
        if (target === "pb") return lvl === "pb" || lvl === "planta baja";
        if (target === "pa") return lvl === "pa" || lvl === "planta alta";
        return lvl === target;
    });

    if (localesPiso.length === 0) {
        container.innerHTML = `<div class="col-span-full py-10"></div>`;
        return;
    }

    container.innerHTML = localesPiso.map((store) => `
        <div onclick="selectMapStore(${escaparHtml(JSON.stringify(store.id))})"
            class="store-map-slot border rounded-xl p-3 cursor-pointer flex flex-col justify-between bg-amber-500/10 border-amber-500/30 text-amber-300">
            <div class="flex justify-between items-center text-[10px] font-bold">
                <span>${escaparHtml(store.local_number || "")}</span>
            </div>
            <div class="my-2 font-semibold text-xs text-white truncate">${escaparHtml(store.name || "")}</div>
        </div>
    `).join("");
}

function selectMapStore(storeId) {
    const store = tiendas.find((x) => String(x.id) === String(storeId));
    if (!store) return;

    const codeEl = document.getElementById("map-detail-code");
    const nameEl = document.getElementById("map-detail-name");
    const catEl = document.getElementById("map-detail-cat");
    const btn = document.getElementById("map-detail-action-btn");

    if (codeEl) codeEl.textContent = store.local_number || "";
    if (nameEl) nameEl.textContent = store.name || "";
    if (catEl) catEl.textContent = store.category_name || store.category || "";

    if (btn) {
        btn.disabled = false;
        btn.className = "w-full bg-brand-gold hover:bg-brand-goldHover text-white py-2.5 rounded-xl text-xs font-bold transition cursor-pointer";
        btn.textContent = store.whatsapp || "";
        btn.onclick = () => abrirModalLocalPorId(store.id);
    }
}

/* --- Auditorio y Calendario de Ocupación --- */

function normalizarFechaSoloDia(valor) {
    if (!valor) return "";
    const str = String(valor).trim();
    const matchIso = str.match(/^(\d{4}-\d{2}-\d{2})/);
    if (matchIso) return matchIso[1];
    const d = new Date(str);
    if (Number.isNaN(d.getTime())) return "";
    return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-${String(d.getDate()).padStart(2, "0")}`;
}

function expandirRangoDias(inicioStr, finStr) {
    const inicio = normalizarFechaSoloDia(inicioStr);
    const fin = normalizarFechaSoloDia(finStr || inicioStr);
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

        if (Array.isArray(rawReservas)) {
            reservasAuditorio = rawReservas;
        } else if (Array.isArray(rawReservas?.items)) {
            reservasAuditorio = rawReservas.items;
        } else {
            reservasAuditorio = [];
        }

        renderizarCabeceraAuditorio();
        renderizarCalendarioAuditorio();
        renderizarEventosAuditorio();
    } catch (e) {
        console.error("Error cargando auditorio público:", e);
    }
}

function renderizarCabeceraAuditorio() {
    const info = auditorioInfo || {};
    const badgeEl = document.getElementById("auditorio-badge");
    const titleEl = document.getElementById("auditorio-title");
    const subtitleEl = document.getElementById("auditorio-subtitle");
    const specsEl = document.getElementById("auditorio-specs");
    const labelAvail = document.getElementById("auditorio-label-available");
    const labelOcc = document.getElementById("auditorio-label-occupied");
    const eventsHeading = document.getElementById("auditorio-events-heading");

    if (badgeEl) badgeEl.textContent = info.badge_text || "";
    if (titleEl) titleEl.textContent = info.title || info.name || "";
    if (subtitleEl) subtitleEl.textContent = info.description || info.subtitle || "";
    if (labelAvail) labelAvail.textContent = info.available_label || "";
    if (labelOcc) labelOcc.textContent = info.occupied_label || "";
    if (eventsHeading) eventsHeading.textContent = info.events_heading || "";

    if (specsEl) {
        const items = Array.isArray(info.amenities)
            ? info.amenities
            : (Array.isArray(info.features) ? info.features : []);

        specsEl.innerHTML = items.map((item) => {
            const label = typeof item === "string" ? item : (item?.label || item?.name || "");
            const icon = typeof item === "object" && item?.icon
                ? `<i class="fa-solid ${escaparHtml(item.icon)} text-amber-600"></i>`
                : "";
            return `<span class="inline-flex items-center gap-1.5 text-xs font-semibold bg-slate-100 text-slate-700 border border-slate-200 px-3 py-1.5 rounded-xl">${icon}<span>${escaparHtml(label)}</span></span>`;
        }).join("");
    }
}

function obtenerMapaOcupacionPorDia() {
    const mapa = new Map();
    reservasAuditorio.forEach((ev) => {
        const start = ev.start_date || ev.fecha_inicio || ev.date || ev.fecha;
        const end = ev.end_date || ev.fecha_fin || start;
        const dias = expandirRangoDias(start, end);
        dias.forEach((dia) => {
            if (!mapa.has(dia)) mapa.set(dia, []);
            mapa.get(dia).push(ev);
        });
    });
    return mapa;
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
        const days = Array.from({ length: 7 }, (_, idx) => {
            const ref = new Date(2026, 0, 4 + idx);
            return ref.toLocaleDateString("es-EC", { weekday: "short" }).replace(".", "");
        });
        weekdaysEl.innerHTML = days.map((d) => `<div>${escaparHtml(d)}</div>`).join("");
    }

    const firstDayIndex = new Date(year, month, 1).getDay();
    const daysInMonth = new Date(year, month + 1, 0).getDate();
    const ocupacionMap = obtenerMapaOcupacionPorDia();

    let html = "";
    for (let i = 0; i < firstDayIndex; i++) {
        html += `<div class="h-14 rounded-xl bg-transparent"></div>`;
    }

    for (let day = 1; day <= daysInMonth; day++) {
        const isoDate = `${year}-${String(month + 1).padStart(2, "0")}-${String(day).padStart(2, "0")}`;
        const eventosDia = ocupacionMap.get(isoDate) || [];
        const ocupado = eventosDia.length > 0;

        const cls = ocupado
            ? "bg-amber-500/15 border-amber-500/60 text-amber-950 font-extrabold"
            : "bg-emerald-500/10 border-emerald-500/40 text-emerald-900 font-semibold";

        const tituloEvento = ocupado
            ? escaparHtml(eventosDia.map((e) => e.title || e.titulo_evento || "").filter(Boolean).join(" / "))
            : "";

        html += `
            <div class="h-14 rounded-xl border ${cls} p-1.5 flex flex-col justify-between text-left transition">
                <div class="flex items-center justify-between text-xs">
                    <span>${day}</span>
                    <span class="w-1.5 h-1.5 rounded-full ${ocupado ? "bg-amber-600" : "bg-emerald-600"}"></span>
                </div>
                <span class="text-[9px] leading-tight line-clamp-1 ${ocupado ? "text-amber-900" : "text-emerald-800/80"}">${tituloEvento}</span>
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
    const prefijoMes = `${year}-${String(month + 1).padStart(2, "0")}`;

    const eventosMes = reservasAuditorio.filter((ev) => {
        const start = normalizarFechaSoloDia(ev.start_date || ev.fecha_inicio || ev.date || ev.fecha);
        const end = normalizarFechaSoloDia(ev.end_date || ev.fecha_fin || start);
        return (start && start.startsWith(prefijoMes)) || (end && end.startsWith(prefijoMes));
    });

    if (countEl) countEl.textContent = `${eventosMes.length}`;

    if (eventosMes.length === 0) {
        listEl.innerHTML = "";
        return;
    }

    listEl.innerHTML = eventosMes.map((ev) => {
        const titulo = escaparHtml(ev.title || ev.titulo_evento || "");
        const promotor = escaparHtml(ev.promoter || ev.company || ev.promotor || "");
        const espacio = escaparHtml(ev.space || ev.location || ev.espacio || "");
        const fechaInicio = escaparHtml(ev.start_date || ev.fecha_inicio || ev.date || "");
        const fechaFin = escaparHtml(ev.end_date || ev.fecha_fin || "");
        const horario = escaparHtml(ev.schedule || ev.time_range || ev.hora_inicio || "");
        const estado = escaparHtml(ev.status || ev.estado || "");
        const afiche = (ev.poster_url || ev.image_url || ev.foto_afiche || "").trim();

        const rangoFechas = fechaFin && fechaFin !== fechaInicio
            ? `${fechaInicio} - ${fechaFin}`
            : fechaInicio;

        return `
            <article class="bg-white border border-slate-200/90 rounded-2xl p-3.5 shadow-2xs flex gap-3.5 items-start">
                ${afiche ? `<img src="${escaparHtml(afiche)}" alt="${titulo}" class="w-16 h-20 rounded-xl object-cover shrink-0 bg-slate-100 border border-slate-200">` : ""}
                <div class="min-w-0 flex-1 space-y-1">
                    <div class="flex items-center justify-between gap-2">
                        ${rangoFechas ? `<span class="text-[10px] font-bold text-amber-800 bg-amber-50 border border-amber-200/70 px-2 py-0.5 rounded">${rangoFechas}</span>` : "<span></span>"}
                        ${estado ? `<span class="text-[10px] font-bold text-slate-600 bg-slate-100 px-2 py-0.5 rounded">${estado}</span>` : ""}
                    </div>
                    <h4 class="text-sm font-extrabold text-brand-navy line-clamp-1">${titulo}</h4>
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

/* --- Modal de Locales: Miniaturas Izquierda | Visor Central Acotado | Info Derecha --- */

function construirMediosLocal(store) {
    const captions = store.media_captions || store.captions || {};
    const items = [];

    const fotoKeys = [
        { key: "main_photo", url: (store.logo_url || "").trim() },
        { key: "photo_1", url: (store.photo_1 || "").trim() },
        { key: "photo_2", url: (store.photo_2 || "").trim() },
        { key: "photo_3", url: (store.photo_3 || "").trim() },
        { key: "photo_4", url: (store.photo_4 || "").trim() },
        { key: "photo_5", url: (store.photo_5 || "").trim() }
    ];

    fotoKeys.forEach((entry) => {
        if (entry.url) {
            items.push({
                type: "image",
                url: entry.url,
                caption: (captions[entry.key] || "").trim()
            });
        }
    });

    const videoUrl = (store.video_url || "").trim();
    if (videoUrl) {
        items.push({
            type: "video",
            url: videoUrl,
            caption: (captions.video_file || "").trim()
        });
    }

    return items;
}

function renderizarMiniaturaLocal(item, idx, isSelected) {
    const borderCls = isSelected
        ? "border-brand-gold ring-2 ring-brand-gold/30 bg-amber-50/50"
        : "border-slate-200 hover:border-slate-300 bg-white";

    const thumbVisual = item.type === "video"
        ? `
            <div class="relative w-full h-14 rounded-lg overflow-hidden bg-slate-900 flex items-center justify-center text-white">
                <video src="${escaparHtml(item.url)}#t=0.5" muted preload="metadata" class="w-full h-full object-cover opacity-75"></video>
                <span class="absolute inset-0 flex items-center justify-center bg-slate-950/35">
                    <span class="w-6 h-6 rounded-full bg-brand-gold text-white flex items-center justify-center shadow">
                        <i class="fa-solid fa-play text-[10px] ml-0.5"></i>
                    </span>
                </span>
            </div>
        `
        : `
            <div class="w-full h-14 rounded-lg overflow-hidden bg-slate-100">
                <img src="${escaparHtml(item.url)}" alt="${escaparHtml(item.caption)}" class="w-full h-full object-cover">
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
        viewerEl.innerHTML = "";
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

function seleccionarMedioModal(index) {
    if (!modalMediaItems.length) return;
    const prevVideo = document.getElementById("modal-active-video");
    if (prevVideo) prevVideo.pause();
    modalMediaIndex = Math.max(0, Math.min(index, modalMediaItems.length - 1));
    renderizarEscenarioMedioModal();
}

function abrirModalLocalPorId(storeId) {
    const store = tiendas.find((x) => String(x.id) === String(storeId));
    if (!store) return;

    const modal = document.getElementById("storeDetailModal");
    const nameEl = document.getElementById("modal-store-name");
    const catEl = document.getElementById("modal-store-category");
    const localEl = document.getElementById("modal-store-local");
    const floorEl = document.getElementById("modal-store-floor");
    const hoursEl = document.getElementById("modal-store-hours");
    const descEl = document.getElementById("modal-store-description");
    const waLink = document.getElementById("modal-store-whatsapp");

    if (nameEl) nameEl.textContent = store.name || "";
    if (catEl) catEl.textContent = store.category_name || store.category || "";
    if (localEl) localEl.textContent = store.local_number || "";
    if (floorEl) floorEl.textContent = store.floor_level || "";
    if (hoursEl) hoursEl.textContent = store.hours || "";
    if (descEl) descEl.textContent = store.description || "";

    const cleanWa = String(store.whatsapp || "").replace(/\D/g, "");
    if (waLink) {
        if (cleanWa) {
            waLink.href = `https://wa.me/${cleanWa}`;
            waLink.classList.remove("pointer-events-none", "opacity-50");
        } else {
            waLink.href = "#";
            waLink.classList.add("pointer-events-none", "opacity-50");
        }
    }

    modalMediaItems = construirMediosLocal(store);
    modalMediaIndex = 0;
    renderizarEscenarioMedioModal();

    if (modal) {
        modal.classList.remove("hidden");
        modal.classList.add("flex");
    }
}

function closeStoreDetailModal() {
    const modal = document.getElementById("storeDetailModal");
    const videoEl = document.getElementById("modal-active-video");
    if (videoEl) videoEl.pause();
    if (modal) {
        modal.classList.add("hidden");
        modal.classList.remove("flex");
    }
}