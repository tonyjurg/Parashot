(() => {
  const viewer = document.querySelector('#chart-viewer');
  if (!viewer || typeof viewer.showModal !== 'function') return;
  const image = viewer.querySelector('#chart-enlarged');
  const scale = viewer.querySelector('#chart-scale');
  const value = viewer.querySelector('#chart-scale-value');
  const scroll = viewer.querySelector('.chart-viewer-scroll');
  const original = viewer.querySelector('#chart-original');
  const caption = viewer.querySelector('#chart-viewer-caption');
  let trigger = null;

  function resize() {
    value.value = scale.value + '%';
    if (image.naturalWidth) {
      image.style.width = Math.round(image.naturalWidth * Number(scale.value) / 100) + 'px';
    }
  }

  for (const link of document.querySelectorAll('.stat-chart > a')) {
    link.addEventListener('click', event => {
      if (event.ctrlKey || event.metaKey || event.shiftKey || event.altKey || event.button !== 0) return;
      event.preventDefault();
      trigger = link;
      image.alt = link.querySelector('img').alt;
      image.removeAttribute('style');
      original.href = link.href;
      caption.textContent = link.closest('figure').querySelector('figcaption').textContent;
      scale.value = '150';
      image.src = link.href;
      viewer.showModal();
      scroll.scrollTo(0, 0);
      resize();
    });
  }
  image.addEventListener('load', resize);
  scale.addEventListener('input', resize);
  viewer.querySelector('#chart-close').addEventListener('click', () => viewer.close());
  viewer.addEventListener('close', () => {
    image.removeAttribute('src');
    if (trigger) trigger.focus();
  });
})();
