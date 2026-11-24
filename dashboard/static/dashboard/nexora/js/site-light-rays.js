import { mountLightRays } from './light-rays.js';

document.querySelectorAll('.site-light-rays, .auth-light-rays').forEach(container => {
  mountLightRays(container, {
    raysColor: '#16A085',
    opacity: 0.42
  });
});
