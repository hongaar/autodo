class Component extends DCLogic {
  // Events (EVT): from mail, papers or by hand. `maybe`: I'm not sure, so it waits for Keep or Not right.
  events() {
    return [
      { id: 'fair', area: 'Business', date: '2026-12-08', last: '2026-12-10', allDay: true, title: 'Hotel De Zwaan, Utrecht', where: 'Stationsplein 4, Utrecht', src: 'mail', srcLabel: 'Hotel De Zwaan, your booking', srcDate: '20 Nov',
        why: 'Two nights for the Example Trade Fair. Check in from 15:00, out by 11:00; breakfast is included.', subjects: ['Example Trade Fair'],
        details: [['Booking reference', 'HZ-48213']], link: ['Manage the booking', 'https://hotel.example.com/booking'] },
      { id: 'delivery', area: 'Household', date: '2026-12-09', start: '13:00', end: '17:00', maybe: true, title: 'Washing machine delivery', where: 'Home', src: 'mail', srcLabel: 'Witgoedwinkel, your order is on its way', srcDate: '7 Dec',
        why: 'Their mail says "Wednesday afternoon, between 13:00 and 17:00". It does not say which Wednesday, so I am not sure it is this one. Example Parcel brings it.', subjects: ['Washing machine'],
        details: [['Tracking code', 'EX1234567890']], link: ['Track the parcel', 'https://parcel.example.com/track'] },
      { id: 'evening', area: 'Household', date: '2026-12-09', start: '16:00', end: '16:30', title: "Parents' evening", where: 'De Regenboog, room 5', src: 'mail', srcLabel: "De Regenboog, parents' evenings", srcDate: '30 Nov',
        why: "Ten minutes with Noor's teacher about the first report. You picked this slot in the parent portal.", subjects: ['Noor', 'De Regenboog'],
        ask: { q: "Change the event “Parents' evening”?", why: 'Their mail of 8 December says 16:30 for group 5. It does not say if that is for everyone, so I left it at 16:00.', yes: 'Yes. It is in the calendar at 16:30.', no: "No. It stays at 16:00.", to: { start: '16:30', end: '17:00' } } },
      { id: 'vos', area: 'Business', date: '2026-12-10', start: '10:00', end: '11:00', title: 'Call with Studio Vos', where: 'Video call, link in the mail', src: 'mail', srcLabel: 'Studio Vos, new campaign', srcDate: '4 Dec',
        why: 'Sanne wants to talk about the spring campaign. She sent the video link in her mail.', subjects: ['Studio Vos'] },
      { id: 'notary', area: 'Household', date: '2026-12-11', start: '14:30', end: '15:30', title: 'Signing at the notary', where: 'Notariskantoor Noord, Stationsweg 12', src: 'paper', srcLabel: 'Notariskantoor Noord, appointment letter', srcDate: '25 Nov',
        why: 'You both sign the new wills. Bring a passport or ID card each.', subjects: ['Wills', 'Notariskantoor Noord'] },
      { id: 'swim', area: 'Household', date: '2026-12-12', start: '10:15', end: '11:00', title: 'Swimming diploma A', where: 'Zwembad De Wetering', src: 'paper', srcLabel: 'Zwembad De Wetering, invitation', srcDate: '1 Dec',
        why: 'Noor swims for diploma A. Parents can watch from the stands from 10:00.', subjects: ['Noor', 'Swimming lessons'] },
      { id: 'accountant', area: 'Business', date: '2026-12-15', start: '09:30', end: '10:30', title: 'Year end with the accountant', where: 'Boekhouder Jansen, Kerkstraat 3', src: 'mail', srcLabel: 'Boekhouder Jansen, year end 2026', srcDate: '2 Dec',
        why: 'The yearly talk about the books for 2026. They asked for the bank statements beforehand.', subjects: ['Boekhouder Jansen', 'Annual accounts'], todo: 'statements' },
      { id: 'museum', area: 'Household', date: '2026-12-17', allDay: true, title: 'Museum trip, group 5', where: 'Rijksmuseum', src: 'mail', srcLabel: 'De Regenboog, museum trip', srcDate: '7 Dec',
        why: "Group 5 goes to the museum. Noor needs a packed lunch.", subjects: ['Noor', 'De Regenboog'] },
      { id: 'dinner', area: 'Household', date: '2026-12-17', start: '17:30', end: '19:00', maybe: true, title: 'Christmas dinner at school', where: 'De Regenboog', src: 'mail', srcLabel: 'De Regenboog, December news', srcDate: '7 Dec',
        why: 'The newsletter mentions a Christmas dinner "on Thursday". I think it is the 17th, but it could be the week after.', subjects: ['Noor', 'De Regenboog'] },
      { id: 'dentist', area: 'Household', date: '2026-12-22', start: '08:45', end: '09:15', title: 'Dentist check-up', where: 'Tandartspraktijk Linde', src: 'paper', srcLabel: 'Tandartspraktijk Linde, appointment card', srcDate: '12 Nov',
        why: 'The half-yearly check-up for Alex.', subjects: ['Tandartspraktijk Linde'] },
      { id: 'flight', area: 'Household', date: '2026-12-19', start: '07:05', end: '10:20', title: 'Flight EX 1693 to Lisbon', where: 'Schiphol, departures 2', src: 'mail', srcLabel: 'Example Airways, your booking', srcDate: '14 Oct',
        why: 'Lands at 09:20 Lisbon time. Check in opens a day before; the bag drop closes at 06:20.', subjects: ['Lisbon trip'],
        details: [['Flight', 'EX 1693'], ['Booking reference', 'K7QX2M'], ['Seats', '14A to 14D']], link: ['Check in', 'https://airline.example.com/check-in'] },
      { id: 'casa', area: 'Household', date: '2026-12-19', last: '2026-12-26', allDay: true, title: 'Casa Example, Lisbon', where: 'Rua Example 12, Lisbon', src: 'mail', srcLabel: 'Example Stays, booking confirmed', srcDate: '14 Oct',
        why: 'Seven nights for the four of you. Check in from 16:00, out by 10:00. The keys are in a lockbox; they send its code two days before.', subjects: ['Lisbon trip'],
        details: [['Booking reference', '5531907']], link: ['Open the booking', 'https://stays.example.com/trips'] }
    ];
  }
  // What is due: deadline facts, VAT period ends and open todos with a due date. No tick boxes here; each opens its own place.
  dues() {
    return [
      { id: 'daycare', area: 'Household', date: '2026-12-11', title: 'Sign the daycare renewal', kind: 'Todo', why: 'Due Friday. Sign it in the parent portal.',
        steps: ['Open the parent portal. The link is in their mail of 2 December.', 'Go to Contracts, then Renewal 2027.', 'Sign with the code they text to your phone.'], done: "I've signed it", src: 'De Kleine Beer, renewal 2027', srcWhere: 'Mail · 2 Dec' },
      { id: 'trip', area: 'Household', date: '2026-12-15', title: 'Trip form back to school', kind: 'Todo', why: "By Tuesday. It's the paper form in Noor's bag.",
        steps: ["The paper form came home in Noor's bag on Monday.", 'Sign it, add an emergency number and hand it in.'], done: "I've returned it", src: 'De Regenboog, museum trip', srcWhere: 'Mail · 7 Dec' },
      { id: 'statements', area: 'Business', date: '2026-12-14', title: 'Send the bank statements to the accountant', kind: 'Todo', why: 'Due Monday, a day before the talk about the year end.',
        steps: ['Download the statements of 2026 from your bank.', 'Reply to the mail of Boekhouder Jansen of 2 December with them.'], done: "I've sent them", src: 'Boekhouder Jansen, year end 2026', srcWhere: 'Mail · 2 Dec' },
      { id: 'invoice', area: 'Business', date: '2026-12-31', title: 'Studio Vos pays invoice 2026-031', kind: 'Deadline', why: 'Studio Vos should pay € 2.420,00 by 31 December. I will tell you if it is late.', src: 'Invoice 2026-031, sent 1 Dec', srcWhere: 'Papers' },
      { id: 'insurance', area: 'Household', date: '2026-12-31', title: 'Notice period of the car insurance ends', kind: 'Deadline', why: 'You can cancel the car insurance until 31 December. After that it runs another year.', src: 'Car insurance policy 2026', srcWhere: 'Papers' },
      { id: 'vat', area: 'Business', date: '2027-01-31', title: 'VAT return, fourth quarter', kind: 'VAT', why: '€ 1.284,00 is set aside for it. That covers it.', src: 'VAT this quarter', srcWhere: 'Money' }
    ];
  }
  cur() { return { area: 'Everything', week: 0, picker: false, month: 0, open: null, closing: false, said: {}, notes: [], feed: false, feedOn: false, plainTitles: false, copied: null, hasKey: false, askKey: false, key: '', ...__STATE__, _view: this.props.view, ...(this.state && this.state._view === this.props.view ? this.state : {}) }; }
  put(patch) { this.setState({ ...this.cur(), ...patch }); }
  after(ms, fn) { setTimeout(fn, ms); }
  close() { if (!this.cur().open) return; this.put({ closing: true }); this.after(240, () => this.put({ open: null, closing: false })); }
  // Dates: today is Wednesday 9 December 2026; weeks start on Monday.
  day(iso) { const [y, m, d] = iso.split('-').map(Number); return new Date(Date.UTC(y, m - 1, d)); }
  iso(d) { return d.toISOString().slice(0, 10); }
  plus(d, n) { return new Date(d.getTime() + n * 86400000); }
  monday(d) { return this.plus(d, -((d.getUTCDay() + 6) % 7)); }
  weekNo(d) { const t = this.plus(d, 3 - ((d.getUTCDay() + 6) % 7)); const y = new Date(Date.UTC(t.getUTCFullYear(), 0, 4)); return 1 + Math.round(((t - y) / 86400000 - 3 + ((y.getUTCDay() + 6) % 7)) / 7); }
  mins(t) { const [h, m] = t.split(':').map(Number); return h * 60 + m; }
  say(id, text, word) { const s = this.cur(); this.put({ said: { ...s.said, [id]: word }, notes: [{ id, word, text }, ...s.notes.filter((n) => n.id !== id)] }); }
  // What happened to an event (#450): where autodo found it and why, what you did since.
  history(e, s) {
    const from = e.src === 'paper' ? 'the paper ' : 'the mail ';
    const lines = [{ when: e.srcDate + ', 08:15', who: 'autodo', what: (e.maybe ? 'put it in your calendar as a Maybe, from ' : 'put it in your calendar, from ') + from + '"' + e.srcLabel + '".', why: e.maybe ? e.why : '', back: true }];
    if (e.id === 'evening') lines.push({ when: e.srcDate + ', 08:15', who: 'autodo', what: 'put it in Household.', why: "You moved the last 2 school events from Business to Household.", learned: true });
    const st = s.said[e.id];
    if (st) lines.push({ when: 'Just now', who: 'You', what: ({ Kept: 'kept it.', 'Not right': 'said it is not right.', Removed: 'removed it.', Cancelled: 'cancelled it.' })[st] || st.toLowerCase() + '.' });
    return lines;
  }
  // The open todo that goes with an event (#489), as a card on it; "Show me how" opens it.
  todoOf(open, s) {
    const t = open && open.todo ? this.dues().find((d) => d.id === open.todo) : null;
    const got = t ? s.said[t.id] : null;
    const press = (word, text) => () => this.say(t.id, text, word);
    const off = t ? ': ' + t.title.toLowerCase() + '.' : '';
    return { openHasTodos: !!t, todoHead: 'To do', openTodos: t ? [{ title: t.title, why: t.why, openLabel: t.detail || 'Show me how', laterTag: '', canLater: true, done: t.done, live: !got, gone: !!got, stamp: got || '', said: got === 'Later' ? 'Back later' + off : t.title + '. Done.',
      open: () => this.put({ open: 'due:' + t.id, closing: false }), finish: press('Done', t.title + '. Done.'), skip: press('Removed', t.title + '. Not needed.'), tomorrow: press('Later', 'Back tomorrow' + off), threeDays: press('Later', 'Back in three days' + off), nextWeek: press('Later', 'Back next week' + off), undo: () => this.undo(t.id) }] : [] };
  }
  undo(id) { const s = this.cur(); const said = { ...s.said }; delete said[id]; this.put({ said, notes: s.notes.filter((n) => n.id !== id) }); }
  renderVals() {
    const night = this.props.nightShift ?? false;
    const s = this.cur();
    const stocks = { Everything: '#FFDDE4', Household: '#CFF3DD', Business: '#CFE6FF' };
    const sheets = { Everything: '#FFF6F7', Household: '#F3FCF6', Business: '#F3F9FF' };
    const strong = { Everything: '#FF6F91', Household: '#2FC27D', Business: '#4A9DFF' };
    const paper = night ? '#121750' : stocks[s.area];
    const sheet = night ? '#1C2370' : sheets[s.area];
    const ink = night ? '#FFDDE4' : '#1F2DBA';
    const stamp = night ? '#FF9A90' : '#C2271D';
    const line = night ? 'rgba(255, 221, 228, .22)' : 'rgba(31, 45, 186, .18)';
    const months = ['January', 'February', 'March', 'April', 'May', 'June', 'July', 'August', 'September', 'October', 'November', 'December'];
    const wd = ['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun'];
    const today = this.day('2026-12-09');
    const mon = this.plus(this.monday(today), 7 * s.week), sun = this.plus(mon, 6);
    const inArea = (x) => s.area === 'Everything' || x.area === s.area;
    const all = this.events().map((e) => (e.ask && (s.asked || {})['event:' + e.id] === 'Yes' ? { ...e, ...e.ask.to } : e));
    const evs = all.filter((e) => inArea(e) && s.said[e.id] !== 'Removed' && s.said[e.id] !== 'Not right');
    const dues = this.dues().filter((d) => inArea(d) && s.said[d.id] !== 'Done');
    const range = mon.getUTCDate() + (mon.getUTCMonth() === sun.getUTCMonth() ? '' : ' ' + months[mon.getUTCMonth()]) + '–' + sun.getUTCDate() + ' ' + months[sun.getUTCMonth()];
    // The hours shown: 08:00 to 20:00, wider when an event needs it.
    const timed = evs.filter((e) => !e.allDay);
    const weekTimed = timed.filter((e) => e.date >= this.iso(mon) && e.date <= this.iso(sun));
    const h0 = Math.min(8, ...weekTimed.map((e) => Math.floor(this.mins(e.start) / 60)));
    const h1 = Math.max(20, ...weekTimed.map((e) => Math.ceil(this.mins(e.end) / 60)));
    const span = (h1 - h0) * 60;
    const strip = (a) => (s.area === 'Everything' ? strong[a] : 'transparent');
    // A stay or trip runs from its first day to its last (`last`): drawn as one bar across the days.
    const on = (e, key) => key >= e.date && key <= (e.last || e.date);
    const nDays = (e) => Math.round((this.day(e.last || e.date) - this.day(e.date)) / 86400000) + 1;
    const dayOf = (e, key) => (e.last ? 'Day ' + (Math.round((this.day(key) - this.day(e.date)) / 86400000) + 1) + ' of ' + nDays(e) : '');
    const evRow = (e, key) => {
      const state = s.said[e.id];
      const maybe = e.maybe && state !== 'Kept';
      const cancelled = state === 'Cancelled';
      const first = !key || key === e.date || key === this.iso(mon), lastDay = !key || key === (e.last || e.date) || key === this.iso(sun);
      return { id: e.id, title: e.title, when: e.allDay ? 'All day' : e.start + '–' + e.end, start: e.allDay ? 'All day' : e.start, where: (key && e.last ? dayOf(e, key) + ' · ' : '') + e.where, maybe, cancelled, plain: !maybe && !cancelled,
        label: first ? e.title : '', radius: (first ? '8px ' : '0 ') + (lastDay ? '8px 8px ' : '0 0 ') + (first ? '8px' : '0'), joinRight: lastDay ? '0' : '-6px', stripW: first ? '4px' : '0', zi: first ? 2 : 1, wrap: e.last ? 'nowrap' : 'normal', multi: !!e.last,
        deco: cancelled ? 'line-through' : 'none', fromMail: e.src === 'mail' && lastDay, fromPaper: e.src === 'paper' && lastDay, strip: strip(e.area), edge: maybe ? 'dashed' : 'solid',
        ring: s.open === e.id ? ink : 'transparent', open: () => this.put({ open: e.id, closing: false, feed: false, copiedDetail: null }),
        keep: () => this.say(e.id, e.title + ' is in the calendar.', 'Kept'), wrong: () => this.say(e.id, "I took out " + e.title.toLowerCase() + ". I won't propose it again.", 'Not right') };
    };
    const dueRow = (d) => ({ title: d.title, kind: d.kind, strip: strip(d.area), ring: s.open === 'due:' + d.id ? ink : 'transparent', open: () => this.put({ open: 'due:' + d.id, closing: false, feed: false }) });
    const days = [...Array(7)].map((_, i) => {
      const d = this.plus(mon, i), key = this.iso(d);
      const isToday = key === this.iso(today);
      const de = evs.filter((e) => on(e, key));
      const allDay = [...de.filter((e) => e.allDay && e.last), ...de.filter((e) => e.allDay && !e.last)].map((e) => evRow(e, key));
      const dd = dues.filter((x) => x.date === key).map(dueRow);
      // Timed events side by side where they overlap.
      const lanes = [], placed = de.filter((e) => !e.allDay).sort((a, b) => this.mins(a.start) - this.mins(b.start)).map((e) => {
        let lane = lanes.findIndex((end) => end <= this.mins(e.start));
        if (lane < 0) { lane = lanes.length; lanes.push(0); }
        lanes[lane] = this.mins(e.end);
        return { e, lane };
      });
      const n = Math.max(1, lanes.length), step = Math.min(30, 60 / Math.max(1, n - 1));
      const blocks = placed.map(({ e, lane }) => ({ ...evRow(e, key), top: ((this.mins(e.start) - h0 * 60) / span * 100) + '%', height: 'calc(' + ((this.mins(e.end) - this.mins(e.start)) / span * 100) + '% - 3px)',
        left: (lane * step) + '%', width: (100 - lane * step) + '%', z: lane + 1, short: (this.mins(e.end) - this.mins(e.start)) < 70, long: (this.mins(e.end) - this.mins(e.start)) >= 70 }));
      const list = [...allDay, ...placed.map(({ e }) => evRow(e, key))];
      return { name: wd[i], num: d.getUTCDate(), label: wd[i] + ' ' + d.getUTCDate() + (isToday ? ' · today' : ''), isToday, headBg: isToday ? ink : 'transparent', headFg: isToday ? paper : ink,
        colBg: isToday ? sheet : 'transparent', allDay, dues: dd, top: [...allDay.filter((x) => x.multi).map((x) => ({ ...x, isDue: false, isEvent: true })), ...dd.map((x) => ({ ...x, isDue: true, isEvent: false })), ...allDay.filter((x) => !x.multi).map((x) => ({ ...x, isDue: false, isEvent: true }))],
        blocks, list, dueList: dd, empty: list.length === 0 && dd.length === 0, hasTop: dd.length + allDay.length > 0 };
    });
    // The week picker: a small month calendar, one row per week.
    const first = new Date(Date.UTC(2026, 11 + s.month, 1));
    const pm = this.monday(first);
    const rows = [];
    for (let r = 0; r < 6; r++) {
      const rm = this.plus(pm, 7 * r);
      if (r > 0 && rm.getUTCMonth() !== first.getUTCMonth()) break;
      const off = Math.round((rm - this.monday(today)) / (7 * 86400000));
      rows.push({ no: this.weekNo(rm), on: off === s.week, bg: off === s.week ? ink : 'transparent', fg: off === s.week ? paper : ink,
        pick: () => this.put({ week: off, picker: false }),
        days: [...Array(7)].map((_, i) => { const d = this.plus(rm, i); return { n: d.getUTCDate(), op: d.getUTCMonth() === first.getUTCMonth() ? 1 : 0.4, mark: this.iso(d) === this.iso(today) ? 'underline' : 'none' }; }) });
    }
    const open = s.open && !s.open.startsWith('due:') ? all.find((e) => e.id === s.open) : null;
    const due = s.open && s.open.startsWith('due:') ? this.dues().find((d) => 'due:' + d.id === s.open) : null;
    const dd = due ? this.day(due.date) : null;
    const od = open ? this.day(open.date) : null;
    const ol = open && open.last ? this.day(open.last) : null;
    const stay = (long) => wd[(od.getUTCDay() + 6) % 7] + ' ' + od.getUTCDate() + (long ? '' : '') + ' to ' + wd[(ol.getUTCDay() + 6) % 7] + ' ' + ol.getUTCDate() + ' ' + (long ? months[ol.getUTCMonth()] : months[ol.getUTCMonth()].slice(0, 3));
    const openState = open ? s.said[open.id] : null;
    const weekHasAny = days.some((d) => !d.empty);
    // Phone: a run of empty days (not today) folds into one quiet line.
    const phoneDays = [];
    days.forEach((d) => {
      const last = phoneDays[phoneDays.length - 1];
      if (d.empty && !d.isToday && last && last.empty && !last.isToday) { last.label = last.first + '–' + d.name + ' ' + d.num; }
      else phoneDays.push({ ...d, first: d.name + ' ' + d.num });
    });
    const token = s.copied === 'new' ? 'q7Rw2LmXc9' : 'k3Vx8NpTb4';
    return {
      paper, sheet, ink, stamp, line, hlText: night ? '#FFF04D' : '#1F2DBA', hl: night ? '#3B45C4' : '#FFF04D', act: night ? '#FFDDE4' : '#1F2DBA', actText: night ? '#1C2370' : '#FFF6F7', iconLine: night ? '#FFF04D' : 'currentColor', iconOp: night ? '0' : '1', solidLine: night ? 'currentColor' : '#FFF04D', solidOp: night ? '1' : '0', bar: night ? '#FFDDE4' : '#1F2DBA', barText: night ? '#121750' : stocks[s.area],
      areaOpen: !!s.amenu, toggleAreas: () => this.put({ amenu: !s.amenu, menu: false }), areaLabel: s.area === 'Everything' ? 'All areas' : s.area, areaDot: strong[s.area],
      menuOpen: !!s.menu, toggleMenu: () => this.put({ menu: !s.menu, amenu: false }),
      topScroll: (e) => this.topScroll(e), shutMenu: (e) => { e.currentTarget.closest('details').open = false; },
      areas: ['Everything', 'Household', 'Business'].map((label) => ({ label: label === 'Everything' ? 'All' : label, longLabel: label === 'Everything' ? 'All areas' : label, find: label === 'Everything' ? 'Find or ask' : 'Find in ' + label + ', or ask', strong: strong[label], weight: s.area === label ? 600 : 400, on: s.area === label, pick: () => this.put({ area: label, amenu: false }) })),
      weekTitle: 'Week ' + this.weekNo(mon), weekRange: range, prevWeek: () => this.put({ week: s.week - 1, picker: false }), nextWeek: () => this.put({ week: s.week + 1, picker: false }),
      notThisWeek: s.week !== 0, thisWeek: () => this.put({ week: 0, picker: false, month: 0 }),
      pickerOpen: s.picker, togglePicker: () => this.put({ picker: !s.picker, month: Math.floor((mon.getUTCFullYear() - 2026) * 12 + mon.getUTCMonth() - 11) }),
      pickerMonth: months[first.getUTCMonth()] + ' ' + first.getUTCFullYear(), prevMonth: () => this.put({ month: s.month - 1 }), nextMonth: () => this.put({ month: s.month + 1 }), pickRows: rows,
      wd: wd.map((n) => ({ n: n.slice(0, 2) })),
      days, phoneDays, hours: [...Array(h1 - h0)].map((_, i) => ({ label: String(h0 + i).padStart(2, '0') + ':00', top: (i * 100 / (h1 - h0)) + '%' })), hourStep: (100 / (h1 - h0)) + '%',
      weekEmpty: !weekHasAny, weekCls: s.week % 2 ? 'a-in' : 'a-in2',
      notes: s.notes.map((n) => ({ ...n, undo: () => this.undo(n.id) })), hasNotes: s.notes.length > 0,
      // The opened event, in the side sheet (#323).
      ...this.histVals(open ? 'event:' + open.id : 'none', open ? this.history(open, s) : []),
      isOpen: !!open || !!due || s.feed, isEvent: !!open, isDue: !!due, isFeed: s.feed && !open && !due, openCls: s.closing ? 'a-slideout' : 'a-slidein', closeEvent: () => { if (s.feed) { this.put({ closing: true }); this.after(240, () => this.put({ feed: false, closing: false })); } else this.close(); },
      openTitle: open ? open.title : due ? due.title : s.feed ? 'In your own calendar app' : '', openWhy: open ? open.why : due ? due.why : '',
      openMeta: due ? due.kind + ' · due ' + wd[(dd.getUTCDay() + 6) % 7] + ' ' + dd.getUTCDate() + ' ' + months[dd.getUTCMonth()].slice(0, 3) + ' · ' + due.area : s.feed && !open ? 'Calendar' : open && ol ? stay(false) + ' · ' + open.area : open ? wd[(od.getUTCDay() + 6) % 7] + ' ' + od.getUTCDate() + ' ' + months[od.getUTCMonth()].slice(0, 3) + ' · ' + (open.allDay ? 'All day' : open.start + '–' + open.end) + ' · ' + open.area : '',
      openMaybe: !!(open && open.maybe && !openState), openKept: openState === 'Kept', openCancelled: openState === 'Cancelled',
      openFacts: open ? [['When', ol ? stay(true) + ', ' + nDays(open) + ' days' : wd[(od.getUTCDay() + 6) % 7] + ' ' + od.getUTCDate() + ' ' + months[od.getUTCMonth()] + (open.allDay ? ', all day' : ', ' + open.start + ' to ' + open.end)], ['Where', open.where], ['Area', open.area]].map(([k, v]) => ({ k, v })) : [],
      withRows: due ? [{ label: due.src, where: due.srcWhere, mail: due.srcWhere.startsWith('Mail'), paper: due.srcWhere === 'Papers', money: due.srcWhere === 'Money', reply: false, plain: false, out: false, inside: true }] : open ? [{ label: open.srcLabel, where: (open.src === 'mail' ? 'Mail' : 'Papers') + ' · ' + open.srcDate, mail: open.src === 'mail', paper: open.src === 'paper', reply: false, money: false, plain: false, out: false, inside: true }] : [],
      ...this.askVals(open ? 'event:' + open.id : 'none', open ? open.ask : null, s),
      ...this.todoOf(open, s),
      subjects: open ? open.subjects.map((n) => ({ n })) : [],
      // What the mail gave to have at hand: values to copy and one link (booking, check in, tracking).
      hasDetails: !!(open && (open.details || open.link)),
      openDetails: open && open.details ? open.details.map(([k, v]) => ({ k, v, label: s.copiedDetail === k ? 'Copied' : 'Copy', cls: s.copiedDetail === k ? 'a-pop' : '', copy: () => { try { navigator.clipboard.writeText(v).catch(() => {}); } catch (e) {} this.put({ copiedDetail: k }); } })) : [],
      openLink: open && open.link ? open.link[0] : '', openHref: open && open.link ? open.link[1] : '#',
      keepOpen: () => open && this.say(open.id, open.title + ' is in the calendar.', 'Kept'),
      wrongOpen: () => { if (!open) return; this.say(open.id, 'I took out ' + open.title.toLowerCase() + ". I won't propose it again.", 'Not right'); this.close(); },
      cancelOpen: () => open && this.say(open.id, open.title + ' is cancelled. It stays in the calendar, struck through.', 'Cancelled'),
      removeOpen: () => { if (!open) return; this.say(open.id, 'I removed ' + open.title.toLowerCase() + '.', 'Removed'); this.close(); },
      undoOpen: () => open && this.undo(open.id),
      dueIsTodo: !!(due && due.kind === 'Todo'), dueSteps: due && due.steps ? due.steps.map((t, i) => ({ n: i + 1, text: t })) : [], dueDone: due && due.done ? due.done : '',
      finishDue: () => { if (!due) return; this.say(due.id, due.title + '. Done.', 'Done'); this.close(); },
      dueIsVat: !!(due && due.kind === 'VAT'),
      // In your own calendar app (CAL-001): the feed, and the public feed for Proton and Google Calendar.
      openFeed: () => this.put({ feed: true, open: null, closing: false }),
      feedOn: s.feedOn, feedOff: !s.feedOn && !s.askKey, askKey: s.askKey,
      toggleFeed: () => s.feedOn ? this.put({ feedOn: false }) : s.hasKey ? this.put({ feedOn: true }) : this.put({ askKey: !s.askKey }),
      keyValue: s.key, typeKey: (e) => this.put({ key: e.target.value }), keyDisabled: !s.key.trim(),
      saveKey: () => { if (s.key.trim()) this.put({ hasKey: true, askKey: false, feedOn: true, key: '' }); }, cancelKey: () => this.put({ askKey: false, key: '' }),
      feedSwitchBg: s.feedOn ? ink : 'transparent', feedKnob: s.feedOn ? '22px' : '2px', feedKnobBg: s.feedOn ? paper : ink,
      plainTitles: s.plainTitles, togglePlain: () => this.put({ plainTitles: !s.plainTitles }),
      plainSwitchBg: s.plainTitles ? ink : 'transparent', plainKnob: s.plainTitles ? '22px' : '2px', plainKnobBg: s.plainTitles ? paper : ink,
      homeUrl: 'https://autodo.home.example/feed/' + token + '.ics', publicUrl: 'https://autodo.tail1234.ts.net/feed/' + token + '.ics',
      copyHome: () => this.put({ copied: 'home' }), copyPublic: () => this.put({ copied: 'public' }), newUrl: () => this.put({ copied: 'new' }),
      homeCopy: s.copied === 'home' ? 'Copied' : 'Copy', publicCopy: s.copied === 'public' ? 'Copied' : 'Copy', isNewUrl: s.copied === 'new'
    };
  }
}
