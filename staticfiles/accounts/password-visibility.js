(() => {
  document.querySelectorAll('[data-password-toggle]').forEach(button => {
    const inputId = button.getAttribute('aria-controls');
    const input = inputId ? document.getElementById(inputId) : null;
    if (!input) return;

    button.addEventListener('click', () => {
      const showPassword = input.type === 'password';
      input.type = showPassword ? 'text' : 'password';
      button.textContent = showPassword ? 'Hide' : 'Show';
      button.setAttribute('aria-label', `${showPassword ? 'Hide' : 'Show'} password`);
      button.setAttribute('aria-pressed', String(showPassword));
      input.focus();
    });
  });
})();
