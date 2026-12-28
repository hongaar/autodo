  topScroll(e) {
    // the phone's top row leaves with the page and comes back as soon as you scroll up
    const el = e.currentTarget, row = el.querySelector('[data-top]');
    if (!row || e.target !== el) return;
    const y = Math.max(0, el.scrollTop), was = this.topWas || 0;
    if (Math.abs(y - was) < 6 && y > 0) return;
    row.style.transform = y > was && y > row.offsetHeight ? 'translateY(-100%)' : 'none';
    this.topWas = y;
  }
