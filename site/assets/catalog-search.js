const messages = {
  en: { label: 'Search apps and games', placeholder: 'Search apps and games…', search: 'Search', loading: 'Searching…', empty: 'No matching apps or games.', error: 'Search is temporarily unavailable.', suggestion: 'Did you mean:', types: ['PC', 'Mobile', 'Game'] },
  fr: { label: 'Rechercher des applications et jeux', placeholder: 'Rechercher une appli, un jeu…', search: 'Rechercher', loading: 'Recherche…', empty: 'Aucune application ni aucun jeu trouvé.', error: 'La recherche est temporairement indisponible.', suggestion: 'Vouliez-vous dire :', types: ['PC', 'Mobile', 'Jeu'] },
  ar: { label: 'ابحث عن التطبيقات والألعاب', placeholder: 'ابحث عن تطبيق أو لعبة…', search: 'بحث', loading: 'جارٍ البحث…', empty: 'لم يتم العثور على تطبيق أو لعبة.', error: 'البحث غير متاح مؤقتاً.', suggestion: 'هل تقصد:', types: ['كمبيوتر', 'جوال', 'لعبة'] },
};

const normalize = value => value.normalize('NFKD').toLowerCase()
  .replace(/[\p{M}ـ]/gu, '').replace(/ى/g, 'ي')
  .replace(/[^\p{L}\p{N}]+/gu, ' ').trim();

function editDistance(a, b) {
  let previous = Array.from({ length: b.length + 1 }, (_, index) => index);
  let earlier;
  for (let i = 1; i <= a.length; i++) {
    const row = [i];
    for (let j = 1; j <= b.length; j++) {
      row[j] = Math.min(previous[j] + 1, row[j - 1] + 1, previous[j - 1] + Number(a[i - 1] !== b[j - 1]));
      if (i > 1 && j > 1 && a[i - 1] === b[j - 2] && a[i - 2] === b[j - 1]) {
        row[j] = Math.min(row[j], earlier[j - 2] + 1);
      }
    }
    earlier = previous;
    previous = row;
  }
  return previous[b.length];
}

function score(entry, query, compact, words) {
  const [name, slug] = entry.aliases;
  if (entry.compact === compact) return 0;
  if (slug.replaceAll(' ', '') === compact) return 1;
  if (entry.aliases.some(alias => alias.startsWith(query))) return 3;
  if (entry.aliases.some(alias => alias.includes(query))) return 4;
  if (words.every(word => entry.words.some(candidate => candidate.startsWith(word)))) return 5;

  if (compact.length >= 3) {
    const limit = compact.length <= 5 ? 1 : compact.length <= 10 ? 2 : 3;
    if (Math.abs(entry.compact.length - compact.length) <= limit) {
      const distance = editDistance(compact, entry.compact);
      if (distance <= limit) return 8 + distance;
    }
    if (words.every(word => entry.words.some(candidate => {
      if (candidate.startsWith(word)) return true;
      const limit = word.length <= 3 ? 0 : word.length <= 6 ? 1 : 2;
      return limit > 0 && Math.abs(candidate.length - word.length) <= limit && editDistance(word, candidate) <= limit;
    }))) return 12 + Math.min(2, Math.abs(name.length - query.length) / 20);
  }
  return Infinity;
}

function make(tag, className, value) {
  const node = document.createElement(tag);
  if (className) node.className = className;
  if (value) node.textContent = value;
  return node;
}

export function mountCatalogSearch(desktop, panel, locale) {
  const text = messages[locale];
  let catalog;
  function loadCatalog() {
    if (!catalog) {
      catalog = fetch('/assets/catalog-search-' + locale + '.json').then(response => {
        if (!response.ok) throw new Error('Catalog unavailable');
        return response.json();
      }).then(rows => rows.map(([label, href]) => {
        const slug = href.split('/').at(-2);
        const aliases = [normalize(label), normalize(slug)];
        const words = [...new Set(aliases.join(' ').split(' '))];
        const type = href.includes('/mobile/apps/') ? 1 : href.includes('/games/apps/') ? 2 : 0;
        return { label, href, aliases, words, type, compact: aliases[0].replaceAll(' ', '') };
      })).catch(error => {
        catalog = undefined;
        throw error;
      });
    }
    return catalog;
  }

  function createSearch(mode) {
    const form = make('form', 'nexdo-catalog-search nexdo-catalog-search--' + mode);
    form.setAttribute('role', 'search');
    form.setAttribute('aria-label', text.label);
    const field = make('div', 'nexdo-catalog-search-field');
    const input = make('input');
    const button = make('button');
    const results = make('div', 'nexdo-catalog-search-results');
    const status = make('div', 'nexdo-catalog-search-status');
    const list = make('div', 'nexdo-catalog-search-list');
    results.hidden = true;
    list.id = 'catalog-results-' + mode;
    list.setAttribute('role', 'listbox');
    list.setAttribute('aria-label', text.label);
    status.setAttribute('role', 'status');
    input.type = 'search';
    input.dir = 'auto';
    input.maxLength = 96;
    input.placeholder = text.placeholder;
    input.autocomplete = 'off';
    input.spellcheck = false;
    input.setAttribute('aria-label', text.label);
    input.setAttribute('role', 'combobox');
    input.setAttribute('aria-autocomplete', 'list');
    input.setAttribute('aria-controls', list.id);
    input.setAttribute('aria-expanded', 'false');
    button.type = 'submit';
    button.setAttribute('aria-label', text.search);
    button.innerHTML = '<svg aria-hidden="true" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round"><circle cx="10.8" cy="10.8" r="5.8"/><path d="m15 15 4.5 4.5"/></svg>';
    field.append(input, button);
    results.append(status, list);
    form.append(field, results);

    let active = -1;
    let revision = 0;
    let options = [];
    let ranked = [];
    let renderedQuery;
    let pending;

    function select(index) {
      active = index;
      options.forEach((option, i) => option.setAttribute('aria-selected', String(i === index)));
      if (index < 0) input.removeAttribute('aria-activedescendant');
      else {
        input.setAttribute('aria-activedescendant', options[index].id);
        options[index].scrollIntoView({ block: 'nearest' });
      }
    }

    function show(visible) {
      results.hidden = !visible;
      input.setAttribute('aria-expanded', String(visible));
    }

    function close() {
      ++revision;
      renderedQuery = undefined;
      pending = undefined;
      select(-1);
      show(false);
    }

    function render(query) {
      if (renderedQuery === query) return pending;
      renderedQuery = query;
      const version = ++revision;
      select(-1);
      ranked = [];
      options = [];
      list.replaceChildren();
      if (query.length < 2) {
        show(false);
        return;
      }
      show(true);
      status.textContent = text.loading;
      const compact = query.replaceAll(' ', '');
      const words = query.split(' ');
      pending = loadCatalog().then(entries => {
        if (revision !== version) return;
        ranked = entries.map(entry => ({ entry, score: score(entry, query, compact, words) }))
          .filter(item => Number.isFinite(item.score))
          .sort((a, b) => a.score - b.score || a.entry.label.length - b.entry.label.length || a.entry.label.localeCompare(b.entry.label, locale))
          .slice(0, 7);
        const best = ranked[0];
        status.textContent = !best ? text.empty : best.score >= 8 ? text.suggestion + ' ' + best.entry.label : '';
        options = ranked.map(({ entry }, i) => {
          const a = make('a', 'nexdo-catalog-search-option');
          a.id = list.id + '-' + i;
          a.href = entry.href;
          a.tabIndex = -1;
          a.setAttribute('role', 'option');
          a.setAttribute('aria-selected', 'false');
          const name = make('span', '', entry.label);
          name.dir = 'auto';
          a.append(name, make('small', '', text.types[entry.type]));
          return a;
        });
        list.append(...options);
      }).catch(() => {
        if (revision !== version) return;
        renderedQuery = undefined;
        status.textContent = text.error;
      });
      return pending;
    }

    input.addEventListener('input', event => { if (!event.isComposing) render(normalize(input.value)); });
    input.addEventListener('compositionend', () => render(normalize(input.value)));
    input.addEventListener('focus', () => render(normalize(input.value)));
    input.addEventListener('keydown', event => {
      if (event.isComposing) return;
      if (event.key === 'Escape' && !results.hidden) {
        event.preventDefault();
        event.stopPropagation();
        close();
      } else if (options.length && (event.key === 'ArrowDown' || event.key === 'ArrowUp')) {
        event.preventDefault();
        const next = active < 0 ? (event.key === 'ArrowDown' ? 0 : options.length - 1) : active + (event.key === 'ArrowDown' ? 1 : -1);
        select((next + options.length) % options.length);
      }
    });
    form.addEventListener('focusout', event => { if (!form.contains(event.relatedTarget)) close(); });
    form.addEventListener('submit', async event => {
      event.preventDefault();
      const query = normalize(input.value);
      if (query.length < 2) {
        input.focus();
        return;
      }
      const rendering = render(query);
      const version = revision;
      await rendering;
      if (version !== revision) return;
      const [best, second] = ranked;
      if (active >= 0) location.assign(ranked[active].entry.href);
      else if (best && (ranked.length === 1 || (best.score <= 1 && second.score > best.score) ||
        (best.score >= 8 && second.score - best.score >= 1))) location.assign(best.entry.href);
      else if (options.length) {
        input.focus();
        select(0);
      }
    });
    return form;
  }

  desktop.before(createSearch('desktop'));
  panel.querySelector('.site-menu-heading').after(createSearch('mobile'));
}
