(async () => {
  const panel = document.querySelector('#weekly-reading');
  const portions = Array.from(document.querySelectorAll('template.weekly-portion'));
  const normalize = name => name.normalize('NFKD').toLowerCase().replace(/[^a-z0-9]/g, '');
  const map = new Map(portions.map(portion => [normalize(portion.dataset.hebcal), [portion]]));
  for (const [first, second] of [[22,23],[27,28],[29,30],[32,33],[39,40],[42,43],[51,52]]) {
    const pair = [portions[first - 1], portions[second - 1]];
    map.set(normalize(pair.map(portion => portion.dataset.hebcal).join('-')), pair);
  }
  const today = new Date();
  const saturday = new Date(today.getFullYear(), today.getMonth(), today.getDate() + (6 - today.getDay()));
  const day = [saturday.getFullYear(), String(saturday.getMonth() + 1).padStart(2, '0'), String(saturday.getDate()).padStart(2, '0')].join('-');
  const params = new URLSearchParams({v:'1', cfg:'json', s:'on', maj:'on', i:'off', lg:'s', start:day, end:day});
  const paragraph = text => Object.assign(document.createElement('p'), {textContent:text});
  try {
    const response = await fetch('https://www.hebcal.com/hebcal?' + params, {signal: AbortSignal.timeout(10000)});
    if (!response.ok) throw new Error('Hebcal unavailable');
    const calendar = await response.json();
    const events = calendar.items.filter(item => item.date === day);
    const reading = events.find(item => item.category === 'parashat');
    const dateLabel = saturday.toLocaleDateString(undefined, {day:'numeric', month:'long', year:'numeric'});
    const content = [paragraph(dateLabel + ' · Diaspora')];
    if (reading) {
      const match = map.get(normalize(reading.title.replace(/^Parashat /, '')));
      if (!match) throw new Error('Unknown parasha');
      const links = document.createElement('div');
      links.className = 'weekly-links';
      const icons = document.createElement('div');
      icons.className = 'weekly-icons';
      for (const portion of match) {
        const entry = portion.content.cloneNode(true);
        links.append(entry.querySelector('.reading-button'));
        icons.append(entry.querySelector('.portion-icon'));
      }
      content.push(links, icons);
      if (reading.leyning?.torah) content.push(paragraph(reading.leyning.torah));
    } else {
      const holidays = events.filter(item => item.category === 'holiday' && item.leyning?.torah);
      if (!holidays.length) throw new Error('No reading');
      content.push(paragraph(holidays.map(item => item.title + ' · ' + item.leyning.torah).join(' / ')));
    }
    panel.replaceChildren(...content);
  } catch {
    const message = panel.dataset.fallback === 'yes'
      ? 'Live calendar unavailable. Showing the reading saved at the last site build.'
      : 'Live calendar unavailable. Use the index to browse all parashot.';
    panel.append(paragraph(message + ' See Hebcal for current information.'));
  }
})();
