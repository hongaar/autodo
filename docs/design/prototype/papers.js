class Component extends DCLogic {
  papers() {
    return [
      { id: 'trip', short: 'A permission form for the museum trip of group 5 on 17 December. It needs your signature by 12 December.', sub: 'De Regenboog', folder: 'School', area: 'Household', year: '2026', fresh: true, title: 'De Regenboog, trip form', fact: 'Return it by 12 Dec', date: '9 Dec', from: 'De Regenboog', head: 'Permission form museum trip', big: '17 December', facts: [['Who', 'De Regenboog, group 5'], ['Trip', '17 Dec 2026'], ['Return by', '12 Dec 2026'], ['Cost', 'None']], links: ['Mail from De Regenboog, 9 Dec'], events: [{ id: 'museum', day: 'Thu 17 Dec', time: 'All day', title: 'Museum trip, group 5', where: 'Rijksmuseum' }], card: 'Return the trip form', todos: [{ title: 'Return the trip form', why: 'By 12 December. Sign it and hand it in at school.', steps: ['Print this form, or use the paper one from Noor\'s bag.', 'Sign it and add an emergency number.', 'Hand it in at school before 12 December.'], go: 'Open the original', done: "I've returned it", stamp: 'Done', said: 'Trip form returned.' }], filed: 'Household, School. It came with the mail about the museum trip.' },
      { id: 'eneco', short: "Eneco's bill for November, € 142,10. It was paid by direct debit on 8 December, so there is nothing to do.", sub: 'Energy', folder: 'Bills', area: 'Household', year: '2026', fresh: true, title: 'Eneco, bill for November', fact: '€ 142,10 · paid 8 Dec', date: '8 Dec', from: 'Eneco', head: 'Bill November 2026', big: '€ 142,10', facts: [['Who', 'Eneco'], ['Amount', '€ 142,10'], ['Dated', '1 Dec 2026'], ['Paid', '8 Dec, direct debit']], links: ['Mail from Eneco, 8 Dec', 'Direct debit of € 142,10 on 8 Dec, in Money'], filed: 'Household, Bills, Energy. It is matched to the direct debit, so there is nothing to do.' },
      { id: 'kantoor', short: 'A receipt for office supplies, € 64,90 with € 11,26 VAT. It is matched to the card payment of 8 December.', sub: 'Costs', folder: 'Receipts', area: 'Business', year: '2026', fresh: true, title: 'Kantoorhal, receipt 48213', fact: '€ 64,90 · VAT € 11,26', date: '8 Dec', from: 'Kantoorhal', head: 'Receipt 48213', big: '€ 64,90', facts: [['Who', 'Kantoorhal'], ['Amount', '€ 64,90'], ['Of which VAT', '€ 11,26'], ['Dated', '8 Dec 2026']], links: ['Mail from Kantoorhal, 8 Dec', 'Card payment of € 64,90 on 8 Dec, in Money'], filed: 'Business, Receipts, Costs. It is matched to the card payment.' },
      { id: 'druk', short: 'A receipt for printed flyers, € 121,00 with € 21,00 VAT. It is matched to the card payment of 8 December.', sub: 'Costs', folder: 'Receipts', area: 'Business', year: '2026', fresh: true, title: 'Drukwerkdeal, receipt DD-7731', fact: '€ 121,00 · VAT € 21,00', date: '8 Dec', from: 'Drukwerkdeal', head: 'Receipt DD-7731', big: '€ 121,00', facts: [['Who', 'Drukwerkdeal'], ['Amount', '€ 121,00'], ['Of which VAT', '€ 21,00'], ['Dated', '8 Dec 2026']], links: ['Mail from Drukwerkdeal, 8 Dec', 'Card payment of € 121,00 on 8 Dec, in Money'], filed: 'Business, Receipts, Costs. It is matched to the card payment.' },
      { id: 'linde', short: "The dentist's bill of 12 November, € 86,40. It is not paid yet and is due today.", sub: 'Health', folder: 'Bills', area: 'Household', year: '2026', title: 'Tandartspraktijk Linde, bill 2026-1187', fact: '€ 86,40 · due today', date: '12 Nov', from: 'Tandartspraktijk Linde', head: 'Bill 2026-1187', big: '€ 86,40', facts: [['Who', 'Tandartspraktijk Linde'], ['Amount', '€ 86,40'], ['Dated', '12 Nov 2026'], ['Due', '9 Dec 2026']], links: ['Mail from Tandartspraktijk Linde, 8 Dec'], card: 'Pay the dentist', todos: [{ title: 'The dentist bill is due today', why: 'Due today, € 86,40. Pay it from your own bank app.', steps: ['Open your bank app.', 'Transfer € 86,40 to NL00 FAKE 0123 4567 89, reference 2026-11-0412.', "Come back and tell me. I'll match the payment."], go: '', done: "I've paid it", stamp: 'Paid', said: 'Dentist bill paid.' }], filed: 'Household, Bills, Health. It is not paid yet, so it has a todo on Today.' },
      { id: 'beer', ask: { q: 'Should “De Kleine Beer, renewal 2027” go with “De Kleine Beer, contract 2026”?', why: 'Same daycare and the same days, but the customer number is a different one.', yes: 'Yes. They go together, and the 2026 contract is under Related.', no: "No. I'll keep them apart." }, short: "The daycare contract for 2027: two days a week, € 9,12 an hour, one month's notice. Sign it by 11 December.", sub: 'Daycare', folder: 'Contracts', area: 'Household', year: '2026', title: 'De Kleine Beer, renewal 2027', fact: 'From 1 Jan 2027 · sign by 11 Dec', date: '2 Dec', from: 'De Kleine Beer', head: 'Contract 2027', big: '2 days a week', facts: [['Who', 'De Kleine Beer'], ['From', '1 Jan 2027'], ['Price', '€ 9,12 per hour'], ['Notice', '1 month']], links: ['Mail from De Kleine Beer, 2 Dec', 'Contract 2026, in Papers'], card: 'Sign the daycare renewal', todos: [{ title: 'Sign the daycare renewal', why: 'De Kleine Beer renews for 2027. Same days and hours, only the dates changed. Sign by 11 December.', steps: [{ t: 'Open the parent portal.', site: 'portal.dekleinebeer.example' }, 'Go to Contracts, then Renewal 2027.', 'Sign with the code they text to your phone.'], go: '', done: "I've signed it", stamp: 'Done', said: 'Daycare renewal signed.' }], filed: 'Household, Contracts, Daycare. It replaces the contract for 2026 once it is signed.' },
      { id: 'ns', short: 'Your NS travel summary for November: 6 journeys, € 84,20 in total.', sub: 'Travel', folder: 'Receipts', area: 'Household', year: '2026', title: 'NS, travel summary November', fact: '€ 84,20 · 6 journeys', date: '8 Dec', from: 'NS', head: 'Travel summary November', big: '€ 84,20', facts: [['Who', 'NS'], ['Amount', '€ 84,20'], ['Journeys', '6'], ['Month', 'November 2026']], links: ['Mail from NS, 8 Dec'], filed: 'Household, Receipts, Travel. A monthly summary, nothing to do.' },
      { id: 'vos', short: 'Your invoice 2026-029 to Studio Vos for € 1.210,00. They paid it on 9 December.', sub: 'Studio Vos', folder: 'Invoices', area: 'Business', year: '2026', title: 'Invoice 2026-029 to Studio Vos', fact: '€ 1.210,00 · paid 9 Dec', date: '18 Nov', from: 'Alex Jansen', head: 'Invoice 2026-029', big: '€ 1.210,00', facts: [['To', 'Studio Vos'], ['Amount', '€ 1.210,00'], ['Of which VAT', '€ 210,00'], ['Paid', '9 Dec 2026']], links: ['Payment of € 1.210,00 on 9 Dec, in Money'], filed: 'Business, Invoices. It is paid, so it is closed.' },
      { id: 'vat', short: 'The VAT return for the third quarter of 2026. You paid € 1.102,00 on 28 October.', sub: 'VAT', folder: 'Tax', area: 'Business', year: '2026', title: 'VAT return, third quarter 2026', fact: '€ 1.102,00 · paid 28 Oct', date: '28 Oct', from: 'Tax office', head: 'VAT return Q3 2026', big: '€ 1.102,00', facts: [['Who', 'Tax office'], ['Amount', '€ 1.102,00'], ['Period', 'Jul to Sep 2026'], ['Paid', '28 Oct 2026']], links: ['Payment of € 1.102,00 on 28 Oct, in Money'], filed: 'Business, Tax. Filed and paid.' },
      { id: 'coolblue', short: 'A receipt for a Bosch dishwasher, € 649,00. It is under warranty until 2 November 2028: 2 years by law, as the receipt names no other.', sub: 'Home', folder: 'Receipts', area: 'Household', year: '2026', title: 'Coolblue, receipt 7712045', fact: '€ 649,00 · under warranty until 2 Nov 2028', date: '2 Nov', from: 'Coolblue', head: 'Receipt 7712045', big: '€ 649,00', facts: [['Who', 'Coolblue'], ['Amount', '€ 649,00'], ['Bought', 'Bosch dishwasher'], ['Under warranty until', '2 Nov 2028, 2 years by law']], links: ['Mail from Coolblue, 2 Nov', 'Card payment of € 649,00 on 2 Nov, in Money', 'Bosch dishwasher, in What I know', 'Bosch dishwasher, manual, in Papers'], filed: 'Household, Receipts, Home. A dishwasher lasts, so I also put it in What I know with this receipt as proof of purchase.' },
      { id: 'manual', short: 'The manual of the Bosch dishwasher. I put it with the dishwasher in What I know, next to its receipt.', sub: 'Home', folder: 'Manuals', area: 'Household', year: '2026', title: 'Bosch dishwasher, manual', fact: 'Manual', date: '4 Nov', from: 'Bosch', head: 'Manual', big: 'Dishwasher', facts: [['Who', 'Bosch'], ['Paper', 'Manual'], ['For', 'Bosch dishwasher']], links: ['Scan 4 Nov.pdf, from your Inbox folder', 'Bosch dishwasher, in What I know', 'Coolblue, receipt 7712045, in Papers'], filed: 'Household, Manuals, Home. It belongs with the dishwasher you bought at Coolblue on 2 November.' },
      { id: 'passport', short: "Noor's passport. It runs out on 2 April 2027. I put that date on Noor, and a todo on Today 4 months before.", sub: 'ID papers', folder: 'Personal', area: 'Household', year: '2026', fresh: true, title: 'Passport Noor', fact: 'Runs out 2 Apr 2027', date: '11 Dec', from: 'Scan', head: 'Passport', big: '2 April 2027', facts: [['Who', 'Noor'], ['Paper', 'Passport'], ['Runs out', '2 Apr 2027'], ['Number', '•••••• 14']], links: ['Scan 11 Dec.jpg, from your Inbox folder'], filed: 'Household, Personal, ID papers. I read the lines at the bottom of the page on this computer, without an AI. The number stays here and never goes to an AI.' },
      { id: 'permit', short: "The municipality's letter about your parking permit for 2027. Renew it before 31 December.", sub: 'Municipality', folder: 'Letters', area: 'Household', year: '2026', title: 'Municipality, parking permit 2027', fact: 'Renew by 31 Dec', date: '10 Dec', from: 'Municipality', head: 'Parking permit 2027', big: '31 December', facts: [['Who', 'Municipality'], ['About', 'Parking permit 2027'], ['Renew by', '31 Dec 2026']], links: ['Scan 10 Dec.pdf, from your Inbox folder'], filed: 'Household, Letters, Municipality. I was not sure whether it is for Household or Business, so it went to your default area. Move it if that is wrong.' },
      { id: 'tax24', short: 'The final assessment of your income tax for 2024. You got € 312,00 back on 3 July.', sub: 'Income tax', folder: 'Tax', area: 'Household', year: '2025', title: 'Income tax assessment 2024', fact: '€ 312,00 back · received 3 Jul', date: '20 Jun', from: 'Tax office', head: 'Assessment 2024', big: '€ 312,00 back', facts: [['Who', 'Tax office'], ['Amount', '€ 312,00 back'], ['Year', '2024'], ['Received', '3 Jul 2025']], links: ['Payment of € 312,00 on 3 Jul 2025, in Money'], filed: 'Household, Tax. Final, nothing to do.' }
    ];
  }
  folders() {
    // counts per year and area: [household, business]
    return [
      { name: 'Bills', subs: [['Energy', 0.3], ['Health', 0.2], ['Telecom', 0.25], ['Local taxes', 0.25]], n: { 2026: [41, 7], 2025: [44, 9], Older: [96, 12] } },
      { name: 'Receipts', subs: [['Costs', 0.6], ['Travel', 0.25], ['Home', 0.15]], n: { 2026: [23, 73], 2025: [19, 81], Older: [30, 140] } },
      { name: 'Contracts', subs: [['Daycare', 0.34], ['Work', 0.33], ['Housing', 0.33]], n: { 2026: [4, 2], 2025: [3, 1], Older: [9, 3] } },
      { name: 'Invoices', subs: [['Studio Vos', 0.4], ['Bakker Dakwerken', 0.3], ['Other clients', 0.3]], n: { 2026: [0, 29], 2025: [0, 34], Older: [0, 61] } },
      { name: 'Tax', subs: [['VAT', 0.5], ['Income tax', 0.5]], n: { 2026: [3, 6], 2025: [4, 6], Older: [11, 14] } },
      { name: 'School', subs: [['De Regenboog', 0.7], ['Swimming lessons', 0.3]], n: { 2026: [17, 0], 2025: [12, 0], Older: [5, 0] } },
      { name: 'Insurance', subs: [['Health', 0.4], ['Home', 0.3], ['Car', 0.3]], n: { 2026: [6, 1], 2025: [6, 1], Older: [14, 2] } },
      { name: 'Manuals', subs: [['Home', 0.7], ['Garden', 0.3]], n: { 2026: [2, 0], 2025: [3, 0], Older: [8, 1] } },
      { name: 'Personal', subs: [['ID papers', 1]], n: { 2026: [1, 0], 2025: [0, 0], Older: [3, 0] } },
      { name: 'Letters', subs: [['Municipality', 0.4], ['Bank', 0.3], ['Other', 0.3]], n: { 2026: [12, 4], 2025: [15, 3], Older: [40, 6] } }
    ];
  }
  // Files from the Inbox folder that need a look (ARC-026): shown for 7 days after they came in.
  inboxProblems() {
    return [
      { id: 'stmt', name: 'Statement Q4.xml', area: 'Household', stamp: 'Not added', text: 'I couldn\'t add it to Money. Download it again from your bank and put it in the Inbox folder.' },
      { id: 'scan', name: 'Scan 10 Dec.pdf', area: 'Household', stamp: 'Check', text: 'Is it for Household? I wasn\'t sure, so I put it there, in Letters, Municipality.', paper: 'permit', ask: true },
      { id: 'quote', name: 'quote-2026-114.pdf', area: 'Business', stamp: 'Waiting', text: 'I read it once your AI answers again.' }
    ];
  }
  // Business records (bills, receipts, statements) are kept seven years (ARC-012): no Remove before then.
  keeps() { return { eneco: '31 Dec 2033', kantoor: '31 Dec 2033', druk: '31 Dec 2033', linde: '31 Dec 2033', ns: '31 Dec 2033', vos: '31 Dec 2033', vat: '31 Dec 2033' }; }
  all() {
    const s = this.cur();
    return this.papers().filter((p) => !(s.removed || []).includes(p.id)).map((p) => {
      const m = (s.moved || {})[p.id];
      return m ? { ...p, area: m.area, folder: m.folder, sub: m.sub, filed: m.area + ', ' + m.folder + (m.sub ? ', ' + m.sub : '') + '. You moved it here, so I put papers like it here too.' } : p;
    });
  }
  move() {
    const s = this.cur();
    const open = this.all().find((p) => p.id === s.open);
    const fresh = (s.newName || '').trim();
    if (s.newOpen && !fresh) return;
    const folder = s.moveTo;
    const sub = s.newOpen ? fresh : s.moveSub;
    this.put({ moving: false, newOpen: false, moved: { ...(s.moved || {}), [s.open]: { area: open.area, folder, sub } }, movedNote: 'Moved to ' + folder + (sub ? ', ' + sub : '') + '.', newName: '' });
  }
  /** To another area, at once: it keeps its folder there. */
  moveToArea(area) {
    const s = this.cur(); const { folder, sub } = this.all().find((p) => p.id === s.open);
    this.put({ moving: false, moved: { ...(s.moved || {}), [s.open]: { area, folder, sub } }, movedNote: 'Moved to ' + [area, folder, sub].filter(Boolean).join(', ') + '.' });
  }
  undoMove() { const s = this.cur(); const moved = { ...(s.moved || {}) }; delete moved[s.open]; this.put({ moved, movedNote: null }); }
  remove() {
    const s = this.cur();
    const p = this.papers().find((x) => x.id === s.open);
    this.put({ closing: true });
    this.after(240, () => this.put({ open: null, closing: false, moving: false, movedNote: null, removed: [...(s.removed || []), s.open], removedNote: { id: s.open, text: 'Removed ' + p.title + '.' } }));
  }
  undoRemove() { const s = this.cur(); if (!s.removedNote) return; this.put({ removed: (s.removed || []).filter((x) => x !== s.removedNote.id), removedNote: null }); }
  // The events that follow it up (#440): as Calendar shows them; today is Wednesday 9 December 2026.
  // What happened to a paper (#450): how it came in, what autodo read and where it filed it and why, what you
  // did since. A step autodo learned from you says so; one it can undo has Put it back.
  history(p, s) {
    const at = (t) => p.date + ', ' + t;
    const viaMail = (p.links || []).find((l) => l.startsWith('Mail from'));
    const paid = (p.links || []).find((l) => l.includes('in Money'));
    const learn = { eneco: 'You moved the last Eneco bill here from Unsorted.', ns: 'You moved 2 NS summaries from Bills to Receipts.' };
    const lines = [viaMail ? { when: at('08:14'), who: 'autodo', what: 'took it from the ' + viaMail.replace(/^Mail from (.*), (.*)$/, "mail of $2 from $1") + '.' } : { when: at('10:02'), who: 'You', what: 'added it.' }];
    lines.push({ when: at('08:16'), who: 'autodo', what: 'read it: ' + p.fact + '.' });
    const place = [p.folder, p.sub].filter(Boolean).join(' / ');
    lines.push({ when: at('08:16'), who: 'autodo', what: 'put it away in the folder “' + place + '”.', why: learn[p.id] || (p.filed || '').replace(/^[^.]*\.\s*/, ''), learned: !!learn[p.id], back: true });
    if (paid) lines.push({ when: at('08:17'), who: 'autodo', what: 'matched it to the ' + paid.replace(/, in Money$/, '').replace(/^./, (c) => c.toLowerCase()) + '.', back: true });
    (p.todos || []).forEach((td) => lines.push({ when: at('08:17'), who: 'autodo', what: 'made the todo "' + td.title + '".', why: td.why }));
    (p.events || []).forEach((e) => lines.push({ when: at('08:17'), who: 'autodo', what: 'put "' + e.title + '" in your calendar.' }));
    (p.todos || []).forEach((td, i) => { const d = s.tdone[p.id + ':' + i]; if (d) lines.push({ when: 'Just now', who: 'You', what: 'marked "' + td.title + '" done.' }); });
    const mv = (s.moved || {})[p.id];
    if (mv) lines.push({ when: 'Just now', who: 'You', what: 'moved it to the folder “' + [mv.folder, mv.sub].filter(Boolean).join(' / ') + '”, in the area ' + mv.area + '.' });
    return lines;
  }
  eventVals(open, s) {
    const ev = s.ev || {};
    const list = open && open.events ? open.events : [];
    return {
      openHasEvents: list.length > 0,
      openEvents: list.map((e) => {
        const kept = ev[e.id] === 'kept', gone = ev[e.id] === 'gone';
        const maybe = !!e.maybe && !kept;
        return { day: e.day, time: e.time, title: e.title, where: e.where, maybe, live: !gone, gone, edge: maybe ? 'dashed' : 'solid', op: e.past ? 0.8 : 1, deco: e.cancelled ? 'line-through' : 'none',
          said: 'Not right. ' + e.title + ' is out of your calendar.',
          keep: () => this.put({ ev: { ...ev, [e.id]: 'kept' } }), wrong: () => this.put({ ev: { ...ev, [e.id]: 'gone' } }),
          undo: () => { const next = { ...ev }; delete next[e.id]; this.put({ ev: next }); } };
      })
    };
  }
  cur() { return { area: 'Everything', ev: {}, year: '2026', folder: null, sub: null, open: null, closing: false, added: 0, flip: 0, moving: false, moveTo: null, moveSub: null, newName: '', newOpen: false, moved: {}, movedNote: null, removed: [], removedNote: null, problems: false, td: null, tdone: {}, answered: {}, asking: null, inboxNote: null, ...__STATE__, _view: this.props.view, ...(this.state && this.state._view === this.props.view ? this.state : {}) }; }
  put(patch) { this.setState({ ...this.cur(), ...patch }); }
  after(ms, fn) { setTimeout(fn, ms); }
  close() { if (!this.cur().open) return; this.put({ closing: true }); this.after(240, () => this.put({ open: null, closing: false, moving: false, movedNote: null, td: null })); }
  add() { if (this.cur().added) return; this.put({ added: 1 }); this.after(1600, () => this.put({ added: 2 })); }
  renderVals() {
    const night = this.props.nightShift ?? false;
    const s = this.cur();
    const stocks = { Everything: '#FFDDE4', Household: '#CFF3DD', Business: '#CFE6FF' };
    const sheets = { Everything: '#FFF6F7', Household: '#F3FCF6', Business: '#F3F9FF' };
    const paper = night ? '#121750' : stocks[s.area];
    const sheet = night ? '#1C2370' : sheets[s.area];
    const ink = night ? '#FFDDE4' : '#1F2DBA';
    const stamp = night ? '#FF9A90' : '#C2271D';
    const inArea = (p) => s.area === 'Everything' || p.area === s.area;
    const pick = (c) => (s.area === 'Household' ? c[0] : s.area === 'Business' ? c[1] : c[0] + c[1]);
    const count = (f) => (s.year ? pick(f.n[s.year]) : pick(f.n['2026']) + pick(f.n['2025']) + pick(f.n.Older));
    const row = (p) => ({ strip: (s.area === 'Everything' && p.area ? ({ Household: '#2FC27D', Business: '#4A9DFF' })[p.area] : 'transparent'), title: p.title, fact: p.fact, date: p.date, meta: p.folder + ' · ' + p.sub + ' · ' + p.area, ring: s.open === p.id ? ink : 'transparent', open: () => this.put({ open: p.id, closing: false, moving: false, movedNote: null }) });
    const fresh = this.all().filter((p) => p.fresh && inArea(p)).map(row);
    const folder = s.folder ? this.folders().find((f) => f.name === s.folder) : null;
    const inYear = (p) => !s.year || p.year === s.year || (s.year === 'Older' && Number(p.year) < 2025);
    const sample = folder ? this.all().filter((p) => p.folder === folder.name && inYear(p) && inArea(p)) : [];
    const folderTotal = folder ? count(folder) : 0;
    let left = folderTotal;
    const subs = folder ? folder.subs.map(([name, w], i) => {
      const have = sample.filter((p) => p.sub === name).length;
      const k = i === folder.subs.length - 1 ? left : Math.min(left, Math.max(have, Math.round(folderTotal * w)));
      left -= k;
      return { name, k, count: String(k), open: () => this.put({ sub: name, flip: s.flip + 1 }) };
    }).filter((x) => x.k > 0) : [];
    const sub = s.sub ? subs.find((x) => x.name === s.sub) : null;
    const inFolder = sample.filter((p) => !s.sub || p.sub === s.sub).map(row);
    const total = s.sub ? (sub ? sub.k : 0) : folderTotal;
    const more = Math.max(0, total - inFolder.length);
    const when = s.year === 'Older' ? 'earlier years' : s.year ? s.year : 'all years';
    const open = s.open ? this.all().find((p) => p.id === s.open) : null;
    const showAdded = s.added > 0 && s.area !== 'Business';
    const n = fresh.length + (showAdded && s.added === 2 ? 1 : 0);
    return {
      paper, sheet, ink, stamp, hlText: night ? '#FFF04D' : '#1F2DBA', hl: night ? '#3B45C4' : '#FFF04D', act: night ? '#FFDDE4' : '#1F2DBA', actText: night ? '#1C2370' : '#FFF6F7', iconLine: night ? '#FFF04D' : 'currentColor', iconOp: night ? '0' : '1', solidLine: night ? 'currentColor' : '#FFF04D', solidOp: night ? '1' : '0', bar: night ? '#FFDDE4' : '#1F2DBA', barText: night ? '#121750' : stocks[s.area],
      page: night ? '#FFF6F7' : '#FFFFFF', pageInk: '#1F2DBA',
      isEmpty: !!s.empty, hasPapers: !s.empty,
      summary: s.empty ? 'No papers yet.' : (n ? n + (n === 1 ? ' paper' : ' papers') + ' came in since yesterday.' : 'Nothing new since yesterday.') + this.filedLine(s, inArea),
      ...this.inbox(s, inArea),
      isHome: !folder, isFolder: !!folder, viewCls: s.flip % 2 ? 'a-in' : 'a-in2',
      fresh: s.empty ? [] : fresh, hasFresh: !s.empty && fresh.length > 0,
      addedReading: showAdded && s.added === 1, addedDone: showAdded && s.added === 2, add: () => this.add(),
      addLabel: s.added === 1 ? 'Reading it…' : 'Add a paper',
      years: ['2026', '2025', 'Older'].map((y) => ({ label: y, on: s.year === y, bg: s.year === y ? ink : 'transparent', fg: s.year === y ? paper : ink, pick: () => this.put({ year: s.year === y ? null : y }) })),
      folders: this.folders().map((f) => ({ name: f.name, count: String(count(f)), fade: count(f) ? 1 : 0.45, open: () => this.put({ folder: f.name, sub: null, flip: s.flip + 1 }) })),
      folderName: folder ? folder.name + (s.sub ? ', ' + s.sub : '') : '', folderLine: folder ? total + (total === 1 ? ' paper' : ' papers') + ' in ' + when + '.' : '',
      subs, hasSubs: !!folder && !s.sub && subs.length > 0, backLabel: s.sub ? s.folder : 'All folders',
      inFolder, hasMore: more > 0, moreLabel: 'and ' + more + ' more', folderEmpty: folder ? total === 0 : false,
      back: () => this.put(s.sub ? { sub: null, flip: s.flip + 1 } : { folder: null, flip: s.flip + 1 }),
      topScroll: (e) => this.topScroll(e), shutMenu: (e) => { e.currentTarget.closest('details').open = false; },
      areas: ['Everything', 'Household', 'Business'].map((label) => ({ label: label === 'Everything' ? 'All' : label, longLabel: label === 'Everything' ? 'All areas' : label, find: label === 'Everything' ? 'Find or ask' : 'Find in ' + label + ', or ask', dot: stocks[label], strong: ({ Everything: '#FF6F91', Household: '#2FC27D', Business: '#4A9DFF' })[label], ring: s.area === label ? '#FFF04D' : 'transparent', weight: s.area === label ? 600 : 400, on: s.area === label, bg: s.area === label ? ink : 'transparent', fg: s.area === label ? paper : ink, pick: () => this.put({ area: label }) })),
      isOpen: !!open, openCls: s.closing ? 'a-slideout' : 'a-slidein', closePaper: () => this.close(),
      openTitle: open ? open.title : '', openMeta: open ? open.folder + ' · ' + open.sub + ' · ' + open.area + ' · ' + open.date : '', openFrom: open ? open.from : '', openHead: open ? open.head : '', openBig: open ? open.big : '',
      openShort: open ? (open.short || '') : '', openFacts: open ? open.facts.map(([k, v]) => ({ k, v })) : [], openLinks: open ? open.links.map((label) => ({ label })) : [],
      openHasCard: open ? !!open.card : false, openCard: open ? (open.card || '') : '',
      ...this.moving(s, open, ink, paper),
      ...this.todoVals(open, s)
    };
  }
  filedLine(s, inArea) {
    const k = s.problems ? this.inboxProblems().filter(inArea).filter((r) => !(s.answered || {})[r.id]).length : 0;
    return k ? (k === 1 ? ' 1 file from your Inbox folder needs a look.' : ' ' + k + ' files from your Inbox folder need a look.') : ' Everything is put away.';
  }
  // Check asks the one question: is this the right area? Yes keeps it there, another area moves it (ARC-027).
  // No moves the paper to that area and keeps its folder, as Move does (ARC-027); Undo puts it back.
  answer(r, area) {
    const s = this.cur();
    const paper = this.papers().find((x) => x.id === r.paper);
    const where = paper.folder + (paper.sub ? ', ' + paper.sub : '');
    const moved = area === r.area ? s.moved : { ...(s.moved || {}), [paper.id]: { area, folder: paper.folder, sub: paper.sub } };
    const text = area === r.area ? 'Kept ' + r.name + ' in ' + area + '.' : 'Moved ' + r.name + ' to ' + area + ', ' + where + '.';
    this.put({ moved, asking: null, answered: { ...(s.answered || {}), [r.id]: area }, inboxNote: { id: r.id, paper: paper.id, text } });
  }
  unanswer() {
    const s = this.cur();
    if (!s.inboxNote) return;
    const answered = { ...(s.answered || {}) }; delete answered[s.inboxNote.id];
    const moved = { ...(s.moved || {}) }; delete moved[s.inboxNote.paper];
    this.put({ answered, moved, inboxNote: null });
  }
  inbox(s, inArea) {
    const rows = s.problems ? this.inboxProblems().filter(inArea).filter((r) => !(s.answered || {})[r.id]) : [];
    return {
      hasInbox: rows.length > 0 || !!s.inboxNote,
      inboxRows: rows.map((r) => ({ name: r.name, stamp: r.stamp, text: r.text, meta: r.area, hasOpen: !!r.paper, open: () => this.put({ open: r.paper, closing: false, moving: false, movedNote: null }),
        // Yes is the primary answer; another area is picked the way an opened mail moves (MTR-029), at once.
        hasChoices: !!r.ask, yesLabel: 'Yes, ' + r.area, yes: () => this.answer(r, r.area),
        notAsking: !!r.ask && s.asking !== r.id, isAsking: !!r.ask && s.asking === r.id,
        startAsk: () => this.put({ asking: r.id }), cancelAsk: () => this.put({ asking: null }),
        areas: ['Household', 'Business'].filter((a) => a !== r.area).map((a) => ({ label: a, strong: ({ Household: '#2FC27D', Business: '#4A9DFF' })[a], pick: () => this.answer(r, a) })) })),
      hasInboxNote: !!s.inboxNote, inboxNote: s.inboxNote ? s.inboxNote.text : '', undoInbox: () => this.unanswer()
    };
  }
  // What goes with a paper, one row each with its icon (#323).
  withRows(open) {
    const row = (label) => ({ label: label.replace(/, in (Papers|Money|What I know)$/, ''), where: /in Money$/.test(label) ? 'Money' : /in What I know$/.test(label) ? 'What I know' : /^Mail from/.test(label) ? 'Mail' : 'Papers', mail: /^Mail from/.test(label), money: /in Money$/.test(label), paper: !/^Mail from/.test(label) && !/in Money$/.test(label), reply: false, plain: false, out: false, inside: true });
    return open ? open.links.map(row) : [];
  }
  // The todos of a paper, each with its own Done, and one opened as on Today (#323).
  todoVals(open, s) {
    const lower = (t) => t.charAt(0).toLowerCase() + t.slice(1);
    const todos = open && open.todos ? open.todos : [];
    const td = s.td !== null && s.td !== undefined ? todos[s.td] : null;
    const doneIt = (i, stamp, said) => this.put({ tdone: { ...s.tdone, [open.id + ':' + i]: { stamp, said } }, td: null });
    return {
      ...this.eventVals(open, s),
      ...this.histVals(open ? 'paper:' + open.id : 'none', open ? this.history(open, s) : []),
      ...this.askVals(open ? 'paper:' + open.id : 'none', open ? open.ask : null, s),
      openHasTodos: todos.length > 0, todoHead: 'To do', paperView: !td, todoView: !!td,
      openTodos: todos.map((t, i) => { const d = (s.tdone || {})[open.id + ':' + i]; return { title: t.title, why: t.why, openLabel: t.detail || 'Show me how', laterTag: '', canLater: true, done: t.done, live: !d, gone: !!d, stamp: d ? d.stamp : '', said: d ? d.said : '', open: () => this.put({ td: i }), finish: () => doneIt(i, t.stamp, t.said), skip: () => doneIt(i, 'Removed', 'Not needed: ' + t.title + '.'), tomorrow: () => doneIt(i, 'Later', 'Back tomorrow: ' + lower(t.title) + '.'), threeDays: () => doneIt(i, 'Later', 'Back in three days: ' + lower(t.title) + '.'), nextWeek: () => doneIt(i, 'Later', 'Back next week: ' + lower(t.title) + '.'), undo: () => { const tdone = { ...s.tdone }; delete tdone[open.id + ':' + i]; this.put({ tdone }); } }; }),
      line: (this.props.nightShift ?? false) ? 'rgba(255, 221, 228, .22)' : 'rgba(31, 45, 186, .18)',
      withRows: this.withRows(open), hasWith: !!open && open.links.length > 0,
      todoBack: 'Back to the paper', backToMail: () => this.put({ td: null, change: false }),
      ...(td ? { openTitle: td.title, openWhy: td.why, openDone: td.done, openSteps: td.steps.map((x, k) => this.step(x, k, s)), openCopy: [], openGo: td.go, openHasMail: false,
        finishOpen: () => doneIt(s.td, td.stamp, td.said), openCanSkip: true, skipOpen: () => doneIt(s.td, 'Removed', 'Not needed: ' + td.title + '.'), openTomorrow: () => doneIt(s.td, 'Later', 'Back tomorrow: ' + lower(td.title) + '.'), openThreeDays: () => doneIt(s.td, 'Later', 'Back in three days: ' + lower(td.title) + '.'), openNextWeek: () => doneIt(s.td, 'Later', 'Back next week: ' + lower(td.title) + '.'), changeOpen: !!s.change, changeOpenNot: !s.change, changePad: s.change ? '14px' : '0', toggleChange: () => this.put({ change: !s.change }), canMute: false, changeLines: [], changeMore: false, dropIn: false } : {})
    };
  }
  moving(s, open, ink, paper) {
    const keep = open ? this.keeps()[open.id] : null;
    const side = open && open.area === 'Business' ? 1 : 0;
    const tops = open ? this.folders().filter((f) => f.n['2026'][side] + f.n['2025'][side] > 0) : [];
    const to = s.moveTo ? this.folders().find((f) => f.name === s.moveTo) : null;
    const typed = (s.newName || '').trim();
    const same = (folder, sub) => open.folder === folder && (open.sub || null) === (sub || null);
    const row = (label, on, here, pick) => ({ label, here: here ? 'Now here' : '', isHere: here, on, mark: on ? ink : 'transparent', bg: on ? paper : 'transparent', pick });
    return {
      notMoving: !!open && !s.moving, isMoving: !!open && s.moving === 'folder', isMovingArea: !!open && s.moving === 'area',
      movePlace: open ? open.folder + (open.sub ? ', ' + open.sub : '') : '',
      startMoveArea: () => this.put({ moving: 'area', movedNote: null }),
      startMove: () => this.put({ moving: 'folder', moveTo: null, moveSub: null, newName: '', newOpen: false, movedNote: null }),
      cancelMove: () => this.put({ moving: false, newName: '', newOpen: false }),
      canRemove: !!open && !keep, removePaper: () => this.remove(),
      hasKeep: !!keep, keepLine: keep ? 'Kept until ' + keep + ': bills, receipts and statements stay seven years, so Remove comes back then.' : '',
      atTop: !to, inTop: !!to,
      moveAreas: open ? ['Household', 'Business'].filter((name) => name !== open.area).map((name) => ({ label: name, strong: ({ Household: '#2FC27D', Business: '#4A9DFF' })[name], pick: () => this.moveToArea(name) })) : [],
      moveTops: tops.map((f) => ({ name: f.name, inside: f.subs.map(([n]) => n).join(', '), here: open.folder === f.name ? 'Now here' : '', isHere: open.folder === f.name, open: () => this.put({ moveTo: f.name, moveSub: open.folder === f.name ? open.sub : null, newName: '', newOpen: false }) })),
      moveFolder: to ? to.name : '', backToAll: () => this.put({ moveTo: null, moveSub: null, newName: '', newOpen: false }),
      moveSubs: to ? [row('Straight in ' + to.name, !s.moveSub && !s.newOpen, same(to.name, null), () => this.put({ moveSub: null, newOpen: false, newName: '' })),
        ...to.subs.map(([name]) => row(name, s.moveSub === name && !s.newOpen, same(to.name, name), () => this.put({ moveSub: name, newOpen: false, newName: '' })))] : [],
      newClosed: !!to && !s.newOpen, newIsOpen: !!to && !!s.newOpen, openNew: () => this.put({ newOpen: true, moveSub: null }),
      newLabel: to ? 'New folder in ' + to.name : '', newName: s.newName || '', typeNew: (e) => this.put({ newName: e.target.value }),
      canMove: !!to && (!s.newOpen || !!typed) && !same(to.name, s.newOpen ? typed : s.moveSub),
      moveLabel: to ? 'Move to ' + to.name + (s.newOpen ? (typed ? ', ' + typed : '') : s.moveSub ? ', ' + s.moveSub : '') : '',
      doMove: () => this.move(),
      hasMoved: !!s.movedNote && !!open, movedNote: s.movedNote || '', undoMove: () => this.undoMove(),
      hasRemoved: !!s.removedNote && !open, removedNote: s.removedNote ? s.removedNote.text : '', undoRemove: () => this.undoRemove()
    };
  }
}
