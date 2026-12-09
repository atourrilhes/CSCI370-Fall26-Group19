// Games and rosters use LA for the Rams, while the team directory uses LAR.
const samples = {
  standings: `SELECT COALESCE(t.full_name, p.team_code) AS team,
       COUNT(*) FILTER (WHERE p.score > g.total - p.score) AS wins,
       COUNT(*) AS games,
       SUM(p.score) AS points_scored
FROM games AS g
JOIN game_participants AS p USING (game_id)
LEFT JOIN teams AS t ON t.team_code =
  CASE p.team_code WHEN 'LA' THEN 'LAR' ELSE p.team_code END
WHERE g.season = 2024 AND g.game_type = 'REG' AND g.total IS NOT NULL
GROUP BY COALESCE(t.full_name, p.team_code)
ORDER BY wins DESC, points_scored DESC;`,
  passing: `SELECT p.player_name, p.team_code, s.passing_yards, s.passing_tds
FROM practice_player_stats AS p
JOIN passing_stats AS s USING (stat_id)
WHERE p.season = 2025 AND s.passing_yards >= 200
ORDER BY s.passing_yards DESC, p.player_name;`,
  receiving: `SELECT p.team_code, COUNT(DISTINCT p.player_key) AS players,
       SUM(r.receiving_yards) AS total_receiving_yards
FROM practice_player_stats AS p
JOIN receiving_stats AS r USING (stat_id)
WHERE p.season = 2025
GROUP BY p.team_code
ORDER BY total_receiving_yards DESC NULLS LAST, p.team_code;`,
  roster: `SELECT COALESCE(t.full_name, r.team_code) AS team,
       COUNT(DISTINCT r.player_key) AS rostered_players
FROM roster_entries AS r
LEFT JOIN teams AS t ON t.team_code =
  CASE r.team_code WHEN 'LA' THEN 'LAR' ELSE r.team_code END
WHERE r.season = 2025
GROUP BY COALESCE(t.full_name, r.team_code)
ORDER BY rostered_players DESC, team;`,
};

const $ = (id) => document.getElementById(id);
const sql = $('sql');
const highlight = $('highlight');
const lineNumbers = $('line-numbers');
const content = $('result-content');
const run = $('run');
const viewButtons = [...document.querySelectorAll('[data-view]')];
const pageSize = 10;
const chartLimit = 40;
const numberTypes = new Set([20, 21, 23, 26, 700, 701, 1700]);
const keywords = /^(?:select|from|as|join|left|right|inner|outer|cross|on|using|where|and|or|not|in|is|null|true|false|group|by|having|order|asc|desc|limit|offset|filter|count|sum|avg|min|max|distinct|with|case|when|then|else|end|union|all|over|partition|last|first|nulls|values|between|exists)$/i;
const tokens = /--[^\n]*|\/\*[\s\S]*?(?:\*\/|$)|'(?:''|[^'])*(?:'|$)|"(?:""|[^"])*(?:"|$)|\b(?:\d+(?:\.\d+)?|[a-z_]\w*)\b/gi;
const tables = new Map();
let result;
let view = 'table';
let page = 0;
let chartLabel = 0;
let chartValue = 1;
let busy = false;
let errorMessage = '';

function node(tag, value, className) {
  const el = document.createElement(tag);
  if (value !== undefined) el.textContent = value;
  if (className) el.className = className;
  return el;
}

function syncScroll() {
  highlight.scrollTop = lineNumbers.scrollTop = sql.scrollTop;
  highlight.scrollLeft = sql.scrollLeft;
}

function updateEditor() {
  const fragment = document.createDocumentFragment();
  let index = 0;
  for (const token of sql.value.matchAll(tokens)) {
    const word = token[0];
    fragment.append(sql.value.slice(index, token.index));
    if (word.startsWith('--') || word.startsWith('/*')) fragment.append(node('span', word, 'sql-comment'));
    else if (word.startsWith("'") || word.startsWith('"')) fragment.append(node('span', word, 'sql-string'));
    else if (/^\d/.test(word)) fragment.append(node('span', word, 'sql-number'));
    else if (keywords.test(word)) fragment.append(node('span', word, 'sql-keyword'));
    else fragment.append(word);
    index = token.index + word.length;
  }
  fragment.append(sql.value.slice(index), '\u200b');
  highlight.replaceChildren(fragment);
  lineNumbers.textContent = sql.value.split('\n').map((_, line) => line + 1).join('\n');
  syncScroll();
}

function setSql(value) {
  sql.value = value;
  sql.setSelectionRange(0, 0);
  sql.scrollTop = sql.scrollLeft = 0;
  run.disabled = busy || !sql.value.trim();
  updateEditor();
}

async function api(path, init) {
  const response = await fetch(path, init);
  const data = await response.json();
  if (!response.ok) throw new Error(data.error);
  return data;
}

function setConnection(state, message) {
  $('connection').dataset.state = state;
  $('connection').lastElementChild.textContent = message;
}

async function loadSchema() {
  try {
    const columns = await api('/api/schema');
    tables.clear();
    for (const column of columns) {
      if (!tables.has(column.table_name)) tables.set(column.table_name, []);
      tables.get(column.table_name).push(column);
    }
    $('schema-summary').textContent = `nfl · ${tables.size} ${tables.size === 1 ? 'relation' : 'relations'}`;
    setConnection('connected', 'PostgreSQL connected');
    renderSchema();
  } catch (error) {
    setConnection('error', 'Database unavailable');
    $('schema-tree').replaceChildren(node('p', error.message, 'sidebar-message'));
  }
}

function renderSchema() {
  const tree = $('schema-tree');
  const term = $('table-filter').value.trim().toLowerCase();
  const matching = [...tables.keys()].filter((name) => name.includes(term));
  tree.replaceChildren();
  if (!matching.length) {
    tree.append(node('p', term ? 'No matching tables.' : 'No tables found in the nfl schema.', 'sidebar-message'));
    return;
  }
  for (const [heading, raw] of [['Project tables & views', false], ['Raw data', true]]) {
    const names = matching.filter((name) => name.startsWith('raw_') === raw);
    if (!names.length) continue;
    const group = node('details', undefined, 'schema-group');
    group.append(node('summary', `${heading} (${names.length})`));
    group.open = !raw || Boolean(term);
    for (const name of names) {
      const entry = node('details', undefined, 'schema-table');
      const title = node('summary');
      const glyph = node('span', '▦', 'table-glyph');
      glyph.setAttribute('aria-hidden', 'true');
      title.append(glyph, name);
      const fields = node('ul', undefined, 'field-list');
      for (const { column_name, data_type } of tables.get(name)) {
        const field = node('li', column_name);
        field.append(node('small', data_type));
        fields.append(field);
      }
      const preview = node('button', 'Load preview query', 'preview');
      preview.type = 'button';
      preview.addEventListener('click', () => {
        $('sample').value = '';
        setSql(`SELECT *\nFROM nfl."${name.replaceAll('"', '""')}"\nLIMIT 100;`);
        sql.focus();
      });
      entry.append(title, fields, preview);
      group.append(entry);
    }
    tree.append(group);
  }
}

async function execute() {
  if (busy || !sql.value.trim()) return;
  busy = true;
  result = undefined;
  errorMessage = '';
  page = 0;
  renderResult();
  try {
    result = await api('/api/query', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ sql: sql.value }),
    });
    chartValue = result.columns.findIndex((column) => numberTypes.has(column.dataTypeID));
    chartLabel = result.columns.findIndex((column) => !numberTypes.has(column.dataTypeID));
    if ($('connection').dataset.state === 'error') await loadSchema();
  } catch (error) {
    errorMessage = error.message;
  } finally {
    busy = false;
    renderResult();
  }
}

function renderTable() {
  const scroll = node('div', undefined, 'grid-scroll');
  scroll.tabIndex = 0;
  scroll.setAttribute('role', 'region');
  scroll.setAttribute('aria-label', 'Query result table');
  const table = node('table');
  const header = table.createTHead().insertRow();
  for (const name of ['#', ...result.columns.map((column) => column.name)]) {
    const cell = node('th', name);
    cell.scope = 'col';
    header.append(cell);
  }
  const body = table.createTBody();
  const start = page * pageSize;
  for (const [index, values] of result.rows.slice(start, start + pageSize).entries()) {
    const row = body.insertRow();
    row.insertCell().textContent = start + index + 1;
    for (const value of values) {
      const cell = row.insertCell();
      cell.textContent = value ?? 'NULL';
      if (value === null) cell.className = 'null-cell';
    }
  }
  scroll.append(table);
  content.append(scroll);
  if (!result.rows.length) content.append(node('p', 'The query returned no rows.', 'result-message'));
}

function chartSelect(title, selected, valuesOnly) {
  const label = node('label', title);
  const select = node('select');
  if (!valuesOnly) select.add(new Option('Row number', '-1'));
  result.columns.forEach((column, index) => {
    if (!valuesOnly || numberTypes.has(column.dataTypeID)) select.add(new Option(column.name, index));
  });
  select.value = selected;
  select.addEventListener('change', () => {
    if (valuesOnly) chartValue = Number(select.value);
    else chartLabel = Number(select.value);
    renderBars();
  });
  label.append(select);
  return label;
}

function renderBars() {
  const chart = $('chart-body');
  chart.replaceChildren();
  const rows = result.rows.flatMap((row, index) => {
    const raw = row[chartValue];
    return raw !== null && Number.isFinite(Number(raw)) ? [{
      label: chartLabel === -1 ? String(index + 1) : row[chartLabel] ?? 'NULL',
      raw,
      value: Number(raw),
    }] : [];
  });
  if (!rows.length) {
    chart.append(node('p', 'This column has no finite values to plot.', 'result-message'));
    return;
  }
  const visible = rows.slice(0, chartLimit);
  const values = visible.map(({ value }) => value);
  const min = Math.min(0, ...values);
  const max = Math.max(0, ...values);
  const scale = Math.max(Math.abs(min), max) || 1;
  const range = (max / scale - min / scale) || 1;
  const percent = (value) => (value / scale - min / scale) / range * 100;
  const zero = percent(0);
  const bars = node('div', undefined, 'chart');
  for (const { label, raw, value } of visible) {
    const row = node('div', undefined, 'chart-row');
    const labelNode = node('span', label, 'chart-label');
    labelNode.title = label;
    const track = node('div', undefined, 'bar-track');
    const bar = node('div', undefined, value < 0 ? 'bar negative' : 'bar');
    track.setAttribute('aria-hidden', 'true');
    track.style.setProperty('--zero', `${zero}%`);
    bar.style.setProperty('--start', `${Math.min(zero, percent(value))}%`);
    bar.style.setProperty('--width', `${Math.abs(percent(value) - zero)}%`);
    track.append(bar);
    row.append(labelNode, track, node('span', raw));
    bars.append(row);
  }
  chart.append(bars);
  const notes = [];
  if (rows.length > chartLimit) notes.push(`Showing the first ${chartLimit} plottable rows.`);
  if (rows.length < result.rows.length) notes.push('Rows with null or non-finite values are omitted.');
  if (notes.length) chart.append(node('p', notes.join(' '), 'chart-note'));
}

function renderChart() {
  if (!result.rows.length || chartValue === -1) {
    content.append(node('p', 'Run a query with rows and a numeric column to plot a chart.', 'result-message'));
    return;
  }
  const controls = node('div', undefined, 'chart-controls');
  controls.append(chartSelect('Label', chartLabel, false), chartSelect('Value', chartValue, true));
  const chart = node('div');
  chart.id = 'chart-body';
  content.append(controls, chart);
  renderBars();
}

function renderResult() {
  content.replaceChildren();
  content.closest('section').setAttribute('aria-busy', String(busy));
  $('download').disabled = !result?.columns.length;
  run.disabled = busy || !sql.value.trim();
  const rowCount = result?.rows.length ?? 0;
  const pages = Math.ceil(rowCount / pageSize);
  $('pagination').hidden = view !== 'table' || pages < 2;
  $('page-label').textContent = `${page + 1} / ${pages}`;
  $('prev').disabled = page === 0;
  $('next').disabled = page >= pages - 1;
  for (const button of viewButtons) button.setAttribute('aria-pressed', String(button.dataset.view === view));

  const status = $('result-status');
  if (busy) {
    status.textContent = 'Running query…';
    content.append(node('p', status.textContent, 'result-message'));
  } else if (errorMessage) {
    status.textContent = 'Query failed';
    const message = node('p', errorMessage, 'result-message result-error');
    message.setAttribute('role', 'alert');
    content.append(message);
  } else if (!result) {
    status.textContent = 'Waiting for a query';
    content.append(node('p', 'Run a query to see its results here.', 'result-message'));
  } else {
    const count = rowCount.toLocaleString();
    status.textContent = `${result.truncated ? 'First ' : ''}${count} ${rowCount === 1 ? 'row' : 'rows'} · ${result.elapsedMs} ms`;
    if (view === 'json') {
      const data = { columns: result.columns.map((column) => column.name), rows: result.rows };
      const pre = node('pre', JSON.stringify(data, null, 2), 'json-result');
      pre.tabIndex = 0;
      content.append(pre);
    } else if (view === 'chart') renderChart();
    else renderTable();
  }
}

function downloadCsv() {
  const header = result.columns.map((column) => column.name);
  const csv = [header, ...result.rows].map((row, index) => row.map((value, col) => {
    if (value === null) return '';
    // Neutralize spreadsheet formulas in labels and text fields.
    const numeric = index > 0 && numberTypes.has(result.columns[col].dataTypeID);
    const text = !numeric && /^(?:\s*[=+@-]|[\t\r\n])/.test(value) ? `'${value}` : value;
    return `"${text.replaceAll('"', '""')}"`;
  }).join(',')).join('\r\n');
  const url = URL.createObjectURL(new Blob([csv], { type: 'text/csv;charset=utf-8' }));
  const link = node('a');
  link.href = url;
  link.download = 'nfl-query-results.csv';
  link.click();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}

sql.addEventListener('input', () => {
  $('sample').value = '';
  run.disabled = busy || !sql.value.trim();
  updateEditor();
});
sql.addEventListener('scroll', syncScroll);
document.addEventListener('keydown', (event) => {
  if ((event.ctrlKey || event.metaKey) && event.key === 'Enter') {
    event.preventDefault();
    execute();
  }
});
$('shortcut').textContent = /Mac|iPhone|iPad/.test(navigator.platform) ? '⌘ + Enter' : 'Ctrl + Enter';
run.addEventListener('click', execute);
$('sample').addEventListener('change', (event) => {
  if (event.target.value) {
    setSql(samples[event.target.value]);
  }
});
$('table-filter').addEventListener('input', renderSchema);
$('prev').addEventListener('click', () => { page -= 1; renderResult(); });
$('next').addEventListener('click', () => { page += 1; renderResult(); });
$('download').addEventListener('click', downloadCsv);
for (const button of viewButtons) {
  button.addEventListener('click', () => { view = button.dataset.view; renderResult(); });
}

$('sample').value = 'standings';
setSql(samples.standings);
await loadSchema();
if (tables.size) execute();
else renderResult();
