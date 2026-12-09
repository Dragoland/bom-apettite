/**
 * BomApettite · Carta Digital v3 — Edición Elegante
 * Soporta ?mesa=N (QR físico) y ?rapido=1 (para llevar).
 */
(() => {
  "use strict";

  const $ = (sel, root = document) => root.querySelector(sel);
  const $$ = (sel, root = document) => [...root.querySelectorAll(sel)];

  const esc = (s) =>
  String(s ?? "").replace(/[&<>"']/g, (c) => (
    { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]
  ));
  const escAttr = (s) =>
  String(s ?? "").replace(/[&<>"'`]/g, (c) => (
    { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;", "`": "&#96;" }[c]
  ));
  const safeUrl = (u) => {
    if (!u) return "";
    const s = String(u).trim();
    if (/^https?:\/\//i.test(s) || /^\/[^/]/.test(s)) return s;
      return "";
  };

  const socialUrl = (platform, v) => {
    if (!v) return "";
    const s = String(v).trim();
    if (/^https?:\/\//i.test(s)) return safeUrl(s);
      const clean = s.replace(/^@/, "");
    if (!/^[\w.\-]+$/i.test(clean)) return "";
    const bases = {
      facebook:  "https://facebook.com/",
 instagram: "https://instagram.com/",
 youtube:   "https://youtube.com/@",
 twitter:   "https://x.com/",
    };
    return (bases[platform] || "") + clean;
  };

  const params = new URLSearchParams(location.search);
  const MESA_ID_PARAM = parseInt(params.get("mesa"), 10);
  const MODO_RAPIDO = params.get("rapido") === "1";

  let MESA_ID = Number.isInteger(MESA_ID_PARAM) && MESA_ID_PARAM > 0
  ? MESA_ID_PARAM
  : null;
  let MESA_LABEL = MESA_ID ? `Mesa ${MESA_ID}` : "";

  const state = {
    config: null,
    menu: {},
    categorias: [],
    catActiva: "Todas",
    busqueda: "",
    carrito: new Map(),
 ultimoPedido: null,
 pollingTimer: null,
 enviando: false,
  };

  const moneda = (v) =>
  `${state.config?.moneda || "$"}${Number(v).toFixed(2)}`;

  function toast(msg, tipo = "ok") {
    const cont = $("#toasts");
    const el = document.createElement("div");
    el.className = `toast ${tipo}`;
    el.innerHTML = `
    <span class="toast-icon" aria-hidden="true">${tipo === "error" ? "⚠️" : "✓"}</span>
    <span>${esc(msg)}</span>`;
    cont.appendChild(el);
    requestAnimationFrame(() => el.classList.add("visible"));
    setTimeout(() => {
      el.classList.remove("visible");
      setTimeout(() => el.remove(), 300);
    }, 2600);
  }

  async function resolverMesaRapida() {
    if (!MODO_RAPIDO) return false;
    try {
      const r = await fetch("/api/mesas", { cache: "no-store" });
      const data = await r.json();
      if (!data.success) return false;
      const paraLlevar = (data.mesas || []).find((m) => m.numero === 0);
      if (!paraLlevar) {
        toast("No hay mesa 'Para llevar' configurada", "error");
        return false;
      }
      MESA_ID = paraLlevar.id;
      MESA_LABEL = "Para llevar";
      return true;
    } catch {
      return false;
    }
  }

  async function cargarConfig() {
    const r = await fetch("/api/config", { cache: "no-store" });
    if (!r.ok) throw new Error("config");
    const c = await r.json();
    state.config = c;

    if (c.nombre_local) {
      $("#nombre").textContent = c.nombre_local;
      document.title = `${c.nombre_local} · Carta`;
    }
    if (c.eslogan) {
      const e = $("#eslogan");
      e.textContent = c.eslogan;
      e.hidden = false;
    }
    if (c.mensaje_bienvenida) {
      $("#bienvenida").hidden = false;
      $("#bienvenida-texto").textContent = c.mensaje_bienvenida;
    }
    if (c.logo_url) {
      const img = $("#logo");
      img.src = safeUrl(c.logo_url);
      img.hidden = false;
      img.onerror = () => (img.hidden = true);
    }

    // Badge de mesa (no sobrescribir "Para llevar")
    if (MESA_ID && !MODO_RAPIDO) {
      const b = $("#mesa-badge");
      b.textContent = MESA_LABEL || `Mesa ${MESA_ID}`;
      b.hidden = false;
    } else if (MODO_RAPIDO && MESA_LABEL) {
      const b = $("#mesa-badge");
      b.textContent = MESA_LABEL;
      b.hidden = false;
    }

    aplicarColor(c.color_primario);
    pintarFooter(c);
  }

  function aplicarColor(hex) {
    const s = String(hex || "").trim();
    if (!/^#[0-9a-f]{6}$/i.test(s)) return;
    const r = parseInt(s.slice(1, 3), 16);
    const g = parseInt(s.slice(3, 5), 16);
    const b = parseInt(s.slice(5, 7), 16);
    const root = document.documentElement.style;
    root.setProperty("--accent-custom", s);
    root.setProperty("--accent-bg", `rgba(${r},${g},${b},.10)`);
    root.setProperty("--accent-border", `rgba(${r},${g},${b},.28)`);
    root.setProperty("--accent-on", luminance(s) > 0.55 ? "#1a1a1a" : "#ffffff");
  }

  function luminance(hex) {
    const r = parseInt(hex.slice(1, 3), 16) / 255;
    const g = parseInt(hex.slice(3, 5), 16) / 255;
    const b = parseInt(hex.slice(5, 7), 16) / 255;
    return 0.2126 * r + 0.7152 * g + 0.0722 * b;
  }

  function pintarFooter(c) {
    const partes = [];
    const lineas = [];

    if (c.direccion) lineas.push(`📍 ${esc(c.direccion)}`);
    const tels = [c.telefono_fijo, c.telefono_movil].filter(Boolean);
    if (tels.length) lineas.push(`📞 ${esc(tels.join(" · "))}`);
    if (c.email) {
      const mail = `mailto:${escAttr(c.email)}`;
      lineas.push(`✉️ <a href="${mail}">${esc(c.email)}</a>`);
    }

    if (lineas.length) {
      partes.push(
        `<div class="footer-contacto">${lineas.map(l => `<div>${l}</div>`).join("")}</div>`
      );
    }

    const redes = [
      ["facebook", "Facebook"],
 ["instagram", "Instagram"],
 ["youtube", "YouTube"],
 ["twitter", "Twitter"],
    ]
    .map(([k, label]) => {
      const u = socialUrl(k, c[k]);
      return u
      ? `<a href="${escAttr(u)}" target="_blank" rel="noopener noreferrer">${label}</a>`
      : "";
    })
    .filter(Boolean);

    if (redes.length) {
      partes.push(`<div class="footer-redes">${redes.join("")}</div>`);
    }

    partes.push(
      `<div class="footer-copy">${esc(c.nombre_local || "BomApettite")} · Carta digital</div>`
    );

    $("#footer").innerHTML = partes.join("");
  }

  async function cargarMenu() {
    const r = await fetch("/api/menu", { cache: "no-store" });
    const data = await r.json();
    if (!data.success) throw new Error(data.mensaje || "menu");
    state.menu = data.menu || {};
    state.categorias = data.categorias || [];
    renderCategorias();
    renderMenu();
    conectarObservador();
  }

  function renderCategorias() {
    const nav = $("#categorias");
    nav.innerHTML = "";
    const cats = ["Todas", ...state.categorias];
    cats.forEach((cat) => {
      const b = document.createElement("button");
      b.type = "button";
      b.className = "chip" + (cat === state.catActiva ? " activa" : "");
      b.dataset.cat = cat;
      b.textContent = cat;
      b.addEventListener("click", () => {
        if (nav.dataset.dragging === "1") return;
        filtrarPorCategoria(cat);
      });
      nav.appendChild(b);
    });
    configurarDragScroll(nav);
  }

  function slug(s) {
    return String(s).normalize("NFD").replace(/[\u0300-\u036f]/g, "")
    .replace(/[^a-z0-9]+/gi, "-").replace(/^-|-$/g, "").toLowerCase() || "cat";
  }

  function renderMenu() {
    const main = $("#menu");
    main.innerHTML = "";

    if (!state.categorias.length) {
      mostrarSinResultados(true);
      return;
    }

    state.categorias.forEach((cat) => {
      const productos = state.menu[cat] || [];
      if (!productos.length) return;

      const h = document.createElement("h2");
      h.className = "category-title";
      h.id = `cat-${slug(cat)}`;
      h.textContent = cat;
      main.appendChild(h);

      productos.forEach((p) => {
        const art = document.createElement("article");
        art.className = "plato";
        art.innerHTML = platoHTML(p);
        art.querySelector(".btn-add").addEventListener("click", () => agregar(p));
        main.appendChild(art);
      });
    });

    mostrarSinResultados(false);
  }

  function platoHTML(p) {
    const img = p.imagen
    ? `<img class="plato-img" src="${escAttr(safeUrl(p.imagen))}" alt=""
    loading="lazy" onerror="this.style.display='none'">`
    : "";
    return `
    ${img}
    <div class="plato-info">
    <div class="plato-nombre">${esc(p.nombre)}</div>
    ${p.descripcion ? `<div class="plato-desc">${esc(p.descripcion)}</div>` : ""}
    <div class="plato-pie">
    <span class="precio">${esc(moneda(p.precio))}</span>
    <button class="btn-add" type="button">Añadir</button>
    </div>
    </div>`;
  }

  function filtrarPorCategoria(cat) {
    state.catActiva = cat;
    $$(".chip", $("#categorias")).forEach((c) =>
    c.classList.toggle("activa", c.dataset.cat === cat)
    );
    if (cat !== "Todas") {
      const el = $(`#cat-${CSS.escape(slug(cat))}`);
      if (el) el.scrollIntoView({ behavior: "smooth", block: "start" });
    } else {
      window.scrollTo({ top: 0, behavior: "smooth" });
    }
    aplicarFiltros();
  }

  function aplicarFiltros() {
    const q = state.busqueda.trim().toLowerCase();
    const catActiva = state.catActiva;
    let total = 0;

    Object.entries(state.menu).forEach(([cat, productos]) => {
      const titulo = $(`#cat-${CSS.escape(slug(cat))}`);
      const matchingCat = catActiva === "Todas" || catActiva === cat;
      let visibles = 0;
      productos.forEach((p) => {
        const nombreOk = !q || p.nombre.toLowerCase().includes(q);
        const descOk = !q || (p.descripcion || "").toLowerCase().includes(q);
        const visible = matchingCat && (nombreOk || descOk);
        if (p._el) p._el.style.display = visible ? "" : "none";
        if (visible) visibles++;
      });
        if (titulo) titulo.style.display = visibles > 0 ? "" : "none";
        total += visibles;
    });

    mostrarSinResultados(total === 0);
  }

  function mostrarSinResultados(si) {
    $("#sin-resultados").hidden = !si;
    $("#menu").hidden = si;
  }

  function asignarReferencias() {
    let idx = 0;
    const all = $$(".plato", $("#menu"));
    state.categorias.forEach((cat) => {
      (state.menu[cat] || []).forEach((p) => {
        p._el = all[idx++] || null;
      });
    });
  }

  const _renderOriginal = renderMenu;
  renderMenu = function () {
    _renderOriginal();
    asignarReferencias();
  };

  function setupBusqueda() {
    const inp = $("#search");
    const clear = $("#search-clear");
    inp.addEventListener("input", () => {
      state.busqueda = inp.value;
      clear.hidden = !inp.value;
      aplicarFiltros();
    });
    inp.addEventListener("keydown", (e) => {
      if (e.key === "Escape") {
        inp.value = ""; state.busqueda = ""; clear.hidden = true;
        aplicarFiltros(); inp.blur();
      }
    });
    clear.addEventListener("click", () => {
      inp.value = ""; state.busqueda = ""; clear.hidden = true;
      aplicarFiltros(); inp.focus();
    });
  }

  function agregar(p) {
    if (!p) return;
    if (navigator.vibrate) navigator.vibrate(10);
    const actual = state.carrito.get(p.id) || {
      id: p.id, nombre: p.nombre, precio: p.precio, cantidad: 0,
    };
    actual.cantidad += 1;
    state.carrito.set(p.id, actual);
    renderCarrito();
    toast(`${p.nombre} añadido`);
  }

  function cambiarCantidad(id, delta) {
    const item = state.carrito.get(id);
    if (!item) return;
    item.cantidad += delta;
    if (item.cantidad <= 0) state.carrito.delete(id);
    else state.carrito.set(id, item);
    renderCarrito();
  }

  function renderCarrito() {
    const bar = $("#btn-carrito");
    const items = [...state.carrito.values()];
    const totalItems = items.reduce((s, i) => s + i.cantidad, 0);
    const totalPrecio = items.reduce((s, i) => s + i.cantidad * i.precio, 0);

    bar.hidden = totalItems === 0;
    $("#carrito-count").textContent = totalItems;
    const barTotal = $("#cart-bar-total");
    if (barTotal) barTotal.textContent = moneda(totalPrecio);
    $("#cart-total").textContent = moneda(totalPrecio);

    const cont = $("#cart-items");
    if (!items.length) {
      cont.innerHTML = `
      <div class="cart-empty">
      <div class="cart-empty-icon" aria-hidden="true">🛒</div>
      <p>Tu carrito está vacío</p>
      </div>`;
      return;
    }

    cont.innerHTML = items.map((it) => `
    <div class="item-carrito" data-id="${it.id}">
    <div class="item-info">
    <strong>${esc(it.nombre)}</strong>
    <span>${esc(moneda(it.precio * it.cantidad))}</span>
    </div>
    <div class="cantidad-ctl">
    <button type="button" data-a="-1" aria-label="Quitar uno">−</button>
    <strong>${it.cantidad}</strong>
    <button type="button" data-a="1" aria-label="Añadir uno">+</button>
    </div>
    </div>`).join("");

    $$(".item-carrito .cantidad-ctl button", cont).forEach((btn) => {
      btn.addEventListener("click", () => {
        const row = btn.closest(".item-carrito");
        const id = Number(row.dataset.id);
        cambiarCantidad(id, Number(btn.dataset.a));
      });
    });
  }

  function abrirCarrito() {
    if (!state.carrito.size) { toast("Añade algo primero", "error"); return; }
    const backdrop = $("#cart-backdrop");
    const sheet = $("#cart-sheet");
    backdrop.hidden = false;
    sheet.hidden = false;
    requestAnimationFrame(() => {
      backdrop.classList.add("open");
      sheet.classList.add("open");
      document.body.style.overflow = "hidden";
      $("#notas").focus();
    });
  }

  function cerrarCarrito() {
    const backdrop = $("#cart-backdrop");
    const sheet = $("#cart-sheet");
    backdrop.classList.remove("open");
    sheet.classList.remove("open");
    document.body.style.overflow = "";
    setTimeout(() => { backdrop.hidden = true; sheet.hidden = true; }, 320);
  }

  async function enviarPedido() {
    if (state.enviando || !state.carrito.size) return;
    state.enviando = true;

    const btn = $("#btn-enviar");
    const original = btn.textContent;
    btn.disabled = true;
    btn.textContent = "Enviando…";

    try {
      const items = [...state.carrito.values()].map((i) => ({
        producto_id: i.id, cantidad: i.cantidad,
      }));
      const r = await fetch(`/api/pedido/${MESA_ID}`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ items, notas: $("#notas").value.trim() }),
      });
      const data = await r.json();
      if (!r.ok || !data.success) {
        throw new Error(data.mensaje || "No se pudo enviar el pedido");
      }
      state.ultimoPedido = data.pedido_id;
      state.carrito.clear();
      $("#notas").value = "";
      renderCarrito();
      cerrarCarrito();
      mostrarSuccess();
      iniciarPollingEstado();
    } catch (err) {
      toast(err.message || "Error de conexión", "error");
    } finally {
      state.enviando = false;
      btn.disabled = false;
      btn.textContent = original;
    }
  }

  function mostrarSuccess() {
    $("#success").hidden = false;
    document.body.style.overflow = "hidden";
  }
  function cerrarSuccess() {
    $("#success").hidden = true;
    document.body.style.overflow = "";
  }

  function iniciarPollingEstado() {
    if (state.pollingTimer) clearTimeout(state.pollingTimer);
    pollEstado();
  }

  async function pollEstado() {
    if (!state.ultimoPedido) return;
    const labels = {
      pendiente: "⏳ Pendiente…",
      preparando: "👨‍🍳 Preparando…",
      listo: "✅ ¡Listo! Disfruta tu pedido",
      entregado: "🍽️ Pedido entregado",
      cancelado: "❌ Pedido cancelado",
    };
    try {
      const r = await fetch(`/api/pedido/${state.ultimoPedido}`, { cache: "no-store" });
      if (!r.ok) throw new Error("fetch");
      const p = await r.json();
      const banner = $("#estado-pedido");
      banner.hidden = false;
      banner.dataset.estado = p.estado;
      banner.textContent = labels[p.estado] || p.estado;
      if (["entregado", "cancelado"].includes(p.estado)) {
        setTimeout(() => (banner.hidden = true), 8000);
        return;
      }
    } catch {
      // reintentar
    }
    state.pollingTimer = setTimeout(pollEstado, 5000);
  }

  function configurarDragScroll(nav) {
    let down = false, startX = 0, scrollStart = 0;
    const getX = (e) => (e.touches ? e.touches[0].pageX : e.pageX);
    nav.addEventListener("mousedown", (e) => {
      down = true; startX = getX(e); scrollStart = nav.scrollLeft;
    });
    const end = () => {
      down = false;
      nav.classList.remove("dragging");
      nav.dataset.dragging = "0";
    };
    const move = (e) => {
      if (!down) return;
      const dx = getX(e) - startX;
      if (Math.abs(dx) > 6) {
        nav.classList.add("dragging");
        nav.dataset.dragging = "1";
        e.preventDefault();
      }
      nav.scrollLeft = scrollStart - dx * 1.4;
    };
    nav.addEventListener("mousemove", move);
    nav.addEventListener("mouseleave", end);
    nav.addEventListener("mouseup", end);
    nav.addEventListener("touchstart", (e) => {
      down = true; startX = getX(e); scrollStart = nav.scrollLeft;
    }, { passive: true });
    nav.addEventListener("touchmove", move, { passive: false });
    nav.addEventListener("touchend", end);
  }

  function conectarObservador() {
    if (!("IntersectionObserver" in window)) return;
    const visibles = new Map();
    const obs = new IntersectionObserver(
      (entries) => {
        entries.forEach((e) => {
          const id = e.target.id;
          const cat = state.categorias.find((c) => `cat-${slug(c)}` === id);
          if (!cat) return;
          visibles.set(cat, e.isIntersecting ? e.intersectionRatio : 0);
        });
        let mejor = null, mejorRatio = 0;
        visibles.forEach((ratio, cat) => {
          if (ratio > mejorRatio) { mejor = cat; mejorRatio = ratio; }
        });
        if (mejor && mejor !== state.catActiva) {
          $$(".chip", $("#categorias")).forEach((c) =>
          c.classList.toggle("activa", c.dataset.cat === mejor)
          );
          state.catActiva = mejor;
        }
      },
      { rootMargin: "-140px 0px -60% 0px", threshold: [0, 0.2, 0.5, 0.9] }
    );
    $$(".category-title", $("#menu")).forEach((h) => obs.observe(h));
  }

  function setupEventos() {
    $("#btn-carrito").addEventListener("click", abrirCarrito);
    $("#btn-enviar").addEventListener("click", enviarPedido);
    $("#btn-seguir").addEventListener("click", cerrarCarrito);
    $("#cart-close").addEventListener("click", cerrarCarrito);
    $("#cart-backdrop").addEventListener("click", cerrarCarrito);
    $("#success-ok").addEventListener("click", cerrarSuccess);
    document.addEventListener("keydown", (e) => {
      if (e.key !== "Escape") return;
      if (!$("#success").hidden) { cerrarSuccess(); return; }
      if (!$("#cart-sheet").hidden) { cerrarCarrito(); return; }
    });
  }

  async function iniciar() {
    // Sin mesa ni modo rápido → página de error
    if (!MESA_ID && !MODO_RAPIDO) {
      document.body.innerHTML = `
      <p style="padding:40px;text-align:center;color:#8a8892;
      font-family:Georgia,serif;font-style:italic">
      Enlace sin mesa.<br>Escanea el código QR de tu mesa para ver la carta.
      </p>`;
      return;
    }

    // Modo rápido: resolver mesa "Para llevar"
    if (MODO_RAPIDO && !MESA_ID) {
      const ok = await resolverMesaRapida();
      if (!ok) {
        document.body.innerHTML = `
        <p style="padding:40px;text-align:center;color:#8a8892;
        font-family:Georgia,serif;font-style:italic">
        Modo para llevar no disponible.<br>Contacta al personal.
        </p>`;
        return;
      }
    }

    try { await cargarConfig(); }
    catch { toast("Sin conexión con el servidor", "error"); $("#skeleton").hidden = true; return; }
    try { await cargarMenu(); }
    catch { toast("Error cargando el menú", "error"); $("#skeleton").hidden = true; return; }
    $("#skeleton").hidden = true;
    setupBusqueda();
    setupEventos();
    renderCarrito();
    aplicarFiltros();
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", iniciar);
  } else {
    iniciar();
  }
})();
