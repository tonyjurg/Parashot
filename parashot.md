---
layout: default
title: All parashot
description: Browse all 54 weekly Torah portions by book, Hebrew name, reading range and word count. Filter the index and
  open the available analyses.
image: /assets/images/Parashot.png
---
<h1>All parashot</h1>
<p>Explore the 54 weekly Torah portions. Select a book or search by name, Hebrew, range or summary. Select a column heading to sort.</p>
<div class="index-controls">
  <label for="book-filter">Book</label>
  <select id="book-filter"><option value="">All books</option>{% assign books = site.data.parashot | map: "book" | uniq %}{% for book in books %}<option>{{ book }}</option>{% endfor %}</select>
  <label for="text-filter">Search portions</label>
  <input type="search" id="text-filter" placeholder="Name, Hebrew, range…">
</div>
<p id="portion-count" aria-live="polite">54 portions</p>
<div class="table-scroll">
<table id="parasha-index">
<thead><tr>
{% assign columns = "#|Name|Hebrew|Book|Range|Words" | split: "|" %}
{% for column in columns %}<th scope="col"><button class="sort-column" type="button" data-column="{{ forloop.index0 }}">{{ column }} <span aria-hidden="true">↕</span></button></th>{% endfor %}
<th scope="col">Analyses</th>
</tr></thead>
<tbody>
{% assign last_book = "" %}
{% for portion in site.data.parashot %}
<tr {% if portion.book != last_book %}id="book-{{ portion.book | slugify }}"{% endif %} data-book="{{ portion.book }}" data-summary="{{ portion.summary | strip_html | escape }}">
<td>{{ portion.number }}</td>
<td>
<a href="{{ portion.url | relative_url }}">{{ portion.name | escape }}</a>
<details class="index-summary"><summary>Summary{% if portion.image %} & image{% endif %}</summary>
{% if portion.image %}<img src="{{ portion.asset_path | relative_url }}/{{ portion.image.file }}" alt="{{ portion.image.alt | escape }}" loading="lazy">{% endif %}
<p>{{ portion.summary | escape }}</p></details>
</td>
<td lang="he" dir="rtl">{{ portion.hebrew }}</td>
<td>{{ portion.book }}</td>
<td>{{ portion.range }}</td>
<td>{{ portion.words }}</td>
<td class="analysis-icons"><a href="{{ portion.url | relative_url }}#statistics" title="Statistics" aria-label="Statistics for {{ portion.name | escape }}">▥</a> <a href="{{ portion.url | relative_url }}#terms" title="Top terms" aria-label="Top terms for {{ portion.name | escape }}">≡</a> {% if portion.analyses.hapax_legomena or portion.hapax_markdown %}<a href="{{ portion.url | relative_url }}#hapax" title="Hapax legomena" aria-label="Hapax legomena for {{ portion.name | escape }}">◇</a>{% endif %} {% if portion.analyses.differences_MT_SP %}<a href="{{ portion.url | relative_url }}#differences" title="SP/MT differences" aria-label="SP/MT differences for {{ portion.name | escape }}">Δ</a>{% endif %} {% if portion.analyses.lexical_parallels %}<a href="{{ portion.url | relative_url }}#analysis-lexical_parallels" title="Lexical parallels" aria-label="Lexical parallels for {{ portion.name | escape }}">↔</a>{% endif %} {% if portion.analyses.levenshtein_differences_MT_SP %}<a href="{{ portion.url | relative_url }}#analysis-levenshtein_differences_MT_SP" title="Levenshtein distance" aria-label="Levenshtein distance for {{ portion.name | escape }}">L</a>{% endif %} {% if portion.analyses.spelling_differences_SP_MT %}<a href="{{ portion.url | relative_url }}#analysis-spelling_differences_SP_MT" title="Spelling differences" aria-label="Spelling differences for {{ portion.name | escape }}">Aa</a>{% endif %}</td>
</tr>
{% assign last_book = portion.book %}
{% endfor %}
</tbody></table>
</div>
<p class="analysis-legend">▥ Statistics · ≡ Top terms · ◇ Hapax legomena · Δ SP/MT differences · ↔ Lexical parallels · L Levenshtein distance · Aa Spelling differences</p>
<script src="{{ '/assets/js/parasha-index.js' | relative_url }}" defer></script>
