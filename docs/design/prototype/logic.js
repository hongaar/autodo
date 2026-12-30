class Component extends DCLogic {
  all() {
    return {
      fog: { id: 'fog', area: null, kind: 'task', due: 0, noLater: true, title: "I can't reach your mailbox.", why: 'Since 08:14. Change the password under Connections.',
        steps: ['Open Connections in the Back office.', 'Pick the mailbox alex@example.com.', "Type the new password and save. I'll try again straight away."], go: 'Open Connections', sources: ['Mailbox alex@example.com, connected since March'], copy: [],
        meta: 'Mailbox', body: 'The mail server refused the password three times. This usually means it was changed somewhere else.', facts: 'Last success  Wed 08:09\nLast try      Wed 11:40', done: "I've fixed it", stamp: 'Fixed', said: 'Mailbox is back. Sorting 12 new mails.' },
      dentist: { id: 'dentist', area: 'Household', kind: 'task', due: 0, title: 'The dentist bill is due today', why: 'Due today, €86,40. Pay it from your own bank app.', detail: 'Payment details', sender: 'Tandartspraktijk Linde',
        steps: ['Open your bank app.', 'Make a transfer with the details below.', "Come back and tell me. I'll match the payment when it shows up."], go: '', sources: ['Bill from Tandartspraktijk Linde, 12 Nov, in Papers'],
        mail: { from: 'Tandartspraktijk Linde', date: '8 Dec', subject: 'Reminder: bill of 12 November', short: 'A reminder for the bill of € 86,40. It is due today.', attach: ['Bill-2026-1187.pdf, in Papers'], body: ['Dear Alex,', 'Our records show that the bill of 12 November is still open. Could you pay it this week? If you already did, you can ignore this message.', { kv: ['Amount', '€ 86,40'] }, { kv: ['Account', 'NL00 FAKE 0123 4567 89'] }, { kv: ['Reference', '2026-11-0412'] }, 'Tandartspraktijk Linde'] }, copy: [['Amount', '€ 86,40'], ['To', 'Tandartspraktijk Linde'], ['Account', 'NL00 FAKE 0123 4567 89'], ['Reference', '2026-11-0412']],
        meta: 'Bill · Household', body: 'Pay it from your own bank app. I never move money. Tell me when it is done and I will match the payment.', facts: 'Amount     € 86,40\nTo         Tandartspraktijk Linde\nReference  2026-11-0412', done: "I've paid it", stamp: 'Paid', said: 'Dentist bill paid.' },
      daycare: { id: 'daycare', area: 'Household', kind: 'task', due: 2, title: 'Sign the daycare renewal', why: 'Due Friday. Sign it in the parent portal.', detail: 'How to sign', sender: 'De Kleine Beer',
        steps: [{ t: 'Open the parent portal. The link is in their mail of 2 December.', site: 'portal.dekleinebeer.example' }, 'Go to Contracts, then Renewal 2027.', 'Sign with the code they text to your phone.'], go: '', sources: [],
        mail: { from: 'De Kleine Beer', date: '2 Dec', subject: 'Renewal 2027', short: 'The daycare contract for 2027 is ready to sign. Same days and hours, only the dates changed.', attach: ['Renewal-2027.pdf, in Papers'], body: ['Dear parents,', 'The contract for 2027 is ready in the parent portal. Nothing changes in your days or hours. Please sign it before 11 December, so we can confirm the place.', [{ t: 'Sign in at ' }, { a: 'the parent portal', host: 'portal.dekleinebeer.example' }, { t: ' and go to Contracts.' }], { kv: ['From', '1 January 2027'] }, { kv: ['Days', 'Monday and Thursday'] }, 'Kind regards, Team De Kleine Beer'] }, copy: [],
        meta: 'Contract · Household', body: 'De Kleine Beer renews for 2027. Two days a week, same hours. I compared it with last year: only the dates changed.', facts: 'From     1 Jan 2027\nPrice    € 9,12 per hour\nNotice   1 month', done: "I've signed it", stamp: 'Done', said: 'Daycare renewal signed.' },
      followup: { id: 'followup', area: 'Household', kind: 'task', due: 0, title: 'Follow up: Claim for the broken window', why: 'You asked Example Insurance on 10 Dec. No answer in 5 days.', detail: 'What you asked', sender: 'You',
        steps: ['Read what you asked in your mail below.', 'Ask again: reply to it in your mail app, or call them.', "Your new mail starts a new wait. If they stay quiet, I'll remind you again."], go: '', sources: ['Your mail to Example Insurance, 10 Dec'],
        mail: { from: 'You, to Example Insurance', date: '10 Dec', subject: 'Claim for the broken window', short: 'You asked whether they need a quote from the glazier before they pay the claim.', attach: ['Quote-glazier.pdf, in Papers'], body: ['Dear claims team,', 'Last week a storm broke our living room window. I attached the quote from the glazier. Do you need anything else before you can pay the claim?', { kv: ['Policy', 'HV-55120'] }, 'Kind regards, Alex'] }, copy: [],
        meta: 'Mail you sent · Household', body: 'You asked them something and no answer came. When their answer arrives, I close this todo myself.', facts: 'Sent     10 Dec\nTo       Example Insurance\nWaiting  5 days', done: "I've followed up", stamp: 'Done', said: 'Followed up on the window claim.' },
      bank: { id: 'bank', area: null, kind: 'task', due: 11, title: 'Renew your bank connection: Fakebank', why: 'You allowed me to look until 20 December. Your bank asks again every 180 days.', detail: 'How to renew it',
        steps: ['Open Connections in the Back office and press Renew.', 'Sign in at Fakebank as you do in your bank app, and allow autodo again.', "You come back by yourself. I go on fetching every night."], go: 'Open Connections', sources: ['Fakebank, through Enable Banking, connected 28 June'], copy: [],
        meta: 'Bank', body: 'Banks let an app look for 180 days at a time. Renew before 20 December, or I stop fetching your payments until you do. I can only look; renewing changes nothing else.', facts: 'Ends      20 Dec 2026\nAccounts  current account, savings', done: "I've renewed it", stamp: 'Renewed', said: 'Bank connection renewed until June.' },
      vote: { id: 'vote', area: 'Household', kind: 'task', due: 4, title: "Vote on the members' meeting decisions", why: 'You can vote online until 8 January.', detail: 'How to vote', sender: 'Woonvereniging De Linde',
        steps: [{ t: 'Open the online vote with the button in their mail.', site: 'stem.example', other: 'delinde.example' }, { t: 'Fill in your voting code.', copy: '48-2210' }, 'Choose for each decision and confirm.', { t: "Can't get in? Call the office before 17:00.", call: '020 555 0123' }], go: '', sources: [],
        mail: { from: 'Woonvereniging De Linde', date: '20 Dec', subject: "Vote online: members' meeting", short: 'The members decide online about the budget, the fee and the new roof. Voting closes on 8 January.', attach: ['Budget-2027.pdf, in Papers'], body: ['Dear member,', [{ t: 'You can now ' }, { a: 'cast your vote', host: 'stem.example' }, { t: ' on the decisions of the meeting.' }], { kv: ['Voting code', '48-2210'] }, { kv: ['Closes', '8 January 2027'] }, 'Questions? Call 020 555 0123.'] }, copy: [],
        meta: 'Vote · Household', body: 'Three decisions: the budget for 2027, the fee and the new roof. Your vote counts only if you confirm it.', facts: 'Closes  8 Jan 2027', done: "I've voted", stamp: 'Done', said: 'Voted on the members\' decisions.' },
      werf: { id: 'werf', area: 'Household', kind: 'question', due: 4, title: 'Which area is the mail from Coworking De Werf for?', why: 'A bill of € 145,00 for a desk. I put it in Household for now.',
        areaQ: true, answers: ['Business', 'Household'], said: { Business: 'Moved to Business, with its paper and its todo.', Household: 'Kept in Household. Mail like it stays there next time.' } },
      interest: { id: 'interest', area: 'Household', kind: 'question', due: 3, title: 'Is this interest on your Wise account?', why: '€ 0,35 came in on Euro balance without a payment, and that fits what interest would bring. If you say yes, I count it as income from now on and don’t ask again.', answers: ['Yes, it’s interest', 'No'],
        said: { 'Yes, it’s interest': 'I count the interest on Euro balance as income from now on, one line a month in Money.', No: 'Not interest. I won’t ask that again for Euro balance.' } },
      bakker: { id: 'bakker', area: 'Business', kind: 'question', due: 9, title: '€240 to Bakker Dakwerken. Home or business?', why: '', answers: ['Home', 'Business'] },
      vos: { id: 'vos', area: 'Business', kind: 'task', due: 5, title: 'Studio Vos has not paid invoice 2026-031', why: '€1.815,00, nine days late. A reminder is drafted for you to send.', detail: 'Read the draft',
        steps: ['Read the draft below and change what you like.', 'Paste it into a reply to Studio Vos in your mail app.', 'Send it yourself. I never send mail.'], go: '', sources: ['Invoice 2026-031, sent 16 Nov, in Papers', 'No payment from Studio Vos on the business account'], copy: [['Draft', 'Hi Sanne, a small nudge about invoice 2026-031 (€ 1.815,00), which was due on 30 November. Could you have a look? Thanks, Alex']],
        meta: 'Invoice · Business', body: 'I wrote a short, friendly reminder in your tone. I never send mail. Copy it into your mail app if you like it.', facts: 'Invoice  2026-031\nAmount   € 1.815,00\nDue      30 Nov', done: "I've sent it", stamp: 'Done', said: 'Reminder to Studio Vos sent.' },
      school: { id: 'school', area: 'Household', kind: 'task', due: 6, title: 'The school wants the trip form back', why: "By Tuesday. It's the paper form in Noor's bag.", sender: 'De Regenboog',
        steps: ["The paper form came home in Noor's bag on Monday.", { t: "Lost it? Print the PDF from the school's mail.", paper: 'Trip-form.pdf' }, 'Sign it, add an emergency number and hand it in.'], go: '', sources: [],
        mail: { from: 'De Regenboog', date: '7 Dec', subject: 'Museum trip', short: 'Group 5 goes to the museum on 17 December. The permission form must be back by Tuesday.', attach: ['Trip-form.pdf, in Papers'], body: ['Dear parents,', 'On 17 December group 5 visits the museum. Your child brought a permission form home on Monday. Please sign it, add an emergency number and hand it in by Tuesday 15 December.', 'Lost it? The form is attached to this mail.', 'Team group 5'] }, copy: [],
        meta: 'Form · Household', body: 'A permission form for the museum trip on 17 December. It needs a signature and an emergency number.', facts: 'Trip    17 Dec\nReturn  by Tue 15 Dec', done: "I've returned it", stamp: 'Done', said: 'Trip form returned.' },
      netflix: { id: 'netflix', area: 'Household', kind: 'question', due: 3, title: 'Netflix went up from € 11,99 to € 13,99 a month. Keep it?', why: '', answers: ['Keep it', "I'll cancel it"] },
      spotify: { id: 'spotify', area: 'Household', kind: 'question', due: 4, title: 'New subscription: Spotify. Keep it?', why: '€ 17,99 every month since October. I saw it for the first time.', answers: ['Keep it', "I'll cancel it"], look: 'Look at the payments',
        said: { 'Keep it': 'Spotify stays in Comes back.', "I'll cancel it": 'Cancel Spotify is a todo now.' },
        turn: { on: "I'll cancel it", kind: 'task', title: 'Cancel Spotify', why: '€ 17,99 every month since October.', detail: 'How to cancel', answers: [], look: '',
          steps: ['Open your account on the Spotify site, under Manage your plan.', 'Cancel it there. I can only look; I never cancel anything.', "I'll see when the payments stop."], go: '', sources: ['3 payments to Spotify on the current account, since 3 Oct'], copy: [],
          meta: 'Subscription · Household', body: 'I saw this one for the first time: three payments of € 17,99, a month apart.', facts: 'Amount   € 17,99 a month\nSince    3 Oct 2026\nNext     3 Jan', done: "I've cancelled it", stamp: 'Done', said: 'Spotify cancelled.' } },
      eneco: { id: 'eneco', area: 'Household', kind: 'task', due: 48, title: 'Compare offers: Eneco, energy', why: 'Your fixed price ends on 1 February. After that it runs on monthly at their variable price.',
        steps: ['Compare offers on a comparison site you trust. You pay € 142,10 a month; your yearly statement from Eneco says how much you use.', 'Switching? The new supplier cancels Eneco for you. The notice is 30 days.', "Press I've compared them when you have decided."], go: '', sources: ['Eneco, energy contract 2025, in Papers', 'Eneco in Comes back, € 142,10 every month'], copy: [],
        meta: 'Energy contract · Household', body: 'I can only look: I never compare prices online or switch anything for you.', facts: 'Fixed until  1 Feb 2027\nNotice       30 days\nFor          Home', detail: 'How to compare', done: "I've compared them", stamp: 'Done', said: 'Compared the Eneco offers.' },
      passport: { id: 'passport', area: 'Household', kind: 'task', due: 108, title: 'Renew passport: Noor', why: "It runs out on 2 April 2027. Renewing takes a few weeks.", detail: 'How to renew it',
        steps: ['Make an appointment with your municipality.', 'Take a recent passport photo and the old passport along.', "Add a scan of the new one to Papers, or tell me its date. I'll close this todo."], go: '', sources: ['Passport Noor, scan of 11 Dec, in Papers'], copy: [],
        meta: 'Passport · Household', body: "Many countries want a passport that is valid for 3 to 6 months after you travel, so I put this todo here 4 months ahead.", facts: 'Runs out  2 Apr 2027\nFor       Noor', done: "I've renewed it", stamp: 'Done', said: 'Passport renewal noted.' },
      car: { id: 'car', area: 'Household', kind: 'task', due: 30, title: 'Book the car inspection', why: 'It runs out on 14 February. Garage Smit has slots in January.',
        steps: ['Pick a day in the last week of January.', { t: 'Book on garagesmit.example or call 010 555 01 42.', site: 'garagesmit.example', call: '010 555 01 42' }, "Tell me the date and I'll put it in the outlook."], go: '', sources: ['Inspection report 2026, in Papers', 'Reminder letter from RDW, 1 Dec, in Papers'], copy: [],
        meta: 'Car · Household', body: 'Last year you went to Garage Smit. They have slots in the last week of January.', facts: 'Expires  14 Feb 2027\nLast     Garage Smit, € 59', done: "I've booked it", stamp: 'Done', said: 'Car inspection booked.' }
    };
  }
  // A new version of autodo (#540): last on Today, and it never counts for the weather. `news` says how this page can
  // update: 'launcher' (opened on the computer autodo runs on), 'nas' (the nightly task) or 'steps' (anywhere else).
  update(s) {
    const c = { id: 'update', area: null, kind: 'question', due: 99, title: 'Version 0.9.3 is out', stamps: { 'Not now': 'Put away' },
      said: { 'Not now': "I'll tell you about the next version.", 'Update tonight': "I'll update tonight. Log in again tomorrow.", 'Update': 'autodo is now version 0.9.3.' } };
    if (s.news === 'nas') return { ...c, why: 'I can update tonight. Tomorrow you log in again, and everything is where you left it.', answers: ['Update tonight', 'Not now'] };
    if (s.news === 'steps') return { ...c, why: 'You update me on the computer I run on.', answers: ['Show me how', 'Not now'], go: 'Show me how' };
    if (s.upd) return { ...c, title: 'Updating to version 0.9.3', why: 'Your browser asks to open autodo. Allow it, and answer y in the window that opens. This page comes back by itself.', answers: ['Try again', 'Stop waiting'] };
    return { ...c, why: 'I can update now. After that you log in again, and everything is where you left it.', answers: ['Update', 'Not now'] };
  }
  // What happened to a todo (#450): what autodo made it from and why, and what you did since.
  history(t, s) {
    const src = t.mail ? 'the mail "' + t.mail.subject + '" from ' + t.mail.from : t.sources && t.sources[0] ? t.sources[0].replace(/, in (Papers|Money)$/, '') : '';
    const when = t.mail ? t.mail.date : '9 Dec';
    if (t.kind === 'question') return [{ when: when + ', 08:15', who: 'autodo', what: 'asked you this.', why: t.why }];
    const lines = [{ when: when + ', 08:15', who: 'autodo', what: 'made this todo' + (src ? ' from ' + src : '') + '.', why: t.why }];
    const learn = { eneco: 'Last year you compared offers 7 weeks before the end, so I put it here that early.', car: 'You put this off twice last year, so I start it a month ahead now.' };
    if (learn[t.id]) lines.push({ when: when + ', 08:15', who: 'autodo', what: 'put it on Today ' + t.due + ' days ahead.', why: learn[t.id], learned: true });
    if (t.id === 'daycare') lines.push({ when: '5 Dec, 19:40', who: 'You', what: 'put it off until Wednesday.' }, { when: '9 Dec, 07:00', who: 'autodo', what: 'put it back on Today: it is due Friday.' });
    const d = (s.done || {})[t.id];
    if (d) lines.push({ when: 'Just now', who: 'You', what: 'marked it done.' });
    return lines;
  }
  initial(sit) {
    return ({ 'All clear': [], 'Mostly clear': ['daycare', 'werf', 'bakker'], 'Clouding over': ['daycare', 'werf', 'bakker', 'bank', 'netflix', 'spotify', 'vos', 'school', 'car', 'eneco', 'passport'], 'Rain today': ['dentist', 'followup', 'daycare', 'vote', 'bakker'], 'Foggy': ['fog', 'daycare', 'bakker'] })[sit] || [];
  }
  cur() {
    const sit = this.props.situation ?? 'Mostly clear';
    return (this.state && this.state.sit === sit && this.state._view === this.props.view) ? this.state : { sit, gone: {}, ev: {}, notes: [], area: 'Everything', more: false, menu: false, open: null, copied: null, leaving: null, noteLeaving: null, fresh: {}, closing: false, opening: false, flash: false, change: false, mode: 'Only clear requests', rule: '', lines: [], ...__STATE__, _view: this.props.view };
  }
  pickUpdate(c, label) {
    if (label === 'Update') this.put({ upd: true });
    else if (label === 'Stop waiting') this.put({ upd: false });
    else if (label === 'Show me how') { try { location.href = '__COMP__'; } catch (e) {} }
    else if (label !== 'Try again') this.remove(c.id, label === 'Not now' ? 'Put away' : 'Noted', c.said[label]);
  }
  put(patch) { this.setState({ ...this.cur(), ...patch }); }
  after(ms, fn) { setTimeout(fn, ms); }
  // A choice that leaves something to do turns its card into that todo.
  now(s) {
    const all = this.all();
    Object.keys(s.turned || {}).forEach((id) => { if (s.turned[id]) all[id] = { ...all[id], ...all[id].turn }; });
    return all;
  }
  answer(c, label) {
    const text = c.said ? c.said[label] : label + ". I'll remember that for Bakker Dakwerken.";
    this.remove(c.id, 'Noted', text, !!c.turn && c.turn.on === label);
  }
  live(s) {
    const all = this.now(s);
    const list = [...(s.asks || []), ...this.initial(s.sit)].filter((id) => !s.gone[id]).map((id) => all[id]).filter((c) => s.area === 'Everything' || !c.area || c.area === s.area);
    return s.news && !s.gone.update ? [...list, this.update(s)] : list;
  }
  word(every) { const list = every.filter((c) => c.id !== 'update'); return list.some((c) => c.due <= 0) ? 'Rain today.' : (list.length >= 3 || list.some((c) => c.due <= 1)) ? 'Clouding over.' : list.length ? 'Mostly clear.' : 'All clear.'; }
  head(s) { const l = this.live(s); return l.some((c) => c.id === 'fog') ? 'Foggy.' : this.word(l); }
  change(patch) {
    const s = this.cur();
    const flash = this.head({ ...s, ...patch }) !== this.head(s);
    this.put({ ...patch, flash });
    this.after(800, () => this.put({ fresh: {}, flash: false }));
  }
  // The first three, and a new version always after them.
  shown(s) { const l = this.live(s); return s.more ? l : [...l.filter((c) => c.id !== 'update').slice(0, 3), ...l.filter((c) => c.id === 'update')]; }
  remove(id, stamp, text, turn) {
    const s = this.cur();
    if (s.leaving) return;
    const start = () => {
      const c = this.cur();
      this.put({ leaving: { id, stamp }, notes: [{ id, stamp, text }, ...c.notes.filter((x) => x.id !== id)], fresh: { ['note:' + id]: true } });
      this.after(1000, () => {
        const d = this.cur();
        const before = this.shown(d).map((x) => x.id);
        const next = turn ? { turned: { ...d.turned, [id]: true }, leaving: null } : { gone: { ...d.gone, [id]: true }, leaving: null };
        const fresh = turn ? { ['card:' + id]: true } : {};
        this.shown({ ...d, ...next }).forEach((x) => { if (!before.includes(x.id)) fresh['card:' + x.id] = true; });
        this.change({ ...next, fresh });
      });
    };
    if (s.open) { this.close(); this.after(280, start); } else start();
  }
  undo(id) {
    const s = this.cur();
    if (s.noteLeaving) return;
    const gone = { ...s.gone }; delete gone[id];
    this.change({ gone, turned: { ...s.turned, [id]: s.gone[id] ? (s.turned || {})[id] : false }, noteLeaving: id, fresh: { ['card:' + id]: true } });
    this.after(440, () => { const c = this.cur(); this.put({ notes: c.notes.filter((x) => x.id !== id), noteLeaving: null }); });
  }
  open(id) { this.put({ open: id, opening: true, whole: false, menu: false, copied: null, change: false, lines: [] }); this.after(400, () => this.put({ opening: false })); }
  note(key, text, patch, back) {
    const s = this.cur();
    this.put({ ...patch, lines: [...s.lines.filter((x) => x.key !== key), { key, text, back }] });
  }
  close() { this.put({ closing: true }); this.after(240, () => this.put({ open: null, closing: false })); }
  // What goes with a todo, one row each with its icon: papers, other sources, its mail in web mail, answering (#323).
  withRows(c) {
    const row = (label, kind, where, out) => ({ label, where, paper: kind === 'paper', mail: kind === 'mail', reply: kind === 'reply', plain: kind === 'plain', out: !!out, inside: !out });
    const paper = (l) => l.replace(/, in Papers$/, '');
    const rows = [...(c.mail ? c.mail.attach : []), ...c.sources].map((l) => (/in Papers$/.test(l) ? row(paper(l), 'paper', 'Papers') : row(l, 'plain', '')));
    if (c.mail) rows.push(row('Open in Proton Mail', 'mail', '', true), row('Answer in Proton Mail', 'reply', '', true));
    return rows;
  }
  block(b) {
    const seg = (x) => (x.a ? { isLink: true, isText: false, text: x.a, title: 'Opens ' + x.host } : { isLink: false, isText: true, text: x.t });
    const kind = typeof b === 'string' || Array.isArray(b) ? 'p' : b.h ? 'h' : b.li ? 'li' : 'kv';
    const segs = typeof b === 'string' ? [seg({ t: b })] : Array.isArray(b) ? b.map(seg) : b.li ? [seg({ t: b.li })] : [];
    return { isP: kind === 'p', isH: kind === 'h', isLi: kind === 'li', isKv: kind === 'kv', segs, head: b.h || '', key: b.kv ? b.kv[0] : '', value: b.kv ? b.kv[1] : '' };
  }
  renderVals() {
    const night = this.props.nightShift ?? false;
    const s = this.cur();
    const all = this.now(s);
    const stocks = { Everything: '#FFDDE4', Household: '#CFF3DD', Business: '#CFE6FF' };
    const sheets = { Everything: '#FFF6F7', Household: '#F3FCF6', Business: '#F3F9FF' };
    const strong = { Everything: '#FF6F91', Household: '#2FC27D', Business: '#4A9DFF' };
    const paper = night ? '#121750' : stocks[s.area];
    const sheet = night ? '#1C2370' : sheets[s.area];
    const ink = night ? '#FFDDE4' : '#1F2DBA';
    const stamp = night ? '#FF9A90' : '#C2271D';
    const inArea = this.live(s);
    const n = inArea.filter((c) => c.id !== 'update').length;
    const rest = inArea.filter((c) => c.id !== 'fog');
    const names = ['No', 'One', 'Two', 'Three', 'Four', 'Five', 'Six', 'Seven', 'Eight', 'Nine', 'Ten', 'Eleven', 'Twelve'];
    const headline = this.head(s);
    const subs = {
      'All clear.': 'Nothing is waiting, and nothing is due this week.',
      'Mostly clear.': names[n] + (n === 1 ? ' small thing' : ' small things') + " today, then you're free.",
      'Clouding over.': names[n] + ' things need you. Start with the top one.',
      'Rain today.': 'One thing is due today. The rest can wait.',
      'Foggy.': "I can't see your mail right now. Otherwise: " + this.word(rest).toLowerCase()
    };
    const lower = (t) => t.charAt(0).toLowerCase() + t.slice(1);
    const shown = this.shown(s);
    const cards = shown.map((c, i) => {
      const leaving = !!s.leaving && s.leaving.id === c.id;
      const task = c.kind === 'task';
    return {
        title: c.title, why: c.why, strip: s.area === 'Everything' && c.area ? strong[c.area] : 'transparent', whyColor: c.due <= 0 && c.id !== 'fog' ? stamp : ink,
        cls: leaving ? 'a-fold' : (s.fresh['card:' + c.id] || (s.fresh.more && i >= 3)) ? 'a-unfold' : '',
        leaving, stampWord: leaving ? s.leaving.stamp : '', ring: s.open === c.id && !s.closing ? ink : 'transparent',
        isTask: task, padRight: task ? '44px' : '14px', doneLabel: c.done, look: c.look || '', go: () => { try { location.href = '__MONEY__'; } catch (e) {} },
        finish: () => this.remove(c.id, c.stamp, c.said), open: () => this.open(c.id),
        canLater: task && !c.noLater,
        tomorrow: () => this.remove(c.id, 'Later', 'Back tomorrow: ' + lower(c.title) + '.'),
        threeDays: () => this.remove(c.id, 'Later', 'Back in three days: ' + lower(c.title) + '.'),
        nextWeek: () => this.remove(c.id, 'Later', 'Back next week: ' + lower(c.title) + '.'),
        answers: (c.answers || []).map((label, i) => ({ label, main: c.id !== 'update' || i === 0, quiet: c.id === 'update' && i > 0, isArea: !!c.areaQ, strong: strong[label] || 'transparent', pick: () => c.id === 'update' ? this.pickUpdate(c, label) : this.answer(c, label) }))
      };
    });
    // Today's events (EVT): in time order, a Maybe with Keep and Not right (#356).
    const ev = s.ev || {};
    const todayEvents = [
      { id: 'fair', area: 'Business', when: 'Day 2 of 3', title: 'Hotel De Zwaan', where: 'Utrecht' },
      { id: 'delivery', area: 'Household', when: '13:00–17:00', title: 'Washing machine delivery', where: 'home', maybe: true },
      { id: 'evening', area: 'Household', when: '16:00', title: "Parents' evening", where: 'De Regenboog' }
    ].filter((e) => ev[e.id] !== 'gone' && (s.area === 'Everything' || e.area === s.area));
    const open = s.open ? all[s.open] : null;
    const inOut = (a, b) => s.closing ? b : s.opening ? a : '';
    return {
      hasTodayEvents: todayEvents.length > 0,
      todayEvents: todayEvents.map((e) => ({ ...e, maybe: e.maybe && ev[e.id] !== 'kept', edge: e.maybe && ev[e.id] !== 'kept' ? 'dashed' : 'solid', strip: s.area === 'Everything' ? strong[e.area] : ink,
        keep: () => this.put({ ev: { ...ev, [e.id]: 'kept' } }), wrong: () => this.put({ ev: { ...ev, [e.id]: 'gone' } }) })),
      paper, sheet, ink, stamp, hlText: night ? '#FFF04D' : '#1F2DBA', hl: night ? '#3B45C4' : '#FFF04D', act: night ? '#FFDDE4' : '#1F2DBA', actText: night ? '#1C2370' : '#FFF6F7', iconLine: night ? '#FFF04D' : 'currentColor', iconOp: night ? '0' : '1', solidLine: night ? 'currentColor' : '#FFF04D', solidOp: night ? '1' : '0', bar: night ? '#FFDDE4' : '#1F2DBA', barText: night ? '#121750' : stocks[s.area],
      headline, sub: subs[headline], headCls: s.flash ? 'a-sweep' : '', subCls: s.flash ? 'a-in' : '', cards,
      hasMore: !s.more && n > 3, moreLabel: 'and ' + (n - 3) + ' more', showMore: () => { this.put({ more: true, fresh: { more: true } }); this.after(800, () => this.put({ fresh: {} })); },
      isEmpty: inArea.length === 0,
      notes: s.notes.map((note) => ({ ...note, cls: s.noteLeaving === note.id ? 'a-fold-now' : s.fresh['note:' + note.id] ? 'a-unfold-late' : '', stampCls: s.fresh['note:' + note.id] ? 'a-thump-late' : '', undo: () => this.undo(note.id) })),
      topScroll: (e) => this.topScroll(e), shutMenu: (e) => { e.currentTarget.closest('details').open = false; },
      areas: ['Everything', 'Household', 'Business'].map((label) => ({ label: label === 'Everything' ? 'All' : label, longLabel: label === 'Everything' ? 'All areas' : label, find: label === 'Everything' ? 'Find or ask' : 'Find in ' + label + ', or ask', dot: stocks[label], strong: strong[label], ring: s.area === label ? '#FFF04D' : 'transparent', weight: s.area === label ? 600 : 400, on: s.area === label, bg: s.area === label ? ink : 'transparent', fg: s.area === label ? paper : ink, pick: () => this.change({ area: label, more: false, amenu: false }) })),
      areaOpen: !!s.amenu, toggleAreas: () => this.put({ amenu: !s.amenu, menu: false }), areaLabel: s.area === 'Everything' ? 'All areas' : s.area, areaDot: strong[s.area],
      menuOpen: s.menu, toggleMenu: () => this.put({ menu: !s.menu }),
      ...this.histVals(open ? 'todo:' + open.id : 'none', open ? this.history(open, s) : []),
      sheetOpen: !!open, sideOpen: !!open,
      fullCls: inOut('a-slidein', 'a-slideout'),
      openTitle: open ? open.title : '', openMeta: open ? open.meta : '', openWhy: open ? open.body : '', openFacts: open ? open.facts : '', openDone: open ? open.done : '',
      openSteps: open ? open.steps.map((x, i) => this.step(x, i, s)) : [],
      openCopy: open ? open.copy.map(([k, v]) => ({ k, v, label: s.copied === k ? 'Copied' : 'Copy', cls: s.copied === k ? 'a-pop' : '', copy: () => { try { navigator.clipboard.writeText(v).catch(() => {}); } catch (e) {} this.put({ copied: k }); } })) : [],
      openGo: open ? open.go : '', openSources: open ? open.sources.map((label) => ({ label })) : [], openCanLater: open ? !open.noLater : false,
      openCanSkip: open ? !open.noLater : false, skipOpen: () => open && this.remove(open.id, 'Removed', 'Not needed: ' + open.title + '.'),
      finishOpen: () => open && this.remove(open.id, open.stamp, open.said), closeSheet: () => this.close(),
      openTomorrow: () => open && this.remove(open.id, 'Later', 'Back tomorrow: ' + lower(open.title) + '.'),
      openThreeDays: () => open && this.remove(open.id, 'Later', 'Back in three days: ' + lower(open.title) + '.'),
      openNextWeek: () => open && this.remove(open.id, 'Later', 'Back next week: ' + lower(open.title) + '.'),
      changeOpen: !!s.change, changeOpenNot: !s.change, changePad: s.change ? '14px' : '0', toggleChange: () => this.put({ change: !s.change }),
      line: night ? 'rgba(255, 221, 228, .22)' : 'rgba(31, 45, 186, .18)',
      withRows: open ? this.withRows(open) : [], hasWith: !!open && this.withRows(open).length > 0,
      openHasMail: !!(open && open.mail), mailFrom: open && open.mail ? open.mail.from : '', mailDate: open && open.mail ? open.mail.date : '', mailSubject: open && open.mail ? open.mail.subject : '',
      mailHasShort: !!(open && open.mail && open.mail.short), mailShort: open && open.mail ? open.mail.short : '',
      mailBody: open && open.mail ? (s.whole ? open.mail.body : open.mail.body.slice(0, 2)).map((b) => this.block(b)) : [],
      mailCls: s.whole ? 'a-in' : '', mailWhole: !!s.whole, mailToggle: s.whole ? 'Show less' : 'Show the whole mail', toggleMail: () => this.put({ whole: !s.whole }),
      mailAttach: open && open.mail ? open.mail.attach.map((label) => ({ label })) : [],
      openHasSources: !!(open && open.sources.length), sourcesHead: open && open.mail ? 'Also with it' : 'Where this came from',
      canMute: open ? !!open.sender && !s.lines.some((l) => l.key === 'mute') : false, openSender: open ? (open.sender || '') : '', openArea: open ? (open.area || '') : '',
      muteSender: () => open && this.note('mute', 'No more todos from ' + open.sender + '.', {}, {}),
      changeLines: s.lines.map((l) => ({ text: l.text, undo: () => { const c = this.cur(); this.put({ ...l.back, lines: c.lines.filter((x) => x.key !== l.key) }); } })),
      changeMore: open ? !!open.sender : false, dropIn: open ? !!open.sender : false,
      dropOpen: () => open && this.remove(open.id, 'Removed', 'Removed. Mail like this gets no todo next time.')
    };
  }
}
