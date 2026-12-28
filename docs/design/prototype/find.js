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
      { g: 'Papers', title: 'Coolblue, receipt 7712045', short: 'A receipt for a Bosch dishwasher, € 649,00. Under warranty until 2 November 2028.', sub: '€ 649,00 · 2 Nov · Receipts, Home', hay: 'coolblue receipt dishwasher bosch warranty' },
      { g: 'Papers', title: 'Bosch dishwasher, manual', short: 'The manual of the Bosch dishwasher.', sub: '4 Nov · Manuals, Home', hay: 'bosch dishwasher manual' },
      { g: 'Papers', title: 'Passport Noor', short: "Noor's passport. It runs out on 2 April 2027.", sub: 'Runs out 2 Apr 2027 · Personal', hay: 'noor passport' },
      { g: 'Money', title: 'Eneco, − € 142,10', short: 'Direct debit for the November bill. Matched to the bill in Papers.', sub: '8 Dec · Current account · Bill for November', hay: 'eneco energy' },
      { g: 'Money', title: 'Eneco, − € 139,80', short: 'Direct debit for the October bill. Matched to the bill in Papers.', sub: '8 Nov · Current account · Bill for October', hay: 'eneco energy' },
      { g: 'Money', title: 'Studio Vos, + € 1.210,00', short: 'Payment for invoice 2026-029. Matched to the invoice in Papers.', sub: '9 Dec · Business account · Invoice 2026-029', hay: 'studio vos invoice' },
      { g: 'Money', title: 'De Kleine Beer, − € 412,00', short: 'Direct debit for daycare in November. Matched to the monthly statement.', sub: '27 Nov · Current account · November', hay: 'kleine beer daycare noor' },
      { g: 'People and things', title: 'Eneco', sub: 'Energy supplier · Household', hay: 'eneco energy', facts: [['Customer number', '55 20 183'], ['Contract', 'Until 31 Dec 2026'], ['Usually', 'About € 147 a month'], ['With me', '11 bills, 11 payments, 14 mails']] },
      { g: 'People and things', title: 'Studio Vos', sub: 'Client · Business', hay: 'studio vos client invoice', facts: [['Contact', 'Sam, by mail'], ['This year', '3 invoices, € 4.840,00'], ['Open', 'Invoice 2026-031, due 31 Dec'], ['Pays', 'Usually within 3 weeks']] },
      { g: 'People and things', title: 'De Kleine Beer', sub: 'Daycare · Household', hay: 'kleine beer daycare noor', facts: [['For', 'Noor'], ['Contract', '2 days a week, until 31 Dec 2026'], ['Usually', '€ 412,00 a month'], ['Open', 'Renewal 2027, to sign']] },
      { g: 'People and things', title: 'Noor', sub: 'Family · Household', hay: 'noor child passport school daycare', facts: [['Passport', 'Runs out 2 Apr 2027'], ['ID card', 'Runs out 9 Jun 2031'], ['School', 'De Regenboog, group 5'], ['Daycare', 'De Kleine Beer'], ['With me', '31 papers, 48 mails']] },
      { g: 'People and things', title: 'Bosch dishwasher', sub: 'Appliance · Household', hay: 'bosch dishwasher warranty appliance coolblue', facts: [['Bought', '2 Nov 2026, Coolblue, € 649,00'], ['Under warranty until', '2 Nov 2028, 2 years by law'], ['Papers', 'Receipt, manual']] },
      { g: 'People and things', title: 'The car', sub: 'Thing · Household', hay: 'car inspection garage smit', facts: [['Inspection', 'Runs out 14 Feb 2027'], ['Garage', 'Garage Smit'], ['Insurance', 'Until 1 Jun 2027']] }
    ];
  }
  answers() {
    // each canned answer plays its steps, then its thinking, then the reply
    return {
      'How much did I spend on energy this year?': { figure: '€ 1.612,40', text: 'so far in 2026, over 11 Eneco bills. That is about € 147 a month, roughly € 9 a month more than last year.', sources: [['Papers', 'Eneco, bill for November'], ['Papers', 'Eneco, bill for October'], ['Money', 'Eneco, − € 142,10']],
        steps: ['Hid names before asking your AI', 'Searched papers for “energy bill 2026”: 11 found', 'Searched money for “Eneco”: 11 found', 'Added up the 11 bills'],
        thinking: 'The question is about this year, so only bills dated 2026 count. Papers has 11 Eneco bills for 2026 and Money has 11 matching direct debits, so nothing is missing. Last year the same 11 months came to about € 1.513.' },
      'And last year?': { figure: '€ 1.648,90', text: 'in 2025, over 12 Eneco bills. December was the highest, € 171,20.', sources: [['Papers', 'Eneco, contract 2026'], ['Papers', 'Eneco, bill for October']],
        steps: ['Hid names before asking your AI', 'Searched papers for “energy bill 2025”: 12 found', 'Added up the 12 bills'],
        thinking: 'This follows the question about energy, so “last year” means energy in 2025. All 12 bills are there.' },
      "When does Noor's passport run out?": { figure: '2 April 2027.', text: 'Renewing takes a few weeks at the municipality, and you need a new photo. There is a todo for it on Today.', sources: [['Papers', 'Passport Noor']],
        steps: ['Hid names before asking your AI', 'Searched papers for “passport”: 1 found', 'Read Passport Noor'],
        thinking: '' },
      'Is the dishwasher still under warranty?': { figure: 'Yes, until 2 November 2028.', text: 'You bought the Bosch dishwasher at Coolblue on 2 November 2026 for € 649,00. The receipt names no warranty of its own, so it is 2 years by law. Show the receipt when you report a fault.', sources: [['Papers', 'Coolblue, receipt 7712045'], ['Papers', 'Bosch dishwasher, manual']],
        steps: ['Hid names before asking your AI', 'Found “Bosch dishwasher” in what I know', 'Read Coolblue, receipt 7712045'],
        thinking: '' },
      'Did Studio Vos pay the last invoice?': { figure: 'Not yet.', text: 'Invoice 2026-031 for € 2.420,00 was sent on 1 December and is due on 31 December. The one before it, 2026-029, was paid on 9 December.', sources: [['Papers', 'Invoice 2026-031 to Studio Vos'], ['Money', 'Studio Vos, + € 1.210,00'], ['Mail', 'Studio Vos: Question about invoice 2026-031']],
        steps: ['Hid names before asking your AI', 'Searched papers for “Studio Vos invoice”: 2 found', 'Searched money for “Studio Vos”: 1 found', 'Read the mail from Studio Vos of 7 Dec'],
        thinking: 'The last invoice is 2026-031. Money has no payment for it yet, and it is not due until 31 December, so it is not late.' }
    };
  }
  firsts() { return ['How much did I spend on energy this year?', "When does Noor's passport run out?", 'Did Studio Vos pay the last invoice?']; }
  chats() {
    // the user's earlier chats, newest first: the five latest show, Show all unfolds the rest
    return [['How much did I spend on energy this year?', 'Today, 09:12'], ["When does Noor's passport run out?", 'Yesterday'], ['Did Studio Vos pay the last invoice?', '11 Dec'],
      ['When does the car need its inspection?', '9 Dec'], ['Is the dishwasher still under warranty?', '5 Dec'], ['What did daycare cost in November?', '3 Dec'], ['Which bills are still open?', '28 Nov'],
      ['How much VAT do I owe this quarter?', '21 Nov'], ['When did we last pay the water board?', '14 Nov']];
  }
  cur() { return { q: '', asked: null, turns: [], next: '', person: null, open: null, closing: false, all: false, area: 'Everything', ...__STATE__, _view: this.props.view, ...(this.state && this.state._view === this.props.view ? this.state : {}) }; }
  put(patch) { this.setState({ ...this.cur(), ...patch }); }
  close() { if (!this.cur().open) return; this.put({ closing: true }); setTimeout(() => this.put({ open: null, closing: false }), 240); }
  match(q) {
    // the prototype knows a few answers: a question that shares two or more words with one of them gets it
    const w = q.toLowerCase().replace(/[?'.,]/g, '').split(/\s+/);
    let best = null, score = 1;
    Object.keys(this.answers()).forEach((k) => { const kw = k.toLowerCase().replace(/[?'.,]/g, '').split(/\s+/); const n = w.filter((x) => x.length > 2 && kw.includes(x)).length; if (n > score) { score = n; best = k; } });
    return best || q;
  }
  turnSet(i, patch) { const turns = this.cur().turns.map((t, j) => (j === i ? { ...t, ...patch } : t)); this.put({ turns }); }
  play(i) {
    // steps appear one by one while the answer runs; Stop ends it before the next step
    const t = this.cur().turns[i]; if (!t || t.phase !== 'working') return;
    const a = this.answers()[t.q];
    const total = a ? a.steps.length : 2;
    if (t.shown < total) { setTimeout(() => { const now = this.cur().turns[i]; if (now && now.phase === 'working') { this.turnSet(i, { shown: now.shown + 1 }); this.play(i); } }, 800); return; }
    setTimeout(() => { const now = this.cur().turns[i]; if (now && now.phase === 'working') this.turnSet(i, { phase: 'done' }); }, 1300);
  }
  ask(q) {
    q = (q || '').trim(); if (!q) return;
    q = this.match(q);
    this.put({ q, asked: q, turns: [{ q, phase: 'working', shown: 0, how: false, think: false }], next: '', person: null });
    this.play(0);
  }
  askOn() {
    const s = this.cur(); const q0 = (s.next || '').trim(); if (!q0 || s.turns.some((t) => t.phase === 'working')) return;
    const q = this.match(q0);
    this.put({ turns: [...s.turns, { q, phase: 'working', shown: 0, how: false, think: false }], next: '' });
    this.play(this.cur().turns.length - 1);
  }
  stop() { const s = this.cur(); const i = s.turns.findIndex((t) => t.phase === 'working'); if (i >= 0) this.turnSet(i, { phase: 'stopped' }); }
  renderVals() {
    const night = this.props.nightShift ?? false;
    const s = this.cur();
    const stocks = { Everything: '#FFDDE4', Household: '#CFF3DD', Business: '#CFE6FF' }, sheets = { Everything: '#FFF6F7', Household: '#F3FCF6', Business: '#F3F9FF' };
    const strong = { Everything: '#FF6F91', Household: '#2FC27D', Business: '#4A9DFF' };
    const paper = night ? '#121750' : stocks[s.area], sheet = night ? '#1C2370' : sheets[s.area], ink = night ? '#FFDDE4' : '#1F2DBA';
    const href = (g) => ({ Mail: 'Mail', Papers: 'Papers', Money: 'Money' }[g] || 'Today') + ('__WIDE__' === 'yes' ? 'Wide' : '') + '.dc.html';
    const words = s.q.toLowerCase().split(/\s+/).filter(Boolean);
    const typing = words.length > 0 && !s.asked;
    const areaOf = (it) => (/Business|Tax savings| paid | due /.test(it.sub) ? 'Business' : 'Household');
    const hit = (it) => (s.area === 'Everything' || areaOf(it) === s.area) && words.every((w) => (it.title + ' ' + it.hay).toLowerCase().includes(w));
    const found = typing ? this.items().filter(hit) : [];
    const groups = ['People and things', 'Mail', 'Papers', 'Money'].map((g) => {
      const all = found.filter((it) => it.g === g);
      return { name: g, isPeople: g === 'People and things', isOther: g !== 'People and things', more: all.length > 3 ? 'and ' + (all.length - 3) + ' more' : '', hasMore: all.length > 3,
        rows: all.slice(0, 3).map((it) => ({ strip: s.area === 'Everything' ? strong[areaOf(it)] : 'transparent', title: it.title, sub: it.sub, href: href(g), ring: s.open === it.g + it.title ? ink : 'transparent', open: () => this.put({ open: it.g + it.title, closing: false }), isOpen: s.person === it.title, label: s.person === it.title ? 'Less' : 'What I know', facts: (it.facts || []).map(([k, v]) => ({ k, v })), toggle: () => this.put({ person: s.person === it.title ? null : it.title }) })) };
    }).filter((g) => g.rows.length);
    const op = s.open ? this.items().find((it) => it.g + it.title === s.open) : null;
    const known = this.answers();
    const pickQ = (q) => ({ q, ask: () => this.ask(q) });
    const working = s.turns.some((t) => t.phase === 'working');
    const turns = s.turns.map((t, i) => {
      const a = known[t.q];
      const steps = (a ? a.steps : ['Hid names before asking your AI', 'Searched mail, papers and money: nothing found']).slice(0, t.shown).map((line) => ({ line }));
      const thinking = a ? a.thinking : '';
      const run = t.phase === 'working', done = t.phase === 'done', stopped = t.phase === 'stopped';
      return {
        q: t.q, isWorking: run, isStopped: stopped, hasAnswer: done && !!a, noAnswer: done && !a,
        steps, showSteps: run || stopped || t.how, hasSteps: steps.length > 0,
        now: t.shown < (a ? a.steps.length : 2) ? 'Working…' : 'Thinking…',
        hasThinking: !!thinking && (t.shown >= (a ? a.steps.length : 2) || !run), thinking, isThink: t.think,
        thinkLabel: t.think ? 'Hide what I was thinking' : 'Show what I was thinking', toggleThink: () => this.turnSet(i, { think: !t.think }),
        howLabel: t.how ? 'Hide how I found this' : 'How I found this (' + steps.length + ' steps)', toggleHow: () => this.turnSet(i, { how: !t.how }),
        again: () => { this.turnSet(i, { phase: 'working', shown: 0 }); this.play(i); },
        figure: a ? a.figure : '', answer: a ? a.text : '', sources: a ? a.sources.map(([g, title]) => ({ label: title, where: g, paper: g === 'Papers', mail: g === 'Mail', money: g === 'Money', weight: s.open === g + title ? '600' : '400', open: () => this.put({ open: g + title, closing: false }) })) : []
      };
    });
    return {
      paper, sheet, ink, line: night ? 'rgba(255, 221, 228, .22)' : 'rgba(31, 45, 186, .18)', hlText: night ? '#FFF04D' : '#1F2DBA', hl: night ? '#3B45C4' : '#FFF04D', act: night ? '#FFDDE4' : '#1F2DBA', actText: night ? '#1C2370' : '#FFF6F7', iconLine: night ? '#FFF04D' : 'currentColor', iconOp: night ? '0' : '1', solidLine: night ? 'currentColor' : '#FFF04D', solidOp: night ? '1' : '0', bar: night ? '#FFDDE4' : '#1F2DBA', barText: night ? '#121750' : '#FFDDE4',
      topScroll: (e) => this.topScroll(e), shutMenu: (e) => { e.currentTarget.closest('details').open = false; }, hint: s.area === 'Everything' ? 'Find or ask' : 'Find in ' + s.area + ', or ask',
      areas: ['Everything', 'Household', 'Business'].map((label) => ({ longLabel: label === 'Everything' ? 'All areas' : label, strong: strong[label], weight: s.area === label ? 600 : 400, on: s.area === label, pick: () => this.put({ area: label }) })),
      q: s.q, type: (e) => this.put({ q: e.target.value, asked: null, turns: [], open: null }), key: (e) => { if (e.key === 'Enter') this.ask(this.cur().q); },
      clear: () => this.put({ q: '', asked: null, turns: [], person: null }), hasQ: s.q.length > 0,
      isEmpty: !s.q && !s.asked, isTyping: typing, groups, noHits: typing && groups.length === 0 && words.length < 2,
      canAsk: typing && words.length >= 2, askNow: () => this.ask(s.q), askLabel: s.q,
      tries: [{ q: 'eneco', go: () => this.put({ q: 'eneco', asked: null }) }, { q: 'noor', go: () => this.put({ q: 'noor', asked: null }) }, { q: 'studio vos', go: () => this.put({ q: 'studio vos', asked: null }) }],
      before: this.chats().slice(0, s.all ? 99 : 5).map(([q, when]) => ({ ...pickQ(q), when })), hasAll: !s.all && this.chats().length > 5,
      allLabel: 'Show all ' + this.chats().length + ' chats', showAll: () => this.put({ all: true }),
      backLabel: s.asked ? 'Chat' : 'Results',
      isOpen: !!op, openCls: s.closing ? 'a-slideout' : 'a-slidein', closeItem: () => this.close(),
      openGroup: op ? op.g : '', openTitle: op ? op.title : '', openShort: op ? (op.short || '') : '', openHref: op ? href(op.g) : '#', openGo: op ? 'Open in ' + op.g : '',
      openFacts: op ? op.sub.split(' · ').map((v) => ({ v })) : [],
      isAsked: !!s.asked, turns, isWorking: working, isIdle: !working,
      next: s.next, typeNext: (e) => this.put({ next: e.target.value }), keyNext: (e) => { if (e.key === 'Enter') this.askOn(); },
      askOn: () => this.askOn(), stop: () => this.stop()
    };
  }
}
