const search = document.querySelector('#service-search');
const serviceCards = [...document.querySelectorAll('.service-card')];
const visibleCount = document.querySelector('#visible-count');
const emptyState = document.querySelector('#empty-state');
const menuToggle = document.querySelector('.menu-toggle');
const navigation = document.querySelector('#site-nav');

function filterServices() {
  const query = search.value.trim().toLocaleLowerCase('zh-CN');
  let visible = 0;
  for (const card of serviceCards) {
    const matches = card.textContent.toLocaleLowerCase('zh-CN').includes(query);
    card.hidden = !matches;
    if (matches) visible += 1;
  }
  visibleCount.textContent = visible;
  emptyState.hidden = visible !== 0;
}

search.addEventListener('input', filterServices);
document.addEventListener('keydown', (event) => {
  if (event.key === '/' && !['INPUT', 'TEXTAREA'].includes(document.activeElement.tagName)) {
    event.preventDefault();
    search.focus();
  }
  if (event.key === 'Escape' && document.activeElement === search) {
    search.value = '';
    filterServices();
    search.blur();
  }
});

menuToggle.addEventListener('click', () => {
  const expanded = menuToggle.getAttribute('aria-expanded') === 'true';
  menuToggle.setAttribute('aria-expanded', String(!expanded));
  navigation.classList.toggle('is-open', !expanded);
});
navigation.querySelectorAll('a').forEach((link) => link.addEventListener('click', () => {
  menuToggle.setAttribute('aria-expanded', 'false');
  navigation.classList.remove('is-open');
}));

document.querySelectorAll('.snippet-tab').forEach((tab) => tab.addEventListener('click', () => {
  document.querySelectorAll('.snippet-tab').forEach((item) => {
    const active = item === tab;
    item.classList.toggle('is-active', active);
    item.setAttribute('aria-selected', String(active));
  });
  document.querySelectorAll('.snippet-panel').forEach((panel) => {
    const active = panel.id === 'panel-' + tab.dataset.tab;
    panel.hidden = !active;
    panel.classList.toggle('is-active', active);
  });
}));

async function copyText(text) {
  if (navigator.clipboard && window.isSecureContext) {
    await navigator.clipboard.writeText(text);
    return;
  }
  const field = document.createElement('textarea');
  field.value = text;
  field.setAttribute('readonly', '');
  field.style.position = 'fixed';
  field.style.opacity = '0';
  document.body.append(field);
  field.select();
  document.execCommand('copy');
  field.remove();
}

document.querySelectorAll('[data-copy]').forEach((button) => button.addEventListener('click', async () => {
  const target = document.getElementById(button.dataset.copy);
  if (!target) return;
  const before = button.textContent;
  try {
    await copyText(target.textContent.trim());
    button.textContent = '已复制';
    button.classList.add('copied');
    window.setTimeout(() => {
      button.textContent = before;
      button.classList.remove('copied');
    }, 1600);
  } catch {
    button.textContent = '复制失败';
  }
}));
