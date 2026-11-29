// Sandoval Legal — interacciones ligeras (menú móvil, encabezado y animaciones).
(() => {
  const header = document.querySelector('[data-header]');
  const toggle = document.querySelector('[data-nav-toggle]');
  const panel = document.querySelector('[data-nav-panel]');

  // Menú hamburguesa
  const setMenu = (open) => {
    if (!toggle || !panel) return;
    toggle.setAttribute('aria-expanded', String(open));
    toggle.querySelector('.sr-only').textContent = open ? 'Cerrar menú' : 'Abrir menú';
    panel.classList.toggle('is-open', open);
    document.body.classList.toggle('nav-open', open);
  };
  toggle?.addEventListener('click', () => setMenu(toggle.getAttribute('aria-expanded') !== 'true'));
  panel?.addEventListener('click', (e) => { if (e.target.closest('a')) { setMenu(false); setSub?.(false); } });
  document.addEventListener('keydown', (e) => {
    if (e.key === 'Escape' && toggle?.getAttribute('aria-expanded') === 'true') { setMenu(false); toggle.focus(); }
  });
  window.matchMedia('(min-width: 961px)').addEventListener?.('change', (m) => m.matches && setMenu(false));

  // Desplegable "Áreas" (clic/teclado; en escritorio también se abre al pasar el ratón)
  const sub = document.querySelector('[data-sub]');
  const subBtn = sub?.querySelector('[data-sub-toggle]');
  const setSub = (open) => {
    if (!sub) return;
    sub.classList.toggle('is-open', open);
    subBtn.setAttribute('aria-expanded', String(open));
  };
  subBtn?.addEventListener('click', (e) => { e.stopPropagation(); setSub(!sub.classList.contains('is-open')); });
  document.addEventListener('click', (e) => { if (sub && !sub.contains(e.target)) setSub(false); });
  sub?.addEventListener('focusout', (e) => { if (!sub.contains(e.relatedTarget) && window.innerWidth > 960) setSub(false); });
  document.addEventListener('keydown', (e) => {
    if (e.key === 'Escape' && sub?.classList.contains('is-open')) { setSub(false); subBtn.focus(); }
  });

  // Sombra del encabezado al hacer scroll
  const onScroll = () => header?.classList.toggle('is-scrolled', window.scrollY > 20);
  onScroll();
  window.addEventListener('scroll', onScroll, { passive: true });

  // Animaciones suaves al aparecer en pantalla
  const items = document.querySelectorAll('.reveal');
  if (!('IntersectionObserver' in window)) { items.forEach((el) => el.classList.add('is-visible')); return; }
  const io = new IntersectionObserver((entries) => {
    entries.forEach((entry) => {
      if (entry.isIntersecting) { entry.target.classList.add('is-visible'); io.unobserve(entry.target); }
    });
  }, { rootMargin: '0px 0px -8% 0px', threshold: 0.08 });
  items.forEach((el) => io.observe(el));
})();
