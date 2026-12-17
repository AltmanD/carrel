'use strict';

// All text and IDs come from the five bundled samples, never from a URL or a file picker.
const $ = selector => document.querySelector(selector);
const papers = DEMO.papers;
const ids = Object.keys(papers);
const primaryCount = ids.filter(id => papers[id].primary).length;
const icon = name => `<svg aria-hidden="true"><use href="#${name}"/></svg>`;
const author = paper => `${paper.author} et al. · ${paper.year}`;
const field = $('#field');
const viewport = $('#viewport');
const detail = $('#detail');
const stage = $('#relations');
const labels = { cite: '引用', cited: '被引', similar: '相似', next: '后续', prior: '前作' };
let view = 'graph';
let selected = 'align';
let evidence = null;
let zoom = 100;

$('#counts').textContent = `${primaryCount} 篇主读 · ${ids.length - primaryCount} 篇关联`;
$('#nodes').innerHTML = ids.map(id => `
  <button class="node" data-id="${id}" aria-controls="detail">
    ${icon(`art-${id}`)}
    <span><strong>${papers[id].label}</strong><small>${author(papers[id])}</small></span>
  </button>`).join('');

function relation(edge) {
  if (edge.target !== selected || edge.kind === 'similar') return edge.kind;
  return edge.kind === 'next' ? 'prior' : 'cited';
}

// Use the actual card bounds. The same seven connections fit a wide canvas
// and a phone without shrinking the labels or their pointer targets.
function curve(edge, boxes, narrow) {
  const a = boxes[edge.source];
  const b = boxes[edge.target];
  const dx = Math.sign(b.x - a.x);
  const dy = Math.sign(b.y - a.y);
  const point = (box, x, y) => [box.x + x * box.w / 2, box.y + y * box.h / 2];
  const horizontal = ([x, y], [u, v], bend = 0) =>
    `M${x},${y} C${(x+u)/2},${y+bend} ${(x+u)/2},${v+bend} ${u},${v}`;
  const vertical = ([x, y], [u, v], bend = 0) =>
    `M${x},${y} C${x+bend},${(y+v)/2} ${u+bend},${(y+v)/2} ${u},${v}`;

  if (view === 'tree') {
    return narrow ? vertical(point(a, dx * .35, 1), point(b, 0, -1))
      : horizontal(point(a, 1, dy * .2), point(b, -1, 0));
  }
  if (!dy) return horizontal(point(a, dx, 0), point(b, -dx, 0), narrow ? 0 : (a.y < field.clientHeight / 2 ? -28 : 28));
  if (!dx) return vertical(point(a, .25, 1), point(b, .25, -1), narrow ? 14 : 50);
  if (narrow) return vertical(point(a, dx * .5, dy), point(b, -dx * .5, -dy));
  if (edge.source === 'align') {
    const [x, y] = point(a, dx, dy * .32);
    const [u, v] = point(b, -dx * .24, -dy);
    return `M${x},${y} C${u},${y} ${u},${(y+v)/2} ${u},${v}`;
  }
  const [x, y] = point(a, dx * .24, dy);
  const [u, v] = point(b, -dx, -dy * .32);
  return `M${x},${y} C${x},${(y+v)/2} ${x},${v} ${u},${v}`;
}

function drawLinks() {
  if (!field.clientWidth) return;
  const boxes = {};
  for (const node of document.querySelectorAll('.node')) {
    boxes[node.dataset.id] = {x: node.offsetLeft, y: node.offsetTop, w: node.offsetWidth, h: node.offsetHeight};
  }
  const narrow = $('#canvas').clientWidth < 720;
  DEMO[view].forEach((edge, i) => {
    const d = curve(edge, boxes, narrow);
    for (const path of $(`#edge-${i}`).querySelectorAll('path')) path.setAttribute('d', d);
  });
}

function renderMap() {
  stage.dataset.view = view;
  for (const button of document.querySelectorAll('button[data-view]')) {
    button.setAttribute('aria-pressed', button.dataset.view === view);
  }
  $('#legend').innerHTML = view === 'graph'
    ? ['cite', 'cited', 'similar'].map(kind => `<span class="${kind}"><i></i>${labels[kind]}</span>`).join('')
    : '<span class="next">研究动机<i></i>后续改进</span>';
  const markers = ['cite', 'cited', 'next'].map(kind => `
    <marker id="tip-${kind}" viewBox="0 0 10 10" refX="10" refY="5" markerWidth="11" markerHeight="11" markerUnits="userSpaceOnUse" orient="auto">
      <path class="${kind}" fill="var(--ink)" stroke="none" d="M0 0 10 5 0 10 2 5Z"/>
    </marker>`).join('');
  $('#links').innerHTML = `<defs>${markers}</defs>` + DEMO[view].map((edge, i) => {
    const action = {cite: '引用', similar: '相似于', next: '递进到'}[edge.kind];
    const label = `${papers[edge.source].label}${action}${papers[edge.target].label}，查看依据`;
    return `<g id="edge-${i}" data-edge="${i}" role="button" tabindex="0" aria-label="${label}" aria-controls="detail">
      <title>${label}</title><path class="hit"/><path class="halo"/><path class="line"/>
    </g>`;
  }).join('');
  drawLinks();
  showDetails();
}

function highlight() {
  for (const node of document.querySelectorAll('.node')) {
    const id = node.dataset.id;
    const active = selected === id;
    node.setAttribute('aria-pressed', active);
    node.setAttribute('aria-label', `${papers[id].label}，${active && !evidence ? '阅读论文' : '查看论文详情'}`);
    node.classList.toggle('related', !!evidence && [evidence.source, evidence.target].includes(id));
  }
  DEMO[view].forEach((edge, i) => {
    const g = $(`#edge-${i}`);
    const kind = edge.kind === 'next' ? 'next' : relation(edge);
    g.setAttribute('class', kind);
    g.setAttribute('aria-pressed', evidence === edge);
    g.classList.toggle('muted', evidence ? evidence !== edge : ![edge.source, edge.target].includes(selected));
    g.querySelector('.line').setAttribute('marker-end', kind === 'similar' ? 'none' : `url(#tip-${kind})`);
  });
}

function paperLink(id, page) {
  return `<a class="primary" href="#read/${id}${page ? `/${page}` : ''}">${icon('book')}${page ? `对照原文 · 第 ${page} 页` : '阅读论文'}</a>`;
}

function paperDetails() {
  const paper = papers[selected];
  const rows = DEMO[view].map((edge, i) => {
    if (edge.source !== selected && edge.target !== selected) return '';
    const id = edge.source === selected ? edge.target : edge.source;
    const kind = relation(edge);
    return `<button class="row ${kind}" data-edge="${i}"><span class="kind">${labels[kind]}</span>
      <strong>${papers[id].label}</strong><small>${papers[id].year}</small>${icon('chevron')}</button>`;
  }).filter(Boolean);
  return `<div class="detail-head">${icon('file')}论文详情<span class="tag">${paper.primary ? '主读论文' : '关联论文'}</span></div>
    <h2>${paper.title}</h2><div class="byline">${author(paper)}</div>
    <p>${paper.summary}</p>${paperLink(selected)}
    <div class="connections"><h3>${icon('link')}${view === 'tree' ? '递进依据' : '关系依据'}<span>${rows.length}</span></h3>
      ${rows.join('')}
    </div>`;
}

function edgeDetails(edge) {
  const source = papers[edge.source];
  const target = papers[edge.target];
  const kind = edge.kind;
  const heading = {cite: '引用依据', next: '递进理由', similar: '相似依据'}[kind];
  return `<button class="return" data-close>${icon('arrow')}返回论文详情</button>
    <h2 class="pair ${kind}">${source.label}<span class="kind">${kind === 'next' ? '递进到' : labels[kind]}</span>${target.label}</h2>
    <h3>${icon(kind === 'next' ? 'branch' : 'link')}${heading}</h3><p>${edge.reason}</p>
    <blockquote><strong>${kind === 'cite' ? '引文片段' : '译文摘录'}</strong>
      <p>“${edge.excerpt}”</p><cite>${papers[edge.paper].label} · 第 ${edge.page} 页</cite>
    </blockquote>
    ${paperLink(edge.paper, edge.page)}
    <button class="other" data-select="${selected === edge.source ? edge.target : edge.source}">查看${selected === edge.source ? target.label : source.label}${icon('chevron')}</button>`;
}

function stacked() {
  return detail.offsetTop >= $('#canvas').offsetTop + $('#canvas').offsetHeight;
}

function showDetails(reveal = false) {
  highlight();
  detail.innerHTML = (evidence ? edgeDetails(evidence) : paperDetails()) +
    `<button class="to-map" data-map>${icon('up')}返回图谱</button>`;
  if (reveal) {
    detail.querySelector('button[data-close], .primary').focus({preventScroll: true});
    if (stacked()) detail.scrollIntoView({block: 'start'});
  }
}

function focusMap() {
  const target = evidence ? $(`#edge-${DEMO[view].indexOf(evidence)}`) : $('.node[aria-pressed="true"]');
  target.focus({preventScroll: true});
  stage.scrollIntoView({block: 'start'});
}

stage.addEventListener('click', event => {
  const item = event.target.closest('button, [data-edge]');
  if (!item) return;
  const data = item.dataset;
  if (data.view) {
    if (view === data.view) return;
    view = data.view;
    evidence = null;
    setZoom(100);
    renderMap();
  } else if (data.id || data.select) {
    if (data.id === selected && !evidence) {
      location.hash = `read/${selected}`;
      return;
    }
    selected = data.id || data.select;
    evidence = null;
    showDetails(stacked() || !!data.select);
  } else if (data.edge != null) {
    evidence = DEMO[view][data.edge];
    if (![evidence.source, evidence.target].includes(selected)) selected = evidence.source;
    showDetails(true);
  } else if ('close' in data) {
    const index = DEMO[view].indexOf(evidence);
    evidence = null;
    showDetails();
    detail.querySelector(`[data-edge="${index}"]`).focus();
  } else if ('map' in data) focusMap();
});
$('#links').addEventListener('keydown', event => {
  if (event.key === 'Enter' || event.key === ' ') {
    event.preventDefault();
    event.target.dispatchEvent(new MouseEvent('click', {bubbles: true}));
  }
});

function setZoom(value) {
  zoom = value;
  field.style.setProperty('--scale', value / 100);
  $('#scale').textContent = `${value}%`;
  $('#out').disabled = value <= 85;
  $('#in').disabled = value >= 160;
  viewport.scrollLeft = (viewport.scrollWidth - viewport.clientWidth) / 2;
  viewport.scrollTop = (viewport.scrollHeight - viewport.clientHeight) / 2;
}
$('#out').onclick = () => setZoom(zoom - 15);
$('#in').onclick = () => setZoom(zoom + 15);
$('#fit').onclick = () => setZoom(100);
const observer = new ResizeObserver(drawLinks);
observer.observe(field);
for (const node of document.querySelectorAll('.node')) observer.observe(node);
renderMap();

// The reader has a fragment URL so browser Back returns to the intact map.
const reader = $('#reader');
const desk = $('.desk');
const phone = matchMedia('(max-width: 800px)');
let paper;
let number;

function openTab(tab) {
  desk.dataset.tab = tab;
  for (const button of document.querySelectorAll('button[data-tab]')) {
    button.setAttribute('aria-pressed', button.dataset.tab === tab);
  }
  $('#overview').hidden = tab !== 'overview';
  $('#translation').hidden = tab === 'overview';
}

function showPage(n) {
  number = n;
  const page = paper.pages[n - 1];
  const total = paper.pages.length;
  $('#prev').disabled = n === 1;
  $('#next').disabled = n === total;
  $('#page-number').textContent = `第 ${n} / ${total} 页`;
  // Keep author abbreviations such as “et al. (2022)” inside the highlighted sentence.
  const end = page.original.search(/\.(?= [A-Z]|$)/) + 1;
  $('#sheet').innerHTML = `
    <div class="running-head">Carrel &nbsp; / &nbsp; Reading sample<span>${n} / ${total}</span></div>
    <h2>${paper.titleEn}</h2><div class="credit">${author(paper)}</div>
    <h3>${n === 1 ? '' : `${n - 1} &nbsp; `}${page.headingEn}</h3>
    <p><mark>${page.original.slice(0, end)}</mark>${page.original.slice(end)}</p>
    <div class="folio">${n}</div>`;
  for (const section of document.querySelectorAll('#translation section')) {
    section.classList.toggle('current', Number(section.dataset.section) === n);
  }
  $('#sheet').parentElement.scrollTop = 0;
}

function locatePage(n) {
  showPage(n);
  openTab(phone.matches ? 'source' : 'translation');
  if (phone.matches) {
    $('#sheet').focus({preventScroll: true});
    desk.scrollIntoView({block: 'start'});
  } else {
    const section = $('#translation .current');
    $('#chinese').scrollTop = section.offsetTop - 12;
    section.querySelector('button').focus({preventScroll: true});
  }
}

function read(id, pageNumber) {
  paper = papers[id];
  stage.hidden = true;
  reader.hidden = false;
  document.title = `${paper.title} · Carrel 在线演示`;
  $('#paper-name').textContent = paper.title;
  $('#overview').innerHTML = `
    <h2>中文摘要</h2><p>${paper.summary}</p>
    <h2>章节要点</h2>` + paper.pages.map((page, i) => `
      <button class="point" data-section="${i + 1}">
        <span class="ordinal">0${i + 1}</span><span><strong>${page.heading}</strong>${page.point}</span>
        ${icon('chevron')}
      </button>`).join('');
  $('#translation').innerHTML = paper.pages.map((page, i) => `
    <section data-section="${i + 1}">
      <h2>${page.heading}
        <button data-page="${i + 1}" aria-label="定位原文第 ${i + 1} 页">${icon('file')}第 ${i + 1} 页${icon('jump')}</button>
      </h2><p>${page.translation}</p>
    </section>`).join('');
  openTab('overview');
  $('#chinese').scrollTop = 0;
  showPage(1);
  window.scrollTo(0, 0);
  $('#paper-name').focus({preventScroll: true});
  if (Number.isInteger(pageNumber) && pageNumber >= 1 && pageNumber <= paper.pages.length) locatePage(pageNumber);
}

function route() {
  const [path, id, page] = location.hash.slice(1).split('/');
  if (path === 'read' && ids.includes(id)) {
    read(id, Number(page));
  } else if (!reader.hidden) {
    document.title = '论文关系 · Carrel 在线演示';
    reader.hidden = true;
    stage.hidden = false;
    drawLinks();
    focusMap();
    window.scrollTo(0, 0);
  }
}

reader.addEventListener('click', event => {
  const button = event.target.closest('button');
  if (!button) return;
  const {tab, page, section} = button.dataset;
  if (tab) {
    openTab(tab);
    if (tab === 'overview') $('#chinese').scrollTop = 0;
    if (tab === 'translation' && phone.matches) {
      $('#translation .current').scrollIntoView({block: 'nearest'});
    }
  } else if (page) {
    locatePage(Number(page));
  } else if (section) {
    openTab('translation');
    showPage(Number(section));
    const current = $('#translation .current');
    current.querySelector('button').focus({preventScroll: true});
    current.scrollIntoView({block: 'nearest'});
  } else if (button.id === 'prev' || button.id === 'next') {
    showPage(number + (button.id === 'prev' ? -1 : 1));
    if (desk.dataset.tab === 'translation') $('#translation .current').scrollIntoView({block: 'nearest'});
  }
});
phone.addEventListener('change', () => {
  if (desk.dataset.tab === 'source') openTab('translation');
});
window.addEventListener('hashchange', route);
route();
