(() => {
  const counters = Array.from(document.querySelectorAll('[data-count-to]'));
  if (!counters.length) return;

  const reducedMotion = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  const duration = 1500;
  const formatter = new Intl.NumberFormat('en', { maximumFractionDigits: 0 });

  function finish(element, target) {
    element.textContent = formatter.format(target);
    element.dataset.counted = 'true';
  }

  function animate(element) {
    if (element.dataset.counted === 'true') return;
    const target = Number(element.dataset.countTo);
    if (!Number.isFinite(target)) return;
    if (reducedMotion || target === 0) {
      finish(element, target);
      return;
    }

    element.textContent = '0';
    const startedAt = performance.now();
    const tick = now => {
      const progress = Math.min(1, (now - startedAt) / duration);
      const eased = 1 - Math.pow(1 - progress, 3);
      element.textContent = formatter.format(Math.round(target * eased));
      if (progress < 1) window.requestAnimationFrame(tick);
      else finish(element, target);
    };
    window.requestAnimationFrame(tick);
  }

  if (reducedMotion || !('IntersectionObserver' in window)) {
    counters.forEach(element => animate(element));
    return;
  }

  counters.forEach(element => {
    if (element.dataset.counted !== 'true') element.textContent = '0';
  });

  const observer = new IntersectionObserver((entries, currentObserver) => {
    entries.forEach(entry => {
      if (!entry.isIntersecting) return;
      animate(entry.target);
      currentObserver.unobserve(entry.target);
    });
  }, { threshold: 0.35 });

  counters.forEach(element => observer.observe(element));
})();
