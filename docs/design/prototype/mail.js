class Component extends DCLogic {
  mails() {
    return [
      { id: 'nas', tab: 'Needs you', area: 'Household', from: 'NAS Alerts', date: '11 Dec', subject: 'Login from a new place', short: 'Your NAS saw a login as alex from Utrecht, from a browser it did not know. Check that it was you.', card: 'Check the login on your NAS', todos: [{ title: 'Check the login on your NAS', why: 'A login from Utrecht on 11 December. Check that it was you.', facts: 'Device    homenas\nSeen      11 Dec, 16:05\nUser      alex', steps: ['Open the details link in the mail.', 'Was it you? Then nothing else to do.', 'Not you? Change the password of alex and turn on two-step sign-in.'], go: '', done: 'It was me', stamp: 'Done', said: 'Login checked.' }], attach: [], filed: 'Household, Home. A security alert, so it stays with you.', body: [{ kv: ['Device', 'homenas'] }, { kv: ['Seen at', '11 December, 16:05'] }, { kv: ['User', 'alex'] }, { kv: ['Location', 'Utrecht, the Netherlands'] }, 'Make sure the login was yours.', [{ t: 'See ' }, { a: 'the details', host: 'alerts.nas.example' }, { t: ' in your NAS account.' }], { h: 'If it was not you' }, { li: 'Change the password of alex.' }, { li: 'Turn on two-step sign-in.' }] },
      { id: 'beer', tab: 'Needs you', area: 'Household', from: 'De Kleine Beer', date: '2 Dec', subject: 'Renewal 2027', short: 'The daycare contract for 2027 is ready to sign. Same days and hours, only the dates changed.', card: 'Sign the daycare renewal', todos: [{ title: 'Sign the daycare renewal', why: 'Due Friday. Sign it in the parent portal.', facts: 'From     1 Jan 2027\nNotice   1 month', steps: [{ t: 'Open the parent portal.', site: 'portal.dekleinebeer.example' }, 'Go to Contracts, then Renewal 2027.', 'Sign with the code they text to your phone.'], go: '', done: "I've signed it", stamp: 'Done', said: 'Daycare renewal signed.' }], attach: ['Renewal-2027.pdf, in Papers'], filed: 'Household, Daycare. It is from De Kleine Beer and has a contract attached.', body: ['Dear parents,', 'The contract for 2027 is ready in the parent portal. Nothing changes in your days or hours. Please sign it before 11 December, so we can confirm the place.', 'Kind regards, Team De Kleine Beer'] },
      { id: 'linde', tab: 'Needs you', area: 'Household', from: 'Tandartspraktijk Linde', date: '8 Dec', subject: 'Reminder: bill of 12 November', short: 'A reminder for the bill of € 86,40. It is due today.', card: 'Pay the dentist', todos: [{ title: 'The dentist bill is due today', why: 'Due today, € 86,40. Pay it from your own bank app.', facts: 'Amount     € 86,40\nReference  2026-11-0412', steps: ['Open your bank app.', 'Transfer € 86,40 to NL00 FAKE 0123 4567 89, reference 2026-11-0412.', "Come back and tell me. I'll match the payment."], go: '', done: "I've paid it", stamp: 'Paid', said: 'Dentist bill paid.' }], attach: ['Bill-2026-1187.pdf, in Papers'], filed: 'Household, Health. It is a bill from a care provider.', body: ['Dear Alex,', 'Our records show that the bill of 12 November is still open. Could you pay it this week? If you already did, you can ignore this message.', 'Tandartspraktijk Linde'] },
      { id: 'vos', tab: 'Needs you', area: 'Business', from: 'Studio Vos', date: '7 Dec', subject: 'Question about invoice 2026-031', short: 'They ask whether the hours for November can be split over two projects.', card: 'Answer Studio Vos', todos: [{ title: 'Split the November hours on invoice 2026-031', why: 'Two lines on the invoice: website and campaign.', facts: 'Invoice  2026-031\nMonth    November', steps: ['Open invoice 2026-031 in your invoicing app.', 'Split the hours over two lines: website and campaign.', 'Send them the new invoice.'], go: '', done: "I've split it", stamp: 'Done', said: 'Invoice split.' }, { title: 'Answer Studio Vos', why: 'Tell Sam the split invoice is coming.', facts: 'Client   Studio Vos\nContact  Sam', steps: ['Tell Sam the new invoice is on its way.'], go: '', done: "I've answered", stamp: 'Done', said: 'Studio Vos answered.' }], attach: [], filed: 'Business, Clients, Studio Vos. It is a question from a client, so it stays with you.', body: ['Hi Alex,', 'For our own books: can you split the November hours over the website and the campaign? Two lines on the invoice is enough.', 'Thanks, Sam'] },
      { id: 'oost', tab: 'Needs you', area: 'Household', from: 'Bandenservice Oost', date: '6 Dec', later: '1 Mar', subject: 'Your tyres are stored with us', short: 'Your summer tyres are stored with them until March; book the swap from February.', card: 'Book the swap to summer tyres', todos: [{ title: 'Book the swap to summer tyres', why: 'Due 15 March. Book a slot in March.', later: '1 Mar', facts: 'Stored   Summer tyres\nSwap     March', steps: [{ t: 'Book a slot in March on bandenserviceoost.example.', site: 'bandenserviceoost.example' }, "Tell me the date and I'll put it in the outlook."], go: '', done: "I've booked it", stamp: 'Done', said: 'Tyre swap booked.' }], attach: [], filed: 'Household, Car. It asks you to book the swap in March.', body: ['Dear Alex,', 'Your summer tyres are stored with us. Bookings for the swap in March open in February.', 'Bandenservice Oost'] },
      { id: 'werf', tab: 'Needs you', area: 'Household', from: 'Coworking De Werf', date: '11 Dec', subject: 'Invoice December, flex desk', short: 'The bill for a flex desk in December, € 145,00. It is due on 24 December.', card: 'Pay Coworking De Werf', todos: [{ title: 'Pay Coworking De Werf', why: 'Due 24 December, € 145,00. Pay it from your own bank app.', facts: 'Amount     € 145,00\nReference  W-2612', steps: ['Open your bank app.', 'Transfer € 145,00 to NL00 FAKE 0987 6543 21, reference W-2612.', "Come back and tell me. I'll match the payment."], go: '', done: "I've paid it", stamp: 'Paid', said: 'Desk rent paid.' }], attach: ['Invoice-W-2612.pdf, in Papers'], whichArea: { guess: 'Business', why: 'A desk at a coworking place could be for your business. I could not tell from the mail, so I kept it in Household, where your mailbox goes.' }, filed: 'Household, Bills. I was not sure which area it is for.', body: ['Hi Alex,', 'Here is the invoice for your flex desk in December. Please pay € 145,00 before 24 December.', { kv: ['Invoice', 'W-2612'] }, { kv: ['Period', 'December 2026'] }, 'See you at De Werf!'] },
      { id: 'fiets', tab: 'Needs you', area: 'Household', from: 'Fietsenmaker Oost', date: '10 Dec', subject: 'Your bike is ready', short: 'Your bike is ready to be picked up. The repair cost € 48,50.', review: 'It could be a bill to pay or just a notice. I could not tell from the mail.', attach: [], filed: 'Household. I was not sure where it goes, so I kept it with you.', body: ['Hi Alex,', 'Your bike is ready. You can pick it up from Tuesday, between 9 and 18. The repair came to € 48,50, which you can pay in the shop.', 'Fietsenmaker Oost'] },
      { id: 'claim', tab: 'Needs you', area: 'Household', sent: true, from: 'You, to Example Insurance', date: '10 Dec', subject: 'Claim for the broken window', short: 'You asked whether they need a quote from the glazier before they pay the claim. No answer in 5 days.', card: 'Follow up: Claim for the broken window', todos: [{ title: 'Follow up: Claim for the broken window', why: 'You asked Example Insurance on 10 Dec. No answer in 5 days.', facts: 'Sent     10 Dec\nTo       Example Insurance\nWaiting  5 days', steps: ['Read what you asked in your mail below.', 'Ask again: reply to it in your mail app, or call them.', "Your new mail starts a new wait. If they stay quiet, I'll remind you again."], go: '', done: "I've followed up", stamp: 'Done', said: 'Followed up on the window claim.' }], attach: ['Quote-glazier.pdf, in Papers'], filed: 'Household, Home. You sent it from alex@example.com, and it asks for an answer.', body: ['Dear claims team,', 'Last week a storm broke our living room window. I attached the quote from the glazier. Do you need anything else before you can pay the claim?', { kv: ['Policy', 'HV-55120'] }, 'Kind regards, Alex'] },
      { id: 'gem', tab: 'Waiting', area: 'Household', sent: true, wait: 'Waiting 3 days', by: '18 Dec', from: 'You, to Gemeente', date: '13 Dec', subject: 'Parking permit for the new car', short: 'You asked whether the permit can move to the new number plate.', attach: [], filed: 'Household, Car. You sent it, and it asks for an answer.', body: ['Dear sir or madam,', 'We replaced our car. Can the parking permit move to the new number plate, XX-123-Y? Or do I need to apply again?', 'Kind regards, Alex'] },
      { id: 'sanne', tab: 'Waiting', area: 'Business', sent: true, wait: 'Waiting 1 day', by: '20 Dec', from: 'You, to Studio Vos', date: '15 Dec', subject: 'Quote for the spring campaign', short: 'You sent the quote and asked them to sign it, or say what to change.', attach: ['Quote-2027-004.pdf, in Papers'], filed: 'Business, Clients, Studio Vos. You sent it, and it asks for an answer.', body: ['Hi Sanne,', 'Here is the quote for the spring campaign. Could you sign it, or tell me what to change?', 'Thanks, Alex'] },
      { id: 'parcel', tab: 'For reading', area: 'Household', from: 'Webshop Noord', date: '9 Dec', subject: 'Your parcel is on its way', short: '', attach: [], filed: 'Household, Shopping. A shipping notice, nothing to do.', body: [{ h: 'Your parcel was dispatched' }, 'Hi Alex, your order left our warehouse today.', { kv: ['Arriving', 'Tuesday 15 December'] }, { kv: ['Order', '4031-7720'] }, { kv: ['Deliver to', 'Alex, Utrecht'] }, { li: 'Desk lamp, black' }, { li: 'Cable clips, 10 pieces' }, [{ t: 'You can ' }, { a: 'track your parcel', host: 'webshop-noord.example' }, { t: ' at any time.' }], [{ a: 'Your orders', host: 'webshop-noord.example' }, { t: ' · ' }, { a: 'Your account', host: 'webshop-noord.example' }]] },
      { id: 'regenboog', tab: 'For reading', area: 'Household', from: 'De Regenboog', date: '8 Dec', subject: 'Weekly letter, group 5', short: 'The weekly letter. The museum trip is on 17 December, and Friday is a short day.', attach: [], filed: 'Household, School. Weekly letters go to For reading.', events: [{ id: 'museum', day: 'Thu 17 Dec', time: 'All day', title: 'Museum trip, group 5', where: 'Rijksmuseum' }], make: { title: 'Pick up early on Friday', why: 'Group 5 is free from 12:00 on Friday.', facts: 'When   Friday, 12:00\nWho    group 5', steps: ['Arrange who picks up at 12:00 on Friday.'], go: '', done: 'Arranged', stamp: 'Done', said: 'Friday pick-up arranged.' }, body: ['Dear parents,', 'Next week group 5 visits the museum. The form went out in a separate mail. On Friday the children are free from 12:00.', 'Team group 5'] },
      { id: 'news', tab: 'For reading', area: 'Household', from: 'De Regenboog', date: '7 Dec', subject: 'December news', short: 'The December news: the tree goes up on Tuesday morning, and the Christmas dinner is probably on 17 December.', attach: [], filed: 'Household, School. School news goes to For reading.', events: [{ id: 'tree', day: 'Tue 8 Dec', time: '08:30–09:00', title: 'Decorating the tree', where: 'De Regenboog', past: true }, { id: 'dinner', day: 'Thu 17 Dec', time: '17:30–19:00', title: 'Christmas dinner at school', where: 'De Regenboog', maybe: true }], body: ['Dear parents,', 'On Tuesday 8 December we decorate the tree from 08:30. You are welcome to help.', 'We plan the Christmas dinner on Thursday 17 December, from 17:30 to 19:00. We will confirm the date next week.', 'Team De Regenboog'] },
      { id: 'ns', tab: 'For reading', area: 'Household', from: 'NS', date: '8 Dec', subject: 'Your travel summary for November', short: 'You travelled 6 times in November, € 84,20 in total.', attach: ['Travel-summary-2026-11.pdf, in Papers'], filed: 'Household, Travel. A monthly summary, nothing to do.', body: ['Your travel summary for November is ready. You made 6 journeys for € 84,20 in total. The summary is attached.'] },
      { id: 'gemeente', tab: 'For reading', area: 'Household', from: 'Gemeente', date: '5 Dec', subject: 'Newsletter December', short: 'Paper is collected a day later around the holidays. The rest is local news.', attach: [], filed: 'Household. A newsletter, nothing to do.', body: ['In this newsletter: changed collection days around the holidays, the new cycle path along the canal, and the winter market.'] },
      { id: 'plein', tab: 'For reading', area: 'Business', from: 'Ondernemersdesk', date: '4 Dec', subject: 'News for the self-employed', short: 'A reminder that the VAT return for the fourth quarter is due on 31 January.', attach: [], filed: 'Business. A newsletter, nothing to do.', body: ['The fourth quarter ends soon. File your VAT return before 31 January. Also in this edition: what changes for the self-employed in 2027.'] },
      { id: 'eneco', tab: 'Put away', area: 'Household', from: 'Eneco', date: '8 Dec', subject: 'Your bill for November', short: 'The bill for November, € 142,10. It was paid by direct debit.', attach: ['Eneco-2026-11.pdf, in Papers'], filed: 'Household, Energy. The bill is matched to the direct debit of 8 December.', body: ['Your bill for November is ready. The amount of € 142,10 will be collected around 8 December.'] },
      { id: 'smit', tab: 'Put away', area: 'Household', from: 'Garage Smit', date: '8 Dec', subject: 'Free slots in January', short: 'They have free slots for the car inspection in January.', attach: [], filed: 'Household, Car. I kept it for the inspection on 14 February.', ask: { q: 'Make a todo for “Book the car inspection at Garage Smit”, due 14 February?', why: 'They have free slots in January, and the inspection is due 14 February. I was not sure you want to book there.', yes: 'Yes. It is on Today, and here under To do.', no: "No. I'll leave it.", makes: true }, make: { title: 'Book the car inspection at Garage Smit', why: 'They have free slots in January. The inspection is due 14 February.', facts: 'Garage    Garage Smit\nDue       14 February', steps: ['Reply to the mail, or call Garage Smit.', 'Pick a slot in the second or third week of January.', 'Put the date in your calendar.'], go: '', done: "I've booked it", stamp: 'Done', said: 'Car inspection booked.' }, body: ['We still have free slots in the second and third week of January. Call or reply to book.'] },
      { id: 'kantoor', tab: 'Put away', area: 'Business', from: 'Kantoorhal', date: '8 Dec', subject: 'Order 48213', short: 'Order confirmation, € 64,90. The receipt is put away under Costs.', attach: ['Receipt-48213.pdf, in Papers'], filed: 'Business, Costs. The receipt is matched to the card payment.', body: ['Thank you for your order 48213. Your receipt is attached.'] },
      { id: 'druk', tab: 'Put away', area: 'Business', from: 'Drukwerkdeal', date: '8 Dec', subject: 'Your order is on its way', short: 'The flyers were sent. Receipt of € 121,00 put away under Costs.', attach: ['Receipt-DD-7731.pdf, in Papers'], filed: 'Business, Costs. The receipt is matched to the card payment.', body: ['Your order has been handed to the courier. Your receipt is attached.'] }
    ];
  }
  // A mail moved to another area takes its papers and its todo along (#322).
  moved(m) {
    const s = this.cur();
    const to = (s.mailMoved || {})[m.id];
    const kept = m.whichArea && (s.areaAsked || {})[m.id] && !to;
    const mv = to ? { ...m, area: to, filed: to + '. You moved it here, so I put mail like it here too.' } : kept ? { ...m, filed: m.area + '. You said it goes here, so I put mail like it here too.' } : m;
    if (m.ask && m.ask.makes && (s.asked || {})['mail:' + m.id] === 'Yes') return { ...mv, todos: [this.made(m)], card: this.made(m).title, tab: 'Needs you' };
    return (s.made || {})[m.id] && !m.todos ? { ...mv, todos: [this.made(m)], card: this.made(m).title, tab: 'Needs you' } : mv;
  }
  // A todo made from a mail without one (#376): autodo writes it from the mail.
  made(m) {
    return m.make || { title: 'Follow up: ' + m.subject, why: m.short || m.subject, facts: '', steps: ['Read the mail again.', 'Do what it asks.'], go: '', done: 'Done', stamp: 'Done', said: m.subject + ': done.' };
  }
  makeTodo(m) {
    this.put({ making: m.id });
    this.after(1400, () => {
      const c = this.cur();
      const moves = c.away[m.id] || m.tab !== 'Needs you';
      const away = { ...c.away }; delete away[m.id];
      this.put({ making: null, away, made: { ...(c.made || {}), [m.id]: true }, madeNote: { id: m.id, text: 'Made a todo from it' + (moves ? ', and moved it to Needs you' : '') + '. Mail like this gets a todo next time.' } });
    });
  }
  undoMake() {
    const s = this.cur();
    if (!s.madeNote) return;
    const made = { ...(s.made || {}) }; delete made[s.madeNote.id];
    const tdone = { ...s.tdone }; delete tdone[s.madeNote.id + ':0'];
    this.put({ made, tdone, madeNote: null });
  }
  // Which area is this mail for (#29): asked when scope.assign was unsure; the answer moves it, or keeps it.
  areaAnswer(m, to) {
    const s = this.cur();
    const mailMoved = { ...(s.mailMoved || {}) };
    const along = [m.attach.length ? (m.attach.length === 1 ? 'its paper' : 'its papers') : '', m.card ? 'its todo' : ''].filter(Boolean).join(' and ');
    if (to !== m.area) mailMoved[m.id] = to;
    const said = to !== m.area ? 'Moved to ' + to + (along ? ', with ' + along : '') + '. Mail like it goes there next time.' : 'Kept in ' + to + '. Mail like it stays there next time.';
    this.put({ mailMoved, areaAsked: { ...(s.areaAsked || {}), [m.id]: said } });
  }
  undoArea(m) {
    const s = this.cur();
    const mailMoved = { ...(s.mailMoved || {}) }; delete mailMoved[m.id];
    const areaAsked = { ...(s.areaAsked || {}) }; delete areaAsked[m.id];
    this.put({ mailMoved, areaAsked });
  }
  mailMove(to) {
    const s = this.cur();
    const m = this.moved(this.mails().find((x) => x.id === s.open));
    if (!to || to === m.area) return;
    const along = [m.attach.length ? (m.attach.length === 1 ? 'its paper' : 'its papers') : '', m.card ? 'its todo' : ''].filter(Boolean).join(' and ');
    this.put({ mailMoving: false, mailMoved: { ...(s.mailMoved || {}), [m.id]: to }, mailMovedNote: { id: m.id, text: 'Moved to ' + to + (along ? ', with ' + along : '') + '.' } });
  }
  undoMailMove() {
    const s = this.cur();
    if (!s.mailMovedNote) return;
    const mailMoved = { ...(s.mailMoved || {}) };
    delete mailMoved[s.mailMovedNote.id];
    this.put({ mailMoved, mailMovedNote: null });
  }
  // The events that follow it up (#440): as Calendar shows them; today is Wednesday 9 December 2026.
  // What happened to a mail (#450), from what autodo kept: how it came in, what autodo decided and why, and
  // what you did since. A step autodo learned from you says so; one it can undo has Put it back.
  history(m, s, tabOf) {
    const at = (t) => m.date + ', ' + t;
    const learn = { gemeente: 'You moved the last 3 newsletters from Gemeente out of Needs you.', smit: 'You put the last 4 mails from Garage Smit away without a todo.', eneco: 'You put the last 5 Eneco bills away once they were paid.' };
    const lines = [m.sent ? { when: at('09:12'), who: 'You', what: 'sent it from alex@example.com.' } : { when: at('08:14'), who: 'autodo', what: 'found it in your mailbox and put it in the area ' + m.area + '.' }];
    if (m.whichArea) lines.push({ when: at('08:14'), who: 'autodo', what: 'kept it in ' + m.area + '.', why: m.whichArea.why });
    if (m.review) lines.push({ when: at('08:15'), who: 'autodo', what: 'wasn\'t sure what kind of mail this is, and asked you.', why: m.review });
    else if (m.todos) m.todos.forEach((td) => lines.push({ when: at('08:15'), who: 'autodo', what: 'made the todo "' + td.title + '".', why: td.why }));
    else if (m.wait) lines.push({ when: at('09:12'), who: 'autodo', what: 'is waiting for their answer, until ' + m.by + '.', why: 'Your mail asks a question.' });
    else if (m.tab === 'For reading') lines.push({ when: at('08:15'), who: 'autodo', what: 'put it on the Mail page under For reading.', why: m.filed, learned: !!learn[m.id], ...(learn[m.id] ? { why: learn[m.id] } : {}) });
    else if (m.tab === 'Put away') {
      if (learn[m.id]) lines.push({ when: at('08:15'), who: 'autodo', what: 'put it away on its own.', why: learn[m.id], learned: true, back: true });
      else lines.push({ when: at('08:15'), who: 'autodo', what: 'moved it to the folder “Archive” in your mailbox.', why: m.filed, back: true });
    }
    (m.events || []).forEach((e) => lines.push({ when: at('08:15'), who: 'autodo', what: (e.maybe ? 'put "' + e.title + '" in your calendar as a Maybe.' : 'put "' + e.title + '" in your calendar.') }));
    (m.todos || []).forEach((td, i) => { const d = s.tdone[m.id + ':' + i]; if (d) lines.push({ when: 'Just now', who: 'You', what: d.stamp === 'Later' ? 'put "' + td.title + '" off.' : 'marked "' + td.title + '" done.' }); });
    if (s.reviewed[m.id]) lines.push({ when: 'Just now', who: 'You', what: 'answered: ' + s.reviewed[m.id].tab + '.' });
    if (s.made[m.id]) lines.push({ when: 'Just now', who: 'You', what: 'asked for a todo from it.' });
    if ((s.mailMoved || {})[m.id]) lines.push({ when: 'Just now', who: 'You', what: 'moved it to ' + s.mailMoved[m.id] + '.' });
    if (s.away[m.id]) lines.push({ when: 'Just now', who: 'You', what: 'put it away in autodo. It is no longer under For reading.' });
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
  cur() { return { area: 'Everything', ev: {}, tab: 'Needs you', open: null, closing: false, away: {}, leaving: null, leavingAll: false, notes: [], fresh: null, flip: 0, mailMoving: false, mailMoved: {}, mailMovedNote: null, tdone: {}, reviewed: {}, td: null, whole: false, made: {}, madeNote: null, areaAsked: {}, making: null, dropped: {}, taught: {}, ...__STATE__, _view: this.props.view, ...(this.state && this.state._view === this.props.view ? this.state : {}) }; }
  put(patch) { this.setState({ ...this.cur(), ...patch }); }
  after(ms, fn) { setTimeout(fn, ms); }
  close() { if (!this.cur().open) return; this.put({ closing: true }); this.after(240, () => this.put({ open: null, closing: false, mailMoving: false, mailMovedNote: null, madeNote: null, td: null })); }
  putAway(m, said) {
    this.put({ open: null, closing: false, leaving: m.id, fresh: null });
    this.after(460, () => { const c = this.cur(); this.put({ leaving: null, away: { ...c.away, [m.id]: true }, notes: [{ id: m.id, text: said || m.from + ': ' + m.subject + '.' }, ...c.notes], fresh: m.id }); });
  }
  // Put all away (#445): every mail the For reading list shows, at once, with one Undo for all of them.
  putAllAway(ms) {
    const ids = ms.map((m) => m.id);
    const key = 'all:' + ids.join(',');
    this.put({ open: null, closing: false, leavingAll: true, fresh: null });
    this.after(460, () => { const c = this.cur(); const away = { ...c.away }; ids.forEach((id) => { away[id] = true; }); this.put({ leavingAll: false, away, notes: [{ id: key, ids, text: ids.length + (ids.length === 1 ? ' mail for reading put away.' : ' mails for reading put away.') }, ...c.notes], fresh: key }); });
  }
  // A todo done on the mail itself; when the last one goes, so does the mail (#323).
  todoDone(m, i, stamp, said) {
    const s = this.cur();
    const tdone = { ...s.tdone, [m.id + ':' + i]: { stamp, said } };
    this.put({ tdone });
    if (m.todos.every((_, k) => tdone[m.id + ':' + k])) this.after(1400, () => { const c = this.cur(); if (c.open === m.id && m.todos.every((_, k) => c.tdone[m.id + ':' + k])) this.putAway(m, 'Done: ' + m.subject + '.'); });
  }
  todoUndo(m, i) { const s = this.cur(); const tdone = { ...s.tdone }; delete tdone[m.id + ':' + i]; this.put({ tdone }); }
  todoVals(open, s) {
    const td = open && open.todos && s.td !== null && s.td !== undefined ? open.todos[s.td] : null;
    const lower = (t) => t.charAt(0).toLowerCase() + t.slice(1);
    const back = () => this.put({ td: null, change: false });
    return {
      todoView: !!td, mailView: !td,
      openTitle: td ? td.title : '', openWhy: td ? td.why : '', openFacts: td ? td.facts : '', openDone: td ? td.done : '',
      openSteps: td ? td.steps.map((x, k) => this.step(x, k, s)) : [], openCopy: [], openGo: td ? td.go : '',
      openHasMail: !!td, mailHasShort: !!(td && open.short), mailShort: open ? open.short : '', mailFrom: open ? open.from : '', mailDate: open ? open.date : '', mailSubject: open ? open.subject : '',
      mailBody: open ? (s.whole ? open.body : open.body.slice(0, 2)).map((b) => this.block(b)) : [], mailWhole: !!s.whole, mailToggle: s.whole ? 'Show less' : 'Show the whole mail', toggleMail: () => this.put({ whole: !s.whole }),
      openCanSkip: true, skipOpen: () => { if (td) { this.todoDone(open, s.td, 'Removed', 'Not needed: ' + td.title + '.'); back(); } },
      finishOpen: () => { if (td) { this.todoDone(open, s.td, td.stamp, td.said); back(); } },
      openTomorrow: () => { if (td) { this.todoDone(open, s.td, 'Later', 'Back tomorrow: ' + lower(td.title) + '.'); back(); } },
      openThreeDays: () => { if (td) { this.todoDone(open, s.td, 'Later', 'Back in three days: ' + lower(td.title) + '.'); back(); } },
      openNextWeek: () => { if (td) { this.todoDone(open, s.td, 'Later', 'Back next week: ' + lower(td.title) + '.'); back(); } },
      backToMail: back, todoBack: 'Back to the mail', changeOpen: !!s.change, changeOpenNot: !s.change, changePad: s.change ? '14px' : '0', toggleChange: () => this.put({ change: !s.change }), canMute: false, changeLines: [],
      changeMore: true, dropIn: true,
      dropOpen: () => { if (td) { this.todoDone(open, s.td, 'Removed', 'Removed. Mail like this gets no todo next time.'); back(); } }
    };
  }
  undo(id) { const c = this.cur(); const away = { ...c.away }; const taught = { ...c.taught }; const note = c.notes.find((n) => n.id === id); ((note && note.ids) || [id]).forEach((x) => { delete away[x]; delete taught[x]; }); this.put({ away, taught, notes: c.notes.filter((n) => n.id !== id), fresh: null }); }
  withRows(m, webmail) {
    const row = (label, kind, where, out) => ({ label, where, paper: kind === 'paper', mail: kind === 'mail', reply: kind === 'reply', plain: false, out: !!out, inside: !out });
    const rows = m.attach.map((l) => row(l.replace(/, in Papers$/, ''), 'paper', 'Papers'));
    if (webmail !== 'None') rows.push(row('Open in ' + webmail, 'mail', '', true));
    rows.push(row('Answer in ' + (webmail !== 'None' ? webmail : 'your mail app'), 'reply', '', true));
    return rows;
  }
  block(b) {
    const seg = (x) => (x.a ? { isLink: true, isText: false, text: x.a, title: 'Opens ' + x.host } : { isLink: false, isText: true, text: x.t });
    const kind = typeof b === 'string' || Array.isArray(b) ? 'p' : b.h ? 'h' : b.li ? 'li' : 'kv';
    const segs = typeof b === 'string' ? [seg({ t: b })] : Array.isArray(b) ? b.map(seg) : b.li ? [seg({ t: b.li })] : [];
    return { isP: kind === 'p', isH: kind === 'h', isLi: kind === 'li', isKv: kind === 'kv', segs, head: b.h || '', key: b.kv ? b.kv[0] : '', value: b.kv ? b.kv[1] : '' };
  }
  areaVals(open, s) {
    const asked = (s.areaAsked || {})[open.id];
    const home = this.mails().find((x) => x.id === open.id).area;
    const order = [open.whichArea.guess, home, ...['Household', 'Business'].filter((a) => a !== open.whichArea.guess && a !== home)];
    return {
      openReview: true, reviewOpen: !asked, reviewStays: false, reviewDone: !!asked, reviewQ: 'Which area is this mail for?', reviewWhy: open.whichArea.why, reviewSaid: asked || '',
      reviewAnswers: order.map((a) => ({ label: a, isArea: true, strong: ({ Household: '#2FC27D', Business: '#4A9DFF' })[a], pick: () => this.areaAnswer({ ...open, area: home }, a) })),
      undoReview: () => this.undoArea(open)
    };
  }
  // A mail you sent that asks something waits for an answer (#48): it ends by itself when one comes.
  waitVals(open, s) {
    const done = s.reviewed[open.id];
    const said = { 'They answered': ['Put away', 'Put away. I stopped waiting.'], 'No answer needed': ['Put away', 'Put away. Mail like this gets no wait next time.'] };
    return {
      openReview: true, reviewOpen: !done, reviewStays: false, reviewDone: !!done, reviewQ: 'Waiting for an answer',
      reviewWhy: 'You asked them something ' + open.wait.replace('Waiting ', '') + ' ago. When their answer comes in, I stop waiting myself. No answer by ' + open.by + ', and I put a todo on Today.',
      reviewSaid: done ? done.said : '',
      reviewAnswers: Object.entries(said).map(([label, [tab, txt]]) => ({ label, pick: () => this.put({ reviewed: { ...s.reviewed, [open.id]: { tab, said: txt } } }) })),
      undoReview: () => { const reviewed = { ...s.reviewed }; delete reviewed[open.id]; this.put({ reviewed }); }
    };
  }
  renderVals() {
    const night = this.props.nightShift ?? false;
    const webmail = this.props.webmail ?? 'Proton Mail';
    const s = this.cur();
    const stocks = { Everything: '#FFDDE4', Household: '#CFF3DD', Business: '#CFE6FF' };
    const sheets = { Everything: '#FFF6F7', Household: '#F3FCF6', Business: '#F3F9FF' };
    const paper = night ? '#121750' : stocks[s.area];
    const sheet = night ? '#1C2370' : sheets[s.area];
    const ink = night ? '#FFDDE4' : '#1F2DBA';
    const stamp = night ? '#FF9A90' : '#C2271D';
    const tabOf = (m) => (s.taught[m.id] ? 'Noise' : s.made[m.id] && !s.away[m.id] ? 'Needs you' : s.away[m.id] ? 'Put away' : (m.review || m.wait) && s.reviewed[m.id] ? s.reviewed[m.id].tab : m.tab);
    const inArea = this.mails().map((m) => this.moved(m)).filter((m) => s.area === 'Everything' || m.area === s.area);
    const n = (t) => inArea.filter((m) => tabOf(m) === t).length;
    const needs = n('Needs you'), reading = n('For reading'), waiting = n('Waiting');
    const open = s.open ? this.moved(this.mails().find((m) => m.id === s.open)) : null;
    const parts = open ? [open.attach.length ? (open.attach.length === 1 ? 'its paper' : 'its papers') : '', open.card ? 'its todo' : ''].filter(Boolean) : [];
    const carry = parts.length ? 'With it: ' + parts.join(' and ') + ', to the same folder. ' : '';
    const rows = inArea.filter((m) => tabOf(m) === s.tab).map((m, i) => ({
      strip: (s.area === 'Everything' && m.area ? ({ Household: '#2FC27D', Business: '#4A9DFF' })[m.area] : 'transparent'), from: m.from, date: m.date, short: m.short || m.subject, meta: m.wait ? m.area + ' · ' + m.wait : m.area, hasCard: (!!m.card || !!m.review) && s.tab === 'Needs you', todayTag: m.later ? 'On Today from ' + m.later : 'On Today',
      cls: s.leaving === m.id || (s.leavingAll && s.tab === 'For reading') ? 'fold a-fold-now' : 'fold', ring: s.open === m.id ? ink : 'transparent',
      canAway: s.tab === 'For reading', metaHeight: s.tab === 'For reading' ? '34px' : 'auto', putAway: () => this.putAway(m),
      open: () => this.put({ open: m.id, closing: false, fresh: null, mailMoving: false, mailMovedNote: null, madeNote: null, td: null, whole: false })
    }));
    const tab = (label, count) => ({ label, count, on: s.tab === label, bg: s.tab === label ? ink : 'transparent', fg: s.tab === label ? paper : ink, pick: () => this.put({ tab: label, fresh: null, flip: s.flip + 1 }) });
    const plural = (k, one, many) => (k === 1 ? one : many);
    const summary = (needs ? needs + ' ' + plural(needs, 'mail needs', 'mails need') + ' you.' : 'No mail needs you.') + ' ' + (reading ? reading + ' ' + plural(reading, 'is', 'are') + ' for reading when you have time.' : 'Nothing is waiting to be read.') + (waiting ? ' ' + waiting + ' ' + plural(waiting, 'mail you sent waits', 'mails you sent wait') + ' for an answer.' : '') + ' The rest is put away.';
    const empty = { 'Needs you': 'No mail needs you. Enjoy it.', 'For reading': 'Nothing to read. I put it all away.', 'Put away': 'Nothing put away here yet.', 'Waiting': 'Nobody owes you an answer.' };
    return {
      paper, sheet, ink, stamp, hlText: night ? '#FFF04D' : '#1F2DBA', hl: night ? '#3B45C4' : '#FFF04D', act: night ? '#FFDDE4' : '#1F2DBA', actText: night ? '#1C2370' : '#FFF6F7', iconLine: night ? '#FFF04D' : 'currentColor', iconOp: night ? '0' : '1', solidLine: night ? 'currentColor' : '#FFF04D', solidOp: night ? '1' : '0', bar: night ? '#FFDDE4' : '#1F2DBA', barText: night ? '#121750' : stocks[s.area],
      summary, rows, isEmpty: rows.length === 0, emptyText: empty[s.tab], listCls: s.flip % 2 ? 'a-in' : 'a-in2',
      showNoise: s.tab === 'Put away',
      canPutAll: s.tab === 'For reading' && rows.length > 1, putAllLabel: 'Put all ' + reading + ' away',
      putAll: () => this.putAllAway(inArea.filter((m) => tabOf(m) === 'For reading')),
      tabs: [tab('Needs you', String(needs)), tab('For reading', String(reading)), tab('Waiting', String(waiting)), tab('Put away', '')],
      notes: s.notes.map((x) => ({ text: x.text, cls: s.fresh === x.id ? 'fold a-unfold' : 'fold', stampCls: s.fresh === x.id ? 'a-thump' : '', undo: () => this.undo(x.id) })),
      topScroll: (e) => this.topScroll(e), shutMenu: (e) => { e.currentTarget.closest('details').open = false; },
      areas: ['Everything', 'Household', 'Business'].map((label) => ({ label: label === 'Everything' ? 'All' : label, longLabel: label === 'Everything' ? 'All areas' : label, find: label === 'Everything' ? 'Find or ask' : 'Find in ' + label + ', or ask', dot: stocks[label], strong: ({ Everything: '#FF6F91', Household: '#2FC27D', Business: '#4A9DFF' })[label], ring: s.area === label ? '#FFF04D' : 'transparent', weight: s.area === label ? 600 : 400, on: s.area === label, bg: s.area === label ? ink : 'transparent', fg: s.area === label ? paper : ink, pick: () => this.put({ area: label, fresh: null, flip: s.flip + 1 }) })),
      isOpen: !!open, openCls: s.closing ? 'a-slideout' : 'a-slidein', closeMail: () => this.close(),
      openFrom: open ? open.from : '', openDate: open ? open.date : '', openSubject: open ? open.subject : '', openShort: open ? open.short : '', openArea: open ? open.area : '',
      openBody: open ? open.body.map((b) => this.block(b)) : [], openHasShort: open ? !!open.short : false, openHasPanel: open ? !!open.short : false,
      webmail, hasWebmail: webmail !== 'None', openWebmail: 'Open in ' + webmail, openAttach: open ? open.attach.map((label) => ({ label })) : [], openHasAttach: open ? open.attach.length > 0 : false,
      openHasTodos: !!(open && open.todos && !s.away[open.id]), todoHead: open && open.todos && open.todos.length > 1 ? open.todos.length + ' things to do' : 'To do',
      openTodos: open && open.todos ? open.todos.map((td, i) => { const d = s.tdone[open.id + ':' + i]; const lower = td.title.charAt(0).toLowerCase() + td.title.slice(1); return { title: td.title, openLabel: td.detail || 'Show me how', steps: td.steps.map((x, k) => this.step(x, k, s)), go: td.go, done: td.done, live: !d, gone: !!d, stamp: d ? d.stamp : '', said: d ? d.said : '', finish: () => this.todoDone(open, i, td.stamp, td.said), skip: () => this.todoDone(open, i, 'Removed', 'Not needed: ' + td.title + '.'), why: td.why, laterTag: td.later ? 'On Today from ' + td.later : '', canLater: !td.later, open: () => this.put({ td: i, whole: false }), tomorrow: () => this.todoDone(open, i, 'Later', 'Back tomorrow: ' + lower + '.'), threeDays: () => this.todoDone(open, i, 'Later', 'Back in three days: ' + lower + '.'), nextWeek: () => this.todoDone(open, i, 'Later', 'Back next week: ' + lower + '.'), undo: () => this.todoUndo(open, i) }; }) : [],
      openCanMake: !!(open && !open.todos && !open.review && !open.wait && !open.ask), makeIdle: !!open && s.making !== open.id, makeBusy: !!open && s.making === open.id, makeTodo: () => open && this.makeTodo(open),
      makeWhy: open && open.tab === 'Needs you' ? 'This mail seems to need you, but I found no todo in it.' : 'No todo: I read it as nothing to do.',
      hasMadeNote: !!open && !!s.madeNote && s.madeNote.id === open.id, madeNote: s.madeNote ? s.madeNote.text : '', undoMake: () => this.undoMake(),
      ...(open && open.ask ? this.askVals('mail:' + open.id, open.ask, s) : open && open.whichArea ? this.areaVals(open, s) : open && open.wait ? this.waitVals(open, s) : {
      openReview: !!(open && open.review), reviewOpen: !!(open && open.review && !s.reviewed[open.id]), reviewStays: !!(open && open.review && !s.reviewed[open.id]), reviewDone: !!(open && s.reviewed[open.id]), reviewWhy: open ? (open.review || '') : '', reviewQ: 'Which kind of mail is this?',
      reviewSaid: open && s.reviewed[open.id] ? s.reviewed[open.id].said : '',
      reviewAnswers: open && open.review ? [['Something to do', 'Needs you', 'Something to do. I made it a todo: pay Fietsenmaker Oost in the shop.'], ['For reading', 'For reading', 'For reading. I moved it there, and I will put mail like it there too.'], ['Nothing, put it away', 'Put away', 'Put away. Mail like this goes away by itself next time.']].map(([label, tab, said]) => ({ label, pick: () => this.put({ reviewed: { ...s.reviewed, [open.id]: { tab, said } } }) })) : [],
      undoReview: () => { if (!open) return; const reviewed = { ...s.reviewed }; delete reviewed[open.id]; this.put({ reviewed }); },
      }),
      line: night ? 'rgba(255, 221, 228, .22)' : 'rgba(31, 45, 186, .18)',
      withRows: open ? this.withRows(open, webmail) : [], hasWith: !!open,
      ...this.todoVals(open, s),
      ...this.eventVals(open, s),
      ...this.histVals(open ? 'mail:' + open.id : 'none', open ? this.history(open, s, tabOf) : []),
      openHasCard: open ? !!open.card && !s.away[open.id] : false, openCard: open ? (open.card || '') : '',
      openCanAway: open ? tabOf(open) === 'For reading' : false, openIsAway: open ? tabOf(open) === 'Put away' && !(open.ask && !(s.asked || {})['mail:' + open.id]) : false,
      openPutAway: () => open && this.putAway(open),
      // Always put mail like this away (#444): the mail becomes noise, its example is kept, Undo takes both back.
      openAlwaysAway: () => { if (!open) return; this.put({ taught: { ...s.taught, [open.id]: true } }); this.putAway(open, "Put away. I'll put mail like it away too."); },
      mailNotMoving: !!open && !s.mailMoving, mailMoving: !!open && !!s.mailMoving,
      startMailMove: () => this.put({ mailMoving: true, mailMovedNote: null }),
      cancelMailMove: () => this.put({ mailMoving: false }),
      mailAreas: open ? ['Household', 'Business'].filter((a) => a !== open.area).map((a) => ({ label: a, strong: ({ Household: '#2FC27D', Business: '#4A9DFF' })[a], pick: () => this.mailMove(a) })) : [],
      mailCarry: open ? carry + 'I learn from it: mail like this goes there next time.' : '',
      hasMailMoved: !!open && !!s.mailMovedNote && s.mailMovedNote.id === open.id, mailMovedNote: s.mailMovedNote ? s.mailMovedNote.text : '', undoMailMove: () => this.undoMailMove()
    };
  }
}
