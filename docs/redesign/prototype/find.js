class Component extends DCLogic {
  items() {
    return [
      { g: 'Mail', title: 'Eneco: Your bill for November', short: 'The bill for November, € 142,10. It was paid by direct debit.', sub: '8 Dec · Household · put away', hay: 'eneco bill november energy' },
      { g: 'Mail', title: 'De Kleine Beer: Renewal 2027', short: 'The daycare contract for 2027 is ready to sign. Same days and hours, only the dates changed.', sub: '2 Dec · Household · needs you', hay: 'kleine beer daycare renewal contract 2027 noor' },
      { g: 'Mail', title: 'Studio Vos: Question about invoice 2026-031', short: 'They ask whether the hours for November can be split over two projects.', sub: '7 Dec · Business · needs you', hay: 'studio vos invoice question' },
      { g: 'Mail', title: 'De Regenboog: Weekly letter, group 5', short: 'The weekly letter. The museum trip is on 17 December, and Friday is a short day.', sub: '8 Dec · Household · for reading', hay: 'regenboog school weekly letter noor' },
      { g: 'Papers', title: 'Eneco, bill for November', short: 'A bill of € 142,10, dated 1 December. Paid on 8 December by direct debit.', sub: '€ 142,10 · Bills, Energy', hay: 'eneco bill november energy' },
      { g: 'Papers', title: 'Eneco, bill for October', short: 'A bill of € 139,80, dated 1 November. Paid on 8 November by direct debit.', sub: '€ 139,80 · Bills, Energy', hay: 'eneco bill october energy' },
      { g: 'Papers', title: 'Eneco, contract 2026', short: 'A one-year energy contract at a fixed price. It ends on 31 December 2026.', sub: 'Until 31 Dec 2026 · Contracts', hay: 'eneco contract energy' },
      { g: 'Papers', title: 'De Kleine Beer, renewal 2027', short: 'The daycare contract for 2027: two days a week, € 9,12 per hour, one month notice.', sub: 'From 1 Jan 2027 · Contracts, Daycare', hay: 'kleine beer daycare renewal contract noor' },
      { g: 'Papers', title: 'Invoice 2026-029 to Studio Vos', short: 'Your invoice of € 1.210,00. Paid on 9 December.', sub: '€ 1.210,00 · paid 9 Dec', hay: 'studio vos invoice' },
      { g: 'Papers', title: 'Invoice 2026-031 to Studio Vos', short: 'Your invoice of € 2.420,00, sent on 1 December. Due on 31 December, not paid yet.', sub: '€ 2.420,00 · due 31 Dec', hay: 'studio vos invoice' },
      { g: 'Papers', title: 'Passport Noor', short: "Noor's passport. It runs out on 18 April 2027.", sub: 'Runs out 18 Apr 2027 · Letters', hay: 'noor passport' },
      { g: 'Money', title: 'Eneco, − € 142,10', short: 'Direct debit for the November bill. Matched to the bill in Papers.', sub: '8 Dec · Current account · Bill for November', hay: 'eneco energy' },
      { g: 'Money', title: 'Eneco, − € 139,80', short: 'Direct debit for the October bill. Matched to the bill in Papers.', sub: '8 Nov · Current account · Bill for October', hay: 'eneco energy' },
      { g: 'Money', title: 'Studio Vos, + € 1.210,00', short: 'Payment for invoice 2026-029. Matched to the invoice in Papers.', sub: '9 Dec · Business account · Invoice 2026-029', hay: 'studio vos invoice' },
      { g: 'Money', title: 'De Kleine Beer, − € 412,00', short: 'Direct debit for daycare in November. Matched to the monthly statement.', sub: '27 Nov · Current account · November', hay: 'kleine beer daycare noor' },
      { g: 'People and things', title: 'Eneco', sub: 'Energy supplier · Household', hay: 'eneco energy', facts: [['Customer number', '55 20 183'], ['Contract', 'Until 31 Dec 2026'], ['Usually', 'About € 147 a month'], ['With me', '11 bills, 11 payments, 14 mails']] },
      { g: 'People and things', title: 'Studio Vos', sub: 'Client · Business', hay: 'studio vos client invoice', facts: [['Contact', 'Sam, by mail'], ['This year', '3 invoices, € 4.840,00'], ['Open', 'Invoice 2026-031, due 31 Dec'], ['Pays', 'Usually within 3 weeks']] },
      { g: 'People and things', title: 'De Kleine Beer', sub: 'Daycare · Household', hay: 'kleine beer daycare noor', facts: [['For', 'Noor'], ['Contract', '2 days a week, until 31 Dec 2026'], ['Usually', '€ 412,00 a month'], ['Open', 'Renewal 2027, to sign']] },
      { g: 'People and things', title: 'Noor', sub: 'Family · Household', hay: 'noor child passport school daycare', facts: [['Passport', 'Runs out 18 Apr 2027'], ['School', 'De Regenboog, group 5'], ['Daycare', 'De Kleine Beer'], ['With me', '31 papers, 48 mails']] },
      { g: 'People and things', title: 'The car', sub: 'Thing · Household', hay: 'car inspection garage smit', facts: [['Inspection', 'Runs out 14 Feb 2027'], ['Garage', 'Garage Smit'], ['Insurance', 'Until 1 Jun 2027']] }
    ];
  }
  answers() {
    return {
      'How much did I spend on energy this year?': { figure: '€ 1.612,40', text: 'so far in 2026, over 11 Eneco bills. That is about € 147 a month, roughly € 9 a month more than last year.', sources: [['11 bills, in Papers under Bills, Energy', 'Papers'], ['11 direct debits to Eneco, in Money', 'Money']] },
      "When does Noor's passport run out?": { figure: '18 April 2027.', text: 'Renewing takes about a week at the municipality, and you need a new photo. I will put a card on Today in March.', sources: [['Passport Noor, in Papers', 'Papers']] },
      'Did Studio Vos pay the last invoice?': { figure: 'Not yet.', text: 'Invoice 2026-031 for € 2.420,00 was sent on 1 December and is due on 31 December. The one before it, 2026-029, was paid on 9 December.', sources: [['Invoice 2026-031 to Studio Vos, in Papers', 'Papers'], ['Payment of € 1.210,00 on 9 Dec, in Money', 'Money'], ['Mail from Studio Vos, 7 Dec', 'Mail']] }
    };
  }
  cur() { return { q: '', asked: null, thinking: false, person: null, open: null, closing: false, ...__STATE__, _view: this.props.view, ...(this.state && this.state._view === this.props.view ? this.state : {}) }; }
  put(patch) { this.setState({ ...this.cur(), ...patch }); }
  close() { if (!this.cur().open) return; this.put({ closing: true }); setTimeout(() => this.put({ open: null, closing: false }), 240); }
  ask(q) {
    q = (q || '').trim(); if (!q) return;
    // the prototype knows three answers: a question that shares two or more words with one of them gets it
    const w = q.toLowerCase().replace(/[?'.,]/g, '').split(/\s+/);
    let best = null, score = 1;
    Object.keys(this.answers()).forEach((k) => { const kw = k.toLowerCase().replace(/[?'.,]/g, '').split(/\s+/); const n = w.filter((x) => x.length > 2 && kw.includes(x)).length; if (n > score) { score = n; best = k; } });
    if (best) q = best;
    this.put({ q, asked: q, thinking: true, person: null });
    setTimeout(() => this.put({ thinking: false }), 1100);
  }
  renderVals() {
    const night = this.props.nightShift ?? false;
    const s = this.cur();
    const paper = night ? '#121750' : '#FFDDE4', sheet = night ? '#1C2370' : '#FFF6F7', ink = night ? '#FFDDE4' : '#1F2DBA';
    const href = (g) => ({ Mail: 'Mail', Papers: 'Papers', Money: 'Money' }[g] || 'Today') + ('__WIDE__' === 'yes' ? 'Wide' : '') + '.dc.html';
    const words = s.q.toLowerCase().split(/\s+/).filter(Boolean);
    const typing = words.length > 0 && !s.asked;
    const hit = (it) => words.every((w) => (it.title + ' ' + it.hay).toLowerCase().includes(w));
    const found = typing ? this.items().filter(hit) : [];
    const groups = ['People and things', 'Mail', 'Papers', 'Money'].map((g) => {
      const all = found.filter((it) => it.g === g);
      return { name: g, isPeople: g === 'People and things', isOther: g !== 'People and things', more: all.length > 3 ? 'and ' + (all.length - 3) + ' more' : '', hasMore: all.length > 3,
        rows: all.slice(0, 3).map((it) => ({ strip: /Business|Tax savings| paid | due /.test(it.sub) ? '#4A9DFF' : '#2FC27D', title: it.title, sub: it.sub, href: href(g), ring: s.open === it.g + it.title ? ink : 'transparent', open: () => this.put({ open: it.g + it.title, closing: false }), isOpen: s.person === it.title, label: s.person === it.title ? 'Less' : 'What I know', facts: (it.facts || []).map(([k, v]) => ({ k, v })), toggle: () => this.put({ person: s.person === it.title ? null : it.title }) })) };
    }).filter((g) => g.rows.length);
    const op = s.open ? this.items().find((it) => it.g + it.title === s.open) : null;
    const known = this.answers();
    const a = s.asked ? known[s.asked] : null;
    const pickQ = (q) => ({ q, ask: () => this.ask(q) });
    return {
      paper, sheet, ink, hlText: '#1F2DBA', bar: night ? '#FFDDE4' : '#1F2DBA', barText: night ? '#121750' : '#FFDDE4',
      q: s.q, type: (e) => this.put({ q: e.target.value, asked: null, thinking: false, open: null }), key: (e) => { if (e.key === 'Enter') this.ask(this.cur().q); },
      clear: () => this.put({ q: '', asked: null, thinking: false, person: null }), hasQ: s.q.length > 0,
      isEmpty: !s.q && !s.asked, isTyping: typing, groups, noHits: typing && groups.length === 0 && words.length < 2,
      canAsk: typing && words.length >= 2, askNow: () => this.ask(s.q), askLabel: s.q,
      tries: [{ q: 'eneco', go: () => this.put({ q: 'eneco', asked: null }) }, { q: 'noor', go: () => this.put({ q: 'noor', asked: null }) }, { q: 'studio vos', go: () => this.put({ q: 'studio vos', asked: null }) }],
      before: Object.keys(known).map(pickQ),
      isOpen: !!op, openCls: s.closing ? 'a-slideout' : 'a-slidein', closeItem: () => this.close(),
      openGroup: op ? op.g : '', openTitle: op ? op.title : '', openShort: op ? (op.short || '') : '', openHref: op ? href(op.g) : '#', openGo: op ? 'Open in ' + op.g : '',
      openFacts: op ? op.sub.split(' · ').map((v) => ({ v })) : [],
      isAsked: !!s.asked, asked: s.asked || '', isThinking: s.thinking, hasAnswer: !!s.asked && !s.thinking && !!a, noAnswer: !!s.asked && !s.thinking && !a,
      figure: a ? a.figure : '', answer: a ? a.text : '', sources: a ? a.sources.map(([label, g]) => ({ label, href: href(g) })) : []
    };
  }
}
