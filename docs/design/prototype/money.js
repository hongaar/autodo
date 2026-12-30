class Component extends DCLogic {
  /** Accounts by kind: everyday, savings or investments. `hand`: added by hand, so its value is what you gave last. */
  accounts() {
    const s = this.cur();
    return [
      { id: 'cur', kind: 'everyday', area: 'Household', name: 'Current account', sub: 'Fakebank · ends in 4821 · fetched today 03:10', bal: 3412.18, change: 140 },
      { id: 'eur', kind: 'everyday', area: 'Household', name: 'Euro balance', sub: 'Wise · ends in 3390 · fetched today 03:10', bal: 2480.15, change: 120, inBalance: true, interest: 1.09, off: { amt: 1.09, since: '1 December', asks: true } },
      { id: 'biz', kind: 'everyday', area: 'Business', name: 'Business account', sub: 'Revolut Business · ends in 7702 · fetched today 03:10', bal: 7914.02, change: 180 },
      { id: 'sav', kind: 'savings', area: 'Household', name: 'Savings', sub: 'Fakebank · ends in 0937 · fetched today 03:10', bal: 21500, change: 300, interest: 286.4, moved: 2900 },
      { id: 'tax', kind: 'savings', area: 'Business', name: 'Tax savings', sub: 'Fakebank · no IBAN · fetched today 03:10', bal: 1284, change: 300, interest: 9.12, moved: 1200 },
      { id: 'inv', kind: 'investments', area: 'Household', name: 'Investments', bal: 14200, change: 200, hand: true, on: '30 Nov', given: 14000, since: 200, put: 12000, from: 'Broker Noord' },
      { id: 'stk', kind: 'investments', area: 'Household', name: 'Stocks', sub: 'Fakebroker · fetched today 03:10', bal: 3150.4, change: 60, put: 2800, paid: 41.2 },
      ...s.addedAcc
    ].map((a) => ({ ...a, ...(s.accEdits[a.id] || {}) })).filter((a) => !a.gone).map((a) => (a.hand ? { ...a, sub: 'By hand · value of ' + a.on } : a));
  }
  moves() {
    const eur = this.accounts().find((a) => a.id === 'eur');
    return [
      ...(eur && eur.inBalance ? [{ id: 'rente-eur', cat: 'income', catFrom: 'balance', derived: eur, area: 'Household', acc: 'eur', who: 'Interest, December', date: '9 Dec', amt: eur.off.amt, state: 'none', what: 'So far', why: 'Wise adds interest to your balance without a payment. You said so on 2 December, so I work it out from the balance every day. It grows until the month is over.', says: '', filed: 'Household.' }] : []),
      { id: 'vos', cat: 'income', catFrom: 'income', area: 'Business', acc: 'biz', who: 'Studio Vos', date: '9 Dec', amt: 1210, state: 'matched', what: 'Invoice 2026-029', why: 'Invoice 2026-029 to Studio Vos. Same amount, and they put the invoice number in the description.', paper: 'Invoice 2026-029 to Studio Vos, in Papers', says: 'Invoice 2026-029', filed: 'Business, Income, Studio Vos.' },
      { id: 'eneco', cat: 'energy', catFrom: 'plan', area: 'Household', acc: 'cur', who: 'Eneco', date: '8 Dec', amt: -142.1, state: 'matched', what: 'Bill for November', why: 'The Eneco bill for November. Same amount, and the bill said it would be collected around this date.', paper: 'Eneco, bill for November, in Papers', says: 'Direct debit, customer 55 20 183', filed: 'Household, Energy.' },
      { id: 'kantoor', cat: 'office', catFrom: 'ai', area: 'Business', acc: 'biz', who: 'Kantoorhal', date: '8 Dec', amt: -64.9, state: 'matched', what: 'Receipt 48213', why: 'Receipt 48213 from the order confirmation. Same amount, same day.', paper: 'Kantoorhal, receipt 48213, in Papers', says: 'Card payment, order 48213', filed: 'Business, Costs, Office. VAT € 11,26 counts for this quarter.' },
      { id: 'druk', cat: 'office', catFrom: 'ai', area: 'Business', acc: 'biz', who: 'Drukwerkdeal', date: '8 Dec', amt: -121, state: 'matched', what: 'Receipt DD-7731', why: 'Receipt DD-7731 from their mail. Same amount, same day.', paper: 'Drukwerkdeal, receipt DD-7731, in Papers', says: 'Card payment, DD-7731', filed: 'Business, Costs, Print. VAT € 21,00 counts for this quarter.' },
      { id: 'transip', cat: 'software', catFrom: 'ai', area: 'Business', acc: 'biz', who: 'Transip', date: '8 Dec', amt: -9.68, state: 'matched', what: 'Invoice December', why: 'Their invoice for December. Same amount.', paper: 'Transip, invoice December, in Papers', says: 'Card payment, hosting', filed: 'Business, Costs, Software.' },
      { id: 'ns', cat: 'transport', catFrom: 'ai', area: 'Business', acc: 'biz', who: 'NS', date: '8 Dec', amt: -27.4, state: 'matched', what: 'Ticket to a client', why: 'The ticket in your NS mail of the same day.', paper: 'NS, ticket 8 Dec, in Papers', says: 'Card payment, e-ticket', filed: 'Business, Costs, Travel.' },
      { id: 'bakker', cat: 'housing', catFrom: 'ai', area: null, acc: 'cur', who: 'Bakker Dakwerken', date: '7 Dec', amt: -240, state: 'needs', what: 'Home or business?', why: 'A gutter repair, invoice 1182, paid from the current account. It is not in any books yet.', card: '€240 to Bakker Dakwerken', says: 'Gutter repair, invoice 1182', filed: 'Not put anywhere yet. It waits for your answer.' },
      { id: 'linde', cat: 'health', catFrom: 'ai', area: 'Household', acc: 'cur', who: 'Tandartspraktijk Linde', date: '7 Dec', amt: -86.4, state: 'maybe', what: '', why: 'One bill has the same amount and a date close by, but the bank only says "Linde". Is it this one?', says: 'Payment 3391', filed: 'Household. It goes with its bill once you say so.', maybe: ['p3391'] },
      { id: 'parkeren', cat: 'transport', catFrom: 'ai', area: 'Household', acc: 'cur', who: 'Gemeente Utrecht', date: '6 Dec', amt: -45, state: 'maybe', what: '', why: 'Two papers have this amount and a date close by. Which one did this pay?', says: 'Parking permit', filed: 'Household. It goes with its paper once you say which.', maybe: ['p-permit', 'p-fine'] },
      { id: 'coolblue', cat: 'office', catFrom: 'ai', area: 'Business', acc: 'biz', who: 'Coolblue', date: '5 Dec', amt: -349, state: 'nopaper', what: 'No paper yet', why: 'No paper yet. Your business books need one for this payment. If you have it, link it.', says: 'Order 7718823', filed: 'Business. No folder yet.' },
      { id: 'spotify', cat: 'leisure', catFrom: 'ai', area: 'Household', acc: 'cur', who: 'Spotify', date: '3 Dec', amt: -17.99, state: 'none', what: 'Every month', why: 'It comes back every month. The next one is around 3 January.', says: 'Spotify P2F8C1', filed: 'Household.' },
      { id: 'groen', cat: 'groceries', catFrom: 'rule', area: 'Household', acc: 'cur', who: 'Supermarkt Groen', date: '7 Dec', amt: -58.12, state: 'none', what: '', why: 'Your 7th payment to Supermarkt Groen this month, € 412,30 in all.', says: 'Card payment', filed: 'Household.' },
      { id: 'pizza', cat: 'eatout', catFrom: 'ai', area: 'Household', acc: 'cur', who: 'Pizzeria Napoli', date: '6 Dec', amt: -48.5, state: 'none', what: '', why: 'The last time was 14 November, € 41,00.', says: 'Card payment', filed: 'Household.' },
      { id: 'dier', cat: 'pets', catFrom: 'new', area: 'Household', acc: 'cur', who: 'Dierenkliniek Oost', date: '4 Dec', amt: -64.5, state: 'none', what: '', why: '', says: 'Card payment, consult and vaccination', filed: 'Household.' },
      { id: 'unsorted', cat: null, catFrom: 'none', area: 'Household', acc: 'cur', who: 'QX Services 2231', date: '2 Dec', amt: -12.5, state: 'none', what: '', why: '', says: 'Card payment, terminal QX2231', filed: 'Household.' },
      { id: 'spaar', cat: 'own', catFrom: 'own', area: 'Household', acc: 'cur', who: 'Savings', date: '1 Dec', amt: -300, state: 'none', what: 'To your savings', why: '', says: 'Transfer to account ending in 0937', filed: 'Household.' },
      { id: 'inleg', cat: 'own', catFrom: 'hand', area: 'Household', acc: 'cur', who: 'Broker Noord', date: '1 Dec', amt: -200, state: 'none', what: 'To your investments', why: '', says: 'Monthly deposit', filed: 'Household.' },
      { id: 'spaar-in', opens: 'spaar', cat: 'own', catFrom: 'own', area: 'Household', acc: 'sav', who: 'Current account', date: '1 Dec', amt: 300, state: 'none', what: 'From your current account', why: '', says: 'Transfer', filed: 'Household.' },
      { id: 'inleg-in', opens: 'inleg', cat: 'own', catFrom: 'hand', area: 'Household', acc: 'inv', who: 'Current account', date: '1 Dec', amt: 200, state: 'none', what: 'From your current account', why: '', says: 'Monthly deposit', filed: 'Household.' },
      { id: 'rente', cat: 'income', catFrom: 'interest', area: 'Household', acc: 'sav', who: 'Interest', date: '30 Nov', amt: 24.8, state: 'none', what: '', why: '', says: 'Interest November', filed: 'Household.' },
      { id: 'dividend', cat: 'income', catFrom: 'dividend', area: 'Household', acc: 'stk', who: 'Dividend', date: '4 Dec', amt: 6.4, state: 'none', what: 'Example Fund', why: '', says: 'Dividend Example Fund', filed: 'Household.' },
      { id: 'salary', cat: 'income', catFrom: 'income', area: 'Household', acc: 'cur', who: 'Noord Onderwijs', date: '25 Nov', amt: 2950, state: 'matched', what: 'Salary November', why: 'The payslip for November. Same net amount.', paper: 'Payslip November, in Papers', says: 'Salary 11-2026', filed: 'Household, Income, Salary.' }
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
      { id: 'hub', area: 'Household', who: 'Stichting Betaalhub', what: '', per: 'year', amt: 7, next: '6 Mar', since: 'March 2025', times: 2, about: '', paper: null, renews: '', cancel: '', from: '', pays: [['6 Mar 2026', 7], ['6 Mar 2025', 7]] },
      { id: 'adobe', area: 'Business', who: 'Adobe', what: 'Creative Cloud', per: 'month', amt: 72.6, next: '1 Jan', since: 'February 2024', times: 34, about: '', paper: 'Adobe, invoice December', renews: '', cancel: '', from: '', pays: [['1 Dec', 72.6], ['1 Nov', 72.6], ['1 Oct', 72.6], ['1 Sep', 72.6]] },
      { id: 'transip', area: 'Business', who: 'Transip', what: 'Hosting', per: 'month', amt: 9.68, next: '8 Jan', since: 'June 2024', times: 19, about: '', paper: 'Transip, invoice December', renews: '', cancel: '', from: '', pays: [['8 Dec', 9.68], ['8 Nov', 9.68], ['8 Oct', 9.68], ['8 Sep', 9.68]] }
    ];
  }
  /** The subscriptions under the name you gave them; `bank` keeps the name the bank says. */
  named(s) { return this.subs().map((x) => ({ ...x, bank: x.who, who: s.names[x.id] || x.who, what: s.names[x.id] ? '' : x.what })); }
  /** A payment under the name you gave its subscription (#571). */
  whoOf(m, s) { const x = this.named(s).find((y) => y.bank === m.who && y.bank !== y.who); return x ? { ...m, who: x.who, bank: m.who } : m; }
  nameVals(o, s) {
    const done = (text, names) => this.put({ naming: false, names, said2: { text, prev: s.names } });
    return {
      subRenamed: !!s.names[o.id], subBank: o.bank, naming: !!s.naming, notNaming: !s.naming, newName: s.newName ?? o.who,
      setName: (e) => this.put({ newName: e.target.value }), startName: () => this.put({ naming: true, newName: o.who, said2: null }), stopName: () => this.put({ naming: false }),
      saveName: () => { const n = (s.newName || '').trim(); const names = { ...s.names }; if (n && n !== o.bank) names[o.id] = n; else delete names[o.id]; done(names[o.id] ? 'You call it ' + n + ' now.' : 'It is called ' + o.bank + ' again.', names); },
      nameDone: !!s.said2, nameSaid: s.said2 ? s.said2.text : '', undoName: () => this.put({ names: s.said2.prev, said2: null })
    };
  }
  /** A subscription opened: In short, its card or todo, Dates, For, Payments, Related, and what you can say. */
  subVals(s, eur) {
    const o = s.sub ? this.named(s).find((x) => x.id === s.sub) : null;
    if (!o) return { isSub: false, naming: false, notNaming: true, subRenamed: false, nameDone: false };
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
      isSub: true, ...this.nameVals(o, s), subWho: o.who + (o.what ? ', ' + o.what.toLowerCase() : ''), subAmt: eur(o.amt), subPer: { month: 'a month', quarter: 'a quarter', year: 'a year' }[o.per],
      subMeta: every + ' · ' + o.area + (o.isNew ? ' · New' : ''), subWhy: why,
      subAsk: !!ask && !answered, subAskDone: !!answered, subAskSaid: answered || '', undoSubAsk: () => { const a = { ...s.answeredSub }; delete a[o.id]; this.put({ answeredSub: a }); },
      subAskHead: o.card ? 'On Today' : 'A todo for you', subQ: o.card || o.todo || '', subQWhy: o.card ? 'It costs € 24,00 more a year. Keep it, or cancel it with them?' : (o.todoWhy || ''),
      subAnswers: o.contract && o.todo ? [['I’ve compared them', 'Done. Switching? The new supplier cancels ' + o.who + ' for you; I’ll see when the payments stop.']].map(([label, said2]) => ({ label, pick: () => this.put({ answeredSub: { ...s.answeredSub, [o.id]: said2 } }) })) : (o.card || o.todo) ? [['Keep it', 'Kept. I won’t ask about ' + o.who + ' again until something changes.'], ['I’ll cancel it', 'Cancel ' + o.who + ' is a todo on Today now. Cancel it with them yourself; I’ll see when the payments stop.']].map(([label, said2]) => ({ label, pick: () => this.put({ answeredSub: { ...s.answeredSub, [o.id]: said2 } }) })) : [],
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
  /** Categories (#22): a fixed list to start, kept as data, so a new one can join (made by the AI model or by you). */
  catList(s) {
    const fixed = [['housing', 'Housing'], ['energy', 'Energy and water'], ['phone', 'Phone and internet'], ['groceries', 'Groceries'], ['eatout', 'Eating out'], ['transport', 'Transport'], ['insurance', 'Insurance'], ['health', 'Health'], ['children', 'Children'], ['shopping', 'Shopping'], ['leisure', 'Leisure'], ['taxes', 'Taxes'], ['gifts', 'Gifts and giving'], ['office', 'Office and supplies'], ['software', 'Software and services'], ['other', 'Other']];
    return [...fixed.map(([id, name]) => ({ id, name })), { id: 'pets', name: 'Pets', isNew: true }, ...(s.added || []).map((name) => ({ id: 'my-' + name.toLowerCase(), name, isNew: true })), { id: 'income', name: 'Income', apart: true }, { id: 'own', name: 'Between your accounts', apart: true }];
  }
  catName(id, s) { const c = this.catList(s).find((x) => x.id === id); return c ? c.name : 'Not sorted yet'; }
  catOf(m, s) { return s.recat[m.id] || m.cat; }
  /** What went out this month that is not in the list below: the mortgage, earlier groceries, and so on. */
  spentBefore() {
    return [['Household', 'housing', 1150], ['Household', 'groceries', 354.18], ['Household', 'eatout', 116], ['Household', 'transport', 86], ['Business', 'software', 72.6]];
  }
  usual() { return { Household: { housing: 1150, groceries: 468, eatout: 118, transport: 142, energy: 139, health: 22, leisure: 30 }, Business: { office: 210, software: 82, transport: 61 } }; }
  /** Spending per category this month for the areas in view; money in and moves between your own accounts don't count. */
  spending(s) {
    const inView = (area) => s.area === 'Everything' || area === s.area;
    const t = {};
    const add = (area, cat, amt) => { if (area ? !inView(area) : s.area !== 'Everything') return; const x = t[cat] || (t[cat] = { amt: 0, areas: {} }); x.amt += amt; if (area) x.areas[area] = (x.areas[area] || 0) + amt; };
    this.spentBefore().forEach(([area, cat, amt]) => add(area, cat, amt));
    this.moves().filter((m) => m.amt < 0 && m.date.endsWith('Dec')).forEach((m) => { const c = this.catOf(m, s); if (c !== 'own' && c !== 'income') add(m.area, c, -m.amt); });
    return t;
  }
  limitOf(cat, s) {
    const all = { 'Household:groceries': 500, 'Household:eatout': 125, ...s.limits };
    const areas = s.area === 'Everything' ? ['Household', 'Business'] : [s.area];
    const found = areas.map((a) => [a, all[a + ':' + cat]]).filter(([, v]) => v);
    return found.length ? { area: found[0][0], amt: found[0][1] } : null;
  }
  spendVals(s, eur, round) {
    const t = this.spending(s);
    const rows = Object.entries(t).map(([id, x]) => ({ id, ...x })).sort((a, b) => b.amt - a.amt);
    const total = rows.reduce((n, r) => n + r.amt, 0);
    const usualOf = (id) => { const u = this.usual(); const areas = s.area === 'Everything' ? ['Household', 'Business'] : [s.area]; const v = areas.reduce((n, a) => n + ((u[a] || {})[id] || 0), 0); return v || null; };
    const limitLine = (r) => { const l = this.limitOf(r.id, s); if (!l) return null; const amt = s.area === 'Everything' ? (r.areas[l.area] || 0) : r.amt; return { over: amt > l.amt, left: Math.abs(l.amt - amt), lim: l.amt }; };
    const name = (id) => this.catName(id, s);
    const lim = rows.map((r) => ({ r, l: limitLine(r) })).filter((x) => x.l);
    const over = lim.filter((x) => x.l.over).sort((a, b) => b.l.left - a.l.left)[0];
    const near = lim.filter((x) => !x.l.over).sort((a, b) => a.l.left - b.l.left)[0];
    const top = rows.slice(0, 2).map((r) => name(r.id).toLowerCase());
    const clause = over ? ' ' + name(over.r.id) + ' is ' + eur(over.l.left) + ' over its limit.' : near ? ' ' + eur(near.l.left) + ' is left for ' + name(near.r.id).toLowerCase() + '.' : '';
    const text = 'went out this month' + (top.length ? ', most of it on ' + top.join(', then on ') : '') + '.' + clause;
    const catRows = rows.map((r) => { const l = limitLine(r); const u = usualOf(r.id); const c = this.catList(s).find((x) => x.id === r.id);
      return { name: name(r.id), amt: eur(r.amt), isNew: !!(c && c.isNew), over: !!(l && l.over), meta: l ? (l.over ? eur(l.left) + ' over your ' + round(l.lim) + ' limit' : eur(l.left) + ' left of ' + round(l.lim)) : u ? 'Usually about ' + round(u) : 'New this month', on: s.cat === r.id, pick: () => { this.put({ cat: r.id, acc: null, limiting: false, flip: s.flip + 1 }); this.toMoves(); } }; });
    // One category in view: its figure, what is usual, and its limit.
    const cat = s.cat, r = cat ? (t[cat] || { amt: 0, areas: {} }) : null;
    const l = cat ? limitLine({ id: cat, ...r }) : null, u = cat ? usualOf(cat) : null;
    const areasWith = r ? Object.keys(r.areas) : [];
    const limArea = s.area !== 'Everything' ? s.area : areasWith.length === 1 ? areasWith[0] : null;
    const key = limArea + ':' + cat;
    return {
      spent: { figure: eur(total), text, catRows },
      catListOpen: !!s.catListOpen, toggleCatList: () => this.put({ catListOpen: !s.catListOpen, accOpen: false }),
      catList: [{ id: null, amt: total }, ...rows].map((r) => ({ name: r.id ? name(r.id) : 'Every category', amt: eur(r.amt), on: s.cat === r.id, weight: s.cat === r.id ? 700 : 500, bg: s.cat === r.id ? 'rgba(0,0,0,.06)' : 'transparent', pick: () => this.put({ cat: r.id, acc: r.id ? null : s.acc, catListOpen: false, limiting: false, flip: s.flip + 1 }) })),
      catOn: !!cat, catOff: !cat, catChip: cat ? name(cat) : '', clearCat: () => this.put({ cat: null, limiting: false, flip: s.flip + 1 }),
      catSum: cat ? eur(r.amt) + ' on ' + name(cat).toLowerCase() + ' this month.' + (u ? ' Usually about ' + round(u) + ' a month.' : '') : '',
      catLimit: l ? (l.over ? eur(l.left) + ' over your limit of ' + round(l.lim) + '.' : eur(l.left) + ' left of your limit of ' + round(l.lim) + '.') : '', hasLimit: !!l, catOver: !!(l && l.over),
      canLimit: !!limArea && !s.limiting, limitLabel: l ? 'Change the limit' : 'Set a monthly limit', noLimitArea: !limArea && !!cat, limitAreaNote: 'It is in more than one area. Pick an area to set a limit.',
      limiting: !!s.limiting, limitValue: l ? String(l.lim) : String(Math.ceil(((u || (r && r.amt) || 100) * 1.1) / 10) * 10),
      limitFor: 'A monthly limit for ' + (cat ? name(cat).toLowerCase() : '') + (limArea ? ' in ' + limArea : ''),
      startLimit: () => this.put({ limiting: true }), stopLimit: () => this.put({ limiting: false }),
      saveLimit: () => this.put({ limiting: false, limits: { ...s.limits, [key]: cat === 'eatout' ? 175 : 450 } }),
      dropLimit: () => this.put({ limiting: false, limits: { ...s.limits, [key]: 0 } }), canDrop: !!l
    };
  }
  /** An opened payment's category: why it is there, and changing it for every payment to the same name. */
  catVals(open, s) {
    if (!open) return { moveOpen: false, hasCat: false, catAsk: '', catApart: [], catGoes: '', addingCat: false, notAdding: true, catName: '', catWhy: '', catPicking: false, catIdle: false, catPicks: [], catDone: false };
    const id = this.catOf(open, s);
    const why = s.recat[open.id] ? 'You put it here.' : ({
      plan: 'From your ' + open.who + ' plan in Comes back: energy.',
      rule: 'You put ' + open.who + ' in ' + this.catName(id, s).toLowerCase() + ' before, so I do that every time.',
      ai: 'I guessed this from the name and what the bank says.',
      new: 'None of the categories fit, so I made a new one.',
      none: 'I couldn’t sort this one.',
      hand: 'It moved between your own accounts, so it is not spending. You said payments to Broker Noord go to your investments.',
      interest: 'Money in on a savings account that you did not move there yourself, so it is interest. Interest is income.',
      balance: 'It is interest, and interest is income.',
      dividend: 'A dividend from your investments. Dividends are income.',
      own: 'It moved between your own accounts, so it is not spending.',
      income: 'Money in. It doesn’t count as going out.'
    })[open.catFrom];
    const done = s.catSaid[open.id];
    const pick = (cid, name, extra) => {
      const same = this.moves().filter((m) => m.who === (open.bank || open.who));
      const recat = { ...s.recat }; same.forEach((m) => { recat[m.id] = cid; });
      const earlier = open.who === 'Supermarkt Groen' ? 6 : 2;
      this.put({ ...(extra || {}), recat, catPicking: false, newCat: '', catSaid: { ...s.catSaid, [open.id]: { text: name + '. Every payment to ' + open.who + ' goes here now, and the ' + earlier + ' earlier ones too.', prev: { ...s.recat } } } });
    };
    const night = this.props.nightShift, ink = night ? '#FFDDE4' : '#1F2DBA';
    const chip = (c) => { const on = c.id === id; return { name: c.name, on, weight: on ? 700 : 500, bg: on ? (night ? '#3B45C4' : '#FFF04D') : 'transparent', fg: on && night ? '#FFF04D' : ink, edge: on ? 'transparent' : 'color-mix(in srgb, ' + ink + ' 45%, transparent)', isNew: !!c.isNew, pick: () => pick(c.id, c.name) }; };
    return {
      moveOpen: true, hasCat: !!id, catName: id ? this.catName(id, s) : '', catAsk: id ? 'Move to another category' : 'Pick a category', catWhy: why,
      catIdle: !s.catPicking, catPicking: !!s.catPicking,
      toggleCat: () => this.put({ catPicking: !s.catPicking, addingCat: false, newCat: '' }), catGoes: 'Every payment to ' + open.who + ' goes along, the earlier ones too.',
      addingCat: !!s.addingCat, notAdding: !s.addingCat, startNewCat: () => this.put({ addingCat: true, newCat: '' }),
      catPicks: this.catList(s).filter((c) => !c.apart).map(chip), catApart: this.catList(s).filter((c) => c.apart).map(chip),
      newCat: s.newCat || '', setNewCat: (e) => this.put({ newCat: e.target.value }),
      addCat: () => { const n = (s.newCat || '').trim() || 'Garden'; pick('my-' + n.toLowerCase(), n, { added: [...(s.added || []), n] }); },
      catDone: !!done, catDoneSaid: done ? done.text : '', undoCat: () => { const x = { ...s.catSaid }; delete x[open.id]; this.put({ recat: done.prev, catSaid: x }); }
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
  cur() { return { accEdits: {}, addedAcc: [], accSheet: null, form: {}, accSaid: null, area: 'Everything', line: null, acc: null, cat: null, catListOpen: false, subsOpen: false, limiting: false, limits: {}, recat: {}, catSaid: {}, catPicking: false, addingCat: false, newCat: '', added: [], accOpen: false, open: null, sub: null, said: {}, names: {}, naming: false, newName: '', said2: null, dates: {}, terms: {}, terming: false, answeredSub: {}, dating: false, closing: false, flip: 0, answered: {}, decided: {}, linking: false, filter: '', ...__STATE__, _view: this.props.view, ...(this.state && this.state._view === this.props.view ? this.state : {}) }; }
  put(patch) { this.setState({ ...this.cur(), ...patch }); }
  after(ms, fn) { setTimeout(fn, ms); }
  /** Brings In and out into view once a category is picked in Where it went: only its own scroll area moves. */
  toMoves() {
    this.after(80, () => {
      const el = document.querySelector('[data-moves]'); if (!el) return;
      let box = el.parentElement;
      while (box && !(/(auto|scroll)/.test(getComputedStyle(box).overflowY) && box.scrollHeight > box.clientHeight)) box = box.parentElement;
      const root = box || document.scrollingElement;
      const top = el.getBoundingClientRect().top - (box ? box.getBoundingClientRect().top : 0) + root.scrollTop - 12;
      root.scrollTo({ top, behavior: 'smooth' });
    });
  }
  close() { const c = this.cur(); if (!c.open && !c.sub && !c.accSheet) return; this.put({ closing: true }); this.after(240, () => this.put({ open: null, sub: null, accSheet: null, dating: false, terming: false, naming: false, said2: null, catPicking: false, closing: false })); }
  /** One savings or investment account in view: what it earned or is up, and for one by hand its value. */
  accSumVals(s, eur) {
    const a = s.acc ? this.accounts().find((x) => x.id === s.acc) : null;
    const said = { accSaidOn: !!s.accSaid, accSaidText: s.accSaid ? s.accSaid.text : '', undoAcc: () => this.put({ ...s.accSaid.prev, accSaid: null }) };
    const off = a && a.off && !a.inBalance && !a.settled ? a.off : null;
    const sayOff = (text, edit) => this.put({ accEdits: { ...s.accEdits, [a.id]: { ...(s.accEdits[a.id] || {}), ...edit } }, accSaid: { text, prev: { accEdits: s.accEdits } }, flip: s.flip + 1 });
    const offs = {
      offAsks: !!off && off.asks, offQuiet: !!off && !off.asks,
      offFigure: off ? eur(off.amt) : '', offText: off ? 'more in this account than its payments explain, since ' + off.since + '.' : '',
      offIsInterest: () => sayOff('It’s interest. From now on I count it as income, one line a month.', { inBalance: true, interest: off.amt }),
      offSettle: () => sayOff('I start again from your bank’s balance.', { settled: true })
    };
    if (!a) return { accSum: !!s.accSaid, accPicked: false, accHand: false, hasFigure: false, ...offs, ...said };
    const inv = a.kind === 'investments' || a.hand, up = a.bal - (a.put || 0);
    return {
      accSum: true, accPicked: true, accHand: !!a.hand, hasFigure: a.kind !== 'everyday' || !!a.inBalance, ...offs,
      accFigure: inv ? (up < 0 ? '− ' : '+ ') + eur(Math.abs(up)) : eur(a.interest || 0),
      accText: a.inBalance ? 'interest this year. Your bank adds it to the balance, not as a payment.' : a.kind === 'everyday' ? '' : inv || a.hand ? 'since you started. You put in ' + eur(a.put || 0) + '.' + (a.paid ? ' It paid out ' + eur(a.paid) + ' in dividends this year.' : '') + (a.hand ? ' You said it was worth ' + eur(a.given ?? a.bal) + ' on ' + a.on + (a.since ? ', and I added the ' + eur(a.since) + ' you moved in since.' : '.') : '')
        : 'interest this year. You also moved in ' + eur(a.moved) + ' yourself.',
      changeAcc: () => this.openAcc('change', a), updateAcc: () => this.openAcc('value', a),
      ...said
    };
  }
  openAcc(mode, a) {
    const n = (x) => x == null ? '' : x.toFixed(2).replace('.', ',');
    this.put({ accSheet: mode, accOpen: false, open: null, sub: null, closing: false, form: a ? { name: a.name, kind: a.kind, area: a.area, value: n(a.bal), put: n(a.put), earlier: n(a.earlier), interest: a.inBalance ? 'balance' : 'payment', from: a.from || '', on: '9 Dec 2026' } : { name: '', kind: 'savings', area: s0(this.cur().area), value: '', put: '', from: '', on: '9 Dec 2026' } });
    function s0(x) { return x === 'Business' ? 'Business' : 'Household'; }
  }
  accSheetVals(s, eur, ink, night) {
    const m = s.accSheet, f = s.form || {}, a = s.acc ? this.accounts().find((x) => x.id === s.acc) : null;
    const set = (k) => (e) => this.put({ form: { ...this.cur().form, [k]: e.target.value } });
    const chip = (k, id, name) => { const on = f[k] === id; return { name, on, weight: on ? 700 : 500, bg: on ? (night ? '#3B45C4' : '#FFF04D') : 'transparent', fg: on && night ? '#FFF04D' : on ? '#1F2DBA' : ink, edge: on ? 'transparent' : 'color-mix(in srgb, ' + ink + ' 45%, transparent)', pick: () => this.put({ form: { ...f, [k]: on && k === 'from' ? '' : id } }) }; };
    const num = (x) => parseFloat(String(x || '0').replace(/\./g, '').replace(',', '.')) || 0;
    const prev = { accEdits: s.accEdits, addedAcc: s.addedAcc, acc: s.acc };
    const on = (f.on || '9 Dec 2026').replace(/ \d{4}$/, '');
    const done = (text, patch) => this.put({ ...patch, accSheet: null, accSaid: { text, prev }, flip: s.flip + 1 });
    const hand = m === 'add' || !!(a && a.hand);
    return {
      isAcc: !!m, accTitle: m === 'add' ? 'Add an account' : m === 'value' ? 'Update the value' : 'Change this account',
      accIntro: m === 'add' ? 'For savings or investments your bank connection doesn’t show. You tell me what they are worth, and I count them in.' : m === 'value' ? (a ? a.name : '') + ' was worth ' + (a ? eur(a.given ?? a.bal) : '') + ' on ' + (a ? a.on : '') + '. I keep the earlier values.' : 'The kind decides how I treat its money. Savings and investments never need papers.',
      showNames: m === 'add' || m === 'change', showValue: m === 'add' || m === 'value', showFrom: hand && m !== 'value', showPut: hand && m !== 'value', showEarlier: m === 'change' && !hand && f.kind === 'investments',
      fName: f.name || '', fValue: f.value || '', fPut: f.put || '', fEarlier: f.earlier || '', setEarlier: set('earlier'), fOn: f.on || '', setName2: set('name'), setValue: set('value'), setPut: set('put'), setOn: set('on'),
      kindPicks: [...(hand ? [] : [['everyday', 'Everyday']]), ['savings', 'Savings'], ['investments', 'Investments']].map(([id, n]) => chip('kind', id, n)),
      showInterest: m === 'change' && !hand && f.kind !== 'investments', interestPicks: [['payment', 'As a payment'], ['balance', 'Only in the balance']].map(([id, n]) => chip('interest', id, n)),
      showArea: m === 'add', areaPicks: [['Household', '#2FC27D'], ['Business', '#4A9DFF']].map(([n, strong]) => ({ ...chip('area', n, n), strong })),
      fromPicks: ['Broker Noord', 'Spaarbank Zuid', 'De Kleine Beer', 'Eneco'].filter((n) => n === f.from || n.toLowerCase().includes((f.find || '').toLowerCase())).map((n) => chip('from', n, n)),
      fFind: f.find || '', setFind: set('find'), showRemove: m === 'change' && hand,
      removeAcc: () => done(a.name + ' is removed.', { accEdits: { ...s.accEdits, [a.id]: { ...(s.accEdits[a.id] || {}), gone: true } }, acc: null }),
      saveLabel: m === 'add' ? 'Add it' : 'Save',
      saveAcc: () => {
        if (m === 'add') { const id = 'my-' + (s.addedAcc.length + 1), name = (f.name || '').trim() || 'Holiday savings'; return done(name + ' is added.', { addedAcc: [...s.addedAcc, { id, name, kind: f.kind, area: f.area, bal: num(f.value), change: 0, interest: 0, moved: 0, hand: true, on, put: num(f.put), from: f.from }], acc: id }); }
        if (m === 'value') return done(a.name + ' was worth ' + eur(num(f.value)) + ' on ' + on + '.', { accEdits: { ...s.accEdits, [a.id]: { ...(s.accEdits[a.id] || {}), bal: num(f.value), given: num(f.value), since: 0, on } } });
        done('Saved.', { accEdits: { ...s.accEdits, [a.id]: { ...(s.accEdits[a.id] || {}), name: f.name, kind: f.kind, ...(hand ? {} : { inBalance: f.interest === 'balance' && f.kind !== 'investments', interest: a.off ? a.off.amt : a.interest }), ...(hand ? { put: num(f.put), from: f.from } : f.kind === 'investments' ? { put: (a.put || 0) - (a.earlier || 0) + num(f.earlier), earlier: num(f.earlier) } : {}) } } });
      }
    };
  }
  /** The opened payment's matches: Could it be? with Confirm and Not this, and Match a paper with its picker (#246). */
  // What happened to a payment (#450): how it came in, where autodo put it and why, what it matched, what you
  // did since. A step autodo learned from you says so; one it can undo has Put it back.
  history(m, s) {
    const at = (t) => m.date + ', ' + t;
    const acc = this.accounts().find((a) => a.id === m.acc);
    const lines = [{ when: at('03:10'), who: 'autodo', what: 'fetched it from ' + (acc ? 'your ' + acc.name.toLowerCase() : 'your bank') + '.' }];
    if (m.derived) return [{ when: at('03:10'), who: 'autodo', what: 'worked it out from the balance of your euro balance.', why: 'You said on 2 December that this account gets interest in its balance.' }];
    const cat = this.catName(m.cat, s).toLowerCase();
    if (m.catFrom === 'rule') lines.push({ when: at('03:11'), who: 'autodo', what: 'put it under ' + cat + '.', why: 'You put ' + m.who + ' under ' + cat + ' twice, so I do that every time now.', learned: true, back: true });
    else if (m.catFrom === 'ai' || m.catFrom === 'plan') lines.push({ when: at('03:11'), who: 'autodo', what: 'put it under ' + cat + '.', back: true });
    if (m.state === 'needs') lines.push({ when: at('03:11'), who: 'autodo', what: 'asked you whether it is home or business.', why: m.why });
    if (m.state === 'maybe') lines.push({ when: at('03:12'), who: 'autodo', what: 'found ' + (m.maybe.length === 1 ? 'a paper' : m.maybe.length + ' papers') + ' it could go with, and asked you.', why: m.why });
    if (m.state === 'matched' && m.paper) lines.push({ when: at('03:12'), who: 'autodo', what: 'matched it to ' + m.paper.replace(/, in Papers$/, '') + '.', why: m.why, back: true });
    const d = s.decided[m.id];
    if (d) lines.push({ when: 'Just now', who: 'You', what: d.said.replace(/^Matched with /, 'matched it with ').replace(/^Linked to /, 'linked it to ').replace(/^Not /, 'said it is not ') });
    if ((s.recat || {})[m.id]) lines.push({ when: 'Just now', who: 'You', what: 'put it under ' + this.catName(s.recat[m.id], s).toLowerCase() + '.' });
    return lines;
  }
  // What happened to a subscription (#461): when autodo saw it come back, and what you said or set since.
  subHistory(o, s) {
    const per = { month: 'every month', quarter: 'every quarter', year: 'every year' }[o.per];
    const lines = [{ when: (o.paper ? '2 Mar' : o.pays[o.pays.length - 1][0]) + ', 03:12', who: 'autodo', what: 'added it to Comes back, in ' + o.area + '.', why: o.paper ? 'From ' + o.paper + '.' : o.who + ' took money ' + per + ', ' + o.times + ' times since ' + o.since + '.' }];
    if (o.was) lines.push({ when: '18 Dec, 03:12', who: 'autodo', what: 'saw it go up from € ' + o.was.toFixed(2).replace('.', ',') + '.' });
    if (s.answeredSub[o.id]) lines.push({ when: 'Just now', who: 'You', what: s.answeredSub[o.id].startsWith('Kept') ? 'kept it.' : 'said you will cancel it.' });
    if (s.dates[o.id]) lines.push({ when: 'Just now', who: 'You', what: 'set its dates.' });
    const said = s.said[o.id];
    if (said) lines.push({ when: 'Just now', who: 'You', what: said.kind === 'not' ? 'said it is not a subscription.' : 'said it has stopped.' });
    return lines;
  }
  sheetVals(open, s, eur) {
    if (!open) return { openWhy: '', hasWhy: false, hasMaybe: false, maybeRows: [], canLink: false, linking: false, pickRows: [], pickEmpty: false, sheetDone: false };
    const f = this.fate(open, s);
    const d = s.decided[open.id];
    const meta = (p) => p.date + ' · ' + eur(p.amt) + ' · ' + p.area;
    const maybeRows = f.maybe.map((id) => this.papers().find((x) => x.id === id)).map((p) => ({ title: p.title, meta: meta(p), confirm: () => this.decide(open, 'confirmed', p.id), not: () => this.decide(open, 'dismissed', p.id) }));
    const amt = Math.abs(open.amt), q = (s.filter || '').toLowerCase();
    const picks = this.papers().filter((p) => !f.maybe.includes(p.id) && !Object.values(s.decided).some((x) => x.kind !== 'dismissed' && x.paper === p.id) && (!q || p.title.toLowerCase().includes(q)));
    picks.sort((a, b) => (b.amt === amt) - (a.amt === amt));
    const why = f.state === 'matched' && d ? 'Matched with ' + this.papers().find((x) => x.id === d.paper).title + ', because you said so.' : f.state === 'nopaper' && open.state === 'maybe' ? 'No paper yet. None of the papers I thought of was it. If you have it, link it.' : open.why;
    return {
      openWhy: why, hasWhy: !!why,
      hasMaybe: maybeRows.length > 0, maybeRows,
      sheetDone: !!d, sheetWord: d ? ({ confirmed: 'Matched', linked: 'Linked', dismissed: 'Noted' })[d.kind] : '', sheetSaid: d ? d.said : '', undoSheet: () => this.undo(open),
      canLink: !open.derived && f.state !== 'matched' && f.state !== 'needs' && !s.linking, linking: !!s.linking && f.state !== 'matched',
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
    if (home) add('pay', '€ 498,40', 'still goes out this month. One bill is yours to pay, the other goes by itself.', [['Tandartspraktijk Linde, due today. It has a todo on Today.', '€ 86,40'], ['De Kleine Beer, December. Direct debit on 27 Dec.', '€ 412,00']]);
    if (biz) add('owed', '€ 2.420,00', 'is owed to you by Studio Vos, due 31 December.', [['Invoice 2026-031, sent 1 Dec. Not late.', '€ 2.420,00']]);
    if (biz) add('vat', '€ 1.284,00', 'is set aside for the VAT return of 31 January. That covers it.', [['VAT on your invoices this quarter', '€ 1.512,00'], ['VAT on your costs this quarter', '− € 228,00'], ['To pay on 31 January', '€ 1.284,00']]);
    const sp = this.spendVals(s, eur, round);
    add('spent', sp.spent.figure, sp.spent.text, []);
    const permonth = (x) => x.per === 'month' ? x.amt : x.per === 'quarter' ? x.amt / 3 : x.amt / 12;
    const subs = this.named(s).filter((x) => (s.area === 'Everything' || x.area === s.area) && !s.said[x.id]);
    const monthly = subs.reduce((t, x) => t + permonth(x), 0);
    add('subs', eur(monthly), 'goes out every month on ' + subs.length + ' things that come back.', [...subs].sort((a, b) => permonth(b) - permonth(a)).map((x) => [x.who + (x.what ? ', ' + x.what.toLowerCase() : '') + (x.per === 'month' ? '' : ', ' + eur(x.amt) + ' a ' + x.per), eur(permonth(x))]));
    add('worth', eur(worth), 'is what you have all together, ' + round(change) + ' more than a month ago.', accs.map((a) => [a.name, eur(a.bal)]));
    const accName = (id) => this.accounts().find((a) => a.id === id).name;
    const moves = this.moves().filter((m) => (s.area === 'Everything' || !m.area || m.area === s.area) && (s.acc ? m.acc === s.acc : !m.opens) && (!s.cat || String(this.catOf(m, s)) === s.cat));
    const found = s.open ? this.moves().find((m) => m.id === s.open) : null;
    const open = found ? this.whoOf(found, s) : null;
    const sub = s.sub ? this.named(s).find((x) => x.id === s.sub) : null;
    return {
      isEmpty: !!s.empty, hasMoney: !s.empty,
      paper, sheet, ink, hlText: night ? '#FFF04D' : '#1F2DBA', hl: night ? '#3B45C4' : '#FFF04D', catFilterBg: s.cat ? (night ? '#3B45C4' : '#FFF04D') : 'transparent', catFilterInk: s.cat ? (night ? '#FFF04D' : '#1F2DBA') : ink, act: night ? '#FFDDE4' : '#1F2DBA', actText: night ? '#1C2370' : '#FFF6F7', iconLine: night ? '#FFF04D' : 'currentColor', iconOp: night ? '0' : '1', solidLine: night ? 'currentColor' : '#FFF04D', solidOp: night ? '1' : '0', bar: night ? '#FFDDE4' : '#1F2DBA', barText: night ? '#121750' : stocks[s.area],
      lines: lines.map((l, i) => ({ ...l, line: i ? '1px solid ' + ink : '0', isSpent: l.id === 'spent', notSpent: l.id !== 'spent', catRows: l.id === 'spent' ? sp.spent.catRows : [] })),
      ...sp,
      accGroups: [[null, [{ id: null, name: 'All accounts', sub: accs.length + ' accounts', bal: worth, area: null }]], ...[['everyday', 'Everyday'], ['savings', 'Savings'], ['investments', 'Investments']].map(([kind, title]) => [title, accs.filter((a) => a.kind === kind)])].filter(([, list]) => list.length).map(([title, list]) => ({ title, titled: !!title, total: title ? eur(list.reduce((n, a) => n + a.bal, 0)) : '', rows: list.map((a) => ({ dot: a.area ? ({ Household: '#2FC27D', Business: '#4A9DFF' })[a.area] : '#FF6F91', name: a.name, sub: a.sub, bal: eur(a.bal), on: s.acc === a.id, weight: s.acc === a.id ? 700 : 500, bg: s.acc === a.id ? paper : 'transparent', pick: () => this.put({ acc: a.id, accOpen: false, accSaid: null, flip: s.flip + 1 }) })) })),
      addAcc: () => this.openAcc('add', null), ...this.accSumVals(s, eur), ...this.accSheetVals(s, eur, ink, night),
      accOpen: !!s.accOpen, toggleAccs: () => this.put({ accOpen: !s.accOpen, catListOpen: false }),
      accName: s.acc ? accName(s.acc) : 'All accounts', accBal: eur(s.acc ? this.accounts().find((a) => a.id === s.acc).bal : worth),
      accDot: s.acc ? ({ Household: '#2FC27D', Business: '#4A9DFF' })[this.accounts().find((a) => a.id === s.acc).area] : '#FF6F91',
      moves: moves.map((m) => { const f = this.fate(m, s); const d = s.decided[m.id]; const one = f.maybe.length === 1 ? this.papers().find((x) => x.id === f.maybe[0]) : null; const what = f.state === 'maybe' ? (one ? 'Could be: ' + one.short : f.maybe.length + ' papers could fit') : f.what; return { hasWhat: !!what, cat: this.catName(this.catOf(m, s), s), strip: (s.area === 'Everything' && m.area ? ({ Household: '#2FC27D', Business: '#4A9DFF' })[m.area] : 'transparent'), who: this.whoOf(m, s).who, date: m.date, what, amt: eur(m.amt, true), weight: m.amt > 0 ? 600 : 400, needs: m.state === 'needs' || f.state === 'maybe', matched: f.state === 'matched', ring: s.open === m.id ? ink : 'transparent', open: () => this.put({ open: m.opens || m.id, sub: null, accSheet: null, closing: false, linking: false, filter: '', catPicking: false }),
        hasOne: !!one && (!d || d.kind === 'dismissed'), confirmOne: () => one && this.decide(m, 'confirmed', one.id), notOne: () => one && this.decide(m, 'dismissed', one.id),
        hasDone: !!d, doneWord: d ? ({ confirmed: 'Matched', linked: 'Linked', dismissed: 'Noted' })[d.kind] : '', doneSaid: d ? d.said : '', undoRow: () => this.undo(m) }; }),
      subRows: subs.map((x) => ({ strip: (s.area === 'Everything' ? ({ Household: '#2FC27D', Business: '#4A9DFF' })[x.area] : 'transparent'), who: x.who, what: x.what, when: ({ month: 'every month', quarter: 'every quarter', year: 'every year' })[x.per] + ' · next ' + x.next, amt: eur(x.amt), tag: x.isNew ? 'New' : x.was ? 'Went up' : (x.cancel && x.per !== 'month') ? 'Cancel by ' + x.cancel.replace(/ \d{4}$/, '') : x.contract ? (x.contract.fixed ? 'Fixed until ' + x.contract.fixed.replace(/ \d{4}$/, '') : 'Runs on monthly') : '', hasTag: !!(x.isNew || x.was || (x.cancel && x.per !== 'month') || x.contract), ring: s.sub === x.id ? ink : 'transparent', open: () => this.put({ sub: x.id, open: null, closing: false, dating: false, terming: false, naming: false, said2: null }) })),
      subsEmpty: subs.length === 0,
      subsShown: !!s.subsOpen, subsCount: subs.length + (subs.length === 1 ? ' thing comes back' : ' things come back') + ((n) => n === 1 ? ', 1 is new or went up' : n ? ', ' + n + ' are new or went up' : '')(subs.filter((x) => x.isNew || x.was).length), subsTurn: s.subsOpen ? 'rotate(180deg)' : 'none',
      subsToggle: subs.length ? (s.subsOpen ? 'Hide what comes back' : 'Show what comes back') : '', hasSubs: subs.length > 0, toggleSubs: () => this.put({ subsOpen: !s.subsOpen }),
      ...this.subVals(s, eur),
      movesEmpty: moves.length === 0, listCls: s.flip % 2 ? 'a-in' : 'a-in2',
      topScroll: (e) => this.topScroll(e), shutMenu: (e) => { e.currentTarget.closest('details').open = false; },
      areas: ['Everything', 'Household', 'Business'].map((label) => ({ label: label === 'Everything' ? 'All' : label, longLabel: label === 'Everything' ? 'All areas' : label, find: label === 'Everything' ? 'Find or ask' : 'Find in ' + label + ', or ask', dot: stocks[label], strong: ({ Everything: '#FF6F91', Household: '#2FC27D', Business: '#4A9DFF' })[label], ring: s.area === label ? '#FFF04D' : 'transparent', weight: s.area === label ? 600 : 400, on: s.area === label, bg: s.area === label ? ink : 'transparent', fg: s.area === label ? paper : ink, pick: () => this.put({ area: label, acc: null, line: null, cat: null, limiting: false }) })),
      isOpen: !!open, openCls: s.closing ? 'a-slideout' : 'a-slidein', closeMove: () => this.close(),
      openWho: open ? open.who : '', openAmt: open ? eur(open.amt, true) : '', openMeta: open ? open.date + ' · ' + accName(open.acc) + (open.area ? ' · ' + open.area : '') : '',
      line: (this.props.nightShift ?? false) ? 'rgba(255, 221, 228, .22)' : 'rgba(31, 45, 186, .18)',
      withRows: open && this.fate(open, s).paper ? [{ label: this.fate(open, s).paper.replace(/, in Papers$/, ''), where: 'Papers', paper: true, mail: false, money: false, reply: false, plain: false, out: false, inside: true }] : [], hasWith: !!(open && this.fate(open, s).paper),
      openReview: !!(open && open.state === 'needs'), reviewQ: open ? open.what : '', reviewWhy: open && open.state === 'needs' ? 'I could not tell from the payment. Your answer puts it in the right books.' : '',
      reviewOpen: !!(open && open.state === 'needs' && !s.answered[open.id]), reviewDone: !!(open && s.answered[open.id]), reviewSaid: open && s.answered[open.id] ? s.answered[open.id] : '',
      reviewAnswers: open && open.state === 'needs' ? ['Home', 'Business'].map((label) => ({ label, pick: () => this.put({ answered: { ...s.answered, [open.id]: label + '. I put it there, and I will remember that for ' + open.who + '.' } }) })) : [],
      undoReview: () => { if (!open) return; const answered = { ...s.answered }; delete answered[open.id]; this.put({ answered }); },
      ...this.sheetVals(open, s, eur),
      ...(sub ? this.histVals('sub:' + sub.id, this.subHistory(sub, s), sub.area + '.') : this.histVals(open ? 'move:' + open.id : 'none', open ? this.history(open, s) : [], open ? open.filed : '')),
      ...this.catVals(open, s),
      openTag: open ? { matched: 'Matched', needs: 'Needs you', none: 'No paper needed', maybe: 'Needs you', nopaper: 'No paper yet' }[this.fate(open, s).state] : '',
      openHasPaper: open ? !!open.paper : false, openPaper: open ? (open.paper || '') : '', openHasCard: open ? !!open.card : false, openCard: open ? (open.card || '') : '',
      factsHead: open && open.derived ? 'How I worked it out' : 'What the bank says',
      openFacts: open && open.derived ? [['Balance', eur(open.derived.bal) + ', on 9 Dec'], ['Payments', eur(open.derived.bal - open.amt) + ' without interest'], ['Interest counted', eur(open.amt) + ', from 1 to 9 Dec'], ['Account', open.derived.name]].map(([k, v]) => ({ k, v })) : open ? [['Date', open.date + ' 2026'], ['Account', accName(open.acc)], [open.amt > 0 ? 'From' : 'To', open.bank || open.who], ['Description', open.says]].map(([k, v]) => ({ k, v })) : [],
      openFiled: open ? open.filed : ''
    };
  }
}
