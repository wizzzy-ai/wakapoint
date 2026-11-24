const menuButton = document.querySelector('.burger');
const mobileMenu = document.querySelector('#mmenu');

const countUp = element => {
  if (element.dataset.done) return;
  const target = Number(element.dataset.to);
  if (!Number.isFinite(target)) return;

  element.dataset.done = 'true';
  const suffix = element.dataset.suf || '';
  const startedAt = performance.now();
  const duration = 1500;
  const update = now => {
    const progress = Math.min(1, (now - startedAt) / duration);
    const eased = 1 - Math.pow(1 - progress, 4);
    element.textContent = `${Math.round(target * eased)}${suffix}`;
    if (progress < 1) requestAnimationFrame(update);
  };
  requestAnimationFrame(update);
};

if (menuButton && mobileMenu) {
  const closeMenu = () => {
    mobileMenu.classList.remove('open');
    menuButton.setAttribute('aria-expanded', 'false');
  };

  menuButton.addEventListener('click', () => {
    const isOpen = mobileMenu.classList.toggle('open');
    menuButton.setAttribute('aria-expanded', String(isOpen));
  });

  mobileMenu.querySelectorAll('a').forEach(link => {
    link.addEventListener('click', closeMenu);
  });
}

const navigation = document.querySelector('#nav');
if (navigation) {
  const updateNavigation = () => {
    navigation.classList.toggle('scrolled', window.scrollY > 30);
  };
  window.addEventListener('scroll', updateNavigation, { passive: true });
  updateNavigation();
}

const revealObserver = 'IntersectionObserver' in window
  ? new IntersectionObserver(entries => {
      entries.forEach(entry => {
        if (!entry.isIntersecting) return;
        entry.target.classList.add('in');
        entry.target.querySelectorAll('.count').forEach(countUp);
        if (entry.target.matches('.count')) countUp(entry.target);
        revealObserver.unobserve(entry.target);
      });
    }, { threshold: 0.12, rootMargin: '0px 0px -6% 0px' })
  : null;

if (revealObserver) {
  document.querySelectorAll('.rv, .steps').forEach(element => revealObserver.observe(element));
} else {
  document.querySelectorAll('.rv, .steps').forEach(element => {
    element.classList.add('in');
    element.querySelectorAll('.count').forEach(countUp);
    if (element.matches('.count')) countUp(element);
  });
}

const whySection = document.querySelector('#why');
if (whySection) {
  const beats = [...whySection.querySelectorAll('.beat')];
  const dots = [...whySection.querySelectorAll('.beat-dots i')];
  const updateStory = () => {
    const start = whySection.offsetTop;
    const range = Math.max(1, whySection.offsetHeight - window.innerHeight);
    const progress = Math.min(0.999, Math.max(0, (window.scrollY - start) / range));
    const activeIndex = Math.floor(progress * beats.length);

    beats.forEach((beat, index) => beat.classList.toggle('active', index === activeIndex));
    dots.forEach((dot, index) => dot.classList.toggle('on', index === activeIndex));
  };
  window.addEventListener('scroll', updateStory, { passive: true });
  window.addEventListener('resize', updateStory);
  updateStory();
}
