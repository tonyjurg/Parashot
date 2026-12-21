(() => {
  const reader = document.querySelector('#hebrew-reader');
  if (!reader) return;

  const container = reader.querySelector('.reader-text');
  const status = reader.querySelector('.reader-status');
  const retry = reader.querySelector('.reader-retry');
  const options = reader.querySelectorAll('input[data-annotation]');
  const boundarySymbols = { phrase: '│', clause: '‖', sentence: '¶' };
  let loaded = false;
  let loading = false;

  function make(tag, className, text) {
    const element = document.createElement(tag);
    if (className) element.className = className;
    if (text !== undefined) element.textContent = text;
    return element;
  }

  function shebanqLink(book, chapter, verse) {
    const url = new URL('https://shebanq.ancient-data.org/hebrew/text');
    url.search = new URLSearchParams({
      version: '2021', book, chapter, verse, mr: 'm', tr: 'hb', tp: 'txt_p', nget: 'x'
    });
    return url.href;
  }

  function renderVerse(data, verse) {
    const line = make('div', 'reader-verse');
    const reference = make('a', 'reader-reference', verse.chapter + ':' + verse.verse);
    reference.href = shebanqLink(data.shebanqBook, verse.chapter, verse.verse);
    reference.target = '_blank';
    reference.rel = 'noopener noreferrer';
    reference.setAttribute('aria-label', data.book + ' ' + reference.textContent + ' in SHEBANQ (opens in a new tab)');
    line.append(reference);

    const words = make('p', 'reader-words');
    words.lang = 'he';
    words.dir = 'rtl';
    for (const word of verse.words) {
      const token = make('span', 'reader-token');
      const trailer = word.after.trimEnd();
      const hebrew = make('span', 'reader-word', word.text + trailer);
      if (!word.text) {
        const implicit = make('span', 'reader-implicit', '∅');
        implicit.title = 'Implicit definite article';
        hebrew.append(implicit);
      }
      token.append(hebrew);
      const gloss = make('span', 'reader-gloss', word.gloss || '—');
      gloss.lang = 'en';
      gloss.dir = 'ltr';
      token.append(gloss);
      words.append(token);
      for (const kind of word.ends) {
        const marker = make('span', 'reader-boundary ' + kind, boundarySymbols[kind]);
        marker.title = kind + ' ends';
        marker.setAttribute('role', 'img');
        marker.setAttribute('aria-label', kind + ' ends');
        words.append(marker);
      }
      words.append(document.createTextNode(word.after.slice(trailer.length)));
    }
    line.append(words);
    return line;
  }

  async function load() {
    if (loaded || loading) return;
    loading = true;
    retry.hidden = true;
    status.textContent = 'Loading Hebrew text…';
    try {
      const response = await fetch(reader.dataset.source);
      if (!response.ok) throw new Error('Reading unavailable');
      const data = await response.json();
      const fragment = document.createDocumentFragment();
      for (const verse of data.verses) fragment.append(renderVerse(data, verse));
      container.replaceChildren(fragment);
      loaded = true;
      status.textContent = data.book + ' · ' + data.verses.length + ' verses';
    } catch (error) {
      status.textContent = 'Could not load the Hebrew reading. Retry or open the text in SHEBANQ.';
      retry.hidden = false;
    } finally {
      loading = false;
    }
  }

  for (const option of options) {
    const update = () => reader.classList.toggle('show-' + option.dataset.annotation, option.checked);
    option.addEventListener('change', update);
    update();
  }
  retry.addEventListener('click', load);
  reader.addEventListener('toggle', () => { if (reader.open) load(); });
  if (reader.open) load();
})();
