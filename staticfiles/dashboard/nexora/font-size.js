(() => {
  const controls = [...document.querySelectorAll('[data-font-size-toggle]')];
  if (!controls.length) return;

  const setLargeText = enabled => {
    document.documentElement.classList.toggle('large-text', enabled);
    controls.forEach(control => {
      control.setAttribute('aria-pressed', String(enabled));
      control.setAttribute(
        'aria-label',
        enabled ? 'Use standard text size' : 'Increase text size',
      );
    });
  };

  setLargeText(localStorage.getItem('wakapoint-large-text') === 'true');
  controls.forEach(control => {
    control.addEventListener('click', () => {
      const enabled = !document.documentElement.classList.contains('large-text');
      localStorage.setItem('wakapoint-large-text', String(enabled));
      setLargeText(enabled);
    });
  });
})();
