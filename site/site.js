const motion = document.querySelector('#motion');
const zoom = document.querySelector('#zoom');
const reduced = matchMedia('(prefers-reduced-motion: reduce)');
let still = reduced.matches;

function updatePreview() {
  const picture = document.querySelector('picture:not([hidden])');
  const source = picture.querySelector('source');
  source.media = still ? 'all' : 'not all';
  zoom.href = still ? source.srcset : picture.querySelector('img').src;
  motion.title = still ? '播放动图' : '显示静态图';
  motion.setAttribute('aria-label', motion.title);
  motion.querySelector('use').setAttribute('href', still ? '#play' : '#still');
}

motion.addEventListener('click', () => {
  still = !still;
  updatePreview();
});
reduced.addEventListener('change', () => {
  still = reduced.matches;
  updatePreview();
});

const copy = document.querySelector('#copy-code');
const statusText = copy.querySelector('span');
let feedbackTimer;
copy.addEventListener('click', async () => {
  const code = document.querySelector('.terminal > div:not([hidden]) code');
  try {
    await navigator.clipboard.writeText(code.textContent);
    statusText.textContent = '已复制';
  } catch {
    // Local HTTP previews may not have clipboard permission.
    window.getSelection().selectAllChildren(code);
    statusText.textContent = '请手动复制';
  }
  clearTimeout(feedbackTimer);
  feedbackTimer = setTimeout(() => { statusText.textContent = '复制'; }, 2500);
});

// Without JavaScript the main illustration and both sets of commands remain readable.
for (const toolbar of document.querySelectorAll('.toolbar')) {
  const buttons = toolbar.querySelectorAll('button[aria-controls]');
  function select(current) {
    for (const button of buttons) {
      button.setAttribute('aria-pressed', button === current);
      document.getElementById(button.getAttribute('aria-controls')).hidden = button !== current;
    }
    if (toolbar.contains(motion)) updatePreview();
    else statusText.textContent = '复制';
  }
  for (const button of buttons) button.addEventListener('click', () => select(button));
  select(buttons[0]);
  toolbar.hidden = false;
}
