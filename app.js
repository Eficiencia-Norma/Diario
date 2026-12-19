document.addEventListener("DOMContentLoaded", () => {
  // 1. Fecha automática en cabecera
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

  // 2. Menú lateral (Drawer) para tablet y móvil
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

  // 3. Filtro por materias
  const filterBtns = document.querySelectorAll(".filter-btn");
  const cards = document.querySelectorAll(".article-card");

  function applyFilter(category) {
    filterBtns.forEach((btn) => {
      btn.classList.toggle("active", btn.dataset.filter === category);
    });

    cards.forEach((card) => {
      const match = category === "all" || card.dataset.category === category;
      card.classList.toggle("hidden", !match);
    });
  }

  filterBtns.forEach((btn) => {
    btn.addEventListener("click", () => applyFilter(btn.dataset.filter));
  });

  // Permitir filtrar desde la cinta superior o menú lateral
  document.querySelectorAll("[data-filter]").forEach((el) => {
    if (!el.classList.contains("filter-btn")) {
      el.addEventListener("click", () => applyFilter(el.dataset.filter));
    }
  });
});
