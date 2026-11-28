# 2. Crear tienda.js (Lógica frontend idéntica al patrón Fajas Isabella adaptada al CC Dicentro)
tienda_js_code = """const API_TIENDAS = "/api/web/tiendas";
const API_CATEGORIAS = "/api/web/categorias";
const API_PROMOS = "/api/web/promociones";

let tiendas = [];
let categorias = [];
let plantaActual = "Planta Baja";
let currentSlideIndex = 0;
let slideTimer = null;

const slidesHero = [
    { tag: "Especialistas en Decoración", titulo: "Todo para remodelar y decorar tu hogar en un solo lugar", desc: "Encuentra porcelanatos, iluminación, muebles, acabados de lujo y asesoría experta en Guayaquil.", img: "https://images.unsplash.com/photo-1618221195710-dd6b41faaea6?auto=format&fit=crop&w=1600&q=80" },
    { tag: "Showroom Exclusivo", titulo: "Pisos y Acabados de Alta Gama", desc: "Renueva tus espacios con materiales duraderos y de diseño europeo directamente en Guayaquil.", img: "https://images.unsplash.com/photo-1513694203232-719a280e022f?auto=format&fit=crop&w=1600&q=80" },
    { tag: "Iluminación & Confort", titulo: "Ambientes Modernos y Eficientes", desc: "Soluciones completas de iluminación arquitectónica y domótica para residencias y oficinas.", img: "https://images.unsplash.com/photo-1507652313519-d4e9174996dd?auto=format&fit=crop&w=1600&q=80" },
    { tag: "Gastronomía & Cafés", titulo: "Disfruta un Momento Agradable", desc: "Visita nuestra zona de restaurantes y cafeterías con parqueo seguro y amplio.", img: "https://images.unsplash.com/photo-1554118811-1e0d58224f24?auto=format&fit=crop&w=1600&q=80" }
];

document.addEventListener("DOMContentLoaded", () => {
    inicializarDicentro();
});

async function inicializarDicentro() {
    iniciarHeroSlider();
    await cargarDatos();
    irAInicio();
}

function iniciarHeroSlider() {
    if (slideTimer) clearInterval(slideTimer);
    slideTimer = setInterval(() => {
        currentSlideIndex = (currentSlideIndex + 1) % slidesHero.length;
        actualizarSlideUI(currentSlideIndex);
    }, 5000);
}

function cambiarSlide(index) {
    currentSlideIndex = index;
    actualizarSlideUI(currentSlideIndex);
    iniciarHeroSlider();
}

function actualizarSlideUI(idx) {
    const slide = slidesHero[idx];
    const imgEl = document.getElementById('hero-slider-img');
    const badgeEl = document.getElementById('hero-badge');
    const titleEl = document.getElementById('hero-title');
    const descEl = document.getElementById('hero-desc');
    const dotsEl = document.getElementById('hero-dots');

    if (imgEl) imgEl.src = slide.img;
    if (badgeEl) badgeEl.innerText = slide.tag;
    if (titleEl) titleEl.innerText = slide.titulo;
    if (descEl) descEl.innerText = slide.desc;

    if (dotsEl) {
        let dotsHtml = '';
        slidesHero.forEach((_, i) => {
            let activeClass = i === idx ? 'bg-amber-500 w-6' : 'bg-white/50 w-2.5';
            dotsHtml += `<span class="h-2.5 rounded-full ${activeClass} transition-all cursor-pointer" onclick="cambiarSlide(${i})"></span>`;
        });
        dotsEl.innerHTML = dotsHtml;
    }
}

async function cargarDatos() {
    try {
        const [resTiendas, resCats] = await Promise.allSettled([
            fetch(API_TIENDAS),
            fetch(API_CATEGORIAS)
        ]);

        tiendas = resTiendas.status === 'fulfilled' && resTiendas.value.ok ? await resTiendas.value.json() : [
            { id: 1, name: "Cerámicas Andinas", local_number: "PB-02", floor_level: "Planta Baja", category_name: "Acabados & Construcción", description: "Pisos, porcelanatos y revestimientos importados.", phone: "(04) 268-0101", whatsapp: "593980000001" },
            { id: 2, name: "Muebles & Confort", local_number: "PA-05", floor_level: "Planta Alta", category_name: "Hogar & Muebles", description: "Salas modulares, comedores y diseño a medida.", phone: "(04) 268-0202", whatsapp: "593980000002" },
            { id: 3, name: "Iluminación Pro", local_number: "PB-12", floor_level: "Planta Baja", category_name: "Iluminación & Diseño", description: "Lámparas decorativas y tecnología LED arquitectónica.", phone: "(04) 268-0303", whatsapp: "593980000003" }
        ];

        categorias = resCats.status === 'fulfilled' && resCats.value.ok ? await resCats.value.json() : [
            { name: "Hogar & Muebles", icon: "🛋️", description: "Salas, dormitorios y decoración" },
            { name: "Acabados & Construcción", icon: "🧱", description: "Porcelanatos, grifería y pisos" },
            { name: "Iluminación & Diseño", icon: "💡", description: "Lámparas y diseño lumínico" },
            { name: "Gastronomía & Cafés", icon: "☕", description: "Cafeterías y restaurantes" }
        ];

        renderizarCategoriasHome();
        renderizarDirectorio(tiendas);
        poblarSelectorSubcategorias();
        renderizarPlanoMapa(plantaActual);

    } catch (e) {
        console.error("Error cargando datos del CC Dicentro:", e);
    }
}

function renderizarCategoriasHome() {
    const grid = document.getElementById('categorias-grid-home');
    if (!grid) return;

    grid.innerHTML = categorias.map(c => `
        <div onclick="filtrarCategoria('${c.name}')" class="bg-slate-50 border border-slate-100 rounded-2xl p-4 text-center cursor-pointer hover:bg-slate-900 hover:text-white transition-all group shadow-xs">
            <div class="w-12 h-12 bg-amber-100 text-amber-700 rounded-xl flex items-center justify-center text-xl mx-auto mb-2 group-hover:bg-amber-600 group-hover:text-white transition">${c.icon || '📂'}</div>
            <h3 class="text-xs font-bold text-slate-900 group-hover:text-white">${c.name}</h3>
            <p class="text-[10px] text-slate-500 group-hover:text-slate-300 mt-1">${c.description || ''}</p>
        </div>
    `).join('');
}

function renderizarDirectorio(lista) {
    const container = document.getElementById('catalog-container');
    if (!container) return;

    if (lista.length === 0) {
        container.innerHTML = `<div class="col-span-full text-center py-10 text-slate-400 text-xs">No se encontraron locales comerciales.</div>`;
        return;
    }

    container.innerHTML = lista.map(t => `
        <div class="bg-white border border-slate-200 rounded-2xl p-5 shadow-xs hover:shadow-md transition flex flex-col justify-between">
            <div>
                <div class="flex items-center justify-between mb-2">
                    <span class="text-[10px] font-extrabold bg-amber-50 text-amber-800 px-2.5 py-1 rounded-md uppercase">${t.category_name || 'General'}</span>
                    <span class="text-[11px] font-bold text-slate-600 bg-slate-100 px-2 py-0.5 rounded">Local ${t.local_number}</span>
                </div>
                <h3 class="text-base font-extrabold text-slate-900 mb-1">${t.name}</h3>
                <p class="text-xs text-slate-600 line-clamp-2 mb-3">${t.description || 'Sin descripción detallada.'}</p>
            </div>
            <div class="pt-3 border-t border-slate-100 flex items-center justify-between text-xs">
                <span class="text-slate-500">🕒 09:00 - 19:00</span>
                <button onclick="abrirModalLocalPorId(${t.id})" class="bg-slate-900 hover:bg-amber-600 text-white font-bold px-3 py-1.5 rounded-xl transition cursor-pointer">Ver Info ></button>
            </div>
        </div>
    `).join('');
}

function poblarSelectorSubcategorias() {
    const select = document.getElementById('filtro-subcategoria');
    if (!select) return;

    let html = '<option value="TODOS">Todos los Locales</option>';
    categorias.forEach(c => {
        html += `<option value="${c.name}">${c.name}</option>`;
    });
    select.innerHTML = html;
}

function filtrarDirectorioSubcategoria() {
    const val = document.getElementById('filtro-subcategoria').value;
    if (val === 'TODOS') {
        renderizarDirectorio(tiendas);
    } else {
        const filtradas = tiendas.filter(t => (t.category_name || '').toLowerCase() === val.toLowerCase());
        renderizarDirectorio(filtradas);
    }
}

function filtrarCategoria(cat) {
    document.getElementById('secciones-intro-container').style.display = 'block';
    document.getElementById('vista-dinamica').style.display = 'none';
    document.getElementById('barra-categorias-container').style.display = 'block';

    const filtradas = tiendas.filter(t => (t.category_name || '').toLowerCase().includes(cat.toLowerCase()));
    renderizarDirectorio(filtradas.length > 0 ? filtradas : tiendas);
    
    document.getElementById('directorio').scrollIntoView({ behavior: 'smooth' });
}

function seleccionarPlanta(planta) {
    plantaActual = planta;
    const btnBaja = document.getElementById('btn-planta-baja');
    const btnAlta = document.getElementById('btn-planta-alta');

    if (planta === 'Planta Baja') {
        btnBaja.className = "bg-amber-600 text-white px-5 py-2 rounded-xl text-xs font-bold transition shadow-md";
        btnAlta.className = "bg-slate-800 text-slate-300 px-5 py-2 rounded-xl text-xs font-bold transition shadow-md";
    } else {
        btnAlta.className = "bg-amber-600 text-white px-5 py-2 rounded-xl text-xs font-bold transition shadow-md";
        btnBaja.className = "bg-slate-800 text-slate-300 px-5 py-2 rounded-xl text-xs font-bold transition shadow-md";
    }

    renderizarPlanoMapa(planta);
}

function renderizarPlanoMapa(planta) {
    const container = document.getElementById('plano-locales-container');
    if (!container) return;

    const localesPiso = tiendas.filter(t => (t.floor_level || '').toLowerCase() === planta.toLowerCase());

    if (localesPiso.length === 0) {
        container.innerHTML = `<div class="col-span-full text-center py-8 text-slate-400 text-xs">No hay locales registrados en ${planta}.</div>`;
        return;
    }

    container.innerHTML = localesPiso.map(t => `
        <div class="bg-slate-800 border border-slate-700 rounded-2xl p-4 text-white hover:border-amber-500 transition">
            <div class="flex justify-between text-xs font-extrabold text-amber-500 mb-1">
                <span>LOCAL ${t.local_number}</span>
                <span>${t.category_name || ''}</span>
            </div>
            <h4 class="text-sm font-bold text-white mb-1">${t.name}</h4>
            <p class="text-[11px] text-slate-400">📞 ${t.phone || '(04) 268-0000'}</p>
        </div>
    `).join('');
}

function irAInicio() {
    document.getElementById('secciones-intro-container').style.display = 'block';
    document.getElementById('vista-dinamica').style.display = 'none';
    document.getElementById('barra-categorias-container').style.display = 'none';
    window.scrollTo({ top: 0, behavior: 'smooth' });
}

function irAMapa() {
    document.getElementById('secciones-intro-container').style.display = 'block';
    document.getElementById('vista-dinamica').style.display = 'none';
    document.getElementById('mapa').scrollIntoView({ behavior: 'smooth' });
}

async function filtrarPromociones() {
    document.getElementById('secciones-intro-container').style.display = 'none';
    const vista = document.getElementById('vista-dinamica');
    vista.style.display = 'block';

    vista.innerHTML = `
        <div class="text-center py-10">
            <h2 class="text-2xl font-black text-slate-900 mb-2">🏷️ Promociones & Eventos en Dicentro</h2>
            <p class="text-xs text-slate-500 mb-8">Descubre las mejores ofertas y eventos exclusivos de nuestros locales.</p>
            <div class="grid grid-cols-1 md:grid-cols-3 gap-6">
                <div class="bg-white border border-slate-200 rounded-2xl p-5 shadow-sm text-left">
                    <span class="bg-amber-100 text-amber-800 text-[10px] font-extrabold px-2 py-0.5 rounded uppercase">Oferta Destacada</span>
                    <h3 class="text-base font-black text-slate-900 mt-2">15% Descuento en Pisos</h3>
                    <p class="text-xs text-slate-600 mt-1">Válido en Cerámicas Andinas (Local PB-02) presentando este aviso digital.</p>
                </div>
                <div class="bg-white border border-slate-200 rounded-2xl p-5 shadow-sm text-left">
                    <span class="bg-rose-100 text-rose-800 text-[10px] font-extrabold px-2 py-0.5 rounded uppercase">Evento</span>
                    <h3 class="text-base font-black text-slate-900 mt-2">Feria de Iluminación LED</h3>
                    <p class="text-xs text-slate-600 mt-1">Exhibición especial este fin de semana en el hall central del centro comercial.</p>
                </div>
                <div class="bg-white border border-slate-200 rounded-2xl p-5 shadow-sm text-left">
                    <span class="bg-emerald-100 text-emerald-800 text-[10px] font-extrabold px-2 py-0.5 rounded uppercase">Beneficio</span>
                    <h3 class="text-base font-black text-slate-900 mt-2">Asesoría de Diseño Gratis</h3>
                    <p class="text-xs text-slate-600 mt-1">En Muebles & Confort (Local PA-05) con tus compras superiores a $500.</p>
                </div>
            </div>
            <button onclick="irAInicio()" class="mt-8 bg-slate-900 text-white font-bold text-xs px-6 py-3 rounded-xl">← Volver al Inicio</button>
        </div>
    `;
    vista.scrollIntoView({ behavior: 'smooth' });
}

function abrirModalCotizar() {
    document.getElementById('secciones-intro-container').style.display = 'none';
    const vista = document.getElementById('vista-dinamica');
    vista.style.display = 'block';

    vista.innerHTML = `
        <div class="max-w-xl mx-auto bg-white border border-slate-200 rounded-3xl p-8 shadow-sm my-6">
            <h2 class="text-xl font-black text-slate-900 mb-1">📋 Cotizar Proyecto o Alquilar Local</h2>
            <p class="text-xs text-slate-500 mb-6">Completa el formulario y la administración se pondrá en contacto contigo.</p>
            <form onsubmit="enviarCotizacion(event)" class="space-y-4">
                <div>
                    <label class="text-xs font-bold text-slate-700 block mb-1">Nombre Completo *</label>
                    <input type="text" id="cot_nombre" required class="w-full bg-slate-100 text-xs rounded-xl p-3 border border-slate-200 outline-none">
                </div>
                <div class="grid grid-cols-2 gap-4">
                    <div>
                        <label class="text-xs font-bold text-slate-700 block mb-1">Correo Electrónico *</label>
                        <input type="email" id="cot_correo" required class="w-full bg-slate-100 text-xs rounded-xl p-3 border border-slate-200 outline-none">
                    </div>
                    <div>
                        <label class="text-xs font-bold text-slate-700 block mb-1">Teléfono / WhatsApp *</label>
                        <input type="text" id="cot_telefono" required class="w-full bg-slate-100 text-xs rounded-xl p-3 border border-slate-200 outline-none">
                    </div>
                </div>
                <div>
                    <label class="text-xs font-bold text-slate-700 block mb-1">Área de Interés</label>
                    <select id="cot_area" class="w-full bg-slate-100 text-xs rounded-xl p-3 border border-slate-200 outline-none">
                        <option>Alquiler de Local Comercial</option>
                        <option>Alquiler de Isla en Pasillo</option>
                        <option>Información General / Publicidad</option>
                    </select>
                </div>
                <div>
                    <label class="text-xs font-bold text-slate-700 block mb-1">Detalle del Requerimiento *</label>
                    <textarea id="cot_mensaje" rows="4" required class="w-full bg-slate-100 text-xs rounded-xl p-3 border border-slate-200 outline-none"></textarea>
                </div>
                <div class="flex gap-3 pt-2">
                    <button type="submit" class="flex-1 bg-amber-600 hover:bg-amber-700 text-white font-bold text-xs py-3 rounded-xl transition">Enviar Consulta</button>
                    <button type="button" onclick="irAInicio()" class="bg-slate-100 hover:bg-slate-200 text-slate-700 font-bold text-xs px-5 py-3 rounded-xl transition">Volver</button>
                </div>
            </form>
        </div>
    `;
    vista.scrollIntoView({ behavior: 'smooth' });
}

function enviarCotizacion(e) {
    e.preventDefault();
    alert("¡Tu consulta ha sido enviada con éxito a la administración del Centro Comercial Dicentro!");
    irAInicio();
}

function abrirModalLocalPorId(id) {
    const t = tiendas.find(x => x.id === id);
    if (!t) return;

    const wappLink = t.whatsapp ? `https://wa.me/${t.whatsapp}` : "#";

    const contenido = `
        <div class="bg-slate-900 text-white p-5 rounded-2xl -mt-6 -mx-6 mb-4">
            <span class="bg-amber-600 text-white text-[10px] font-extrabold px-2.5 py-0.5 rounded uppercase">Local ${t.local_number}</span>
            <h3 class="text-xl font-black text-white mt-1">${t.name}</h3>
            <p class="text-xs text-slate-300 mt-0.5">${t.category_name || 'General'}</p>
        </div>
        <div class="space-y-3 text-xs text-slate-700">
            <div class="flex justify-between bg-slate-50 p-3 rounded-xl border border-slate-100">
                <span>🕒 <b>Horario:</b> 09:00 - 19:00</span>
                <span>📞 <b>Teléfono:</b> ${t.phone || '(04) 268-0000'}</span>
            </div>
            <div>
                <b class="text-slate-900 block mb-1">Descripción y Productos:</b>
                <p class="text-slate-600 leading-relaxed">${t.description || 'Sin descripción detallada.'}</p>
            </div>
        </div>
        <div class="mt-6 pt-4 border-t border-slate-100 flex gap-2">
            ${t.whatsapp ? `<a href="${wappLink}" target="_blank" class="flex-1 bg-emerald-600 hover:bg-emerald-700 text-white font-bold text-xs py-3 rounded-xl text-center transition">💬 Consultar por WhatsApp</a>` : ''}
            <button onclick="cerrarModalLocal()" class="bg-slate-100 hover:bg-slate-200 text-slate-700 font-bold text-xs px-5 py-3 rounded-xl transition">Cerrar</button>
        </div>
    `;

    document.getElementById('modal-local-contenido').innerHTML = contenido;
    document.getElementById('modal-local').classList.remove('hidden');
}

function cerrarModalLocal() {
    document.getElementById('modal-local').classList.add('hidden');
}

function buscarLocal() {
    const q = document.getElementById('input-busqueda').value.toLowerCase();
    if (!q.trim()) {
        renderizarDirectorio(tiendas);
        return;
    }
    const filtrados = tiendas.filter(t => t.name.toLowerCase().includes(q) || (t.description || '').toLowerCase().includes(q) || t.local_number.toLowerCase().includes(q));
    renderizarDirectorio(filtrados);
    document.getElementById('directorio').scrollIntoView({ behavior: 'smooth' });
}

function scrollCategorias(distancia) {
    const c = document.getElementById('categorias-scroll');
    if (c) c.scrollBy({ left: distancia, behavior: 'smooth' });
}
"""

with open("app_ccdicentro/static/tienda.js", "w", encoding="utf-8") as f:
    f.write(tienda_js_code)

print("Archivo tienda.js creado correctamente.")