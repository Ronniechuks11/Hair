(() => {
  const toggle = document.querySelector('.nav-toggle');
  const nav = document.querySelector('#mainNav');
  if (toggle && nav) {
    toggle.addEventListener('click', () => {
      const open = nav.classList.toggle('open');
      toggle.setAttribute('aria-expanded', String(open));
      toggle.setAttribute('aria-label', open ? 'Close navigation' : 'Open navigation');
    });
    nav.querySelectorAll('a').forEach(link => link.addEventListener('click', () => {
      nav.classList.remove('open'); toggle.setAttribute('aria-expanded', 'false');
    }));
  }
  const reduceMotion = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  const revealItems = document.querySelectorAll('.reveal');
  if (!reduceMotion && 'IntersectionObserver' in window) {
    const observer = new IntersectionObserver(entries => entries.forEach(entry => {
      if (entry.isIntersecting) { entry.target.classList.add('is-visible'); observer.unobserve(entry.target); }
    }), { threshold: .12 });
    revealItems.forEach(item => observer.observe(item));
  } else revealItems.forEach(item => item.classList.add('is-visible'));
  document.querySelectorAll('[data-dismiss]').forEach(button => button.addEventListener('click', () => button.closest('.flash')?.remove()));
})();

// Accessible, dependency-free gallery lightbox.
(() => {
  const box = document.querySelector('#lightbox');
  if (!box) return;
  const image = box.querySelector('img');
  const caption = box.querySelector('p');
  const close = box.querySelector('.lightbox-close');
  let lastTrigger = null;
  const hide = () => {
    box.classList.remove('open'); box.setAttribute('aria-hidden', 'true');
    image.src = ''; lastTrigger?.focus();
  };
  document.querySelectorAll('[data-lightbox]').forEach(button => button.addEventListener('click', () => {
    lastTrigger = button;
    image.src = button.dataset.lightbox;
    image.alt = button.dataset.caption || 'Cake and gifting gallery image';
    caption.textContent = button.dataset.caption || '';
    box.classList.add('open'); box.setAttribute('aria-hidden', 'false'); close?.focus();
  }));
  close?.addEventListener('click', hide);
  box.addEventListener('click', event => { if (event.target === box) hide(); });
  document.addEventListener('keydown', event => { if (event.key === 'Escape' && box.classList.contains('open')) hide(); });
})();
