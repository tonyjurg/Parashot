(() => {
  const table = document.querySelector('#parasha-index');
  const body = table.tBodies[0];
  const rows = Array.from(body.querySelectorAll("tr[data-book]"));
  const summaries = new Map(rows.map(row => [row, row.nextElementSibling]));
  const book = document.querySelector('#book-filter');
  const search = document.querySelector('#text-filter');
  const count = document.querySelector('#portion-count');
  const normalize = value => value.normalize('NFKD').replace(/\p{M}/gu, '').toLowerCase();
  function filter() {
    const query = normalize(search.value.trim());
    let visible = 0;
    rows.forEach(row => {
      row.hidden = (book.value && row.dataset.book !== book.value) ||
        !normalize(row.textContent + ' ' + row.dataset.summary).includes(query);
      summaries.get(row).hidden = row.hidden;
      if (!row.hidden) visible++;
    });
    count.textContent = visible + (visible === 1 ? ' portion' : ' portions');
  }
  book.addEventListener('change', filter);
  search.addEventListener('input', filter);
  for (const button of table.querySelectorAll('.sort-column')) {
    button.addEventListener('click', () => {
      const column = Number(button.dataset.column);
      const header = button.closest('th');
      const ascending = header.getAttribute('aria-sort') !== 'ascending';
      for (const th of table.querySelectorAll('th')) th.removeAttribute('aria-sort');
      header.setAttribute('aria-sort', ascending ? 'ascending' : 'descending');
      const direction = ascending ? 1 : -1;
      rows.sort((a, b) => direction * a.cells[column].textContent.trim()
        .localeCompare(b.cells[column].textContent.trim(), undefined, { numeric: true, sensitivity: 'base' }));
      body.append(...rows.flatMap(row => [row, summaries.get(row)]));
    });
  }
  const hash = location.hash.replace('#book-', '');
  const selected = Array.from(book.options).find(option => option.value.toLowerCase() === hash);
  if (selected) book.value = selected.value;
  filter();
})();
