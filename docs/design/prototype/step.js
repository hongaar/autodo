  // A step's words and what it offers: a site from the mail, a value to copy, a call, a paper (step-actions).
  step(x, i, s) {
    const d = typeof x === 'string' ? { t: x } : x;
    const act = (kind, label, title, more) => ({ label, title: title || '', out: kind === 'out', inside: kind === 'in', copies: kind === 'copy', cls: '', copy: () => {}, ...more });
    const acts = [];
    if (d.site) acts.push(act('out', 'Open ' + d.site, 'Opens ' + d.site));
    if (d.copy) acts.push(act('copy', s.copied === d.copy ? 'Copied' : 'Copy ' + d.copy, '', { cls: s.copied === d.copy ? 'a-pop' : '', copy: () => { try { navigator.clipboard.writeText(d.copy).catch(() => {}); } catch (e) {} this.put({ copied: d.copy }); } }));
    if (d.call) acts.push(act('out', 'Call ' + d.call, 'Calls ' + d.call));
    if (d.paper) acts.push(act('in', 'Open ' + d.paper));
    return { n: (i + 1) + '.', text: d.t, acts, has: acts.length > 0, warn: d.other ? 'The mail came from ' + d.other + '.' : '' };
  }
