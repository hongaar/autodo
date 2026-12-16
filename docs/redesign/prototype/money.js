class Component extends DCLogic {
  accounts() {
    return [
      { id: 'cur', area: 'Household', name: 'Current account', sub: 'Fakebank · ends in 4821', bal: 3412.18, change: 140 },
      { id: 'sav', area: 'Household', name: 'Savings', sub: 'Fakebank · ends in 0937', bal: 21500, change: 300 },
      { id: 'inv', area: 'Household', name: 'Investments', sub: 'Broker Noord · value yesterday', bal: 14200, change: 200 },
      { id: 'biz', area: 'Business', name: 'Business account', sub: 'Fakebank · ends in 7702', bal: 7914.02, change: 180 },
      { id: 'tax', area: 'Business', name: 'Tax savings', sub: 'Fakebank · ends in 7710', bal: 1284, change: 300 }
    ];
  }
  moves() {
    return [
      { id: 'vos', area: 'Business', acc: 'biz', who: 'Studio Vos', date: '9 Dec', amt: 1210, state: 'matched', what: 'Invoice 2026-029', why: 'Invoice 2026-029 to Studio Vos. Same amount, and they put the invoice number in the description.', paper: 'Invoice 2026-029 to Studio Vos, in Papers', says: 'Invoice 2026-029', filed: 'Business, Income, Studio Vos.' },
      { id: 'eneco', area: 'Household', acc: 'cur', who: 'Eneco', date: '8 Dec', amt: -142.1, state: 'matched', what: 'Bill for November', why: 'The Eneco bill for November. Same amount, and the bill said it would be collected around this date.', paper: 'Eneco, bill for November, in Papers', says: 'Direct debit, customer 55 20 183', filed: 'Household, Energy.' },
      { id: 'kantoor', area: 'Business', acc: 'biz', who: 'Kantoorhal', date: '8 Dec', amt: -64.9, state: 'matched', what: 'Receipt 48213', why: 'Receipt 48213 from the order confirmation. Same amount, same day.', paper: 'Kantoorhal, receipt 48213, in Papers', says: 'Card payment, order 48213', filed: 'Business, Costs, Office. VAT € 11,26 counts for this quarter.' },
      { id: 'druk', area: 'Business', acc: 'biz', who: 'Drukwerkdeal', date: '8 Dec', amt: -121, state: 'matched', what: 'Receipt DD-7731', why: 'Receipt DD-7731 from their mail. Same amount, same day.', paper: 'Drukwerkdeal, receipt DD-7731, in Papers', says: 'Card payment, DD-7731', filed: 'Business, Costs, Print. VAT € 21,00 counts for this quarter.' },
      { id: 'transip', area: 'Business', acc: 'biz', who: 'Transip', date: '8 Dec', amt: -9.68, state: 'matched', what: 'Invoice December', why: 'Their invoice for December. Same amount.', paper: 'Transip, invoice December, in Papers', says: 'Card payment, hosting', filed: 'Business, Costs, Software.' },
      { id: 'ns', area: 'Business', acc: 'biz', who: 'NS', date: '8 Dec', amt: -27.4, state: 'matched', what: 'Ticket to a client', why: 'The ticket in your NS mail of the same day.', paper: 'NS, ticket 8 Dec, in Papers', says: 'Card payment, e-ticket', filed: 'Business, Costs, Travel.' },
      { id: 'bakker', area: null, acc: 'cur', who: 'Bakker Dakwerken', date: '7 Dec', amt: -240, state: 'needs', what: 'Home or business?', why: 'A gutter repair, invoice 1182, paid from the current account. It is not in any books yet.', card: '€240 to Bakker Dakwerken', says: 'Gutter repair, invoice 1182', filed: 'Not put anywhere yet. It waits for your answer.' },
      { id: 'linde', area: 'Household', acc: 'cur', who: 'Tandartspraktijk Linde', date: '7 Dec', amt: -86.4, state: 'maybe', what: '', why: 'One bill has the same amount and a date close by, but the bank only says "Linde". Is it this one?', says: 'Payment 3391', filed: 'Household. It goes with its bill once you say so.', maybe: ['p3391'] },
      { id: 'parkeren', area: 'Household', acc: 'cur', who: 'Gemeente Utrecht', date: '6 Dec', amt: -45, state: 'maybe', what: '', why: 'Two papers have this amount and a date close by. Which one did this pay?', says: 'Parking permit', filed: 'Household. It goes with its paper once you say which.', maybe: ['p-permit', 'p-fine'] },
      { id: 'coolblue', area: 'Business', acc: 'biz', who: 'Coolblue', date: '5 Dec', amt: -349, state: 'nopaper', what: 'No paper yet', why: 'No paper yet. Your business books need one for this payment. If you have it, link it.', says: 'Order 7718823', filed: 'Business. No folder yet.' },
      { id: 'spotify', area: 'Household', acc: 'cur', who: 'Spotify', date: '3 Dec', amt: -17.99, state: 'none', what: 'Family plan, every month · New', why: 'No paper needed. It comes back every month: Spotify, family plan, in Comes back.', says: 'Spotify P2F8C1', filed: 'Household, Subscriptions.' },
      { id: 'groen', area: 'Household', acc: 'cur', who: 'Supermarkt Groen', date: '7 Dec', amt: -58.12, state: 'none', what: 'Groceries', why: 'No paper needed. Groceries do not need a receipt.', says: 'Card payment', filed: 'Household, Groceries.' },
      { id: 'salary', area: 'Household', acc: 'cur', who: 'Noord Onderwijs', date: '25 Nov', amt: 2950, state: 'matched', what: 'Salary November', why: 'The payslip for November. Same net amount.', paper: 'Payslip November, in Papers', says: 'Salary 11-2026', filed: 'Household, Income, Salary.' }
    ];
  }
  /** What comes back (#14): found in payments without AI, or from a filed contract. per: month | quarter | year. */
  subs() {
    return [
      { id: 'beer', area: 'Household', who: 'De Kleine Beer', what: 'Daycare', per: 'month', amt: 412, next: '27 Dec', since: 'January 2026', times: 11, about: 'Noor', paper: 'De Kleine Beer, renewal 2027', renews: '1 Jan 2028', cancel: '1 Dec 2027', from: 'your contract', pays: [['27 Nov', 412], ['27 Oct', 412], ['26 Sep', 412], ['27 Aug', 412]] },
      { id: 'allianz', area: 'Household', who: 'Allianz', what: 'Car insurance', per: 'year', amt: 612, next: '10 Feb', since: 'February 2024', times: 3, about: 'Family car', paper: 'Allianz, car policy 2026', renews: '10 Feb 2027', cancel: '10 Jan 2027', from: 'your policy', todo: 'Decide on renewal: Allianz, car insurance', todoWhy: 'It renews on 10 February for another year. You can cancel until 10 January.', pays: [['10 Feb 2026', 612], ['10 Feb 2025', 589], ['10 Feb 2024', 571]] },
      { id: 'eneco', area: 'Household', who: 'Eneco', what: 'Energy', per: 'month', amt: 142.1, next: '8 Jan', since: 'February 2025', times: 23, about: 'Home', paper: 'Eneco, energy contract 2025', renews: '', cancel: '', from: '', todo: 'Compare offers: Eneco, energy', todoWhy: 'Your fixed price ends on 1 February. After that it runs on monthly at their variable price.', contract: { kind: 'Energy', fixed: '1 Feb 2027', notice: '30 days', after: 'Runs on monthly, variable price' }, pays: [['8 Dec', 142.1], ['8 Nov', 142.1], ['8 Oct', 142.1], ['8 Sep', 142.1]] },
      { id: 'vodafone', area: 'Household', who: 'Vodafone', what: 'Phone plan', per: 'month', amt: 25, next: '22 Dec', since: 'April 2025', times: 20, about: 'Sam', paper: 'Vodafone, contract with phone 2025', renews: '', cancel: '', from: '', contract: { kind: 'Phone', fixed: '22 Apr 2027', notice: '1 month', after: 'Runs on monthly', device: '22 Apr 2027' }, pays: [['22 Nov', 25], ['22 Oct', 25], ['22 Sep', 25], ['22 Aug', 25]] },
      { id: 'ziggo', area: 'Household', who: 'Ziggo', what: 'Internet and TV', per: 'month', amt: 61.5, next: '28 Dec', since: 'March 2023', times: 45, about: 'Home', paper: 'Ziggo, contract 2023', renews: '', cancel: '', from: '', contract: { kind: 'Internet and TV', fixed: '', ended: '1 Mar 2024', notice: '1 month', after: 'Runs on monthly' }, pays: [['28 Nov', 61.5], ['28 Oct', 61.5], ['28 Sep', 61.5], ['28 Aug', 61.5]] },
      { id: 'spotify', area: 'Household', who: 'Spotify', what: 'Family plan', per: 'month', amt: 17.99, next: '3 Jan', since: 'October 2026', times: 3, isNew: true, about: '', paper: null, renews: '', cancel: '', from: '', todo: 'New subscription: Spotify. Keep it?', todoWhy: 'I saw it for the first time: € 17,99 every month since October.', pays: [['3 Dec', 17.99], ['3 Nov', 17.99], ['3 Oct', 17.99]] },
      { id: 'netflix', area: 'Household', who: 'Netflix', what: 'Streaming', per: 'month', amt: 13.99, was: 11.99, next: '18 Dec', since: 'October 2025', times: 14, about: '', paper: null, renews: '', cancel: '', from: '', card: 'Netflix went up from € 11,99 to € 13,99 a month', pays: [['18 Nov', 13.99], ['18 Oct', 11.99], ['18 Sep', 11.99], ['18 Aug', 11.99]] },
      { id: 'adobe', area: 'Business', who: 'Adobe', what: 'Creative Cloud', per: 'month', amt: 72.6, next: '1 Jan', since: 'February 2024', times: 34, about: '', paper: 'Adobe, invoice December', renews: '', cancel: '', from: '', pays: [['1 Dec', 72.6], ['1 Nov', 72.6], ['1 Oct', 72.6], ['1 Sep', 72.6]] },
      { id: 'transip', area: 'Business', who: 'Transip', what: 'Hosting', per: 'month', amt: 9.68, next: '8 Jan', since: 'June 2024', times: 19, about: '', paper: 'Transip, invoice December', renews: '', cancel: '', from: '', pays: [['8 Dec', 9.68], ['8 Nov', 9.68], ['8 Oct', 9.68], ['8 Sep', 9.68]] }
    ];
  }
  /** A subscription opened: In short, its card or todo, Dates, For, Payments, Related, and what you can say. */
  subVals(s, eur) {
    const o = s.sub ? this.subs().find((x) => x.id === s.sub) : null;
    if (!o) return { isSub: false };
    const said = s.said[o.id];
    const every = { month: 'Every month', quarter: 'Every quarter', year: 'Every year' }[o.per];
    const why = said && said.kind === 'not' ? 'Not a subscription, because you said so. I won’t suggest ' + o.who + ' again.'
      : said && said.kind === 'stopped' ? 'Stopped, because you said so. I’ll tell you if ' + o.who + ' takes money again.'
      : o.isNew ? 'New. I saw ' + o.who + ' take ' + eur(o.amt) + ' every month since ' + o.since + ', ' + o.times + ' times so far.'
      : o.was ? o.who + ' took ' + eur(o.amt) + ' on the 18th, ' + o.times + ' times since ' + o.since + '. It went up from ' + eur(o.was) + ' in November.'
      : o.contract && o.contract.fixed ? 'From your contract, ' + o.paper + '. The price is fixed until ' + o.contract.fixed + ', then it runs on monthly.'
      : o.contract ? 'From your contract, ' + o.paper + '. Its fixed term ended on ' + o.contract.ended + '; since then it runs on monthly.'
      : o.paper && o.cancel ? 'From ' + o.from + ', ' + o.paper + '. It renews on ' + o.renews + ' and you can cancel until ' + o.cancel + '.'
      : o.who + ' took about ' + eur(o.amt) + ' ' + every.toLowerCase() + ', ' + o.times + ' times since ' + o.since + '.';
    const d = s.dates[o.id] || { renews: o.renews, cancel: o.cancel, from: o.from };
    const ask = !said && (o.card || o.todo);
    const answered = s.answeredSub[o.id];
    return {
      isSub: true, subWho: o.who + ', ' + o.what.toLowerCase(), subAmt: eur(o.amt), subPer: { month: 'a month', quarter: 'a quarter', year: 'a year' }[o.per],
      subMeta: every + ' · ' + o.area + (o.isNew ? ' · New' : ''), subWhy: why,
      subAsk: !!ask && !answered, subAskDone: !!answered, subAskSaid: answered || '', undoSubAsk: () => { const a = { ...s.answeredSub }; delete a[o.id]; this.put({ answeredSub: a }); },
      subAskHead: o.card ? 'On Today' : 'A todo for you', subQ: o.card || o.todo || '', subQWhy: o.card ? 'It costs € 24,00 more a year. Keep it, or cancel it with them?' : (o.todoWhy || ''),
      subAnswers: o.contract && o.todo ? [['Done', 'Done. Switching? The new supplier cancels ' + o.who + ' for you; I’ll see when the payments stop.']].map(([label, said2]) => ({ label, pick: () => this.put({ answeredSub: { ...s.answeredSub, [o.id]: said2 } }) })) : (o.card || o.todo) ? [['Keep it', 'Kept. I won’t ask about ' + o.who + ' again until something changes.'], ['I’ll cancel it', 'Noted. Cancel it with ' + o.who + ' yourself; I’ll see when the payments stop.']].map(([label, said2]) => ({ label, pick: () => this.put({ answeredSub: { ...s.answeredSub, [o.id]: said2 } }) })) : [],
      hasDates: !!(d.renews || d.cancel), dateRows: [['Renews on', d.renews || 'Not known'], ['Cancel by', d.cancel || 'Not known']].map(([k, v]) => ({ k, v })),
      datesFrom: d.from ? 'From ' + d.from + '.' : (d.renews || d.cancel) ? 'You set these.' : 'I don’t know these yet.',
      datesNote: o.per === 'month' && !o.isNew ? 'A monthly plan gets no todo for these dates.' : (d.cancel ? 'A todo comes 30 days before Cancel by.' : 'A todo comes 14 days before it renews.'),
      noDates: !(d.renews || d.cancel), dating: !!s.dating, notDating: !s.dating,
      startDates: () => this.put({ dating: true }), stopDates: () => this.put({ dating: false }),
      saveDates: () => this.put({ dating: false, dates: { ...s.dates, [o.id]: { renews: '22 Apr 2027', cancel: '22 Mar 2027', from: '' } } }),
      ...this.contractVals(o, s),
      hasAbout: !!o.about, about: o.about, aboutKind: o.about === 'Family car' ? 'car' : o.about === 'Home' ? 'house' : 'person',
      payRows: o.pays.map(([date, a]) => ({ date, amt: eur(-a, true), up: o.was && a > o.was })),
      subPaper: o.paper ? [{ label: o.paper, where: 'Papers', paper: true, mail: false, money: false, reply: false, plain: false, out: false, inside: true }] : [], hasSubPaper: !!o.paper,
      subOpen: !said, subSaid: said ? said.text : '', subWord: said ? ({ not: 'Noted', stopped: 'Stopped' })[said.kind] : '', subDone: !!said,
      notSub: () => this.put({ said: { ...s.said, [o.id]: { kind: 'not', text: o.who + ' is not a subscription. It leaves Comes back.' } } }),
      stopSub: () => this.put({ said: { ...s.said, [o.id]: { kind: 'stopped', text: o.who + ' has stopped. It leaves Comes back.' } } }),
      undoSub: () => { const x = { ...s.said }; delete x[o.id]; this.put({ said: x }); },
      subFiled: o.area + '. Its payments stay in In and out.'
    };
  }
  /** The contract behind an energy, phone or internet plan (#18): its terms, when a todo comes, and changing them. */
  contractVals(o, s) {
    const c = o.contract ? { ...o.contract, ...(s.terms[o.id] || {}) } : null;
    if (!c) return { hasContract: false, noContract: true, contractRows: [], contractNote: '', termsOpen: false, termsShut: true };
    const rows = [['Kind', c.kind], ['Fixed until', c.fixed || 'Ended ' + c.ended], ['Notice', c.notice], ['After that', c.after], ['Phone paid off', c.device]].filter(([, v]) => v);
    const note = c.fixed
      ? 'A todo to compare offers comes 60 days before ' + c.fixed.replace(/ \d{4}$/, '') + (c.device ? ', and one 30 days before the phone is paid off: a SIM-only plan may be cheaper.' : '.')
      : c.kind === 'Energy' ? 'It runs on monthly, so a todo to compare offers comes once a year.' : 'It runs on monthly. You can switch any month, with ' + c.notice + '’s notice.';
    return {
      hasContract: true, noContract: false, contractRows: rows.map(([k, v]) => ({ k, v })),
      contractFrom: s.terms[o.id] ? 'You changed these.' : 'From ' + o.paper + '.', contractNote: note,
      termsOpen: !!s.terming, termsShut: !s.terming, termFixed: c.fixed || '', termNotice: c.notice, termDevice: c.device || '', isPhone: c.kind === 'Phone',
      startTerms: () => this.put({ terming: true }), stopTerms: () => this.put({ terming: false }),
      saveTerms: () => this.put({ terming: false, terms: { ...s.terms, [o.id]: { notice: '1 month' } } })
    };
  }
  papers() {
    return [
      { id: 'p3391', title: 'Tandartspraktijk Linde, invoice 3391', short: 'Invoice 3391', amt: 86.4, date: '1 Dec', area: 'Household' },
      { id: 'p-permit', title: 'Gemeente Utrecht, parking permit 2027', short: 'Parking permit 2027', amt: 45, date: '28 Nov', area: 'Household' },
      { id: 'p-fine', title: 'Gemeente Utrecht, parking fine 4410', short: 'Parking fine 4410', amt: 45, date: '2 Dec', area: 'Household' },
      { id: 'p-cool', title: 'Coolblue, invoice 7718823', short: 'Invoice 7718823', amt: 349, date: '4 Dec', area: 'Business' },
      { id: 'p-horn', title: 'Hornbach, receipt 5521', short: 'Receipt 5521', amt: 47.95, date: '30 Nov', area: 'Household' },
      { id: 'p-adobe', title: 'Adobe, invoice December', short: 'Invoice December', amt: 72.6, date: '1 Dec', area: 'Business' },
      { id: 'p-beer', title: 'De Kleine Beer, December', short: 'December', amt: 412, date: '1 Dec', area: 'Household' }
    ];
  }
  /** What a press made of a payment: { kind: 'confirmed'|'linked', paper } or { kind: 'dismissed', papers }. */
  fate(m, s) {
    const d = s.decided[m.id];
    if (!d) return { state: m.state, what: m.what, paper: m.paper, maybe: m.maybe || [] };
    const p = this.papers().find((x) => x.id === d.paper);
    if (d.kind === 'confirmed' || d.kind === 'linked') return { state: 'matched', what: p.short, paper: p.title + ', in Papers', maybe: [] };
    const left = (m.maybe || []).filter((id) => !d.gone.includes(id));
    return { state: left.length ? 'maybe' : 'nopaper', what: left.length ? '' : 'No paper yet', paper: null, maybe: left };
  }
  decide(m, kind, paper) {
    const s = this.cur();
    const before = s.decided[m.id];
    const gone = kind === 'dismissed' ? [...((before && before.gone) || []), paper] : [];
    const said = { confirmed: 'Matched with ', linked: 'Linked to ', dismissed: 'Not ' }[kind] + this.papers().find((x) => x.id === paper).title + '.';
    this.put({ decided: { ...s.decided, [m.id]: { kind, paper, gone, said, prev: before || null } }, linking: false, filter: '' });
  }
  undo(m) {
    const s = this.cur();
    const d = s.decided[m.id];
    const decided = { ...s.decided };
    if (d && d.prev) decided[m.id] = d.prev; else delete decided[m.id];
    this.put({ decided });
  }
  cur() { return { area: 'Everything', line: null, acc: null, accOpen: false, open: null, sub: null, said: {}, dates: {}, terms: {}, terming: false, answeredSub: {}, dating: false, closing: false, flip: 0, answered: {}, decided: {}, linking: false, filter: '', ...__STATE__, _view: this.props.view, ...(this.state && this.state._view === this.props.view ? this.state : {}) }; }
  put(patch) { this.setState({ ...this.cur(), ...patch }); }
  after(ms, fn) { setTimeout(fn, ms); }
  close() { const c = this.cur(); if (!c.open && !c.sub) return; this.put({ closing: true }); this.after(240, () => this.put({ open: null, sub: null, dating: false, terming: false, closing: false })); }
  /** The opened payment's matches: Could it be? with Confirm and Not this, and Link a paper with its picker (#246). */
  sheetVals(open, s, eur) {
    if (!open) return { openWhy: '', hasMaybe: false, maybeRows: [], canLink: false, linking: false, pickRows: [], pickEmpty: false, sheetDone: false };
    const f = this.fate(open, s);
    const d = s.decided[open.id];
    const meta = (p) => p.date + ' · ' + eur(p.amt) + ' · ' + p.area;
    const maybeRows = f.maybe.map((id) => this.papers().find((x) => x.id === id)).map((p) => ({ title: p.title, meta: meta(p), confirm: () => this.decide(open, 'confirmed', p.id), not: () => this.decide(open, 'dismissed', p.id) }));
    const amt = Math.abs(open.amt), q = (s.filter || '').toLowerCase();
    const picks = this.papers().filter((p) => !f.maybe.includes(p.id) && !Object.values(s.decided).some((x) => x.kind !== 'dismissed' && x.paper === p.id) && (!q || p.title.toLowerCase().includes(q)));
    picks.sort((a, b) => (b.amt === amt) - (a.amt === amt));
    const why = f.state === 'matched' && d ? 'Matched with ' + this.papers().find((x) => x.id === d.paper).title + ', because you said so.' : f.state === 'nopaper' && open.state === 'maybe' ? 'No paper yet. None of the papers I thought of was it. If you have it, link it.' : open.why;
    return {
      openWhy: why,
      hasMaybe: maybeRows.length > 0, maybeRows,
      sheetDone: !!d, sheetWord: d ? ({ confirmed: 'Matched', linked: 'Linked', dismissed: 'Noted' })[d.kind] : '', sheetSaid: d ? d.said : '', undoSheet: () => this.undo(open),
      canLink: f.state !== 'matched' && f.state !== 'needs' && !s.linking, linking: !!s.linking && f.state !== 'matched',
      startLink: () => this.put({ linking: true, filter: '' }), stopLink: () => this.put({ linking: false, filter: '' }),
      filter: s.filter || '', setFilter: (e) => this.put({ filter: e.target.value }),
      pickRows: picks.map((p) => ({ title: p.title, meta: meta(p), same: p.amt === amt, pick: () => this.decide(open, 'linked', p.id) })), pickEmpty: picks.length === 0
    };
  }
  renderVals() {
    const night = this.props.nightShift ?? false;
    const s = this.cur();
    const stocks = { Everything: '#FFDDE4', Household: '#CFF3DD', Business: '#CFE6FF' };
    const sheets = { Everything: '#FFF6F7', Household: '#F3FCF6', Business: '#F3F9FF' };
    const paper = night ? '#121750' : stocks[s.area];
    const sheet = night ? '#1C2370' : sheets[s.area];
    const ink = night ? '#FFDDE4' : '#1F2DBA';
    const eur = (n, sign) => { const a = Math.abs(n).toFixed(2).split('.'); const v = '€ ' + a[0].replace(/\B(?=(\d{3})+$)/g, '.') + ',' + a[1]; return sign ? (n < 0 ? '− ' : '+ ') + v : v; };
    const round = (n) => '€ ' + String(Math.round(Math.abs(n))).replace(/\B(?=(\d{3})+$)/g, '.');
    const home = s.area !== 'Business', biz = s.area !== 'Household';
    const accs = this.accounts().filter((a) => s.area === 'Everything' || a.area === s.area);
    const worth = accs.reduce((t, a) => t + a.bal, 0), change = accs.reduce((t, a) => t + a.change, 0);
    const lines = [];
    const add = (id, figure, text, rows) => lines.push({ id, figure, text, rows: rows.map(([k, v]) => ({ k, v })), isOpen: s.line === id, label: s.line === id ? 'Less' : 'How so?', toggle: () => this.put({ line: s.line === id ? null : id }) });
    if (home) add('pay', '€ 498,40', 'still goes out this month. One bill is yours to pay, the other goes by itself.', [['Tandartspraktijk Linde, due today. It has a card on Today.', '€ 86,40'], ['De Kleine Beer, December. Direct debit on 27 Dec.', '€ 412,00']]);
    if (biz) add('owed', '€ 2.420,00', 'is owed to you by Studio Vos, due 31 December.', [['Invoice 2026-031, sent 1 Dec. Not late.', '€ 2.420,00']]);
    if (biz) add('vat', '€ 1.284,00', 'is set aside for the VAT return of 31 January. That covers it.', [['VAT on your invoices this quarter', '€ 1.512,00'], ['VAT on your costs this quarter', '− € 228,00'], ['To pay on 31 January', '€ 1.284,00']]);
    const permonth = (x) => x.per === 'month' ? x.amt : x.per === 'quarter' ? x.amt / 3 : x.amt / 12;
    const subs = this.subs().filter((x) => (s.area === 'Everything' || x.area === s.area) && !s.said[x.id]);
    const monthly = subs.reduce((t, x) => t + permonth(x), 0);
    add('subs', eur(monthly), 'goes out every month on ' + subs.length + ' things that come back.', [...subs].sort((a, b) => permonth(b) - permonth(a)).map((x) => [x.who + ', ' + x.what.toLowerCase() + (x.per === 'month' ? '' : ', ' + eur(x.amt) + ' a ' + x.per), eur(permonth(x))]));
    add('worth', eur(worth), 'is what you have all together, ' + round(change) + ' more than a month ago.', accs.map((a) => [a.name, eur(a.bal)]));
    const accName = (id) => this.accounts().find((a) => a.id === id).name;
    const moves = this.moves().filter((m) => (s.area === 'Everything' || !m.area || m.area === s.area) && (!s.acc || m.acc === s.acc));
    const open = s.open ? this.moves().find((m) => m.id === s.open) : null;
    return {
      isEmpty: !!s.empty, hasMoney: !s.empty,
      paper, sheet, ink, hlText: night ? '#FFF04D' : '#1F2DBA', hl: night ? '#3B45C4' : '#FFF04D', act: night ? '#FFDDE4' : '#1F2DBA', actText: night ? '#1C2370' : '#FFF6F7', iconLine: night ? '#FFF04D' : 'currentColor', iconOp: night ? '.3' : '1', solidLine: night ? 'currentColor' : '#FFF04D', solidOp: night ? '1' : '.3', bar: night ? '#FFDDE4' : '#1F2DBA', barText: night ? '#121750' : stocks[s.area],
      lines: lines.map((l, i) => ({ ...l, line: i ? '1px solid ' + ink : '0' })),
      accounts: [{ id: null, name: 'All accounts', sub: accs.length + ' accounts', bal: worth, area: null }, ...accs].map((a) => ({ dot: a.area ? ({ Household: '#2FC27D', Business: '#4A9DFF' })[a.area] : '#FF6F91', name: a.name, sub: a.sub, bal: eur(a.bal), on: s.acc === a.id, weight: s.acc === a.id ? 700 : 500, bg: s.acc === a.id ? paper : 'transparent', pick: () => this.put({ acc: a.id, accOpen: false, flip: s.flip + 1 }) })),
      accOpen: !!s.accOpen, toggleAccs: () => this.put({ accOpen: !s.accOpen }),
      accName: s.acc ? accName(s.acc) : 'All accounts', accBal: eur(s.acc ? this.accounts().find((a) => a.id === s.acc).bal : worth),
      accDot: s.acc ? ({ Household: '#2FC27D', Business: '#4A9DFF' })[this.accounts().find((a) => a.id === s.acc).area] : '#FF6F91',
      moves: moves.map((m) => { const f = this.fate(m, s); const d = s.decided[m.id]; const one = f.maybe.length === 1 ? this.papers().find((x) => x.id === f.maybe[0]) : null; return { strip: (s.area === 'Everything' && m.area ? ({ Household: '#2FC27D', Business: '#4A9DFF' })[m.area] : 'transparent'), who: m.who, date: m.date, what: f.state === 'maybe' ? (one ? 'Could be: ' + one.short : f.maybe.length + ' papers could fit') : f.what, amt: eur(m.amt, true), weight: m.amt > 0 ? 600 : 400, needs: m.state === 'needs' || f.state === 'maybe', matched: f.state === 'matched', ring: s.open === m.id ? ink : 'transparent', open: () => this.put({ open: m.id, sub: null, closing: false, linking: false, filter: '' }),
        hasOne: !!one && (!d || d.kind === 'dismissed'), confirmOne: () => one && this.decide(m, 'confirmed', one.id), notOne: () => one && this.decide(m, 'dismissed', one.id),
        hasDone: !!d, doneWord: d ? ({ confirmed: 'Matched', linked: 'Linked', dismissed: 'Noted' })[d.kind] : '', doneSaid: d ? d.said : '', undoRow: () => this.undo(m) }; }),
      subRows: subs.map((x) => ({ strip: (s.area === 'Everything' ? ({ Household: '#2FC27D', Business: '#4A9DFF' })[x.area] : 'transparent'), who: x.who, what: x.what, when: ({ month: 'every month', quarter: 'every quarter', year: 'every year' })[x.per] + ' · next ' + x.next, amt: eur(x.amt), tag: x.isNew ? 'New' : x.was ? 'Went up' : (x.cancel && x.per !== 'month') ? 'Cancel by ' + x.cancel.replace(/ \d{4}$/, '') : x.contract ? (x.contract.fixed ? 'Fixed until ' + x.contract.fixed.replace(/ \d{4}$/, '') : 'Runs on monthly') : '', hasTag: !!(x.isNew || x.was || (x.cancel && x.per !== 'month') || x.contract), ring: s.sub === x.id ? ink : 'transparent', open: () => this.put({ sub: x.id, open: null, closing: false, dating: false, terming: false }) })),
      subsEmpty: subs.length === 0,
      ...this.subVals(s, eur),
      movesEmpty: moves.length === 0, listCls: s.flip % 2 ? 'a-in' : 'a-in2',
      areas: ['Everything', 'Household', 'Business'].map((label) => ({ label: label === 'Everything' ? 'All' : label, longLabel: label === 'Everything' ? 'All areas' : label, dot: stocks[label], strong: ({ Everything: '#FF6F91', Household: '#2FC27D', Business: '#4A9DFF' })[label], ring: s.area === label ? '#FFF04D' : 'transparent', weight: s.area === label ? 600 : 400, on: s.area === label, bg: s.area === label ? ink : 'transparent', fg: s.area === label ? paper : ink, pick: () => this.put({ area: label, acc: null, line: null }) })),
      isOpen: !!open, openCls: s.closing ? 'a-slideout' : 'a-slidein', closeMove: () => this.close(),
      openWho: open ? open.who : '', openAmt: open ? eur(open.amt, true) : '', openMeta: open ? open.date + ' · ' + accName(open.acc) + (open.area ? ' · ' + open.area : '') : '',
      line: (this.props.nightShift ?? false) ? 'rgba(255, 221, 228, .22)' : 'rgba(31, 45, 186, .18)',
      withRows: open && this.fate(open, s).paper ? [{ label: this.fate(open, s).paper.replace(/, in Papers$/, ''), where: 'Papers', paper: true, mail: false, money: false, reply: false, plain: false, out: false, inside: true }] : [], hasWith: !!(open && this.fate(open, s).paper),
      openReview: !!(open && open.state === 'needs'), reviewQ: open ? open.what : '', reviewWhy: open && open.state === 'needs' ? 'I could not tell from the payment. Your answer puts it in the right books.' : '',
      reviewOpen: !!(open && open.state === 'needs' && !s.answered[open.id]), reviewDone: !!(open && s.answered[open.id]), reviewSaid: open && s.answered[open.id] ? s.answered[open.id] : '',
      reviewAnswers: open && open.state === 'needs' ? ['Home', 'Business'].map((label) => ({ label, pick: () => this.put({ answered: { ...s.answered, [open.id]: label + '. I put it there, and I will remember that for ' + open.who + '.' } }) })) : [],
      undoReview: () => { if (!open) return; const answered = { ...s.answered }; delete answered[open.id]; this.put({ answered }); },
      ...this.sheetVals(open, s, eur),
      openTag: open ? { matched: 'Matched', needs: 'Needs you', none: 'No paper needed', maybe: 'Needs you', nopaper: 'No paper yet' }[this.fate(open, s).state] : '',
      openHasPaper: open ? !!open.paper : false, openPaper: open ? (open.paper || '') : '', openHasCard: open ? !!open.card : false, openCard: open ? (open.card || '') : '',
      openFacts: open ? [['Date', open.date + ' 2026'], ['Account', accName(open.acc)], [open.amt > 0 ? 'From' : 'To', open.who], ['Description', open.says]].map(([k, v]) => ({ k, v })) : [],
      openFiled: open ? open.filed : ''
    };
  }
}
