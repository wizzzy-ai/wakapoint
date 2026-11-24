import { createScene } from './scene.js';

const container = document.getElementById('scene-canvas');
if (!container) {
  throw new Error('The Django homepage is missing its 3D scene container.');
}

const fallback = document.getElementById('scene-fallback');
let scene;

try {
  scene = createScene(container, {
    reduceMotion: window.matchMedia('(prefers-reduced-motion: reduce)').matches
  });
} catch (error) {
  console.error('Could not initialize the 3D coach scene.', error);
}

if (!scene) {
  if (fallback) fallback.hidden = false;
} else {
  const story = document.getElementById('why');
  if (story) {
    const updateScene = () => {
      const viewportHeight = window.innerHeight || 1;
      const storyStart = story.getBoundingClientRect().top + window.scrollY;
      const storyEnd = Math.max(storyStart + 1, storyStart + story.offsetHeight - viewportHeight);
      const scrollPosition = window.scrollY;
      const progress = scrollPosition < storyStart
        ? 0.25 * Math.max(0, scrollPosition) / Math.max(1, storyStart)
        : 0.25 + 0.75 * Math.min(1, Math.max(0, (scrollPosition - storyStart) / (storyEnd - storyStart)));
      const pastStory = scrollPosition > storyEnd + viewportHeight * 0.5;

      scene.setProgress(progress);
      scene.setActive(!pastStory);
      document.body.classList.toggle('past-story', pastStory);
    };

    window.addEventListener('scroll', updateScene, { passive: true });
    window.addEventListener('resize', updateScene);
    scene.ready.then(() => {
      if (fallback) fallback.hidden = true;
      updateScene();
    });
  } else {
    scene.ready.then(() => {
      if (fallback) fallback.hidden = true;
    });
  }
}
