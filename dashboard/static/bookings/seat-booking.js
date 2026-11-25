(() => {
  const form = document.getElementById('seat-booking-form');
  if (!form) return;
  const limit = Number(form.dataset.passengers || 1);
  const fare = Number(form.dataset.fare || 0);
  const seatInput = document.getElementById('id_seat_numbers');
  const countInput = document.getElementById('id_seats_booked');
  const seatLabel = document.getElementById('selected-seat-label');
  const totalLabel = document.getElementById('seat-total');
  const continueButton = document.getElementById('seat-continue');
  const details = document.getElementById('passenger-details');
  const error = document.getElementById('seat-error');
  const selected = new Set((seatInput.value || '').split(',').filter(Boolean).map(Number));

  const formatMoney = amount => new Intl.NumberFormat('en-NG', {
    style: 'currency', currency: 'NGN', minimumFractionDigits: 2
  }).format(amount);

  function update() {
    const numbers = [...selected].sort((a, b) => a - b);
    seatInput.value = numbers.join(',');
    countInput.value = String(numbers.length);
    seatLabel.textContent = numbers.length ? numbers.map(n => String(n).padStart(2, '0')).join(', ') : `Choose ${limit} seat${limit === 1 ? '' : 's'}`;
    totalLabel.textContent = formatMoney(numbers.length * fare);
    continueButton.disabled = numbers.length !== limit;
    document.querySelectorAll('.seat.available').forEach(button => {
      const number = Number(button.dataset.seat);
      const isSelected = selected.has(number);
      button.classList.toggle('selected', isSelected);
      button.setAttribute('aria-pressed', String(isSelected));
      button.disabled = !isSelected && numbers.length >= limit;
    });
  }

  document.querySelectorAll('.seat.available').forEach(button => {
    button.addEventListener('click', () => {
      const number = Number(button.dataset.seat);
      if (selected.has(number)) selected.delete(number);
      else if (selected.size < limit) selected.add(number);
      error.textContent = '';
      update();
    });
  });
  continueButton.addEventListener('click', () => {
    if (selected.size !== limit) {
      error.textContent = `Choose exactly ${limit} seat${limit === 1 ? '' : 's'} to continue.`;
      return;
    }
    details.hidden = false;
    continueButton.hidden = true;
    continueButton.setAttribute('aria-expanded', 'true');
    details.scrollIntoView({ behavior: 'smooth', block: 'center' });
  });
  form.addEventListener('submit', event => {
    if (selected.size !== limit) {
      event.preventDefault();
      error.textContent = `Choose exactly ${limit} seat${limit === 1 ? '' : 's'} before confirming.`;
    }
  });
  if (selected.size === limit) {
    details.hidden = false;
    continueButton.hidden = true;
    continueButton.setAttribute('aria-expanded', 'true');
  }
  update();
})();
