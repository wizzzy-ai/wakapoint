(() => {
  const cards = document.querySelectorAll('[data-tilt-card]');
  if (!cards.length) return;

  const reduceMotion = window.matchMedia('(prefers-reduced-motion: reduce)').matches;

  const clamp = (value, min, max) => Math.min(max, Math.max(min, value));
  const advanceSpring = (position, velocity, target, frequency, damping, elapsed) => {
    const steps = Math.max(1, Math.ceil(elapsed * 240));
    const stepDuration = elapsed / steps;
    for (let index = 0; index < steps; index++) {
      velocity += (
        frequency * frequency * (target - position)
        - 2 * damping * frequency * velocity
      ) * stepDuration;
      position += velocity * stepDuration;
    }

    const settled = Math.abs(target - position) < 0.001 && Math.abs(velocity) < 0.01;
    return settled
      ? { position: target, velocity: 0, moving: false }
      : { position, velocity, moving: true };
  };

  cards.forEach(card => {
    const inner = card.querySelector('.destination-card-inner');
    const state = {
      x: 0,
      y: 0,
      targetX: 0,
      targetY: 0,
      active: false,
      flip: card.dataset.flipped === 'true' ? 180 : 0,
      flipVelocity: 0,
      targetFlip: card.dataset.flipped === 'true' ? 180 : 0,
      press: 0,
      pressVelocity: 0,
      pressActive: false,
      pressMoved: false,
      pressX: 0,
      pressY: 0,
      lastFrame: 0
    };
    let frame = 0;

    if (card.hasAttribute('data-flip-card')) {
      const toggles = card.querySelectorAll('[data-flip-toggle]');
      const faces = card.querySelectorAll('[data-flip-face]');
      const setFlipped = flipped => {
        card.dataset.flipped = String(flipped);
        state.targetFlip = flipped ? 180 : 0;
        toggles.forEach(toggle => toggle.setAttribute('aria-expanded', String(flipped)));
        faces.forEach(face => {
          face.setAttribute('aria-hidden', String(
            face.dataset.flipFace !== (flipped ? 'back' : 'front')
          ));
        });
        queueRender();
      };
      const toggleFlip = event => {
        if (event.detail !== 0 && state.pressMoved) {
          state.pressMoved = false;
          return;
        }
        state.pressMoved = false;
        setFlipped(card.dataset.flipped !== 'true');
      };

      toggles.forEach(toggle => {
        toggle.addEventListener('click', event => {
          event.stopPropagation();
          toggleFlip(event);
        });
      });
      card.addEventListener('click', event => {
        if (event.target.closest('a,button,input,select,textarea')) return;
        toggleFlip(event);
      });
    }

    const amplitude = reduceMotion ? 0 : clamp(Number(card.dataset.tiltRotateAmplitude) || 3, 0, 8);
    const scale = reduceMotion ? 1 : clamp(Number(card.dataset.tiltScaleOnHover) || 1, 1, 1.025);
    const glare = reduceMotion ? 0 : clamp(Number(card.dataset.tiltGlare) || 0, 0, 0.25);

    const render = now => {
      frame = 0;
      const elapsed = state.lastFrame
        ? Math.min((now - state.lastFrame) / 1000, 1 / 30)
        : 1 / 60;
      state.lastFrame = now;
      state.x += (state.targetX - state.x) * 0.2;
      state.y += (state.targetY - state.y) * 0.2;
      const flip = advanceSpring(
        state.flip, state.flipVelocity, state.targetFlip, reduceMotion ? 18 : 9.5, 0.72, elapsed
      );
      state.flip = flip.position;
      state.flipVelocity = flip.velocity;
      const press = advanceSpring(
        state.press, state.pressVelocity, state.pressActive ? 1 : 0, 26, 0.8, elapsed
      );
      state.press = press.position;
      state.pressVelocity = press.velocity;
      if (inner) {
        inner.style.transform = state.flip > 0.001
          ? `rotateY(${state.flip.toFixed(3)}deg)`
          : '';
      }
      const activeScale = state.active ? scale : 1;
      card.style.transform = `perspective(1100px) rotateX(${(-state.y * amplitude).toFixed(2)}deg) rotateY(${(state.x * amplitude).toFixed(2)}deg) scale(${(activeScale - 0.02 * state.press).toFixed(4)})`;
      card.style.setProperty('--tilt-glare-x', `${((state.x + 1) * 50).toFixed(1)}%`);
      card.style.setProperty('--tilt-glare-y', `${((state.y + 1) * 50).toFixed(1)}%`);
      card.style.setProperty('--tilt-glare-opacity', state.active ? glare : 0);
      const tiltMoving = Math.abs(state.x - state.targetX) + Math.abs(state.y - state.targetY) > 0.002;
      if (tiltMoving || flip.moving || press.moving) {
        frame = window.requestAnimationFrame(render);
      } else if (!state.active) {
        card.style.removeProperty('transform');
        card.style.removeProperty('--tilt-glare-x');
        card.style.removeProperty('--tilt-glare-y');
        card.style.removeProperty('--tilt-glare-opacity');
        card.removeAttribute('data-tilt-active');
      }
    };

    const queueRender = () => {
      if (!frame) frame = window.requestAnimationFrame(render);
    };

    if (card.hasAttribute('data-flip-card')) {
      card.addEventListener('pointerdown', event => {
        state.pressActive = true;
        state.pressMoved = false;
        state.pressX = event.clientX;
        state.pressY = event.clientY;
        queueRender();
      }, { passive: true });
      card.addEventListener('pointermove', event => {
        if (
          state.pressActive
          && Math.hypot(event.clientX - state.pressX, event.clientY - state.pressY) > 6
        ) {
          state.pressMoved = true;
        }
      }, { passive: true });
      window.addEventListener('pointerup', () => {
        if (!state.pressActive) return;
        state.pressActive = false;
        queueRender();
      }, { passive: true });
      window.addEventListener('pointercancel', () => {
        if (!state.pressActive) return;
        state.pressActive = false;
        state.pressMoved = true;
        queueRender();
      }, { passive: true });
    }

    const point = event => {
      const bounds = card.getBoundingClientRect();
      state.targetX = clamp(((event.clientX - bounds.left) / bounds.width - 0.5) * 2, -1, 1);
      state.targetY = clamp(((event.clientY - bounds.top) / bounds.height - 0.5) * 2, -1, 1);
      state.active = true;
      card.dataset.tiltActive = 'true';
      queueRender();
    };

    card.addEventListener('pointerenter', event => {
      if (event.pointerType === 'mouse' || event.pointerType === 'pen') point(event);
    }, { passive: true });
    card.addEventListener('pointermove', event => {
      if (event.pointerType === 'mouse' || (event.pointerType === 'pen' && event.buttons === 0) || (event.pointerType === 'touch' && state.active)) point(event);
    }, { passive: true });
    card.addEventListener('pointerdown', event => {
      if (event.pointerType === 'touch') point(event);
    }, { passive: true });
    const reset = () => {
      state.active = false;
      state.targetX = 0;
      state.targetY = 0;
      queueRender();
    };
    card.addEventListener('pointerleave', reset, { passive: true });
    window.addEventListener('pointerup', event => {
      if (event.pointerType === 'touch' && state.active) reset();
    }, { passive: true });
    card.addEventListener('pointercancel', reset, { passive: true });
    card.addEventListener('focusin', () => card.setAttribute('data-tilt-focus', 'true'));
    card.addEventListener('focusout', event => {
      if (!card.contains(event.relatedTarget)) card.removeAttribute('data-tilt-focus');
    });
  });
})();
