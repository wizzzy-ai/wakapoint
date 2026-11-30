(() => {
  const button = document.getElementById('start-scanner');
  const video = document.getElementById('ticket-camera');
  const status = document.getElementById('scanner-status');
  const referenceInput = document.getElementById('booking-reference');
  const form = referenceInput?.form;
  if (!button || !video || !status || !referenceInput || !form) return;

  let stream;
  let active = false;
  const stopCamera = () => {
    active = false;
    stream?.getTracks().forEach(track => track.stop());
    video.srcObject = null;
  };
  const submitReference = value => {
    const reference = value.trim().toUpperCase();
    if (!/^BSC-[A-F0-9]{8}$/.test(reference)) {
      status.textContent = 'The scanned value is not a valid Wakapoint booking reference.';
      return false;
    }
    referenceInput.value = reference;
    stopCamera();
    form.requestSubmit();
    return true;
  };

  button.addEventListener('click', async () => {
    if (!('BarcodeDetector' in window)) {
      status.textContent = 'QR scanning is not supported by this browser. Enter the booking reference below.';
      return;
    }
    try {
      const detector = new BarcodeDetector({ formats: ['qr_code'] });
      stream = await navigator.mediaDevices.getUserMedia({
        audio: false,
        video: { facingMode: { ideal: 'environment' } },
      });
      video.srcObject = stream;
      await video.play();
      active = true;
      button.disabled = true;
      status.textContent = 'Camera is active. Hold the ticket QR code in view.';
      const scan = async () => {
        if (!active) return;
        try {
          const results = await detector.detect(video);
          if (results.length && submitReference(results[0].rawValue)) return;
        } catch (error) {
          status.textContent = 'Could not read the QR code. Keep the ticket steady or enter the reference manually.';
        }
        if (active) requestAnimationFrame(scan);
      };
      requestAnimationFrame(scan);
    } catch (error) {
      stopCamera();
      button.disabled = false;
      status.textContent = 'Camera access failed. Allow camera permission or enter the booking reference manually.';
    }
  });
})();
