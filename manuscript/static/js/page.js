// The manuscript page: full-size figures, copy buttons, the section navigation's
// current section, scroll to top (after the Academic Project Page Template) and the
// colour mode. No dependencies; works from disk.
{
  const root = document.documentElement;
  const theme = document.querySelector('button.theme');
  const modes = ['auto', 'light', 'dark'];
  const setMode = mode => {
    if (mode === 'auto') delete root.dataset.theme; else root.dataset.theme = mode;
    theme.textContent = `Colours: ${mode}`;
    try { localStorage.setItem('theme', mode); } catch (e) { /* storage may be off for file:// pages */ }
  };
  let stored = null;
  try { stored = localStorage.getItem('theme'); } catch (e) { /* as above */ }
  setMode(modes.includes(stored) ? stored : 'auto');
  theme.addEventListener('click', () => {
    setMode(modes[(modes.indexOf(theme.textContent.split(' ')[1]) + 1) % modes.length]);
  });

  const lb = document.getElementById('lb');
  const pic = lb.querySelector('img');
  const cap = lb.querySelector('.bar p');
  document.addEventListener('click', e => {
    const a = e.target.closest('a.zoom');
    if (!a || typeof lb.showModal !== 'function') return;
    e.preventDefault();
    pic.src = a.getAttribute('href');
    pic.alt = a.dataset.t;
    cap.textContent = a.dataset.t;
    lb.showModal();
    lb.querySelector('.pic').scrollTo(0, 0);
  });
  lb.addEventListener('click', e => {
    if (e.target === lb || e.target.classList.contains('pic') || e.target.closest('.x')) lb.close();
  });

  for (const b of document.querySelectorAll('button.copy')) {
    b.addEventListener('click', () => {
      const text = b.nextElementSibling.innerText;
      Promise.resolve().then(() => navigator.clipboard.writeText(text)).then(() => {
        b.textContent = 'Copied';
        b.classList.add('copied');
        setTimeout(() => { b.textContent = 'Copy'; b.classList.remove('copied'); }, 2000);
      }, () => { b.textContent = 'Copy failed: select the text'; });
    });
  }

  const up = document.querySelector('.scroll-to-top');
  up.addEventListener('click', () => window.scrollTo({ top: 0 }));
  const onScroll = () => up.classList.toggle('visible', window.scrollY > 600);
  window.addEventListener('scroll', onScroll, { passive: true });
  onScroll();

  const links = new Map([...document.querySelectorAll('nav.toc a')].map(a => [a.getAttribute('href').slice(1), a]));
  let current = null;
  const spy = new IntersectionObserver(entries => {
    for (const e of entries) {
      const a = e.isIntersecting && links.get(e.target.dataset.nav);
      if (a && a !== current) {
        if (current) current.removeAttribute('aria-current');
        a.setAttribute('aria-current', 'location');
        current = a;
      }
    }
  }, { rootMargin: '-30% 0px -65% 0px' });
  for (const s of document.querySelectorAll('[data-nav]')) spy.observe(s);
}
