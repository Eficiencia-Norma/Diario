document.addEventListener("DOMContentLoaded", () => {
  // 1. Fecha automática
  const dateEl = document.getElementById("currentDate");
  if (dateEl) {
    const today = new Date();
    const formatted = today.toLocaleDateString("es-CL", {
      weekday: "long",
      day: "numeric",
      month: "long",
      year: "numeric"
    });
    dateEl.textContent = formatted.charAt(0).toUpperCase() + formatted.slice(1);
  }

  // 2. Menú lateral (Tablet y Móvil)
  const drawer = document.getElementById("mobileDrawer");
  const overlay = document.getElementById("drawerOverlay");
  const openBtn = document.getElementById("openDrawerBtn");
  const closeBtn = document.getElementById("closeDrawerBtn");

  function openDrawer() {
    drawer.classList.add("open");
    overlay.classList.add("open");
  }

  function closeDrawer() {
    drawer.classList.remove("open");
    overlay.classList.remove("open");
  }

  if (openBtn) openBtn.addEventListener("click", openDrawer);
  if (closeBtn) closeBtn.addEventListener("click", closeDrawer);
  if (overlay) overlay.addEventListener("click", closeDrawer);

  document.querySelectorAll(".drawer-link, .drawer-sublink").forEach((link) => {
    link.addEventListener("click", closeDrawer);
  });

  // 3. Filtros de materias
  let currentFilter = "all";

  function applyFilter(category) {
    currentFilter = category;
    document.querySelectorAll(".filter-btn").forEach((btn) => {
      btn.classList.toggle("active", btn.dataset.filter === category);
    });

    const cards = document.querySelectorAll(".article-card");
    const emptyState = document.getElementById("emptyState");
    let visibleCount = 0;

    cards.forEach((card) => {
      const match = category === "all" || card.dataset.category === category;
      card.style.display = match ? "" : "none";
      if (match) visibleCount++;
    });

    if (emptyState) {
      emptyState.style.display = visibleCount === 0 ? "block" : "none";
    }
  }

  document.querySelectorAll(".filter-btn").forEach((btn) => {
    btn.addEventListener("click", () => applyFilter(btn.dataset.filter));
  });

  document.querySelectorAll("[data-filter]").forEach((el) => {
    if (!el.classList.contains("filter-btn")) {
      el.addEventListener("click", () => applyFilter(el.dataset.filter));
    }
  });

  // 4. Plantillas de tarjetas clicables
  function createCardHTML(art) {
    return `
      <article class="article-card" data-category="${art.categoria}" style="background:#fff;border:1px solid #dcd6cc;padding:18px;display:flex;flex-direction:column;justify-content:space-between;">
        <div>
          <span style="font-size:0.74rem;font-weight:700;text-transform:uppercase;color:#1b4d3e;letter-spacing:0.05em;">${art.materia}</span>
          <h3 style="font-family:'Playfair Display',Georgia,serif;font-size:1.1rem;line-height:1.3;margin:6px 0 8px;">
            <a href="articulo.html?id=${encodeURIComponent(art.id)}">${art.titulo}</a>
          </h3>
          <p style="font-size:0.87rem;color:#595e66;">${art.bajada}</p>
        </div>
        <div style="display:flex;justify-content:space-between;margin-top:12px;font-size:0.78rem;color:#595e66;">
          <span>${art.autor}</span>
          <span style="font-weight:600;color:#0f2942;">${art.lectura}</span>
        </div>
      </article>
    `;
  }

  function createDarkCardHTML(art) {
    return `
      <article style="background:rgba(255,255,255,0.04);border:1px solid rgba(255,255,255,0.16);padding:24px;display:flex;flex-direction:column;justify-content:space-between;">
        <div>
          <span style="font-size:0.74rem;font-weight:700;text-transform:uppercase;color:#9dd4b5;letter-spacing:0.05em;">${art.seccion} · ${art.materia}</span>
          <h3 style="font-family:'Playfair Display',Georgia,serif;font-size:1.3rem;line-height:1.28;margin:8px 0 10px;color:#fff;">
            <a href="articulo.html?id=${encodeURIComponent(art.id)}">${art.titulo}</a>
          </h3>
          <p style="font-size:0.92rem;color:#d0d5dd;margin-bottom:14px;">${art.bajada}</p>
        </div>
        <div style="display:flex;justify-content:space-between;font-size:0.8rem;color:#9dd4b5;">
          <span>${art.autor}</span>
          <span>${art.lectura}</span>
        </div>
      </article>
    `;
  }

  // 5. Cargar publicaciones desde articulos.json
  fetch("articulos.json")
    .then((res) => (res.ok ? res.json() : []))
    .then((articulos) => {
      if (!Array.isArray(articulos) || articulos.length === 0) return;

      // Portada (Principal)
      const principal = articulos.find((a) => a.seccion === "Portada (Principal)");
      const heroMainSlot = document.querySelector(".slot-hero-main");
      if (principal && heroMainSlot) {
        heroMainSlot.outerHTML = `
          <article style="background:#fff;border:1px solid #dcd6cc;padding:24px;display:flex;flex-direction:column;justify-content:center;">
            <span style="font-size:0.76rem;font-weight:700;text-transform:uppercase;color:#1b4d3e;">${principal.materia}</span>
            <h2 style="font-family:'Playfair Display',Georgia,serif;font-size:1.85rem;line-height:1.2;margin:8px 0 12px;color:#0f2942;">
              <a href="articulo.html?id=${encodeURIComponent(principal.id)}">${principal.titulo}</a>
            </h2>
            <p style="color:#595e66;margin-bottom:14px;">${principal.bajada}</p>
            <div style="display:flex;justify-content:space-between;font-size:0.82rem;color:#595e66;">
              <span>Por <strong>${principal.autor}</strong></span>
              <span style="font-weight:600;color:#0f2942;">${principal.lectura}</span>
            </div>
          </article>
        `;
      }

      // Portada (Destacado) - hasta 2
      const destacados = articulos.filter((a) => a.seccion === "Portada (Destacado)").slice(0, 2);
      const sideSlots = document.querySelectorAll(".slot-hero-side");
      destacados.forEach((dest, idx) => {
        if (sideSlots[idx]) {
          sideSlots[idx].outerHTML = createCardHTML(dest);
        }
      });

      // Opinión - hasta 4
      const opiniones = articulos.filter((a) => a.seccion === "Opinión").slice(0, 4);
      const opinionSlots = document.querySelectorAll(".slot-opinion");
      opiniones.forEach((op, idx) => {
        if (opinionSlots[idx]) {
          opinionSlots[idx].outerHTML = createCardHTML(op);
        }
      });

      // Entrevistas y Mooties
      const entrevista = articulos.find((a) => a.seccion === "Entrevistas");
      const mootie = articulos.find((a) => a.seccion === "Mooties");
      const darkSlots = document.querySelectorAll("#entrevistas .empty-slot-dark");
      if (entrevista && darkSlots) {
        darkSlots.outerHTML = createDarkCardHTML(entrevista);
      }
      if (mootie && darkSlots[4]) {
        darkSlots[4].outerHTML = createDarkCardHTML(mootie);
      }

      // Archivo de Materias (todas las notas)
      const grid = document.getElementById("articlesGrid");
      if (grid) {
        grid.innerHTML = articulos.map(createCardHTML).join("");
        applyFilter(currentFilter);
      }
    })
    .catch(() => {});

  // 6. Cargar Equipo de Prensa desde equipo.json
  fetch("equipo.json")
    .then((res) => (res.ok ? res.json() : []))
    .then((equipo) => {
      if (!Array.isArray(equipo) || equipo.length === 0) return;
      const teamGrid = document.querySelector(".team-grid");
      if (teamGrid) {
        teamGrid.innerHTML = equipo
          .map(
            (m) => `
          <article style="background:#fff;border:1px solid #dcd6cc;padding:20px;">
            <div style="width:42px;height:42px;border-radius:50%;background:#0f2942;color:#fff;display:flex;align-items:center;justify-content:center;font-weight:700;font-size:0.88rem;margin-bottom:12px;">${m.iniciales}</div>
            <h3 style="font-family:'Playfair Display',Georgia,serif;font-size:1.12rem;color:#0f2942;">${m.nombre}</h3>
            <p style="font-size:0.8rem;font-weight:600;color:#1b4d3e;margin-bottom:8px;">${m.cargo}</p>
            <p style="font-size:0.86rem;color:#595e66;margin-bottom:10px;">${m.bio}</p>
            <p style="font-size:0.8rem;font-weight:600;color:#0f2942;">${m.contacto}</p>
          </article>
        `
          )
          .join("");
      }
    })
    .catch(() => {});
});
