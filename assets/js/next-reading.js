(() => {
  const panel = document.querySelector('#next-reading');
  const readings = [...panel.querySelectorAll('time')];
  const fallback = panel.querySelector('a');
  let timer;

  function update() {
    const now = new Date();
    const today = [
      now.getFullYear(),
      String(now.getMonth() + 1).padStart(2, '0'),
      String(now.getDate()).padStart(2, '0')
    ].join('-');
    const next = readings.find(time => time.dateTime >= today);
    for (const time of readings) time.parentElement.hidden = time !== next;
    fallback.hidden = Boolean(next);

    // Keep today's reading through local midnight, including on clock-change days.
    const tomorrow = new Date(now.getFullYear(), now.getMonth(), now.getDate() + 1);
    clearTimeout(timer);
    timer = setTimeout(update, tomorrow - now);
  }

  update();
  document.addEventListener('visibilitychange', () => {
    if (!document.hidden) update();
  });
})();
