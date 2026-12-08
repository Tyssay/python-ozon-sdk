const metadata = JSON.parse(document.querySelector('#api-data').textContent);
const queryInput = document.querySelector('#docs-search');
const modeButtons = [...document.querySelectorAll('.mode-button')];
const serviceButtons = [...document.querySelectorAll('.service-link, .model-service-button')];
const endpointContent = document.querySelector('#endpoint-content');
const endpointList = document.querySelector('#endpoint-list');
const modelCatalog = document.querySelector('#models');
const modelResults = document.querySelector('#model-results');
const modelPicker = document.querySelector('#model-service-picker');
const searchCount = document.querySelector('#search-count');
const noResults = document.querySelector('#no-results');
const loadMoreButton = document.querySelector('#load-more');
const methodsByService = new Map(metadata.services.map((service) => [service, []]));
for (const method of metadata.methods) methodsByService.get(method.service)?.push(method);

const models = Object.entries(metadata.models).map(([key, fields]) => ({
  key,
  service: key.split('.', 1)[0],
  name: key.slice(key.indexOf('.') + 1),
  fields,
  search: `${key} ${fields.map((field) => `${field.name} ${field.json} ${field.type}`).join(' ')}`.toLocaleLowerCase('zh-CN'),
}));
const modelByKey = new Map(models.map((model) => [model.key, model]));
const enums = Object.entries(metadata.enums).map(([key, value]) => ({
  key,
  service: key.split('.', 1)[0],
  name: key.slice(key.indexOf('.') + 1),
  value,
  search: `${key} ${Object.entries(value.constants || {}).map(([name, item]) => `${name} ${item}`).join(' ')}`.toLocaleLowerCase('zh-CN'),
}));
const enumByKey = new Map(enums.map((item) => [item.key, item]));
const typeTargets = new Map();
for (const key of [...modelByKey.keys(), ...enumByKey.keys()]) {
  const shortName = key.slice(key.indexOf('.') + 1);
  typeTargets.set(shortName, [...(typeTargets.get(shortName) || []), key]);
}
const targetById = new Map([
  ...models.map((item) => [modelId(item.key), { kind: 'model', key: item.key }]),
  ...enums.map((item) => [enumId(item.key), { kind: 'enum', key: item.key }]),
]);

let currentService = 'product';
let mode = 'all';
let resultLimit = 100;

function esc(value) {
  return String(value ?? '').replace(/[&<>"']/g, (char) => ({
    '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;',
  })[char]);
}

function serviceTitle(service) {
  return ['fbo', 'fbs'].includes(service) ? service.toUpperCase() : service[0].toUpperCase() + service.slice(1);
}

function modelId(key) {
  return `model-${key.replace(/[^a-zA-Z0-9_-]+/g, '-').replace(/^-|-$/g, '').toLowerCase()}`;
}

function enumId(key) {
  return `enum-${key.replace(/[^a-zA-Z0-9_-]+/g, '-').replace(/^-|-$/g, '').toLowerCase()}`;
}

function updateServiceButtons() {
  serviceButtons.forEach((button) => {
    const active = button.dataset.service === currentService;
    button.classList.toggle('is-active', active);
    button.setAttribute('aria-pressed', String(active));
  });
}

function setMode(nextMode) {
  mode = nextMode;
  modeButtons.forEach((button) => {
    const active = button.dataset.mode === mode;
    button.classList.toggle('is-active', active);
    button.setAttribute('aria-pressed', String(active));
  });
  refresh();
}

function endpointCard(method) {
  const request = method.request
    ? `<a href="#${modelId(`${method.service}.${method.request}`)}">${esc(method.request)}</a>`
    : '<span class="no-model">无请求模型</span>';
  const response = method.response
    ? `<a href="#${modelId(`${method.service}.${method.response}`)}">${esc(method.response)}</a>`
    : '<span class="no-model">无响应模型</span>';
  return `<article class="endpoint-card">
    <div class="endpoint-main"><span class="http-method">${esc(method.method.toUpperCase())}</span>
      <div class="endpoint-title"><h3>${esc(method.name)}</h3><code>${esc(method.path)}</code></div>
    </div><div class="endpoint-models"><div><small>请求</small>${request}</div><span class="model-arrow">→</span>
      <div><small>响应</small>${response}</div></div></article>`;
}

function renderEndpoints(query) {
  const allMatches = query
    ? metadata.methods.filter((item) => `${item.service} ${item.name} ${item.path} ${item.request || ''} ${item.response || ''}`.toLocaleLowerCase('zh-CN').includes(query))
    : methodsByService.get(currentService);
  document.querySelector('#service-title').textContent = query ? '搜索结果' : serviceTitle(currentService);
  document.querySelector('#endpoint-total').textContent = `${allMatches.length} 个方法`;
  endpointList.innerHTML = allMatches.map(endpointCard).join('');
  return allMatches.length;
}

function resolveType(typeName, service) {
  if (modelByKey.has(typeName) || enumByKey.has(typeName)) return typeName;
  const local = `${service}.${typeName}`;
  if (modelByKey.has(local) || enumByKey.has(local)) return local;
  const matches = typeTargets.get(typeName) || [];
  return matches.length === 1 ? matches[0] : null;
}

function typeMarkup(typeName, service) {
  return typeName.split(/([\[\]{}(), ]+)/).map((part) => {
    const key = resolveType(part, service);
    if (!key) return esc(part);
    const id = modelByKey.has(key) ? modelId(key) : enumId(key);
    return `<a class="type-link" href="#${id}">${esc(part)}</a>`;
  }).join('');
}

function renderFields(fields, service) {
  if (!fields.length) return '<p class="empty-schema">该类型没有字段定义。</p>';
  const rows = fields.map((field) => {
    const serialization = field.omitempty ? '省略零值' : '输出零值';
    return `<tr><td><code>${esc(field.json || field.name)}</code><span class="field-python">${esc(field.name)}</span></td>
      <td><code>${typeMarkup(field.type, service)}</code></td>
      <td><span class="field-kind ${field.omitempty ? 'optional' : 'required'}">${serialization}</span></td></tr>`;
  }).join('');
  return `<div class="schema-scroll"><table class="schema-table"><thead><tr><th>JSON 字段 / Python 属性</th><th>类型</th><th>序列化</th></tr></thead><tbody>${rows}</tbody></table></div>`;
}

function modelCard(model) {
  return `<details class="model-card" id="${modelId(model.key)}" data-key="${esc(model.key)}">
    <summary><span class="model-name"><code>${esc(model.name)}</code><small>${esc(model.key)}</small></span>
    <span class="model-field-count">${model.fields.length} 个字段</span></summary><div class="model-body"></div></details>`;
}

function enumCard(item) {
  return `<details class="enum-card" id="${enumId(item.key)}" data-key="${esc(item.key)}">
    <summary><span><code>${esc(item.name)}</code><small>${esc(item.service)} · ${esc(item.value.base || 'string')}</small></span>
    <span class="model-field-count">枚举</span></summary><div class="model-body"></div></details>`;
}

function renderModels(query) {
  const modelMatches = query
    ? models.filter((item) => item.search.includes(query))
    : models.filter((item) => item.service === currentService);
  const enumMatches = query
    ? enums.filter((item) => item.search.includes(query))
    : enums.filter((item) => item.service === currentService || item.service === 'enum');
  const combined = [
    ...modelMatches.map((item) => ({ type: 'model', item })),
    ...enumMatches.map((item) => ({ type: 'enum', item })),
  ];
  const visible = combined.slice(0, resultLimit);
  modelResults.innerHTML = visible.map(({ type, item }) => type === 'model' ? modelCard(item) : enumCard(item)).join('');
  loadMoreButton.hidden = combined.length <= visible.length;
  loadMoreButton.textContent = `加载更多（${visible.length} / ${combined.length}）`;
  return combined.length;
}

function refresh() {
  const query = queryInput.value.trim().toLocaleLowerCase('zh-CN');
  resultLimit = 100;
  const showEndpoints = mode !== 'model';
  const showModels = mode === 'model' || (mode === 'all' && query.length > 0);
  endpointContent.hidden = !showEndpoints;
  modelCatalog.hidden = !showModels;
  modelPicker.hidden = query.length > 0;
  const endpointCount = showEndpoints ? renderEndpoints(query) : 0;
  const modelCount = showModels ? renderModels(query) : 0;
  const total = endpointCount + modelCount;
  searchCount.textContent = query || mode !== 'all'
    ? `${total} 条匹配`
    : `${endpointCount} 个接口`;
  noResults.hidden = total > 0;
  updateServiceButtons();
}

function activateModel(key, kind) {
  const entry = kind === 'model' ? modelByKey.get(key) : enumByKey.get(key);
  if (!entry) return;
  currentService = entry.service;
  queryInput.value = '';
  setMode('model');
  requestAnimationFrame(() => {
    const target = document.getElementById(kind === 'model' ? modelId(key) : enumId(key));
    if (!target) return;
    target.open = true;
    target.scrollIntoView({ block: 'center', behavior: 'smooth' });
  });
}

queryInput.addEventListener('input', refresh);
modeButtons.forEach((button) => button.addEventListener('click', () => setMode(button.dataset.mode)));
serviceButtons.forEach((button) => button.addEventListener('click', () => {
  currentService = button.dataset.service;
  if (button.classList.contains('model-service-button')) mode = 'model';
  refresh();
  document.querySelector('#main').scrollIntoView({ block: 'start', behavior: 'smooth' });
}));
document.querySelector('.model-nav-link').addEventListener('click', () => {
  setMode('model');
  modelCatalog.scrollIntoView({ block: 'start', behavior: 'smooth' });
});
loadMoreButton.addEventListener('click', () => {
  resultLimit += 100;
  renderModels(queryInput.value.trim().toLocaleLowerCase('zh-CN'));
});
modelResults.addEventListener('toggle', (event) => {
  const card = event.target;
  if (!(card instanceof HTMLDetailsElement) || !card.open || card.dataset.loaded) return;
  const model = modelByKey.get(card.dataset.key);
  const enumType = enumByKey.get(card.dataset.key);
  card.querySelector('.model-body').innerHTML = model
    ? renderFields(model.fields, model.service)
    : `<div class="schema-scroll"><table class="schema-table"><thead><tr><th>常量名</th><th>值</th></tr></thead><tbody>${Object.entries(enumType?.value.constants || {}).map(([name, value]) => `<tr><td><code>${esc(name)}</code></td><td><code>${esc(value)}</code></td></tr>`).join('')}</tbody></table></div>`;
  card.dataset.loaded = 'true';
}, true);
document.addEventListener('click', (event) => {
  const link = event.target.closest('a[href^="#model-"], a[href^="#enum-"]');
  if (!link) return;
  const target = targetById.get(decodeURIComponent(link.hash.slice(1)));
  if (!target) return;
  event.preventDefault();
  history.replaceState(null, '', `#${link.hash.slice(1)}`);
  activateModel(target.key, target.kind);
});
window.addEventListener('hashchange', () => {
  const target = targetById.get(decodeURIComponent(location.hash.slice(1)));
  if (target) activateModel(target.key, target.kind);
});
document.addEventListener('keydown', (event) => {
  if (event.key === '/' && !['INPUT', 'TEXTAREA'].includes(document.activeElement.tagName)) {
    event.preventDefault();
    queryInput.focus();
  }
  if (event.key === 'Escape' && document.activeElement === queryInput) {
    queryInput.value = '';
    refresh();
    queryInput.blur();
  }
});

refresh();
