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
      { id: 'groen', area: 'Household', acc: 'cur', who: 'Supermarkt Groen', date: '7 Dec', amt: -58.12, state: 'none', what: 'Groceries', why: 'No paper needed. Groceries do not need a receipt.', says: 'Card payment', filed: 'Household, Groceries.' },
      { id: 'salary', area: 'Household', acc: 'cur', who: 'Noord Onderwijs', date: '25 Nov', amt: 2950, state: 'matched', what: 'Salary November', why: 'The payslip for November. Same net amount.', paper: 'Payslip November, in Papers', says: 'Salary 11-2026', filed: 'Household, Income, Salary.' }
    ];
  }
  cur() { return { area: 'Everything', line: null, acc: null, open: null, closing: false, flip: 0, answered: {}, ...__STATE__, _view: this.props.view, ...(this.state && this.state._view === this.props.view ? this.state : {}) }; }
  put(patch) { this.setState({ ...this.cur(), ...patch }); }
  after(ms, fn) { setTimeout(fn, ms); }
  close() { if (!this.cur().open) return; this.put({ closing: true }); this.after(240, () => this.put({ open: null, closing: false })); }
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
    add('worth', eur(worth), 'is what you have all together, ' + round(change) + ' more than a month ago.', accs.map((a) => [a.name, eur(a.bal)]));
    const accName = (id) => this.accounts().find((a) => a.id === id).name;
    const moves = this.moves().filter((m) => (s.area === 'Everything' || !m.area || m.area === s.area) && (!s.acc || m.acc === s.acc));
    const open = s.open ? this.moves().find((m) => m.id === s.open) : null;
    return {
      isEmpty: !!s.empty, hasMoney: !s.empty,
      paper, sheet, ink, hlText: '#1F2DBA', bar: night ? '#FFDDE4' : '#1F2DBA', barText: night ? '#121750' : stocks[s.area],
      lines: lines.map((l, i) => ({ ...l, line: i ? '1px solid ' + ink : '0' })),
      accounts: accs.map((a) => ({ strip: (s.area === 'Everything' && a.area ? ({ Household: '#2FC27D', Business: '#4A9DFF' })[a.area] : 'transparent'), name: a.name, sub: a.sub, bal: eur(a.bal), on: s.acc === a.id, ring: s.acc === a.id ? ink : 'transparent', pick: () => this.put({ acc: s.acc === a.id ? null : a.id, flip: s.flip + 1 }) })),
      movesTitle: s.acc ? 'In and out, ' + accName(s.acc).toLowerCase() : 'In and out', hasAcc: !!s.acc, clearAcc: () => this.put({ acc: null, flip: s.flip + 1 }),
      moves: moves.map((m) => ({ strip: (s.area === 'Everything' && m.area ? ({ Household: '#2FC27D', Business: '#4A9DFF' })[m.area] : 'transparent'), who: m.who, date: m.date, what: m.what, amt: eur(m.amt, true), weight: m.amt > 0 ? 600 : 400, needs: m.state === 'needs', matched: m.state === 'matched', ring: s.open === m.id ? ink : 'transparent', open: () => this.put({ open: m.id, closing: false }) })),
      movesEmpty: moves.length === 0, listCls: s.flip % 2 ? 'a-in' : 'a-in2',
      areas: ['Everything', 'Household', 'Business'].map((label) => ({ label: label === 'Everything' ? 'All' : label, longLabel: label === 'Everything' ? 'All areas' : label, dot: stocks[label], strong: ({ Everything: '#FF6F91', Household: '#2FC27D', Business: '#4A9DFF' })[label], ring: s.area === label ? '#FFF04D' : 'transparent', weight: s.area === label ? 600 : 400, on: s.area === label, bg: s.area === label ? ink : 'transparent', fg: s.area === label ? paper : ink, pick: () => this.put({ area: label, acc: null, line: null }) })),
      isOpen: !!open, openCls: s.closing ? 'a-slideout' : 'a-slidein', closeMove: () => this.close(),
      openWho: open ? open.who : '', openAmt: open ? eur(open.amt, true) : '', openMeta: open ? open.date + ' · ' + accName(open.acc) + (open.area ? ' · ' + open.area : '') : '',
      line: (this.props.nightShift ?? false) ? 'rgba(255, 221, 228, .22)' : 'rgba(31, 45, 186, .18)',
      withRows: open && open.paper ? [{ label: open.paper.replace(/, in Papers$/, ''), where: 'Papers', paper: true, mail: false, money: false, reply: false, plain: false, out: false, inside: true }] : [], hasWith: !!(open && open.paper),
      openReview: !!(open && open.state === 'needs'), reviewQ: open ? open.what : '', reviewWhy: open && open.state === 'needs' ? 'I could not tell from the payment. Your answer puts it in the right books.' : '',
      reviewOpen: !!(open && open.state === 'needs' && !s.answered[open.id]), reviewDone: !!(open && s.answered[open.id]), reviewSaid: open && s.answered[open.id] ? s.answered[open.id] : '',
      reviewAnswers: open && open.state === 'needs' ? ['Home', 'Business'].map((label) => ({ label, pick: () => this.put({ answered: { ...s.answered, [open.id]: label + '. I put it there, and I will remember that for ' + open.who + '.' } }) })) : [],
      undoReview: () => { if (!open) return; const answered = { ...s.answered }; delete answered[open.id]; this.put({ answered }); },
      openTag: open ? { matched: 'Matched', needs: 'Needs you', none: 'No paper needed' }[open.state] : '', openWhy: open ? open.why : '',
      openHasPaper: open ? !!open.paper : false, openPaper: open ? (open.paper || '') : '', openHasCard: open ? !!open.card : false, openCard: open ? (open.card || '') : '',
      openFacts: open ? [['Date', open.date + ' 2026'], ['Account', accName(open.acc)], [open.amt > 0 ? 'From' : 'To', open.who], ['Description', open.says]].map(([k, v]) => ({ k, v })) : [],
      openFiled: open ? open.filed : ''
    };
  }
}
