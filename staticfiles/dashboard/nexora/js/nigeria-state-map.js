(() => {
  const wrapper = document.querySelector('.nigeria-map-wrap');
  const svg = document.getElementById('nigeria-state-map');
  const list = document.getElementById('state-map-list');
  const loading = document.getElementById('state-map-loading');
  const tooltip = document.getElementById('state-map-tooltip');
  const form = document.getElementById('state-map-form');
  const searchInput = document.getElementById('state-map-search');
  const searchPopup = document.getElementById('state-map-search-popup');
  if (!wrapper || !svg || !list || !form) return;

  const NS = 'http://www.w3.org/2000/svg';
  const capitals = {
    'Abia': 'Umuahia', 'Adamawa': 'Yola', 'Akwa Ibom': 'Uyo', 'Anambra': 'Awka',
    'Bauchi': 'Bauchi', 'Bayelsa': 'Yenagoa', 'Benue': 'Makurdi', 'Borno': 'Maiduguri',
    'Cross River': 'Calabar', 'Delta': 'Asaba', 'Ebonyi': 'Abakaliki', 'Edo': 'Benin City',
    'Ekiti': 'Ado-Ekiti', 'Enugu': 'Enugu', 'Federal Capital Territory': 'Abuja',
    'Gombe': 'Gombe', 'Imo': 'Owerri', 'Jigawa': 'Dutse', 'Kaduna': 'Kaduna', 'Kano': 'Kano',
    'Katsina': 'Katsina', 'Kebbi': 'Birnin Kebbi', 'Kogi': 'Lokoja', 'Kwara': 'Ilorin',
    'Lagos': 'Lagos', 'Nasarawa': 'Lafia', 'Niger': 'Minna', 'Ogun': 'Abeokuta',
    'Ondo': 'Akure', 'Osun': 'Osogbo', 'Oyo': 'Ibadan', 'Plateau': 'Jos',
    'Rivers': 'Port Harcourt', 'Sokoto': 'Sokoto', 'Taraba': 'Jalingo', 'Yobe': 'Damaturu',
    'Zamfara': 'Gusau'
  };
  const stateByRole = { origin: null, destination: null };
  let activeRole = 'origin';
  let statePaths = [];
  let searchTimer;

  const makeSvg = (name, attrs = {}) => {
    const node = document.createElementNS(NS, name);
    Object.entries(attrs).forEach(([key, value]) => node.setAttribute(key, String(value)));
    return node;
  };
  const stateName = feature => {
    const name = feature.properties.name_en || feature.properties.name || '';
    return name.replace(/ State$/i, '');
  };
  const eachPosition = (geometry, callback) => {
    const polygons = geometry.type === 'Polygon' ? [geometry.coordinates] : geometry.coordinates;
    polygons.forEach(polygon => polygon.forEach(ring => ring.forEach(point => callback(point))));
  };
  const projectFactory = features => {
    const bounds = { minLon: Infinity, maxLon: -Infinity, minLat: Infinity, maxLat: -Infinity };
    features.forEach(feature => eachPosition(feature.geometry, ([lon, lat]) => {
      bounds.minLon = Math.min(bounds.minLon, lon);
      bounds.maxLon = Math.max(bounds.maxLon, lon);
      bounds.minLat = Math.min(bounds.minLat, lat);
      bounds.maxLat = Math.max(bounds.maxLat, lat);
    }));
    const width = 700;
    const height = 540;
    const scale = Math.min(width / (bounds.maxLon - bounds.minLon), height / (bounds.maxLat - bounds.minLat));
    const drawnWidth = (bounds.maxLon - bounds.minLon) * scale;
    const drawnHeight = (bounds.maxLat - bounds.minLat) * scale;
    const offsetX = (760 - drawnWidth) / 2;
    const offsetY = (600 - drawnHeight) / 2;
    return ([lon, lat]) => [offsetX + (lon - bounds.minLon) * scale, offsetY + (bounds.maxLat - lat) * scale];
  };
  const geometryPath = (geometry, project) => {
    const polygons = geometry.type === 'Polygon' ? [geometry.coordinates] : geometry.coordinates;
    return polygons.map(polygon => polygon.map(ring => {
      if (!ring.length) return '';
      const points = ring.map(project);
      return `M${points[0][0].toFixed(2)},${points[0][1].toFixed(2)}${points.slice(1).map(([x, y]) => `L${x.toFixed(2)},${y.toFixed(2)}`).join('')}Z`;
    }).join('')).join('');
  };

  const showTooltip = (name, event, node) => {
    tooltip.textContent = name;
    tooltip.hidden = false;
    const wrapRect = wrapper.getBoundingClientRect();
    const nodeRect = node.getBoundingClientRect();
    const x = event && Number.isFinite(event.clientX) ? event.clientX - wrapRect.left : nodeRect.left - wrapRect.left + nodeRect.width / 2;
    const y = event && Number.isFinite(event.clientY) ? event.clientY - wrapRect.top : nodeRect.top - wrapRect.top;
    tooltip.style.left = `${Math.max(8, Math.min(wrapRect.width - tooltip.offsetWidth - 8, x + 12))}px`;
    tooltip.style.top = `${Math.max(6, y - 34)}px`;
  };
  const hideTooltip = () => { tooltip.hidden = true; };

  const originInput = document.getElementById('state-map-origin');
  const destinationInput = document.getElementById('state-map-destination');
  const originLabel = document.getElementById('state-origin-label');
  const destinationLabel = document.getElementById('state-destination-label');
  const routeLabel = document.getElementById('state-route-label');
  const stepLabel = document.getElementById('state-map-step');
  const submitButton = document.getElementById('state-map-submit');
  const message = document.getElementById('state-map-message');
  const roleButtons = [...form.querySelectorAll('[data-role]')];

  const renderSelection = () => {
    const origin = stateByRole.origin;
    const destination = stateByRole.destination;
    originLabel.textContent = origin ? origin.name : 'Choose departure';
    destinationLabel.textContent = destination ? destination.name : 'Choose destination';
    originInput.value = origin ? (capitals[origin.name] || '') : '';
    destinationInput.value = destination ? (capitals[destination.name] || '') : '';
    routeLabel.textContent = origin && destination
      ? `${origin.name}  →  ${destination.name}`
      : 'Choose two states to build your route';
    stepLabel.textContent = origin && destination ? '02 / 02' : origin || destination ? '02 / 02' : '01 / 02';
    submitButton.disabled = !(origin && destination && origin.name !== destination.name && originInput.value && destinationInput.value);
    roleButtons.forEach(button => {
      const selected = button.dataset.role === activeRole;
      button.classList.toggle('is-active', selected);
      button.setAttribute('aria-pressed', String(selected));
    });
    statePaths.forEach(({ name, path }) => {
      path.classList.toggle('is-origin', origin?.name === name);
      path.classList.toggle('is-destination', destination?.name === name);
      path.classList.toggle('is-selected', origin?.name === name || destination?.name === name);
      path.setAttribute('aria-pressed', String(origin?.name === name || destination?.name === name));
    });
    list.querySelectorAll('[data-state-name]').forEach(button => {
      const name = button.dataset.stateName;
      button.classList.toggle('is-origin', origin?.name === name);
      button.classList.toggle('is-destination', destination?.name === name);
      button.setAttribute('aria-pressed', String(origin?.name === name || destination?.name === name));
    });
  };

  const selectState = (name, sourceNode) => {
    message.textContent = '';
    const current = stateByRole[activeRole];
    const otherRole = activeRole === 'origin' ? 'destination' : 'origin';
    if (stateByRole[otherRole]?.name === name) {
      message.textContent = `Choose a different state for ${activeRole === 'origin' ? 'departure' : 'destination'}.`;
      return;
    }
    if (current?.name === name) {
      message.textContent = `${name} is already selected as ${activeRole === 'origin' ? 'departure' : 'destination'}.`;
      return;
    }
    stateByRole[activeRole] = { name, node: sourceNode };
    if (activeRole === 'origin' && !stateByRole.destination) activeRole = 'destination';
    renderSelection();
  };

  roleButtons.forEach(button => button.addEventListener('click', () => {
    activeRole = button.dataset.role;
    message.textContent = '';
    renderSelection();
  }));
  document.getElementById('state-map-clear').addEventListener('click', () => {
    stateByRole.origin = null;
    stateByRole.destination = null;
    activeRole = 'origin';
    message.textContent = '';
    renderSelection();
  });

  if (searchInput && searchPopup) {
    searchInput.addEventListener('input', () => {
      window.clearTimeout(searchTimer);
      searchTimer = window.setTimeout(() => {
        const query = searchInput.value.trim().toLocaleLowerCase();
        searchPopup.replaceChildren();
        if (!query) {
          searchPopup.hidden = true;
          searchInput.setAttribute('aria-expanded', 'false');
          return;
        }
        const matches = statePaths
          .filter(({ name }) => name.toLocaleLowerCase().includes(query))
          .slice(0, 8);
        matches.forEach(({ name, path }) => {
          const option = document.createElement('button');
          option.type = 'button';
          option.className = 'state-map-search-option';
          option.setAttribute('role', 'option');
          option.textContent = name;
          option.addEventListener('click', () => {
            selectState(name, path);
            searchInput.value = '';
            searchPopup.hidden = true;
            searchInput.setAttribute('aria-expanded', 'false');
          });
          searchPopup.append(option);
        });
        if (!matches.length) {
          const empty = document.createElement('p');
          empty.className = 'state-map-search-empty';
          empty.textContent = 'No matching state found.';
          searchPopup.append(empty);
        }
        searchPopup.hidden = false;
        searchInput.setAttribute('aria-expanded', 'true');
      }, 180);
    });
    document.addEventListener('click', event => {
      if (!searchInput.contains(event.target) && !searchPopup.contains(event.target)) {
        searchPopup.hidden = true;
        searchInput.setAttribute('aria-expanded', 'false');
      }
    });
  }

  const renderMap = features => {
    const project = projectFactory(features);
    const ordered = features.map(feature => ({ feature, name: stateName(feature) }));
    svg.replaceChildren();
    const pathsLayer = makeSvg('g', { class: 'state-paths' });
    const labelsLayer = makeSvg('g', { class: 'state-labels', 'aria-hidden': 'true' });
    ordered.forEach(({ feature, name }, index) => {
      const path = makeSvg('path', {
        d: geometryPath(feature.geometry, project),
        class: `nigeria-state ${index % 2 ? 'fill-white' : 'fill-green'}`,
        'data-state-name': name,
        tabindex: 0,
        role: 'button',
        'aria-label': `${name}${name === 'Federal Capital Territory' ? '' : ' State'}`,
        'aria-pressed': 'false',
        'vector-effect': 'non-scaling-stroke',
        'fill-rule': 'evenodd'
      });
      const title = makeSvg('title');
      title.textContent = name;
      path.append(title);
      path.addEventListener('pointerenter', event => { path.classList.add('is-hovered'); showTooltip(name, event, path); });
      path.addEventListener('pointermove', event => showTooltip(name, event, path));
      path.addEventListener('pointerleave', () => { path.classList.remove('is-hovered'); hideTooltip(); });
      path.addEventListener('focus', () => { path.classList.add('is-hovered'); showTooltip(name, null, path); });
      path.addEventListener('blur', () => { path.classList.remove('is-hovered'); hideTooltip(); });
      path.addEventListener('click', () => selectState(name, path));
      path.addEventListener('keydown', event => {
        if (event.key === 'Enter' || event.key === ' ') { event.preventDefault(); selectState(name, path); }
        if (event.key.startsWith('Arrow')) {
          event.preventDefault();
          const index = statePaths.findIndex(item => item.path === path);
          const next = event.key === 'ArrowLeft' || event.key === 'ArrowUp' ? (index - 1 + statePaths.length) % statePaths.length : (index + 1) % statePaths.length;
          statePaths[next]?.path.focus();
        }
      });
      pathsLayer.append(path);
      statePaths.push({ name, path });

      const rawLon = Number(feature.properties.longitude);
      const rawLat = Number(feature.properties.latitude);
      if (Number.isFinite(rawLon) && Number.isFinite(rawLat)) {
        const [x, y] = project([rawLon, rawLat]);
        const label = makeSvg('text', { x: x.toFixed(1), y: y.toFixed(1), class: `state-label${name === 'Federal Capital Territory' ? ' fct-label' : ''}` });
        label.textContent = name === 'Federal Capital Territory' ? 'FCT' : name;
        labelsLayer.append(label);
      }

      const listButton = document.createElement('button');
      listButton.type = 'button';
      listButton.className = 'state-list-button';
      listButton.dataset.stateName = name;
      listButton.setAttribute('aria-pressed', 'false');
      listButton.textContent = name;
      listButton.addEventListener('click', () => selectState(name, listButton));
      list.append(listButton);
    });
    svg.append(pathsLayer, labelsLayer);
    renderSelection();
  };

  fetch(wrapper.dataset.geojsonUrl)
    .then(response => {
      if (!response.ok) throw new Error('State boundary data could not be loaded.');
      return response.json();
    })
    .then(data => {
      if (data.type !== 'FeatureCollection' || !Array.isArray(data.features) || data.features.length !== 37) {
        throw new Error('The state boundary file must contain 36 states and the FCT.');
      }
      const names = data.features.map(stateName);
      if (new Set(names).size !== 37 || !names.includes('Federal Capital Territory')) {
        throw new Error('The state boundary file contains duplicate or missing state names.');
      }
      statePaths = [];
      renderMap(data.features);
      loading.hidden = true;
    })
    .catch(error => {
      loading.textContent = 'State boundaries could not load. Please refresh and try again.';
      loading.classList.add('has-error');
      message.textContent = error.message;
    });
})();
