class Component extends DCLogic {
  kinds() {
    // sure: false = a kind where autodo is more often unsure, so "Mostly" still asks
    return [
      { g: 'Mail', id: 'mail.file', name: 'Put a mail away in a folder', help: 'Moves it out of your inbox. Put it back from Put away.' },
      { g: 'Mail', id: 'mail.read', name: 'Mark a mail as read', help: 'Only for mail that is put away.' },
      { g: 'Mail', id: 'mail.card', name: 'Make a todo on Today from a mail', help: 'When a mail asks something of you.', sure: false },
      { g: 'Mail', id: 'mail.unsub', name: 'Unsubscribe from a newsletter', lock: 'I always ask', why: 'It tells the sender something, and that cannot be taken back.' },
      { g: 'Mail', id: 'mail.send', name: 'Send a reply', lock: 'I always ask', why: 'I write the draft. You send it.' },
      { g: 'Papers', id: 'paper.file', name: 'Put a paper away in a folder', help: 'Put it back from Put away.' },
      { g: 'Papers', id: 'paper.read', name: 'Read the facts from a paper', help: 'Amount, date, who. You can fix what I read.' },
      { g: 'Papers', id: 'paper.name', name: 'Give a paper a clear name', help: 'The original name is kept.', sure: false },
      { g: 'Papers', id: 'paper.dup', name: 'Throw away a double', lock: 'I always ask', why: 'A paper that is gone is gone.' },
      { g: 'Money', id: 'money.match', name: 'Match a payment to a paper', help: 'Same amount and date, or a reference that fits.' },
      { g: 'Money', id: 'money.cat', name: 'Put a payment in a category', help: 'Groceries, energy, costs and so on.' },
      { g: 'Money', id: 'money.area', name: 'Decide if a payment is home or business', help: 'It changes your VAT, so I am careful.', sure: false },
      { g: 'Money', id: 'money.pay', name: 'Pay a bill or move money', lock: 'I never do this', why: 'I can only look at your accounts. That is built in and cannot be changed.' }
    ];
  }
  sections() {
    return [
      { id: 'may', name: 'What I may do', state: '' },
      { id: 'know', name: 'What I know', state: '212 facts and 18 rules. 2 learned this week.' },
      { id: 'conn', name: 'Connections', state: '3 mailboxes, 2 AI services, backup made at 03:00. Two mailboxes need you.' },
      { id: 'areas', name: 'Areas', state: 'Household and Business. Household is the default.' },
      { id: 'reg', name: 'Regional settings', state: 'English, 24-hour time. For everyone on this computer.' },
      { id: 'priv', name: 'Privacy', state: '€ 3,12 spent on AI this month. Names and numbers are hidden first.' },
      { id: 'comp', name: 'This installation', state: 'autodo-home, version 0.9.2. ' + (this.cur().up ? 'Version 0.9.3 is out.' : 'Up to date.') + ' 2 people can log in.' },
      { id: 'log', name: 'Logbook', state: '11 lines since yesterday. The last one was today at 11:36.' },
      { id: 'set', name: 'Settings', state: '3 settings differ from how they came.' }
    ];
  }
  // ---- the sections that are lists of rows: Logbook, What I know, Connections, Privacy, This installation; and Your profile
  rowsFor(s, ink, stamp, bg) {
    const F = (k) => s.f[k], setF = (k, v) => this.put({ f: { ...this.cur().f, [k]: v } });
    const work = (k, ms) => () => { setF(k, 'busy'); setTimeout(() => setF(k, 'done'), ms || 1400); };
    const acting = (k, label, done) => (F(k) === 'busy' ? { status: 'Working…', busy: true } : F(k) === 'done' ? { stampText: done } : { actLabel: label, act: work(k) });
    const B = (label, go) => ({ label, go, isBtn: true, isA: false, href: '' }), A = (label, href) => ({ label, href, isA: true, isBtn: false });
    const more = (id, label) => B(F('o:' + id) ? 'Close' : label, () => setF('o:' + id, !F('o:' + id)));
    const R = (o) => {
      const open = !!F('o:' + o.id);
      return { title: '', line: '', meta: '', status: '', stampText: '', actLabel: '', act: null, links: [], strike: 'none', op: 1, ...o,
        hasSwatch: !!o.swatch, swatch: o.swatch || '', hasFace: !!o.face || !!o.photo, face: o.face || '', photo: !!o.photo, noPhoto: !o.photo, faceBg: ink, faceSize: (o.big ? 72 : 44) + 'px', faceFont: (o.big ? 30 : 19) + 'px', hasTitle: !!o.title, hasLine: !!o.line, hasMeta: !!o.meta, hasStatus: !!o.status, statusColor: o.warn ? stamp : ink, blink: o.busy ? 'a-blink' : '', hasStamp: !!o.stampText, hasAct: !!o.actLabel, opens: /^(Add |Connect a |Choose (a|where)|Record )/.test(o.actLabel || ''), actsNow: !/^(Add |Connect a |Choose (a|where)|Record )/.test(o.actLabel || ''),
        isOpen: (open || !!o.shown) && !!(o.detail || o.mono), detail: (o.detail || []).map((text) => ({ text })), hasMono: !!o.mono, mono: o.mono || '', hasSegs: !!o.segs, segs: o.segs || [], hasLinks: (o.links || []).length > 0, hasPills: (o.pills || []).length > 0, pills: o.pills || [] };
    };
    const P = (label, on, pick) => ({ label, on, bg: on ? ink : 'transparent', fg: on ? bg : ink, pick });
    const gone = (id, doLabel, stampText) => (F('x:' + id) ? { strike: 'line-through', op: 0.6, stampText, links: [B('Undo', () => setF('x:' + id, false))] } : { links: [B(doLabel, () => setF('x:' + id, true))] });
    const sec = s.sec;
    if (sec === 'log') {
      // The logbook: what changed in autodo itself, and by whom. autodo's own work is in Put away, never here.
      // Backups and calendar fetches of one day are one line. All is every kind.
      const kinds = ['All', 'Settings', 'Connections', 'Logins', 'Backups', 'Mail, papers, todos'];
      const all = [
        { id: 'l1', day: 'Today', t: '11:36', kind: 'Mail, papers, todos', text: 'Alex marked the todo "Sign the museum trip form" done.' },
        { id: 'l2', day: 'Today', t: '11:00', kind: 'Backups', text: 'I made 4 backups. The last one was at 11:00.' },
        { id: 'l3', day: 'Today', t: '10:42', kind: 'Connections', text: 'The calendar of Alex was fetched 11 times by Google Calendar.' },
        { id: 'l4', day: 'Today', t: '10:20', kind: 'Settings', text: 'Alex changed how much I do on my own from "I always ask first" to "I act when I am sure".' },
        { id: 'l5', day: 'Today', t: '08:01', kind: 'Logins', text: 'Alex logged in with the passkey "Phone".' },
        { id: 'l6', day: 'Yesterday', t: '21:00', kind: 'Backups', text: 'I made 9 backups. The last one was at 21:00.' },
        { id: 'l7', day: 'Yesterday', t: '20:14', kind: 'Connections', text: 'Sam connected Fakebank.' },
        { id: 'l8', day: 'Yesterday', t: '20:02', kind: 'Logins', text: 'Sam logged in.' },
        { id: 'l9', day: 'Yesterday', t: '14:00', kind: 'Backups', warn: true, text: 'A backup did not work.' },
        { id: 'l10', day: 'Yesterday', t: '09:31', kind: 'Mail, papers, todos', text: 'Alex moved the paper "Parking permit" to Car.' },
        { id: 'l11', day: 'Yesterday', t: '09:12', kind: 'Settings', text: 'I ask first for matching payments in Business after 3 put backs.' }
      ];
      const older = [
        { id: 'l12', day: 'Mon 7 Dec', t: '19:40', kind: 'Logins', text: 'Alex added the login sam.' },
        { id: 'l13', day: 'Mon 7 Dec', t: '19:22', kind: 'Connections', text: 'Alex added the mailbox alex@example.com.' },
        { id: 'l14', day: 'Mon 7 Dec', t: '19:05', kind: 'Settings', text: 'Alex made the area Business.' }
      ];
      const kind = s.lk || 'All', seen = F('older') ? [...all, ...older] : all;
      const rows = seen.filter((d) => kind === 'All' || d.kind === kind);
      return {
        intro: 'What changed in autodo itself and who did it, newest first. What I did with your mail, papers and money is in Put away.',
        filters: [{ label: 'What', opts: kinds.map((l) => P(l, kind === l, () => this.put({ lk: l }))) }],
        groups: [...new Set(rows.map((d) => d.day))].map((day) => ({ name: day, rows: rows.filter((d) => d.day === day).map((d) => R({ id: d.id, title: d.text, meta: d.t + (kind === 'All' ? ' · ' + d.kind : '') })) }))
          .concat(F('older') ? [] : [{ name: '', rows: [R({ id: 'older', links: [B('Show older', () => setF('older', true))] })] }]),
        none: 'Nothing like that yet.', foot: [{ pre: 'Looking for what I did?', label: 'Open Put away', href: '__REC__' }]
      };
    }
    if (sec === 'know') {
      const tab = s.kt || 'People and things';
      const open = (sheet) => () => this.put({ sheet });
      const shut = () => this.put({ sheet: null });
      const AREAS = ['Household', 'Business'], SKIP = 'Leave out';
      // People and things (SBJ-006): "Same as…" puts two together, "Move to" changes the area; both undo here.
      const people0 = [
        { id: 'k1', title: 'Eneco', type: 'org', kind: 'Energy supplier', area: 'Household', meta: '3 papers · 12 mails · 12 payments', detail: ['Sends a bill around the 1st of each month. It is paid by direct debit around the 8th.', 'The contract runs until 31 December 2026.'] },
        { id: 'k2', title: 'Noor', type: 'person', kind: 'Your daughter', area: 'Household', meta: '3 papers · 9 mails', detail: ['Goes to De Regenboog, group 6. Mail from the school is about her.', 'Swimming lessons are on Wednesday.'] },
        { id: 'k2b', title: 'Noor', type: 'person', kind: 'Person', area: 'Household', meta: '1 mail', dup: 'k2', detail: ['Named in a mail from the swimming club.'] },
        { id: 'k3', title: 'Studio Vos', type: 'org', kind: 'Client', area: 'Business', meta: '4 invoices · 7 mails · 4 payments', detail: ['Pays invoices within about 20 days.', 'Invoices to them carry 21% VAT.'] },
        { id: 'k14', title: 'Bosch dishwasher', type: 'thing', kind: 'Appliance', area: 'Household', meta: '2 papers · 1 mail · 1 payment', detail: ['The manual is in Papers, with the receipt.'] },
        { id: 'k15', title: 'Lenovo laptop', type: 'thing', kind: 'Computer', area: 'Business', meta: '1 paper · 1 payment', detail: [] }
      ];
      const into = (p) => F('m:' + p.id), areaOf = (p) => F('a:' + p.id) || p.area;
      // ID papers on a person (#16): the date each runs out, and its number, hidden. A todo comes on Today 4 months ahead.
      const SAME = 'Two names for one person or thing? Put them together: everything I know about both stays, and both names keep working. You can undo it in the list.';
      const DOCS = [['passport', 'Passport'], ['id_card', 'ID card'], ['licence', 'Driving licence']];
      const ids0 = { k2: { passport: { date: '2027-04-02', end: '14' }, id_card: { date: '2031-06-09', end: '' } } };
      const MONTHS = ['January', 'February', 'March', 'April', 'May', 'June', 'July', 'August', 'September', 'October', 'November', 'December'];
      const longDate = (iso) => { const [y, m, d] = iso.split('-'); return +d + ' ' + MONTHS[+m - 1] + ' ' + y; };
      const idOf = (p, doc) => F('id:' + p.id + ':' + doc) || (ids0[p.id] || {})[doc] || null;
      // Warranties (#15): a receipt for something that lasts makes a thing, with the day it was bought and the day its
      // warranty ends; 2 years by law when the receipt names none. No todo on Today: it shows here and in Find.
      const TODAY = '2026-12-09';
      const war0 = { k14: { bought: '2026-11-02', until: '2028-11-02', law: true, from: 'Coolblue, € 649,00' }, k15: { bought: '2024-09-12', until: '2026-09-12', law: true, from: 'Laptopshop, € 1.149,00' } };
      const warOf = (p) => F('w:' + p.id) || war0[p.id] || null;
      const warLine = (w) => w.until < TODAY ? 'Warranty ended on ' + longDate(w.until) + '.' : 'Under warranty until ' + longDate(w.until) + (w.law ? ', 2 years by law.' : '.');
      const warLines = (p) => { const w = warOf(p); return w && w.until ? [warLine(w), ...(w.bought ? ['Bought on ' + longDate(w.bought) + (w.from ? ', ' + w.from : '') + '.'] : [])] : []; };
      const idLines = (p) => DOCS.map(([doc, name]) => { const d = idOf(p, doc); return d && d.date ? name + ' runs out on ' + longDate(d.date) + '.' : ''; }).filter(Boolean);
      const name = (id) => people0.find((p) => p.id === id).title;
      const merge = (p, t) => () => this.put({ sheet: null, f: { ...this.cur().f, ['m:' + p.id]: t } });
      const people = people0.map((p) => {
        const gone = into(p), also = people0.filter((q) => into(q) === p.id).map((q) => q.title);
        if (gone) return { id: p.id, title: p.title, line: 'Now one with ' + name(gone) + '. Everything I knew is there.', strike: 'line-through', op: 0.6, stampText: 'Put together', links: [B('Undo', () => setF('m:' + p.id, null))] };
        const dupOpen = p.dup && !into(people0.find((q) => q.id === p.dup)) && !F('nd:' + p.id);
        return { ...p, detail: [...idLines(p), ...warLines(p), ...(p.detail || [])], line: p.kind + ' · ' + areaOf(p) + (also.length ? ' · also called ' + also.join(', ') : ''),
          ...(F('a:' + p.id) ? { stampText: 'Moved' } : {}),
          ...(dupOpen ? { status: 'Maybe the same as ' + name(p.dup), actLabel: 'Same as ' + name(p.dup), act: merge(p, p.dup) } : {}),
          links: [more(p.id, 'What I know'), B('Change', open('p:' + p.id)), ...(dupOpen ? [B('Not the same', () => setF('nd:' + p.id, true))] : [])] };
      });
      // Rules: your own, learned ones, and the examples I learned from what you did (TUN-006, now listed here).
      const rules0 = [
        { id: 'k4', title: 'Mail from Eneco with a bill goes to Bills, Energy.', from: 'You confirmed this on 3 November' },
        { id: 'k5', title: 'Mail from the school gets a todo on Today when it asks for a reply.', from: 'I learned this after you did it 4 times' },
        { id: 'k6', title: 'Payments from Studio Vos are Business.', from: 'You told me on 12 October', area: 'Business' },
        { id: 'k7', title: 'Mail from news@shop.example needs no todo.', from: 'You said so on a todo on 5 December' },
        { id: 'k11', title: 'No todo for mail like “Sale ends tonight” from news@shop.example.', from: 'Learned when you said “This isn’t for me” on 3 December', example: true },
        { id: 'k12', title: 'No todo for mail like “Your parcel is on its way” from track@parcel.example.', from: 'Learned when you said “This isn’t for me” on 28 November', example: true }
      ];
      const told = (s.told || []).map((t, i) => ({ id: 't' + i, title: t, from: 'You told me just now', fresh: true }));
      const facts0 = [...told,
        { id: 'k8', title: 'The energy contract ends on 31 December 2026.', from: 'From the paper "Eneco, contract 2026"' },
        { id: 'k9', title: 'VAT is due at the end of January, April, July and October.', from: 'You told me on 12 October', area: 'Business' },
        { id: 'k10', title: 'The parking permit has to be renewed every December.', from: 'From the paper "Parking permit"' },
        { id: 'k13', title: 'The spare key is with the neighbours at number 12.', from: 'You told me on 2 November' }
      ];
      // A fact or rule as it is now: what was saved in the sheet wins over the sample.
      const now = (k) => ({ ...k, title: F('t:' + k.id) ?? k.title, area: F('a:' + k.id) || k.area || 'Household' });
      const known = (k0) => {
        const k = now(k0), g = gone(k.id, 'Forget this', 'Forgotten');
        const meta = k.from + ' · ' + k.area;
        return R({ id: k.id, title: k.title, meta, ...g, stampText: g.stampText || (F('saved:' + k.id) ? 'Changed' : k.fresh ? 'Remembered' : ''),
          links: [...(F('x:' + k.id) || k.example ? [] : [B('Change', open('k:' + k.id))]), ...g.links] });
      };
      const tabs = { 'People and things': people, Rules: rules0, Facts: facts0 };
      // The summary of an area's memory (MEM-015, CFG-044): only once its facts and rules no longer all fit what I may
      // send to the AI. Read-only: change the facts and rules, and I make it again overnight.
      const sums = [
        { id: 'sumH', area: 'Household', facts: 176, rules: 12, text: 'A family of four. Energy comes from Eneco until the end of 2026 and is paid by direct debit. Noor is in group 6 at De Regenboog and swims on Wednesdays. The parking permit is renewed every December, and the spare key is with the neighbours at number 12.' },
        { id: 'sumB', area: 'Business', facts: 31, rules: 5, text: 'A one-person BV with quarterly VAT, due at the end of January, April, July and October. Studio Vos is the main client and pays within about 20 days; its invoices carry 21% VAT.' }
      ];
      const sumRow = (m) => R({ id: m.id, title: m.text, meta: 'Made from ' + m.facts + ' facts and ' + m.rules + ' rules · ' + m.area, links: [B('What it’s made from', open('sum:' + m.id))] });
      const sheetFor = (key) => {
        if (key.startsWith('sum:')) {
          const m = sums.find((x) => 'sum:' + x.id === key), mine = (k) => (now(k).area || 'Household') === m.area;
          return { title: 'What the summary is made from',
            lines: ['When everything I know about ' + m.area + ' doesn’t fit what I may send to the AI, I send this summary instead of these ' + (m.facts + m.rules) + '. To change it, change them: I make it again overnight.'],
            groups: [
              { name: 'Facts (' + m.facts + ')', rows: facts0.filter((k) => !k.fresh && mine(k)).map((k) => R({ id: 's-' + k.id, title: now(k).title, meta: k.from })) },
              { name: 'Rules (' + m.rules + ')', rows: rules0.filter((k) => !k.example && mine(k)).map((k) => R({ id: 's-' + k.id, title: now(k).title, meta: k.from })) }
            ],
            buttons: [{ label: 'Close', go: shut }] };
        }
        if (key.startsWith('id:')) {
          const [, pid, doc] = key.split(':'), p = people0.find((x) => x.id === pid), name = DOCS.find((d) => d[0] === doc)[1];
          const was = idOf(p, doc) || { date: '', end: '' }, draft = (k) => F('d:' + k);
          const date = draft('iddate') ?? was.date, num = (draft('idnum') ?? '').replace(/[\s-]/g, '');
          const back = () => this.put({ sheet: 'p:' + pid, f: { ...this.cur().f, 'd:iddate': undefined, 'd:idnum': undefined } });
          const save = () => this.put({ sheet: 'p:' + pid, f: { ...this.cur().f, ['id:' + pid + ':' + doc]: { date, end: num ? num.slice(-2) : was.end }, ['idsaved:' + pid + ':' + doc]: true, 'd:iddate': undefined, 'd:idnum': undefined } });
          return { title: name + ' of ' + p.title,
            lines: ['I put a todo on Today 4 months before it runs out. Renewing can take weeks' + (doc === 'licence' ? '.' : ', and many countries want ID that is still valid for months after you travel.')],
            fields: [
              { label: 'Runs out on', hint: '', type: 'date', value: date, edit: (e) => setF('d:iddate', e.target.value) },
              { label: 'Number (you can leave this empty)', hint: was.end ? '•••••• ' + was.end : '', type: 'text', value: draft('idnum') ?? '', edit: (e) => setF('d:idnum', e.target.value) }
            ],
            foot: 'The number never goes to an AI. I use it to put a scan of this ' + name.toLowerCase() + ' with ' + p.title + ', and I hide it wherever it shows up in mail or papers I ask an AI about.',
            buttons: [{ label: 'Save', primary: true, go: save }, { label: 'Cancel', go: back }] };
        }
        if (key.startsWith('w:')) {
          const pid = key.slice(2), p = people0.find((x) => x.id === pid), was = warOf(p) || { bought: '', until: '' }, draft = (k) => F('d:' + k);
          const bought = draft('wbought') ?? was.bought, typed = draft('wuntil') ?? (was.law ? '' : was.until);
          const plus2 = (iso) => iso ? (+iso.slice(0, 4) + 2) + iso.slice(4) : '';
          const back = () => this.put({ sheet: 'p:' + pid, f: { ...this.cur().f, 'd:wbought': undefined, 'd:wuntil': undefined } });
          const save = () => this.put({ sheet: 'p:' + pid, f: { ...this.cur().f, ['w:' + pid]: { bought, until: typed || plus2(bought), law: !typed, from: was.from }, ['wsaved:' + pid]: true, 'd:wbought': undefined, 'd:wuntil': undefined } });
          return { title: 'Warranty of ' + p.title,
            lines: ['The receipt is your proof of purchase. I keep it with ' + p.title + ', so it is there when something breaks.'],
            fields: [
              { label: 'Bought on', hint: '', type: 'date', value: bought, edit: (e) => setF('d:wbought', e.target.value) },
              { label: 'Under warranty until (leave it empty for 2 years by law)', hint: '', type: 'date', value: typed, edit: (e) => setF('d:wuntil', e.target.value) }
            ],
            foot: 'A longer warranty from the shop or the maker? Put its end date here, it replaces the 2 years.',
            buttons: [{ label: 'Save', primary: true, go: save }, { label: 'Cancel', go: back }] };
        }
        if (key.startsWith('p:')) {
          const p = people0.find((x) => 'p:' + x.id === key), here = areaOf(p);
          const others = people0.filter((q) => q.id !== p.id && q.type === p.type && !into(q) && areaOf(q) === here);
          const hasIds = DOCS.some(([doc]) => idOf(p, doc)) || !!F('addid:' + p.id), w = warOf(p);
          return { title: 'Change ' + p.title,
            lines: [],
            groups: [
              // No behaviour hangs on a kind's name (P11): a subject with ID papers lists them; any other offers to add one.
              ...(!hasIds ? [] : [{ name: 'ID papers', rows: DOCS.map(([doc, name]) => { const d = idOf(p, doc), shown = F('show:' + p.id + ':' + doc);
                return R({ id: 'id-' + doc, title: name,
                  line: d && d.date ? 'Runs out on ' + longDate(d.date) + (d.end ? ' · number ' + (shown ? 'XN00000' + d.end.padStart(2, '0') : '•••••• ' + d.end) : '') : "I don't know this one yet",
                  ...(F('idsaved:' + p.id + ':' + doc) ? { stampText: 'Saved' } : {}),
                  links: [B(d ? 'Change' : 'Add', open('id:' + p.id + ':' + doc)), ...(d && d.end ? [B(shown ? 'Hide number' : 'Show number', () => setF('show:' + p.id + ':' + doc, !shown))] : [])] }); }) }]),
              ...(!w ? [] : [{ name: 'Warranty', rows: [
                R({ id: 'w-until', title: w.until < TODAY ? 'Warranty ended' : 'Under warranty', line: (w.until < TODAY ? 'On ' : 'Until ') + longDate(w.until) + (w.law ? ' · 2 years by law' : ''), ...(F('wsaved:' + p.id) ? { stampText: 'Saved' } : {}), links: [B('Change', open('w:' + p.id))] }),
                R({ id: 'w-bought', title: 'Bought', line: (w.bought ? longDate(w.bought) : 'Not known') + (w.from ? ' · ' + w.from : ''), links: [B('Open the receipt', () => {})] })] }]),
              { name: 'The same as', rows: [R({ id: 'same-line', line: SAME }), ...others.map((q) => R({ id: 'sa-' + q.id, title: q.title, line: q.kind, actLabel: 'Same as ' + q.title, act: merge(p, q.id) }))] },
              { name: 'Area', rows: AREAS.map((a) => R({ id: 'ar-' + a, title: a, ...(a === here ? { status: 'Here' } : { actLabel: 'Move here', act: () => this.put({ sheet: null, f: { ...this.cur().f, ['a:' + p.id]: a } }) }) })) },
              ...(w ? [] : [{ name: 'Warranty', rows: [R({ id: 'w-add', line: 'Bought it? Add the day you bought it and I keep the warranty with the receipt.', links: [B('Add one', open('w:' + p.id))] })] }]),
              ...(hasIds ? [] : [{ name: 'ID papers', rows: [R({ id: 'id-add', line: 'Passport, ID card or driving licence: I put a todo on Today before one runs out.', links: [B('Add one', () => setF('addid:' + p.id, true))] })] }])
            ],
            foot: 'Moving takes what I know about ' + p.title + ' along. Papers and mail about them stay where they are.', buttons: [] };
        }
        const k = now([...rules0, ...facts0].find((x) => 'k:' + x.id === key)), isFact = facts0.some((x) => x.id === k.id);
        const area = F('d:area') || k.area;
        const save = () => this.put({ sheet: null, f: { ...this.cur().f, ['t:' + k.id]: F('v:' + k.id) ?? k.title, ['a:' + k.id]: area, ['saved:' + k.id]: true, 'd:area': undefined } });
        return { title: isFact ? 'Change this fact' : 'Change this rule',
          fields: [{ label: isFact ? 'What I know' : 'The rule', long: true, hint: '', type: 'text', value: F('v:' + k.id) ?? k.title, edit: (e) => setF('v:' + k.id, e.target.value) }],
          groups: [
            { name: 'Area', rows: AREAS.map((a) => R({ id: 'ka-' + a, title: a, ...(a === area ? { status: 'Here' } : { actLabel: 'Move here', act: () => setF('d:area', a) }) })) }
          ],
          buttons: [{ label: 'Save', primary: true, go: save }, { label: 'Cancel', go: shut }] };
      };
      const tell = (s.tell || '').trim();
      const remember = () => { if (tell) this.put({ told: [tell, ...(s.told || [])], tell: '', kt: 'Facts' }); };
      return {
        intro: 'What I have learned about your household and your business. Everything here says where it comes from. You can change it, or make me forget it.',
        hasTell: true, tell: s.tell || '', typeTell: (e) => this.put({ tell: e.target.value }), tellKey: (e) => { if (e.key === 'Enter') remember(); }, remember, tellOp: tell ? 1 : 0.5,
        filters: [{ label: 'What', opts: Object.keys(tabs).map((l) => P(l + ' (' + tabs[l].length + ')', tab === l, () => this.put({ kt: l }))) }],
        sheet: s.sheet ? sheetFor(s.sheet) : null, closeSheet: shut,
        groups: tab === 'Facts' && s.ksum !== false
          ? [{ name: 'In short, when it doesn’t all fit', rows: sums.map(sumRow) }, { name: 'Facts', rows: facts0.map(known) }]
          : [{ name: '', rows: tab === 'People and things' ? people.map((p) => R(p)) : tabs[tab].map(known) }],
        none: '', foot: []
      };
    }
    if (sec === 'conn') {
      const fixed = F('signin') === 'done';
      const mode = this.props.connections ?? 'Set up', fresh = mode === 'Just started';
      // Add, Change, choosing a model and the cloud sign-in open in the side sheet, so the rows never shift.
      const open = (sheet) => () => this.put({ sheet });
      const shut = () => this.put({ sheet: null });
      const field = (k, label, value, hint, type) => ({ label, hint: hint || '', type: type || 'text', value: F('v:' + k) ?? value, edit: (e) => setF('v:' + k, e.target.value) });
      const saved = (id) => (F('saved:' + id) ? { stampText: 'Saved' } : {});
      const boxes = [
        { id: 'c1', title: 'alex@example.com', line: 'Gmail · Household', server: 'imap.gmail.com', port: '993', webmail: 'Gmail', done: 'All Mail', extra: { meta: 'Read 4 minutes ago', status: 'Fine' } },
        { id: 'c2', title: 'studio@example.com', line: 'Outlook · Business', server: 'outlook.office365.com', port: '993', webmail: '', done: '', extra: { meta: fixed ? 'Read just now' : 'Last read 2 days ago', ...(fixed ? { stampText: 'Connected' } : F('signin') === 'busy' ? { status: 'Waiting for you to sign in…', busy: true } : { status: 'Needs you', warn: true, actLabel: 'Sign in again', act: work('signin', 1600) }) } }
,
        { id: 'cp', title: 'home@example.com', line: 'Proton Mail · Household', server: '127.0.0.1', port: '1143', webmail: 'Proton Mail', done: 'Archive', self: true,
          extra: { meta: F('cert:cp') === 'done' ? 'Read just now' : 'Not read yet', ...(F('cert:cp') === 'done' ? { stampText: 'Connected' } : F('cert:cp') === 'busy' ? { status: 'Signing in…', busy: true } : { status: 'Needs you', warn: true, actLabel: 'Check the certificate', act: () => this.put({ sheet: 'cert:cp' }) }) } }
      ];
      const { SV, MS, has, model, emb, embOn, ner, online, where } = this.ai(s.f);
      const svcs = Object.keys(SV).filter(has);
      const svcName = (k) => SV[k].name + (SV[k].online ? '' : ', on this computer');
      const svcLine = (k) => (k === 'lms' ? 'Found on this computer. ' + MS.filter((m) => m.svc === k).length + ' models. Nothing they read leaves this computer.'
        : k === 'or' ? 'Signed in as you. 312 models, each with its price.' : 'Connected with a key. ' + MS.filter((m) => m.svc === k).length + ' models.');
      const pickM = (key, m) => () => this.put({ sheet: null, f: { ...this.cur().f, [key]: m.id, ['set:' + key]: true } });
      const hides = (k) => (SV[k].online ? (ner ? 'Names and numbers are hidden first' : 'Names and addresses go as they are') : 'Nothing leaves this computer');
      const choice = (key, m, inUse) => R({ id: key + '-' + m.id, title: m.name, line: m.note || hides(m.svc), meta: m.price, ...(inUse ? { status: 'In use' } : { actLabel: 'Use this', act: pickM(key, m) }) });
      const nerAsk = F('nerAsk');
      const aiRows = [
        model
          ? R({ id: 'cm', title: model.name, line: 'The AI model I use for all my work. It runs ' + where(model) + (SV[model.svc].online ? (ner ? '. I hide names and numbers on this computer first.' : '. Names and addresses go there as they are.') : ', so nothing it reads leaves it.'),
              meta: model.price + ' · Used 280 times this month', ...(F('set:model') ? { stampText: 'Chosen' } : {}), links: [B('Choose another model', open('model'))] })
          : R({ id: 'cm', title: 'No AI model yet', line: svcs.length ? 'Choose one of the models your services have. Until then, mail and papers wait.' : 'Add an AI service first. Until then, mail and papers wait.', status: 'Needs you', warn: true,
              ...(svcs.length ? { actLabel: 'Choose a model', act: open('model') } : { actLabel: 'Add an AI service', act: open('add') }) }),
        R({ id: 'ce', title: 'Searching by meaning',
          ...(embOn
            ? { line: 'With ' + emb.name + ', ' + where(emb) + '. Find also turns up papers and mail that mean the same thing, not only the same words.', meta: emb.price, status: 'On', links: [B('Choose another model', open('emb')), B('Turn off', () => setF('emb', ''))] }
            : { line: 'Off. Find looks for the words you type, and nothing more.', status: 'Off', links: [B('Turn on', open('emb'))] }) }),
        R({ id: 'cn', title: 'Hiding names and numbers',
          ...(ner && nerAsk
            ? { line: 'If I stop, names, addresses, email addresses and amounts go to ' + (online ? SV[model.svc].name : 'an online model') + ' as they are. IBANs and other ID numbers stay hidden.', status: 'On', actLabel: 'Yes, stop hiding them', act: () => this.put({ f: { ...this.cur().f, ner: false, nerAsk: false } }), links: [B('No, keep it on', () => setF('nerAsk', false))] }
            : ner
              ? { line: 'A small name finder on this computer hides names, addresses, email addresses and amounts before anything goes to an online model.' + (online || !model ? '' : ' Your model runs here, so right now nothing needs hiding.'), status: 'On', links: [B('Turn off', () => setF('nerAsk', true))] }
              : { line: (online ? 'Off. Names, addresses, email addresses and amounts go to ' + SV[model.svc].name + ' as they are. ' : 'Off. Your model runs here, so this only matters for an online model. ') + 'IBANs and other ID numbers are always hidden.', status: 'Off', ...(online ? { warn: true } : {}), links: [B('Turn on', () => setF('ner', true))] }) })
      ];
      const keyStep = (k, then) => (F('chk:' + k) === 'busy'
        ? { lines: ['Checking the key… I ask ' + SV[k].name + ' which models it may use.'], fields: [], buttons: [] }
        : { fields: [field('key-' + k, 'The key', '', 'It starts with ' + SV[k].start, 'password')], buttons: [{ label: 'Check the key', primary: true, go: () => { setF('chk:' + k, 'busy'); setTimeout(() => this.put({ ...then, f: { ...this.cur().f, ['chk:' + k]: null, ...then.f } }), 1500); } }] });
      // Cloud storage (#251) works like AI services: add drives in their own group, then papers and the backup
      // each pick one of them. The Inbox lives with the papers' folder: on a drive with the inbox ability, or on
      // this computer. Papers kept only in the app have no Inbox: new ones are added in the app.
      const DV = { proton: { name: 'Proton Drive', acct: 'alex@proton.example', inbox: true, how: 'link' }, google: { name: 'Google Drive', acct: 'alex@example.com', inbox: false, how: 'code' } };
      const drives = (F('drives') ?? (fresh ? [] : ['proton'])).filter((d) => DV[d]);
      const rootOf = (d) => F('root:' + d) ?? 'autodo papers';
      // The backup's folder (STO-023): a path from the top of the drive, like the papers folder.
      const backOf = (d) => F('broot:' + d) ?? (d === 'google' ? 'autodo-a1b2c3d4' : 'autodo/a1b2c3d4');
      const on = (d) => (d && drives.includes(d) ? d : null);
      const bk = on(F('bk') === undefined ? drives[0] : F('bk'));
      const papers = F('papers') === undefined ? (fresh ? 'none' : drives[0] || 'none') : on(F('papers')) || (F('papers') === 'here' ? 'here' : 'none');
      const sharing = this.props.sharing ?? 'Alone';
      const other = { who: 'Sam', machine: 'sam-laptop' };
      const drive = bk ? DV[bk].name : 'cloud storage';
      const save = (id) => () => this.put({ sheet: null, f: { ...this.cur().f, ['saved:' + id]: true } });
      // Who makes the changes (SHR-002 to SHR-008): one row, only once another computer uses the same data.
      const share = () => {
        const here = { id: 'c8', title: 'Changes are made here', line: 'Another computer that uses this data only reads along, and can ask to take over.' };
        if (F('forked')) return R({ ...here, line: 'You went on with the version from ' + (F('forked') === 'here' ? 'this computer' : other.machine) + '. The other one is kept aside in ' + drive + '.', stampText: 'Chosen', links: [B('Delete the other version', () => setF('forked', 'gone'))] });
        if (F('took') || F('handed') === 'back') return R({ ...here, stampText: 'Taken over' });
        if (sharing === 'Alone') return R({ ...here, status: 'Fine' });
        if (sharing === 'Reader') return R({ id: 'c8', title: 'Read-only here', line: other.who + ' is making changes on ' + other.machine + ' since 09:12, last seen 2 minutes ago. You can look, not change.',
          ...(F('ask') ? { status: 'Asked ' + other.who, links: [B('Withdraw', () => setF('ask', false))] } : { actLabel: 'Ask to take over', act: () => setF('ask', true) }) });
        if (sharing === 'Asked to hand over') return F('handed')
          ? R({ id: 'c8', title: 'Read-only here', line: other.who + ' is making changes on ' + other.machine + ' now. You can look, not change.', stampText: 'Handed over' })
          : R({ ...here, line: other.who + ' asks to make changes on ' + other.machine + '. I make a copy first, then hand over.', status: 'Needs you', warn: true, actLabel: 'Hand over', act: () => setF('handed', true) });
        if (sharing === 'Holder gone') return R({ id: 'c8', title: 'Read-only here', line: other.machine + ' makes the changes, but I have not seen it for 3 hours.', status: 'Needs you', warn: true, actLabel: 'Take over', act: open('takeover') });
        return R({ id: 'c8', title: 'Two versions of your data', line: 'This computer and ' + other.machine + ' both made changes. Choose the one to go on with. I keep the other aside; nothing is lost.', status: 'Needs you', warn: true, actLabel: 'Choose one', act: open('fork') });
      };
      const limit = F('limit') ?? '10', cur = F('currency') ?? 'EUR', sign = cur === 'EUR' ? '€ ' : cur + ' ';
      const costRow = R({ id: 'cc', title: sign + '3,12 of ' + (limit ? sign + limit : 'no limit') + ' spent this month', line: limit ? 'At ' + sign + limit + ' I stop sending and tell you on Today. Your AI services bill in ' + cur + '.' : 'No limit: I keep going whatever it costs. Your AI services bill in ' + cur + '.', ...saved('cc'), links: [B('Change the limit', open('cost'))] });
      // Bank connections (#311): read-only, fetched every night. Enable Banking reaches most European banks;
      // Wise among them. Revolut Business and Trading 212 take a read-only key. Banks in none of these stay on
      // statement files.
      const bankMode = this.props.bank ?? 'Connected';
      const AREAS = ['Household', 'Business'], SKIP = 'Leave out';
      const picked = F('ebpick') || 'Fakebank';
      const BK = {
        eb: { title: 'Fakebank', bank: 'Fakebank', accts: [['cur', 'Current account', '4821', 'Household'], ['sav', 'Savings', '0937', 'Household']],
          until: bankMode === 'Connected' ? '14 June 2027' : bankMode === 'Renew soon' ? '20 December' : '7 December' },
        wise: { title: 'Wise', bank: 'Wise', accts: [['wise-eur', 'Euro balance', '3390', 'Household'], ['wise-usd', 'Dollar balance', '3391', 'Business']], until: '14 June 2027' },
        other: { title: (F('othname') || picked), bank: F('othname') || picked, accts: [['oth', 'Current account', '5512', 'Household'], ['oth-b', 'Business account', '5520', 'Business', true]], until: '14 June 2027' },
        rev: { title: 'Revolut Business', bank: 'Revolut', accts: [['biz', 'Business account', '7702', 'Business']] },
        t212: { title: 'Trading 212', bank: 'Trading 212', accts: [['inv', 'Investment account', '0468', 'Household']] }
      };
      const KEYED = { 'Revolut Business': 'rev', 'Trading 212': 't212' }, keyed = (b) => b === 'rev' || b === 't212';
      const keyOf = (n) => (n === 'Wise' ? 'wise' : n === 'Fakebank' ? 'eb' : 'other');
      const areaOf = (a) => F('acc:' + a[0]) ?? a[3];
      const acctRow = (a, biz) => R({ id: 'ba-' + a[0], title: a[1] + ', ends in ' + a[2], line: biz ? 'A business account. Enable Banking\'s free use is meant for your own accounts, so for a business account it counts as a trial. It works the same.' : '',
        pills: [...AREAS, SKIP].map((x) => ({ ...P(x, areaOf(a) === x, () => setF('acc:' + a[0], x)), hasDot: x !== SKIP, dot: ({ Household: '#2FC27D', Business: '#4A9DFF' })[x] || '' })) });
      const banks = ['eb', 'wise', 'other', 'rev', 't212'].filter((b) => !F('x:bank-' + b) && (F('bank:' + b) || (!fresh && (b === 'eb' || b === 'rev'))));
      const ebReady = F('ebsetup') || banks.some((b) => !keyed(b));
      const listOf = (b) => {
        const as = BK[b].accts.filter((a) => areaOf(a) !== SKIP), ar = [...new Set(as.map(areaOf))];
        const names = as.map((a, i) => (i ? a[1].toLowerCase() : a[1]) + ' ends in ' + a[2]).join(', ');
        return names + '. ' + (ar.length === 1 ? (as.length > 1 ? 'Both in ' : 'In ') + ar[0] + '.' : as.map((a) => a[2] + ' in ' + areaOf(a)).join(', ') + '.');
      };
      const bankRow = (b) => {
        const v = BK[b], isNew = F('bank:' + b) === 'new' && !F('f-' + b);
        const ends = !keyed(b) ? (b !== 'eb' || bankMode === 'Connected' ? ' · Your permission ends ' + v.until : bankMode === 'Ended' ? ' · Your permission ended on ' + v.until + '. I stopped fetching.' : ' · Your permission ends ' + v.until) : '';
        const base = { id: 'bk-' + b, title: v.title, line: listOf(b) + ' I can only look.', ...saved('bk-' + b), links: [B('Change', open('bankc:' + b)), B('Remove', () => setF('x:bank-' + b, true))] };
        if (isNew) return R({ ...base, meta: b === 't212' ? 'Fetching its value and its history for the first time' : 'Fetching your payments for the first time', stampText: 'Connected' });
        if (b === 'eb' && bankMode !== 'Connected' && !F('renewed')) return R({ ...base, meta: (bankMode === 'Ended' ? 'Last fetched 7 December at 03:10' : 'Fetched today at 03:10') + ends, status: 'Needs you', warn: true, actLabel: 'Renew', act: open('bank:renew') });
        const fetch = F('f-' + b);
        return R({ ...base, meta: (fetch === 'done' ? 'Fetched just now' : 'Fetched today at 03:10') + (F('renewed') && !keyed(b) ? ' · Your permission ends 14 June 2027' : ends),
          ...(fetch === 'busy' ? { status: 'Fetching…', busy: true } : fetch === 'done' ? { stampText: 'Fetched' } : { status: 'Fine' }), links: [B('Fetch now', work('f-' + b)), ...base.links] });
      };
      const signIn = (title, then, name) => (F('bsign') === 'busy'
        ? { title, lines: ['Waiting for you to sign in at ' + name + '…', name + ' opened in a new tab. Sign in as you do in your bank app, and allow autodo to look for 180 days. You come back here by yourself.', 'On another device, or did the page not come back? Paste the address you landed on.'],
            fields: [field('bback', 'The address you landed on', '', 'It starts with https://autodo-home.local/bank/back')], buttons: [{ label: 'Done', primary: true, go: () => this.put({ ...then, f: { ...this.cur().f, bsign: null, ...then.f } }) }, { label: 'Cancel', go: () => setF('bsign', null) }] }
        : null);
      const bankSheet = (k) => {
        // One list of every bank: those Enable Banking reaches, and Revolut Business and Trading 212, our own adapters.
        // Picking one signs in at the bank; the Enable Banking setup comes only the first time, as a step on the way.
        if (k === 'bank') return signIn('Sign in at ' + picked, { sheet: 'bank:' + keyOf(picked) + ':areas', f: keyOf(picked) === 'other' ? { othname: picked } : {} }, picked) || { title: 'Connect a bank', lines: ['Choose your bank or broker. I fetch your payments every night, and I can only look: I can never pay, transfer or change anything.'],
          fields: [field('bfind', 'Find your bank or broker', '', '')],
          groups: [{ name: 'Netherlands', rows: ['Fakebank', 'Revolut Business', 'Testbank', 'Trading 212', 'Voorbeeld Bank', 'Wise'].map((n) => {
            const key = KEYED[n] || keyOf(n), on = banks.includes(key) && BK[key].bank.startsWith(n.split(' ')[0]);
            const go = keyed(key) ? open('bank:' + key) : ebReady ? () => this.put({ f: { ...this.cur().f, bsign: 'busy', ebpick: n } }) : () => this.put({ sheet: 'bank:eb', f: { ...this.cur().f, ebpick: n } });
            return R({ id: 'bp-' + n, title: n, ...(on ? { status: 'Connected' } : { actLabel: 'Choose', act: go }) });
          }) }, { name: '', rows: [R({ id: 'bw-file', line: 'Your bank is not in the list? Give me its statements as files instead.', actLabel: 'How', act: open('bank:file') })] }], buttons: [] };
        if (k === 'bank:eb') return { title: 'One-time setup for ' + picked, lines: ['To reach ' + picked + ' I go through Enable Banking, a licensed service that passes on what your bank shows and nothing else. It is free for your own accounts. You set it up once.', '1. Make a free account at Enable Banking and add an application. Choose Production, and give it this return address: https://autodo-home.local/bank/back', '2. Download the public key below and upload it there as the application\'s certificate. I made it just now; its secret half stays locked here.', '3. Activate the application there by linking your accounts: every account I may look at, at each bank. Enable Banking passes on only the accounts you link.', '4. Paste the application id that Enable Banking shows.'],
          links: [{ label: 'Open Enable Banking', href: 'https://enablebanking.com/cp/' }, { label: 'Download the public key', href: '#' }],
          fields: [field('ebapp', 'Application id', '', 'It looks like 1a2b3c4d-5e6f-…')], buttons: [{ label: 'Next: sign in at ' + picked, primary: true, go: () => this.put({ sheet: 'bank', f: { ...this.cur().f, ebsetup: true, bsign: 'busy' } }) }, { label: 'Back', go: open('bank') }] };
        if (/^bank:(eb|wise|other|rev|t212):areas$/.test(k)) {
          const b = k.slice(5, -6), v = BK[b], n = v.accts.filter((a) => areaOf(a) !== SKIP).length;
          return { title: b === 't212' ? 'Which area is this account for?' : 'Which area is each account for?', lines: [b === 't212' ? 'I found your investment account at Trading 212. I look at its total value, the money you put in and took out, and its dividends and interest.' : 'I found ' + v.accts.length + (v.accts.length === 1 ? ' account' : ' accounts') + ' at ' + v.bank + '. Leave out any you don\'t want me to look at. An account you already give me statement files for stays one account: I keep each payment once.'],
            groups: [{ name: '', rows: v.accts.map((a) => acctRow(a, !keyed(b) && !!a[4])) }],
            buttons: n ? [{ label: 'Connect ' + (n === 1 ? '1 account' : n + ' accounts'), primary: true, go: () => this.put({ sheet: null, f: { ...this.cur().f, ['bank:' + b]: 'new', ['x:bank-' + b]: false } }) }] : [{ label: 'Connect nothing', go: shut }] };
        }
        if (k === 'bank:rev') return F('chk:rev') === 'busy'
          ? { title: 'Connect Revolut Business', lines: ['Checking the key… I ask Revolut which accounts it can see.'], buttons: [] }
          : { title: 'Connect Revolut Business', lines: ['1. In Revolut Business, open Settings, then APIs, then API Console, and make an API key named "autodo". Tick only the read permissions: accounts and transactions.', '2. Paste it here. I check it straight away. It is kept locked, and I never show it.'],
              links: [{ label: 'Open Revolut Business', href: 'https://business.revolut.com/' }], fields: [field('revkey', 'The key', '', '', 'password')],
              buttons: [{ label: 'Check the key', primary: true, go: () => { setF('chk:rev', 'busy'); setTimeout(() => this.put({ sheet: 'bank:rev:areas', f: { ...this.cur().f, 'chk:rev': null } }), 1500); } }, { label: 'Back', go: open('bank') }] };
        if (k === 'bank:t212') return F('chk:t212') === 'busy'
          ? { title: 'Connect Trading 212', lines: ['Checking the key… I ask Trading 212 for your account.'], buttons: [] }
          : { title: 'Connect Trading 212', lines: ['1. In the Trading 212 app, switch to your Invest account. Open Settings, then API (Beta), and make a key named "autodo". Tick only account data, dividend history and transaction history. Leave everything about orders off.', '2. Paste the key and its secret here. Trading 212 shows the secret only once. I check them straight away. They are kept locked, and I never show them.'],
              links: [{ label: 'How to make the key', href: 'https://helpcentre.trading212.com/hc/en-us/articles/14584770928157-Trading-212-API-key' }],
              fields: [field('t2key', 'The key', '', '', 'password'), field('t2secret', 'The secret', '', '', 'password')],
              buttons: [{ label: 'Check the key', primary: true, go: () => { setF('chk:t212', 'busy'); setTimeout(() => this.put({ sheet: 'bank:t212:areas', f: { ...this.cur().f, 'chk:t212': null } }), 1500); } }, { label: 'Back', go: open('bank') }] };
        if (k === 'bank:file') return { title: 'A bank not in the list', lines: ['Download a statement from your bank as a file. Most banks offer CAMT.053 or MT940 under Download or Export.', 'Put the file in Papers, or in the Inbox folder. I add the payments to Money and keep each one once.'], buttons: [{ label: 'Back', go: open('bank') }] };
        if (k === 'bank:renew') return signIn('Renew at Fakebank', { sheet: null, f: { renewed: true, 'saved:bk-eb': true } }, 'Fakebank') || { title: 'Renew at Fakebank', lines: ['Your bank lets me look for 180 days at a time. Sign in at Fakebank once more and allow it again: nothing else changes.'],
          buttons: [{ label: 'Sign in at Fakebank', primary: true, go: () => setF('bsign', 'busy') }, { label: 'Not now', go: shut }] };
        if (k.startsWith('bankc:')) {
          const b = k.slice(6), v = BK[b];
          return { title: v.title, lines: [!keyed(b) ? 'You allowed me to look until ' + (F('renewed') ? '14 June 2027' : v.until) + '. Your bank asks for that again every 180 days; two weeks before, I put a todo on Today.' : b === 't212' ? 'Connected with a read-only key. I ask only for the total value, the money in and out, and the dividends and interest. I can never buy, sell or take money out.' : 'Connected with a read-only key. It can see your accounts and payments, and nothing else.'],
            groups: [{ name: 'Accounts', rows: v.accts.map((a) => acctRow(a, false)) }],
            buttons: [...(!keyed(b) ? [{ label: 'Renew now', go: open('bank:renew') }] : [{ label: 'Change the key', go: open('bank:' + b) }]), { label: 'Done', primary: true, go: save('bk-' + b) }] };
        }
        return null;
      };
      const sheetFor = (k) => {
        if (k.startsWith('bank')) return bankSheet(k);
        if (k === 'cost') return { title: 'What AI may cost', lines: ['The most I may spend on AI in a calendar month. When it is reached I stop sending and tell you on Today. Leave it empty for no limit.'],
          fields: [field('limit', 'Most per month', limit, 'An amount, like 10 or 12,50'), field('currency', 'Currency', cur, 'The three letters your AI services bill in, like EUR or USD')],
          buttons: [{ label: 'Save', primary: true, go: () => this.put({ sheet: null, f: { ...this.cur().f, limit: F('v:limit') ?? limit, currency: (F('v:currency') ?? cur).toUpperCase(), 'saved:cc': true } }) }, { label: 'Cancel', go: shut }] };
        const b = boxes.find((x) => 'ch:' + x.id === k);
        const box = (k, pre) => boxes.find((x) => pre + x.id === k);
        const back = (id) => ({ label: 'Back', go: open('ch:' + id) });
        const saveTo = (id, key) => () => this.put({ sheet: 'ch:' + id, f: { ...this.cur().f, [key]: true } });
        if (b) {
          // A mailbox's details (CFG-011.e): each row saves on its own, so the sheet has no Save button.
          const id = b.id, tidy = F('tidy:' + id), older = F('back:' + id), trusted = b.self && F('cert:' + id) === 'done';
          const fp = '4F:9A:31:C2:7E:05:D8:B6';
          const tidyRow = R({ id: 't-' + id, title: 'Tidy this mailbox',
            ...(tidy === 'busy' ? { line: 'Looking on ' + b.server + ' for the folder for mail that does not need you…', status: 'Checking…', busy: true }
              : tidy === 'on' ? { line: 'Mail that doesn\'t need you moves to ' + (b.done || 'Done') + ', with a label. You can put it back from Put away.', status: 'On', ...(F('tidyNew:' + id) ? { stampText: 'Turned on' } : {}), links: [B('Its settings', open('tidy:' + id)), B('Turn off', () => setF('tidy:' + id, null))] }
              : tidy === 'no' ? { line: b.server + ' has no folder marked for mail that does not need you. Name the folder to use in its settings, then turn it on.', status: 'Off', warn: true, links: [B('Its settings', open('tidy:' + id))] }
              : { line: 'Off. I sort your mail here in autodo, and leave your mailbox as it is.', status: 'Off', links: [B('Turn on', () => { setF('tidy:' + id, 'busy'); setTimeout(() => this.put({ f: { ...this.cur().f, ['tidy:' + id]: b.done ? 'on' : 'no', ['tidyNew:' + id]: true } }), 1400); }), B('Its settings', open('tidy:' + id))] }) });
          const olderRow = R({ id: 'b-' + id, title: 'Older mail',
            ...(older === 'done' ? { line: 'Bringing in 312 mails from the last 30 days. They show up in Mail within the hour.', stampText: 'Started' }
              : { line: 'I read mail from 3 December on, the day you added this mailbox.', links: [B('Bring in older mail', open('back:' + id))] }) });
          return { title: b.title, lines: [b.line + '. Each change here is saved straight away.'],
            groups: [
              { name: 'Signing in', rows: [
                R({ id: 'l-' + id, title: b.title + ' on ' + b.server, line: 'Port ' + b.port + '. The password is kept locked, and I never show it.', ...(F('login:' + id) ? { stampText: 'Saved' } : {}), links: [B('Change the sign-in', open('login:' + id))] }),
                ...(b.self ? [R({ id: 'f-' + id, title: 'The certificate', line: trusted ? 'Trusted by you just now. If it changes, I stop and ask you again before I sign in.' : 'Not trusted yet. I sign in only once you trust it.', mono: fp + '…', shown: true, ...(trusted ? { status: 'Trusted' } : { status: 'Needs you', warn: true, actLabel: 'Check the certificate', act: open('cert:' + id) }) })] : [])
              ] },
              { name: 'In your mailbox', rows: [tidyRow, olderRow] }
            ], buttons: [] };
        }
        const lb = box(k, 'login:');
        if (lb) return { title: 'Change the sign-in for ' + lb.title, lines: ['I check the new sign-in straight away.'],
          fields: [field(lb.id + 'u', 'User name', lb.title), field(lb.id + 'p', 'Password', '', 'Leave empty to keep it', 'password'), field(lb.id + 'h', 'Server', lb.server), field(lb.id + 'o', 'Port', lb.port)],
          buttons: [{ label: 'Save', go: saveTo(lb.id, 'login:' + lb.id), primary: true }], back: back(lb.id) };
        const cb = box(k, 'cert:');
        if (cb) {
          const id = cb.id;
          return F('cert:' + id) === 'busy'
            ? { title: 'Trust this certificate?', lines: ['Signing in to ' + cb.server + '…'], buttons: [] }
            : { title: 'Trust this certificate?', lines: ['The mail server at ' + cb.server + ' shows a certificate that no public authority signed. Proton Bridge makes its own like that, so this is what you expect when it runs on your computer.', 'Once you trust it, I sign in only to a server that shows this exact certificate. If it changes, I stop and ask you again.'],
              groups: [{ name: '', rows: [R({ id: 'fp-' + id, title: 'Its fingerprint', line: 'Shown by the server just now.', mono: '4F:9A:31:C2:7E:05:D8:B6:0A:11:93:5C:E2:47:BF:68:2D:90:C4:7A:13:E8:56:0B:F1:3D:A9:62:84:CE:07:5B', shown: true })] }],
              buttons: [{ label: 'Trust it', primary: true, go: () => { setF('cert:' + id, 'busy'); setTimeout(() => this.put({ sheet: null, f: { ...this.cur().f, ['cert:' + id]: 'done' } }), 1400); } }, { label: 'Not now', go: shut }] };
        }
        const tb = box(k, 'tidy:');
        if (tb) {
          const id = tb.id, mode = F('lm:' + id) ?? (tb.webmail === 'Gmail' || tb.self ? 'labels' : 'keywords');
          return { title: 'Tidying ' + tb.title, lines: ['How I tidy your mailbox when Tidy this mailbox is on. The presets fill this in; change it only if your server differs.'],
            groups: [{ name: 'Labels', rows: [['labels', 'As label folders', 'Gmail and Proton Mail show labels as folders.'], ['keywords', 'As keywords', 'Most other mail servers.'], ['off', 'No labels', 'I only move done mail.']]
              .map(([v, t, l]) => R({ id: 'lm-' + id + v, title: t, line: l, ...(mode === v ? { status: 'In use' } : { actLabel: 'Use this', act: () => setF('lm:' + id, v) }) })) }],
            fields: [field('tp-' + id, 'Labels go under', tb.self ? 'Labels/' : ''), field('td-' + id, 'Mail that doesn\'t need you goes to', tb.done || '', 'A folder name, or empty for the one your server marks'), field('tf-' + id, 'Folders go under', tb.self ? 'Folders/' : ''), field('tn-' + id, 'Mail you don\'t need goes to', 'Noise')],
            buttons: [{ label: 'Save', go: saveTo(id, 'tidySaved:' + id), primary: true }], back: back(id) };
        }
        const ob = box(k, 'back:');
        if (ob) {
          const id = ob.id, st = F('count:' + id), also = !!F('also:' + id), tidyOn = F('tidy:' + id) === 'on';
          if (st === 'busy') return { title: 'Bring in older mail', lines: ['Counting on ' + ob.server + '… I only look, nothing is imported yet.'], buttons: [] };
          if (st === 'done') return { title: 'Bring in older mail', lines: ['312 mails from the last 30 days, 48 MB together: 287 in Inbox and 25 in Sent.', 'I read and sort them like new mail, a few at a time, so it may take an hour.'],
            groups: [{ name: '', rows: [R({ id: 'al-' + id, title: 'Also tidy these', line: tidyOn ? (also ? 'I move and label these in your mailbox too.' : 'Off. These stay in your mailbox as they are.') : 'Turn on Tidy this mailbox first.', status: also && tidyOn ? 'On' : 'Off', links: tidyOn ? [B(also ? 'Turn off' : 'Turn on', () => setF('also:' + id, !also))] : [] })] }],
            buttons: [{ label: 'Bring them in', primary: true, go: () => this.put({ sheet: 'ch:' + id, f: { ...this.cur().f, ['back:' + id]: 'done', ['count:' + id]: null } }) }, { label: 'Count again', go: () => setF('count:' + id, null) }], back: back(id) };
          return { title: 'Bring in older mail', lines: ['How far back? Up to a year. I count them first, and import nothing until you say so.'],
            fields: [field('days-' + id, 'Days back', '30')],
            buttons: [{ label: 'Count them', primary: true, go: () => { setF('count:' + id, 'busy'); setTimeout(() => setF('count:' + id, 'done'), 1400); } }], back: back(id) };
        }
        if (k === 'model' || k === 'emb') {
          const search = k === 'emb', cur = search ? (embOn ? emb : null) : model;
          const groups = svcs.map((v) => ({ name: svcName(v), rows: MS.filter((m) => m.svc === v && !!m.search === search).map((m) => choice(k, m, cur && cur.id === m.id)) })).filter((g) => g.rows.length);
          return { title: search ? 'Choose the model for searching by meaning' : 'Choose the model I use',
            lines: [search ? 'It turns your papers and mail into something I can search by meaning. A model on this computer costs nothing.' : 'One model does all my work: reading mail and papers, and writing drafts. The list comes from the AI services you connected.',
              ...(groups.length ? [] : [search ? 'None of your services has a model for this. LM Studio and Ollama do.' : 'You have not connected an AI service yet.'])],
            groups, buttons: [{ label: 'Add an AI service', go: open('add') }] };
        }
        if (k.startsWith('svc:')) {
          const v = k.slice(4), forWork = MS.filter((m) => m.svc === v && !m.search), forFind = MS.filter((m) => m.svc === v && m.search);
          return { title: svcName(v), lines: [svcLine(v) + (v === 'or' ? ' These fit my work best. Choose another model to see them all.' : '')],
            groups: [{ name: 'For my work', rows: forWork.map((m) => choice('model', m, model && model.id === m.id)) }, ...(forFind.length ? [{ name: 'For searching by meaning', rows: forFind.map((m) => choice('emb', m, embOn && emb.id === m.id)) }] : [])],
            ...(v === 'lms' ? { foot: 'Want another model? Download it in LM Studio, and it shows up here.' } : {}),
            buttons: [...(SV[v].how === 'key' ? [{ label: 'Change the key', go: open('key:' + v) }] : []), { label: 'Remove ' + SV[v].name, go: () => this.put({ sheet: null, f: { ...this.cur().f, ['x:' + v]: true } }) }] };
        }
        if (k === 'tskey') {
          const then = F('ts:want') ? { 'ts:net': true, 'ts:want': false } : {};
          return { title: 'Tailscale key', lines: ['Tailscale puts me on your own private network, your tailnet, so your phone reaches me from anywhere, and your public calendar feed on the internet. Paste a Tailscale auth key once: make a reusable key with the tag tag:autodo in the Tailscale admin console. I keep it locked and never show it.'],
            links: [{ label: 'How to make the key', href: 'https://autodo.now/docs/nas#tailnet' }],
            fields: [field('tskey', 'Tailscale auth key', '', 'It starts with tskey-auth-')], buttons: [{ label: 'Use this key', primary: true, go: () => this.put({ sheet: null, f: { ...this.cur().f, 'ts:key': true, 'saved:ts-key': true, ...then } }) }, { label: 'Cancel', go: shut }] };
        }
        if (k.startsWith('key:')) {
          const v = k.slice(4);
          return { title: 'Change the key for ' + SV[v].name, lines: ['Make a new key on ' + SV[v].pageName + ' and paste it here. The old key keeps working until the new one checks out.'],
            links: [{ label: 'Open ' + SV[v].pageName, href: SV[v].page }], ...keyStep(v, { sheet: null, f: { ['saved:s-' + v]: true } }) };
        }
        if (k === 'add') {
          return { title: 'Add an AI service', lines: ['Where the AI model runs. Online is quick and costs a little per mail. On this computer is free and keeps everything here, but needs a strong computer.'],
            groups: [{ name: '', rows: Object.keys(SV).map((v) => R({ id: 'add-' + v, title: SV[v].name + (v === 'anthropic' ? ' (Claude)' : v === 'openai' ? ' (ChatGPT)' : v === 'lms' ? ' or Ollama, on this computer' : ''), line: SV[v].why,
              ...(has(v) ? { status: 'Connected' } : { actLabel: SV[v].how === 'signin' ? 'Sign in' : SV[v].how === 'look' ? 'Look for it' : 'Connect', act: open('add:' + v) }) })) }], buttons: [] };
        }
        if (k.startsWith('add:')) {
          const v = k.slice(4), sv = SV[v], st = F('svc:' + v);
          const done = { sheet: 'svc:' + v, f: { ['svc:' + v]: 'done', ['x:' + v]: false } };
          const finish = () => this.put({ ...done, f: { ...this.cur().f, ...done.f } });
          const back = { label: 'Back to the list', go: open('add') };
          if (sv.how === 'key') return { title: 'Connect ' + sv.name, lines: [sv.why, '1. Make a key on ' + sv.pageName + '. Give it a name like "autodo", and set a monthly limit there if you like.', '2. Paste it here. I check it straight away by asking which models it may use. It is kept locked, and I never show it.'],
            links: [{ label: 'Open ' + sv.pageName, href: sv.page }], ...keyStep(v, done), back };
          if (sv.how === 'signin') return st === 'busy'
            ? { title: 'Connect OpenRouter', lines: ['Waiting for you to sign in…', 'OpenRouter\'s page opened in a new tab. Sign in there and allow autodo. You can set a monthly limit on that page.'], buttons: [{ label: 'Cancel', go: () => setF('svc:' + v, null) }] }
            : { title: 'Connect OpenRouter', lines: [sv.why, 'OpenRouter\'s page opens in a new tab. Sign in there and allow autodo, and you come back here by yourself. No key to copy.'], buttons: [{ label: 'Sign in with OpenRouter', primary: true, go: () => { setF('svc:' + v, 'busy'); setTimeout(finish, 1800); } }], back };
          return st === 'busy'
            ? { title: 'Look for LM Studio or Ollama', lines: ['Looking on this computer…'], buttons: [] }
            : { title: 'Look for LM Studio or Ollama', lines: [sv.why, 'Start LM Studio or Ollama on this computer first, then let me look for it.'], buttons: [{ label: 'Look for it', primary: true, go: () => { setF('svc:' + v, 'busy'); setTimeout(finish, 1400); } }], back };
        }
        if (k === 'addmail') return { title: 'Add a mailbox', lines: ['Which mail is it? I fill in the server for you.'],
          groups: [{ name: '', rows: [['proton', 'Proton Mail', 'Through Proton Bridge, on this computer.'], ['gmail', 'Gmail', 'With an app password from your Google account.'], ['other', 'Another mail server', 'Any mail that works with IMAP.']].map(([id, title, line]) => R({ id: 'am-' + id, title, line, actLabel: 'Choose', act: open('addmail:' + id) })) }], buttons: [] };
        if (k.startsWith('addmail:')) {
          const p = { proton: ['Proton Mail', '127.0.0.1', '1143', 'Proton Bridge shows the password to use.'], gmail: ['Gmail', 'imap.gmail.com', '993', 'An app password from your Google account.'], other: ['Another mail server', '', '993', ''] }[k.slice(8)];
          return { title: 'Add a mailbox: ' + p[0], lines: ['I only read. I never send or delete without asking you.'],
            fields: [field('new-a', 'Address', ''), field('new-p', 'Password', '', p[3], 'password'), field('new-h', 'Server', p[1]), field('new-o', 'Port', p[2])],
            buttons: [{ label: 'Add it', primary: true, go: k === 'addmail:proton' ? open('cert:cp') : save('new') }, { label: 'Back', go: open('addmail') }] };
        }
        if (k === 'cloud') {
          return { title: 'Add cloud storage', lines: ['Cloud storage of yours where I can keep the backup and your papers. You sign in there yourself, and I only use folders of my own there.'],
            groups: [{ name: '', rows: Object.keys(DV).map((d) => R({ id: 'add-' + d, title: DV[d].name, line: DV[d].inbox ? 'If your papers are kept there, it has an Inbox folder: put a file in it and I take it in.' : 'No Inbox folder: Google lets me see only the files I made.',
              ...(drives.includes(d) ? { status: 'Connected' } : { actLabel: 'Sign in', act: open('cloud:' + d) }) })) }], buttons: [] };
        }
        if (k.startsWith('cloud:')) {
          const d = k.slice(6), link = DV[d].how === 'link';
          const done = () => this.put({ sheet: 'drive:' + d, f: { ...this.cur().f, drives: [...drives, d], ['new:' + d]: true, ...(bk ? {} : { bk: d, backup: 'busy' }) } });
          return { title: 'Sign in at ' + DV[d].name, lines: ['Waiting for you to sign in…', link ? 'Open this link to sign in:' : 'Open this link and enter the code below:', link ? 'account.proton.me/desktop/login' : 'google.com/device'],
            ...(link ? {} : { code: 'ABCD-EFGH' }), buttons: [{ label: 'Done, I signed in', primary: true, go: done }, { label: 'Back', go: open('cloud') }] };
        }
        if (k.startsWith('drive:')) {
          const d = k.slice(6), v = DV[d];
          const where = [papers === d ? 'your papers in “' + rootOf(d) + '”' + (v.inbox ? ', with its Inbox' : '') : '', bk === d ? 'the locked backup in “' + backOf(d) + '”' : ''].filter(Boolean);
          return { title: v.name, lines: ['Signed in as ' + v.acct + '. I only use folders of my own there, and touch nothing else.' + (where.length ? ' I keep ' + where.join(', and ') + '.' : ''),
              ...(where.length ? ['You choose those folders, and move them, under Papers and backups.'] : [])],
            buttons: [...(papers === d ? [{ label: 'Change the papers folder', go: open('folder:papers:' + d) }] : []), ...(bk === d ? [{ label: 'Change the backup folder', go: open('folder:backup:' + d) }] : []),
              { label: 'Use other data from ' + v.name, go: open('replace:' + d) }, { label: 'Disconnect ' + v.name, go: open('disconnect:' + d) }] };
        }
        if (k.startsWith('folder:')) {
          // The papers folder (STO-017, STO-022) and the backup folder (STO-023) are paths from the top of the
          // drive. Saving another one moves the folder with everything in it and deletes nothing.
          const [, what, d] = k.split(':'), v = DV[d], isP = what === 'papers', key = (isP ? 'root:' : 'broot:') + d;
          const now = isP ? rootOf(d) : backOf(d);
          const typed = (F('v:' + key) ?? now).split('/').map((p) => p.trim()).join('/');
          const bad = !typed || typed.split('/').length > 5 || typed.split('/').some((p) => !p || p.startsWith('.') || p.endsWith('.') || /[\\:*?"<>|]/.test(p));
          const sib = isP ? backOf(d) : rootOf(d);
          const taken = !bad && typed !== now && v.inbox && (typed.toLowerCase() === 'documents/scans' || typed === sib);
          const inside = !bad && typed !== now && (typed.startsWith(now + '/') || typed.startsWith(sib + '/'));
          const shared = !isP && sharing !== 'Alone' && !(sharing === 'Asked to hand over' && F('handed'));
          const name = isP ? 'your papers' : 'the backup';
          if (F('mv:' + key) === 'busy') return { title: isP ? 'The papers folder' : 'The backup folder', lines: ['Moving ' + name + ' to “' + typed + '”… It is one step in ' + v.name + ', so it takes a moment, not long.'], fields: [], buttons: [] };
          const what2 = shared && typed !== now ? 'I can’t move the backup while ' + other.machine + ' uses this data too: it would lose track of it. Stop sharing first, or leave it where it is.'
            : bad ? 'That can’t be a folder. Use folder names with / between them, like Documents/Papers.'
            : taken ? 'There is already a folder “' + typed + '” in ' + v.name + '. Choose another, or move that folder away there first.'
            : inside ? 'That folder is inside one of my folders. Choose a place outside it.'
            : typed === now ? '' : 'When you save, I move “' + now + '” with everything in it' + (isP && v.inbox ? ', the Inbox too,' : '') + ' to “' + typed + '”. Nothing is deleted.';
          const go = () => {
            if (bad || taken || inside || (shared && typed !== now)) return;
            if (typed === now) return this.put({ sheet: null, f: { ...this.cur().f, ['v:' + key]: undefined } });
            setF('mv:' + key, 'busy');
            setTimeout(() => this.put({ sheet: null, f: { ...this.cur().f, ['mv:' + key]: null, [key]: typed, ['v:' + key]: undefined, [isP ? 'saved:c6' : 'saved:c7']: true } }), 1500);
          };
          return { title: isP ? 'The papers folder' : 'The backup folder',
            lines: [(isP ? 'Your papers are kept as ordinary files in this folder' + (v.inbox ? ', with the Inbox in it' : '') : 'The locked backup is kept in this folder') + ', in your ' + v.name + '. It starts at the top of your ' + v.name + '; use / for a folder in a folder.' + (v.inbox ? '' : ' I can only see folders I made: if you already have a “Documents”, Google Drive shows a second one.'), ...(what2 ? [what2] : [])],
            fields: [field(key, 'The folder', now, isP ? 'Documents/Papers' : 'Backups/autodo')],
            buttons: [{ label: 'Save', primary: true, go }, { label: 'Back', go: shut }] };
        }
        if (k.startsWith('disconnect:')) {
          const d = k.slice(11), v = DV[d];
          const uses = [bk === d ? 'make backups there' : '', papers === d ? 'keep your papers there' : '', papers === d && v.inbox ? 'look in its Inbox' : ''].filter(Boolean);
          return { title: 'Disconnect ' + v.name + '?', lines: [(uses.length ? 'I stop: ' + uses.join(', ') + '. ' : '') + 'Nothing there is deleted: what I put there stays where it is.', ...(bk === d ? ['After that there is no backup. If this computer breaks, everything is lost, until you choose another place.'] : [])],
            buttons: [{ label: 'Disconnect', primary: true, go: () => this.put({ sheet: null, f: { ...this.cur().f, drives: drives.filter((x) => x !== d), ['x:d-' + d]: true } }) }, { label: 'Keep it', go: open('drive:' + d) }] };
        }
        if (k === 'papers' || k === 'backup') {
          const isP = k === 'papers', cur = isP ? papers : bk || 'none';
          const pick = (id) => (isP && id === 'none' && papers !== 'none' ? open('papers:off') : isP && id === 'here' && fresh && !F('mounted') ? open('papers:here') : () => this.put({ sheet: null, f: { ...this.cur().f, [isP ? 'papers' : 'bk']: id, ['saved:' + (isP ? 'c6' : 'c7')]: true, ...(isP || id === 'none' ? {} : { backup: 'busy' }) } }));
          const opt = (id, title, line) => R({ id: k + '-' + id, title, line, ...(cur === id ? { status: 'In use' } : { actLabel: 'Use this', act: pick(id) }) });
          const there = drives.map((d) => opt(d, 'In your ' + DV[d].name, isP ? 'In “' + rootOf(d) + '”.' : 'Locked, so only autodo can read it.'));
          return isP
            ? { title: 'Where your papers are kept', lines: ['I always keep your papers locked away, and you open them in Papers. I can also keep each one as an ordinary file, sorted in folders, so you can open them without autodo. Those files are not locked: anyone who can open the folder can read them.'],
                groups: [{ name: '', rows: [...there, opt('here', 'In a folder on your computer', 'Ordinary files in ~/autodo-papers, to open with any app.'), opt('none', 'Not outside the autodo app', 'Locked away with everything else. You open them in Papers, and add new ones there too.')] }],
                buttons: [{ label: 'Add cloud storage', go: open('cloud') }] }
            : { title: 'Where the backup goes', lines: ['I keep a fresh copy of everything there, locked so that only autodo can read it. If this computer breaks, nothing is lost.'],
                groups: [{ name: '', rows: [...there, opt('none', 'No backup', 'If this computer breaks, everything is lost.')] }],
                buttons: [{ label: 'Add cloud storage', go: open('cloud') }] };
        }
        if (k === 'papers:here') {
          // The launcher mounts the one host folder (LCH-022); the app can only point at the command.
          return { title: 'A folder on your computer', lines: ['I run in a closed box on your computer, so I can only reach a folder you give me. Run this in a terminal, then come back here:'], code: 'autodo papers ~/autodo-papers',
            buttons: [{ label: 'Done, I ran it', primary: true, go: () => this.put({ sheet: null, f: { ...this.cur().f, mounted: true, papers: 'here', 'saved:c6': true } }) }, { label: 'Back', go: open('papers') }] };
        }
        if (k === 'papers:off') {
          return { title: 'Keep your papers only in the autodo app?', lines: ['The files I put in the folder can stay there, or I remove them. Files you put there yourself I leave alone. I stop looking in its Inbox: from then on you add new papers in the app.'],
            buttons: [{ label: 'Leave the files', primary: true, go: () => this.put({ sheet: null, f: { ...this.cur().f, papers: 'none', 'saved:c6': true } }) }, { label: 'Remove the files I put there', go: () => this.put({ sheet: null, f: { ...this.cur().f, papers: 'none', 'saved:c6': true } }) }, { label: 'Back', go: open('papers') }] };
        }
        if (k === 'takeover') {
          return { title: 'Take over from ' + other.machine + '?', lines: ['I have not seen ' + other.machine + ' for 3 hours. If it made changes after its last copy, they end up in a second version, and then I ask you which one to go on with.'],
            buttons: [{ label: 'Take over', primary: true, go: () => this.put({ sheet: null, f: { ...this.cur().f, took: true } }) }, { label: 'Not now', go: shut }] };
        }
        if (k === 'fork') {
          const pickF = (id) => () => this.put({ sheet: null, f: { ...this.cur().f, forked: id } });
          return { title: 'Two versions of your data', lines: ['Both computers made changes while the other did not see them. Choose the version to go on with. The other is kept aside in ' + drive + ' until you delete it.'],
            groups: [{ name: '', rows: [R({ id: 'f-here', title: 'This computer', line: 'Alex, last change today at 10:40', meta: '1.284 papers · 3.210 mails · 412 payments', actLabel: 'Go on with this one', act: pickF('here') }),
              R({ id: 'f-other', title: other.machine, line: other.who + ', last change today at 09:55', meta: '1.281 papers · 3.198 mails · 412 payments', actLabel: 'Go on with this one', act: pickF('other') })] }], buttons: [] };
        }
        if (k.startsWith('replace:') && k !== 'replace:unlock') {
          const v = DV[k.slice(8)];
          return { title: 'Use other data from ' + v.name, lines: ['This puts another autodo from your ' + v.name + ' on this computer, instead of what is here now. Your own settings on this computer stay.', 'The data here now stays in its own folder there, untouched.'],
            groups: [{ name: '', rows: [R({ id: 'v1', title: 'autodo of Alex and Sam', line: 'Last copy today at 09:55, from ' + other.machine, actLabel: 'Use this', act: open('replace:unlock') })] }],
            // Proton Drive is searched by path: a backup moved elsewhere (STO-023) is found by typing its folder.
            ...(v.inbox ? { fields: [field('rpath', 'Not listed? The folder it is in', '', 'Backups/autodo')] } : {}),
            buttons: [...(v.inbox ? [{ label: 'Look there', go: open('replace:unlock') }] : []), { label: 'Back', go: open('drive:' + k.slice(8)) }] };
        }
        if (k === 'replace:unlock') {
          return { title: 'Unlock autodo of Alex and Sam', lines: ['Your password for that autodo, or its recovery key.', 'Changes made here in the last 2 hours are in no copy yet. They are lost when you go on.'],
            fields: [field('rp', 'Password or recovery key', '', '', 'password')],
            buttons: [{ label: 'Replace, and lose those changes', primary: true, go: () => this.put({ sheet: null, f: { ...this.cur().f, 'saved:c7': true } }) }, { label: 'Back', go: shut }] };
        }
        return null;
      };
      return {
        intro: 'Everything I am connected to, and whether it works. Passwords and keys are kept locked, and I never show them.',
        filters: [],
        sheet: s.sheet ? sheetFor(s.sheet) : null, closeSheet: shut,
        groups: [
          { name: 'Mailboxes', rows: boxes.map((b) => R({ id: b.id, title: b.title, line: b.line, ...b.extra, ...saved(b.id), links: [B('Change', open('ch:' + b.id)), more(b.id, 'What I may do there'), B('Remove', () => {})], detail: ['I may read mail, move it to a folder and mark it as read. I may not send or delete.'] })).concat([R({ id: 'madd', line: 'Another mailbox, at home or for work.', actLabel: 'Add a mailbox', act: open('addmail') })]) },
          { name: 'Bank', rows: [
            ...banks.map(bankRow),
            ...['eb', 'wise', 'other', 'rev', 't212'].filter((b) => F('x:bank-' + b)).map((b) => R({ id: 'xb-' + b, title: BK[b].title, strike: 'line-through', op: 0.6, stampText: 'Removed', links: [B('Undo', () => setF('x:bank-' + b, false))] })),
            ...(fresh ? [] : [R({ id: 'c3', title: 'Fakebank, tax savings', line: 'You give me the statements as files. I can only look.', meta: 'Last statement: 8 December', status: 'Fine' })]),
            R({ id: 'badd', line: banks.length ? 'Another bank, or another account.' : 'No bank yet. Connect one and I fetch your payments every night, or put a statement file in Papers.', actLabel: 'Connect a bank', act: open('bank') })
          ] },
          { name: 'AI', rows: [...aiRows, costRow] },
          { name: 'AI services', rows: [
            ...svcs.map((v) => R({ id: 's-' + v, title: svcName(v), line: svcLine(v), meta: F('svc:' + v) === 'done' ? 'Connected just now' : 'Checked today at 08:00', ...saved('s-' + v), ...(F('svc:' + v) === 'done' && !F('saved:s-' + v) ? { stampText: 'Connected' } : { status: 'Fine' }),
              links: [B('Its models', open('svc:' + v)), ...(SV[v].how === 'key' ? [B('Change the key', open('key:' + v))] : []), B('Remove', () => setF('x:' + v, true))] })),
            ...Object.keys(SV).filter((v) => F('x:' + v)).map((v) => R({ id: 'r-' + v, title: svcName(v), strike: 'line-through', op: 0.6, stampText: 'Removed', links: [B('Undo', () => setF('x:' + v, false))] })),
            R({ id: 'cadd', line: svcs.length ? 'Connect another one, online or on this computer.' : 'No AI service yet.', actLabel: 'Add an AI service', act: open('add') })
          ] },
          { name: 'Tailscale', rows: (() => {
            const key = F('ts:key') ?? true, net = !!F('ts:net'), feedPaused = !!F('ts:feedPaused');
            const on = () => (key ? setF('ts:net', true) : this.put({ sheet: 'tskey', f: { ...this.cur().f, 'ts:want': true } }));
            return [
              R({ id: 'ts-net', title: 'Open from anywhere', ...saved('ts-net'),
                ...(net ? { line: 'Your devices on your tailnet open me at https://autodo.example-tailnet.ts.net, from anywhere, with your login. Nobody else can.', status: 'On', links: [B('Turn off', () => setF('ts:net', false))] }
                  : { line: 'Off. Only devices on your home network open me. Turn it on to open me from your phone, wherever you are, over your own tailnet.', status: 'Off', actLabel: 'Turn on', act: on }) }),
              R({ id: 'ts-feed', title: 'Calendar feed', ...saved('ts-feed'),
                line: feedPaused ? 'Paused: your public calendar feed is off the internet. Everyone\'s links stay the same.' : 'Your public calendar feed is at autodo-feed.example-tailnet.ts.net, for Proton or Google Calendar.',
                status: feedPaused ? 'Paused' : 'Fine', links: [B(feedPaused ? 'Turn on again' : 'Pause', () => setF('ts:feedPaused', !feedPaused))] }),
              R({ id: 'ts-key', title: 'Tailscale key', ...saved('ts-key'), line: key ? (F('ts:key') === true ? 'Key added just now. I never show it.' : 'Key added 12 December. I never show it.') : 'No key yet.', links: [B(key ? 'Change the key' : 'Add a key', open('tskey'))] })
            ];
          })() },
          { name: 'Cloud storage', rows: [
            ...drives.map((d) => R({ id: 'd-' + d, title: DV[d].name, line: 'Signed in as ' + DV[d].acct + '.' + (papers === d ? ' Your papers are kept in “' + rootOf(d) + '”.' : '') + (bk === d ? ' The backup is in “' + backOf(d) + '”.' : ''),
              meta: F('new:' + d) ? 'Connected just now' : 'Checked today at 08:00', ...saved('d-' + d), ...(F('new:' + d) && !F('saved:d-' + d) ? { stampText: 'Connected' } : { status: 'Fine' }), links: [B('Change', open('drive:' + d))] })),
            ...Object.keys(DV).filter((d) => F('x:d-' + d) && !drives.includes(d)).map((d) => R({ id: 'xd-' + d, title: DV[d].name, strike: 'line-through', op: 0.6, stampText: 'Disconnected', links: [] })),
            R({ id: 'dadd', line: drives.length ? 'Connect another one.' : 'No cloud storage yet. Add one to keep a backup, and your papers if you like.', actLabel: 'Add cloud storage', act: open('cloud') })
          ] },
          { name: 'Papers and backups', rows: [
            R({ id: 'c6', ...saved('c6'), links: [B('Change', open('papers')), ...(DV[papers] ? [B('Change the folder', open('folder:papers:' + papers))] : [])],
              ...(DV[papers] ? { title: 'Papers are also kept in your ' + DV[papers].name, line: (fresh ? 'Sorted in folders' : '1.284 papers, 2,1 GB, sorted in folders') + ' in “' + rootOf(papers) + '”, as ordinary files you can open.' + (DV[papers].inbox ? ' Put a file in its Inbox folder and I take it in.' : '') + (papers === 'google' ? ' Move, rename, change or remove a file there and I do the same here. Files you add there yourself I can\'t see.' : ' Move, rename, change or remove a file there and I do the same here; files you add there come in too.'), status: 'Fine' }
                : papers === 'here' ? { title: 'Papers are also kept in a folder on your computer', line: 'Ordinary files in ~/autodo-papers, sorted in folders, to open with any app. Put a file in its Inbox folder and I take it in. Move, rename, change or remove a file there and I do the same here; files you add there come in too.', status: 'Fine' }
                : { title: 'Papers are not available outside the autodo app', line: 'Locked away: you open them, and add new ones, in Papers. Want to open them with other apps too, or drop new ones in an Inbox folder? Keep them as ordinary files in a folder as well.', status: 'Off' }) }),
            bk
              ? R({ id: 'c7', title: 'Backup, to your ' + DV[bk].name, line: 'Whenever something changed, in “' + backOf(bk) + '”. Locked, so only autodo can read it.', ...saved('c7'), links: [B('Change', open('backup')), B('Change the folder', open('folder:backup:' + bk))],
                  ...(mode === 'Copy failed' && !F('backup') ? { meta: 'The last copy failed', status: 'Needs you', warn: true, actLabel: 'Try again', act: work('backup') }
                    : { meta: F('backup') === 'done' ? 'Last made just now' : F('backup') === 'busy' || fresh ? 'First copy being made' : 'Last made today at 09:00', ...acting('backup', 'Make one now', 'Made') }) })
              : R({ id: 'c7', title: 'No backup', line: 'Everything is kept on this computer only. If it breaks, everything is lost.', status: 'Needs you', warn: true,
                  ...(drives.length ? { actLabel: 'Choose where', act: open('backup') } : { actLabel: 'Add cloud storage', act: open('cloud') }) }),
            ...(bk ? [share()] : [])
          ] }
        ],
        none: '', foot: [{ pre: 'How often I look, and how long I keep things:', label: 'see All settings', href: '__SET__' }]
      };
    }
    if (sec === 'areas') {
      const PAPERS = ['Mint', 'Sky', 'Butter', 'Lilac'], HEX = { Mint: '#CFF3DD', Sky: '#CFE6FF', Butter: '#FFEDB0', Lilac: '#E3D6FF' };
      const start = [
        { id: 'a1', name: 'Household', paper: 'Mint', n: 1284, about: 'Our family in Voorbeeld: Alex, Sam, Noor and Daan. Bills, school, the house and the car.',
          was: [{ by: 'Alex', at: '2 December, 14:05', text: 'Our family in Voorbeeld. Bills, school and the house.' }] },
        { id: 'a2', name: 'Business', paper: 'Sky', n: 214, about: 'Studio Vos Design, a one-person design studio. Invoices, costs and VAT every quarter.', was: [] }
      ];
      const list = F('areas') || start, def = F('def') || 'a1';
      const keep = (next, extra) => this.put({ f: { ...this.cur().f, areas: next, ...(extra || {}) } });
      const open = (sheet) => () => this.put({ sheet, f: { ...this.cur().f, why: null } });
      const shut = () => this.put({ sheet: null });
      const field = (k, label, value, hint, long) => ({ label, hint: hint || '', type: 'text', long: !!long, value: F('v:' + k) ?? value, edit: (e) => setF('v:' + k, e.target.value) });
      const nextPaper = PAPERS.find((p) => !list.some((a) => a.paper === p)) || 'Mint';
      const things = (n) => (n ? n.toLocaleString('nl-NL') + (n === 1 ? ' thing' : ' things') : 'Nothing in it yet');
      const sheetFor = (k) => {
        if (k === 'add') {
          const name = (F('v:new-name') ?? '').trim(), clash = list.some((a) => a.name.toLowerCase() === name.toLowerCase());
          const add = () => {
            if (!name || clash) return setF('why', !name ? 'Give the area a name.' : 'There is already an area called ' + name + '.');
            const id = 'a' + (list.length + 1) + name.length;
            this.put({ sheet: null, f: { ...this.cur().f, areas: [...list, { id, name, paper: nextPaper, n: 0, about: (F('v:new-about') ?? '').trim(), was: [], fresh: true }], 'v:new-name': '', 'v:new-about': '', why: null } });
          };
          return { title: 'Add an area', lines: ['A part of your life you want kept apart, like a club, a rental or a second business. Its paper will be ' + nextPaper + '.', ...(F('why') ? [F('why')] : [])],
            fields: [field('new-name', 'Name', ''), field('new-about', 'What this area is about', '', 'Who and what belongs here. I read this when I decide where mail and papers go.', true)],
            buttons: [{ label: 'Add it', primary: true, go: add }, { label: 'Cancel', go: shut }] };
        }
        if (k.startsWith('area:')) {
          const a = list.find((x) => x.id === k.slice(5));
          if (!a) return null;
          const isDef = a.id === def;
          const name = (F('v:name-' + a.id) ?? a.name).trim(), about = (F('v:about-' + a.id) ?? a.about).trim();
          const save = () => {
            if (!name || list.some((x) => x.id !== a.id && x.name.toLowerCase() === name.toLowerCase())) return setF('why', !name ? 'Give the area a name.' : 'There is already an area called ' + name + '.');
            const was = about !== a.about && a.about ? [{ by: 'Alex', at: 'just now', text: a.about }, ...a.was] : a.was;
            this.put({ sheet: null, f: { ...this.cur().f, areas: list.map((x) => (x.id === a.id ? { ...x, name, about, was } : x)), ['saved:' + a.id]: true, why: null } });
          };
          const remove = () => {
            if (isDef) return setF('why', a.name + ' is the default area, so it stays. Make another area the default first.');
            if (a.n) return setF('why', a.name + ' still holds ' + things(a.n) + '. Move them to another area first, then remove it.');
            this.put({ sheet: null, f: { ...this.cur().f, areas: list.filter((x) => x.id !== a.id), why: null } });
          };
          const paperRow = (p) => R({ id: 'pp-' + a.id + p, title: p, swatch: HEX[p], ...(a.paper === p ? { status: 'In use' } : { actLabel: 'Use this', act: () => keep(list.map((x) => (x.id === a.id ? { ...x, paper: p } : x))) }) });
          return { title: a.name, lines: [things(a.n) + (isDef ? '. The default area: what has no area goes here.' : '.'), ...(F('why') ? [F('why')] : [])],
            fields: [field('name-' + a.id, 'Name', a.name), field('about-' + a.id, 'What this area is about', a.about, 'Who and what belongs here. I read this when I decide where mail and papers go.', true)],
            groups: [{ name: 'Paper', rows: PAPERS.map(paperRow) },
              { name: 'Todos from mail', rows: [R({ id: 'tm-' + a.id, pills: ['Only clear requests', 'Every mail that needs you', 'Never'].map((v) => P(v, (F('todos:' + a.id) || 'Only clear requests') === v, () => setF('todos:' + a.id, v))) })] },
              { name: 'Earlier versions of what it is about', rows: a.was.map((w, i) => R({ id: 'w-' + a.id + i, title: w.text, meta: 'Written by ' + w.by + ' · ' + w.at })) }],
            buttons: [{ label: 'Save', primary: true, go: save },
              ...(isDef ? [] : [{ label: 'Make this the default', go: () => this.put({ sheet: null, f: { ...this.cur().f, def: a.id } }) }]),
              { label: 'Remove this area', go: remove }] };
        }
        return null;
      };
      return {
        intro: 'Your areas keep the parts of your life apart. Each has its own paper, and what you write about it helps me decide where mail and papers go.',
        filters: [],
        sheet: s.sheet ? sheetFor(s.sheet) : null, closeSheet: shut,
        groups: [
          { name: 'Your areas', rows: list.map((a) => R({ id: a.id, swatch: HEX[a.paper], title: a.name, line: a.about || 'Nothing written about it yet.', meta: a.paper + ' paper · ' + things(a.n),
            ...(a.id === def ? { status: 'Default' } : {}), ...(F('saved:' + a.id) ? { stampText: 'Saved' } : a.fresh ? { stampText: 'Added' } : {}), links: [B('Open', open('area:' + a.id))] }))
            .concat([R({ id: 'aadd', line: 'Another part of your life to keep apart.', actLabel: 'Add an area', act: open('add') })]) }
        ],
        none: '', foot: []
      };
    }
    if (sec === 'priv') {
      const { SV, model, ner, online } = this.ai(s.f);
      const svc = model ? SV[model.svc].name : 'the AI service';
      const open = (k) => () => this.put({ sheet: k }), shut = () => this.put({ sheet: null });
      // The egress log: what went out, never its text (CFG-012.c).
      const sent = [
        { id: 'p1', title: 'Sorting mail', meta: 'Today 08:12', detail: ['Sent at 08:12: sender, subject, text. ' + (ner ? '5' : '1') + ' names and numbers were hidden first.'] },
        { id: 'p2', title: 'Reading the facts from a paper', meta: 'Today 08:12', detail: ['Sent at 08:12: text. ' + (ner ? '4' : '1') + ' names and numbers were hidden first.'] },
        { id: 'p3', title: 'Finding what a mail asks of you', meta: 'Today 07:40', detail: ['Sent at 07:40: sender, subject, text. ' + (ner ? '2' : '0') + ' names and numbers were hidden first.'] }
      ].map((x) => ({ ...x, detail: [x.detail[0] + (F('rec') ? '' : ' I keep no copy of the text.')] }));
      // The recorder: the last calls with their text, in memory only.
      const RULE = 'A fixed rule', FINDER = 'The name finder', KNOWN = 'Something I already know';
      const calls = [
        { id: 'c1', title: 'Sorting mail', at: 'Today 09:52', facts: '1,3 seconds · 812 tokens in, 64 out · € 0,0009', sure: '94% sure',
          how: 'Decide in which folder this mail belongs. Answer with one category from the list and how sure you are. Say why in one short sentence.',
          text: '{\n  "sender": "[NAME_1]",\n  "subject": "Your bill for November",\n  "body": "Dear [NAME_2], the amount of [AMOUNT_1] will be taken from [IBAN_1]. [NAME_3] number 2026-118."\n}',
          back: '{\n  "category": "bill",\n  "reason": "A bill that is paid by itself.",\n  "confidence": 0.94\n}',
          hid: [['[NAME_1]', 'Example Energy', FINDER], ['[NAME_2]', 'Alex Jansen', FINDER], ['[NAME_3]', 'Invoice', FINDER], ['[AMOUNT_1]', '€ 142,10', FINDER], ['[IBAN_1]', 'NL91ABNA0417164300', RULE]] },
        { id: 'c2', title: 'Reading the facts from a paper', at: 'Today 09:49', facts: '4,8 seconds · 1.904 tokens in, 1.024 out · € 0,0057', sure: '', bad: 'I could not use this answer: it was cut off at the output limit.',
          how: 'Read the date, the sender, the amount and what the paper is about. Leave out what is not there.',
          text: '{\n  "text": "Garage Example. Service for [CAR_1] on 3 December. Total [AMOUNT_1]. For questions ask Noor at the desk."\n}',
          back: '{\n  "sender": "Garage Example",\n  "date": "2026-12-03",\n  "about": "Service, with a list of every part that was',
          hid: [['[CAR_1]', 'XX-99-ZZ', KNOWN], ['[AMOUNT_1]', '€ 318,00', FINDER]] },
        { id: 'c3', title: 'Answering your question', at: 'Today 09:45', facts: '2,1 seconds · 2.310 tokens in, 120 out · € 0,0029', sure: '88% sure',
          how: 'Answer the question with what is in the context. Name the source of every fact.',
          text: '{\n  "question": "When does the passport of [PERSON_1] run out?"\n}',
          back: '{\n  "reply": "The passport of [PERSON_1] runs out on 14 March 2027.",\n  "confidence": 0.88\n}',
          hid: [['[PERSON_1]', 'Sam Jansen', KNOWN]] }
      ];
      const fill = (c, t) => c.hid.reduce((x, h) => x.split(h[0]).join(h[1]), t);
      const callSheet = (c) => {
        const names = online || F('try:' + c.id), shown = (h) => (!ner && h[2] === FINDER ? null : h), hid = names ? c.hid.filter(shown) : [];
        const segs = (t) => {
          let x = t; c.hid.filter((h) => !hid.includes(h)).forEach((h) => { x = x.split(h[0]).join(h[1]); });
          return x.split(/(\[[A-Z]+_\d+\])/).filter(Boolean).map((part) => {
            const h = hid.find((y) => y[0] === part), k = 'see:' + c.id + part, on = !!F(k);
            return { text: h && on ? h[1] : part, isMark: !!h, isText: !h, on, say: h ? (on ? 'Show ' + h[0] + ' again' : 'Show what ' + h[0] + ' stands for') : '', flip: () => setF(k, !on) };
          });
        };
        const mine = !online && F('try:' + c.id);
        return { title: c.title, lines: [c.at + ', with ' + (model ? model.name : 'no model') + (online ? ' at ' + svc : ' on this computer') + '.', (online ? c.facts : c.facts.replace(/ · €.*/, '')) + (c.sure ? ' · ' + c.sure : '')],
          groups: [
            { name: mine ? 'What an online service would see' : 'What was sent', rows: [
              R({ id: 'ci', title: 'What I asked for', links: [B(F('how:' + c.id) ? 'Close' : 'Show the instructions', () => setF('how:' + c.id, !F('how:' + c.id)))], line: F('how:' + c.id) ? c.how : '' }),
              R({ id: 'ct', title: 'The text', line: hid.length ? 'Press a marked word to see what it stands for.' : '', segs: segs(c.text) }),
              ...(online ? [] : [R({ id: 'cl', line: mine ? 'A try-out on this computer. Nothing was sent.' : 'Nothing was hidden, because this model is on this computer.', links: [B(mine ? 'Show what was really sent' : 'Try the name hiding', () => setF('try:' + c.id, !mine))] })])
            ] },
            { name: 'What came back', rows: [R({ id: 'cb', line: c.bad || '', segs: segs(online ? c.back : fill(c, c.back)) })] },
            { name: 'What was hidden', rows: hid.map((h) => R({ id: 'h' + h[0], title: h[1], line: 'Sent as ' + h[0], status: h[2] })) }
          ], buttons: [], foot: online && ner ? 'A name I missed still stands in the text above. I cannot point at it myself.' : '' };
      };
      const asks = { title: 'Record AI calls', lines: [
          'For 24 hours I keep the text of the last 50 calls: what I sent, with the real names beside it, and what came back.',
          'I keep it in memory only. It is not in the backup or in any log. It is gone when the 24 hours are over, when you stop, and when I restart.',
          'Everyone who can log in here can look inside. A chat question shows only to the person who asked it.'],
        buttons: [{ label: 'Record for 24 hours', primary: true, go: () => this.put({ sheet: null, f: { ...this.cur().f, rec: true } }) }, { label: 'Cancel', go: shut }] };
      const one = calls.find((c) => 'call:' + c.id === s.sheet);
      const rec = F('rec')
        ? [R({ id: 'rec', title: 'Recording AI calls', line: 'Turned on by Alex. It stops tomorrow at 09:40 and the text is deleted then.', status: 'On', links: [B('Stop and delete', () => setF('rec', false))] }),
          ...(F('norec') ? [R({ id: 'rec0', line: 'No calls yet. They show up here as I work.' })] : calls.map((c) => R({ id: c.id, title: c.title, meta: c.at + (c.sure ? ' · ' + c.sure : ''), ...(c.bad ? { status: 'Not usable', warn: true } : {}), links: [B('Look inside', open('call:' + c.id))] }))), ...(F('norec') ? [] : [R({ id: 'recmore', links: [B('Show the 21 before these', () => {})] })])]
        : [R({ id: 'rec', title: 'Record AI calls', line: 'Off. Turn it on for a day to see exactly what a service gets, what I hid and what it answers.', actLabel: 'Record for a day', act: open('rec') })];
      const does = [['Sorting mail', '412 answers, 2 not usable, 31 unsure', '1,3 seconds · € 0,37'], ['Finding what a mail asks of you', '96 answers, 1 not usable, 12 unsure', '1,9 seconds · € 0,22'], ['Reading the facts from a paper', '58 answers, 7 not usable, 9 unsure', '4,6 seconds · € 0,31'], ['Answering your questions', '24 answers, all usable, 2 unsure', '2,2 seconds · € 0,07']];
      const toConn = (sheet) => () => this.put({ sec: 'conn', sheet: sheet || null, flip: s.flip + 1 });
      return {
        intro: 'What leaves this computer, and what it costs. The rest stays here.',
        filters: [],
        groups: [
          { name: 'This month', rows: [R({ id: 'p0', title: '€ 3,12 of € 10 spent on AI', line: 'Mostly on reading mail. At this pace it will be about € 4,60 by the end of the month. At € 10 I stop and tell you on Today.', links: [B('Change the limit in Connections', toConn('cost'))] })] },
          { name: 'Before anything is sent', rows: [
            R({ id: 'pmm', title: model ? 'The AI model is ' + model.name + (online ? ', online at ' + svc : ', on this computer') : 'No AI model yet', line: !model ? 'Nothing is sent until you choose one.' : online ? 'Choose a model on this computer, and nothing leaves at all.' : 'Nothing it reads leaves this computer.', links: [B('Choose another model', toConn('model'))] }),
            R({ id: 'pm', title: 'Hiding names and numbers', line: ner ? svc + ' sees [PERSON 1] and [AMOUNT 1], not the real thing. I put them back when the answer comes in.' : 'Off. ' + svc + ' sees real names, addresses and amounts. IBANs and other ID numbers are always hidden.', status: ner ? 'On' : 'Off', warn: !ner && online, links: [B('Change in Connections', toConn())] })
          ] },
          { name: 'Look inside AI calls', rows: rec },
          { name: 'How ' + (model ? model.name : 'the model') + ' does, the last 30 days', rows: model ? does.map((d, i) => R({ id: 'do' + i, title: d[0], line: d[1], meta: 'Usually ' + (online ? d[2] : d[2].replace(/ · €.*/, '')) })) : [] },
          { name: 'What was sent last', rows: online ? sent.map((x) => R({ ...x, links: [more(x.id, 'Show what was sent')] })) : [R({ id: 'p9', line: 'Nothing since you chose a model on this computer.' })] },
          { name: 'What never leaves', rows: [
            R({ id: 'p4', title: 'Passwords and keys' }), R({ id: 'p5', title: 'The papers themselves', line: 'Only the text I read from a page is sent' + (ner ? ', with names and numbers hidden.' : '.') }), R({ id: 'p6', title: 'Your bank statements', line: 'I work these out on this computer.' })
          ] },
          { name: 'Yours to take or remove', rows: [
            R({ id: 'p7', title: 'A copy of everything', line: 'All mail summaries, papers, payments and what I know, as files you can open without me.', ...acting('copy', 'Make a copy', 'Ready') }),
            R({ id: 'p8', title: 'Delete everything', line: 'Removes all of it from this computer. Your mail stays in your mailbox.', status: 'Asks twice' })
          ] }
        ],
        none: '', foot: [], sheet: s.sheet === 'rec' ? asks : one ? callSheet(one) : null, closeSheet: shut
      };
    }
    if (sec === 'reg') {
      const lang = F('lang') || 'English', clock = F('clock') || '24-hour';
      const P2 = (k, v, label) => { const now = F(k) || (k === 'lang' ? 'English' : '24-hour'); return P(label || v, now === v, () => setF(k, v)); };
      const at = clock === '24-hour' ? '13:30' : '1:30 PM';
      return {
        intro: 'How autodo speaks and shows dates and times. These count for everyone who logs in on this computer.',
        filters: [],
        groups: [
          { name: 'Language', rows: [R({ id: 'rl', title: 'Language', line: lang === 'English' ? 'Every screen, the morning report, and what I write and ask the AI in. A Dutch mail is still read as Dutch.' : 'Elk scherm, het ochtendverslag, en waarin ik schrijf en de AI vraag. Een Engelse mail lees ik nog steeds als Engels.', pills: [P2('lang', 'English'), P2('lang', 'Nederlands')] })] },
          { name: 'Time', rows: [R({ id: 'rt', title: 'Time format', line: 'A todo that comes back tomorrow at ' + at + '. Used on every screen.', pills: [P2('clock', '24-hour', '24-hour, 13:30'), P2('clock', '12-hour', '12-hour, 1:30 PM')] })] }
        ],
        none: '', foot: []
      };
    }
    if (sec === 'me') {
      const open = (sheet) => () => this.put({ sheet });
      const shut = () => this.put({ sheet: null });
      const field = (k, label, value, hint, type) => ({ label, hint: hint || '', type: type || 'text', value: F('v:' + k) ?? value, edit: (e) => setF('v:' + k, e.target.value) });
      const done = (k) => () => this.put({ sheet: null, f: { ...this.cur().f, [k]: true } });
      const name = F('v:name') || 'Alex', pic = F('pic') ?? true;
      const keys = ['pk1', 'pk2', 'pk3'].filter((k) => !F('x:' + k)).length + (F('pkadd') === 'done' ? 1 : 0);
      const sheets = {
        name: { title: 'Your name', lines: ['How I call you, and how the others see you here.'], fields: [field('name', 'Name', 'Alex')], buttons: [{ label: 'Save', go: done('savedName'), primary: true }] },
        pic: { title: 'Your picture', lines: ['A square photo works best. It stays on this computer, locked like everything else.'], fields: [field('picf', 'Photo', '', 'JPEG, PNG or WebP, up to 5 MB', 'file')], buttons: [{ label: 'Use this picture', go: () => this.put({ sheet: null, f: { ...this.cur().f, pic: true } }), primary: true }] },
        phone: { title: 'Add a phone', qr: true, lines: ['Install the autodo app from Google Play, open it and choose Scan the code. Point it at this code.', 'The code holds this address and its certificate, and works for 5 minutes. Then log in on the phone, and add a passkey there.'], buttons: [{ label: 'Done', go: done('phoneAdded'), primary: true }] },
        phoneGone: { title: 'Remove Pixel 8', lines: ['It gets no notifications any more. You can turn them on again in the app, under This phone.', 'Did you lose this phone? Then also remove its passkey under Your passkeys, so nobody can log in with it.'], buttons: [{ label: 'Remove it', go: done('x:ph1'), primary: true }] },
        pw: { title: 'Change your password', lines: ['At least 12 characters. Your passkeys keep working, and you stay logged in here.'], fields: [field('pw1', 'New password', '', '', 'password'), field('pw2', 'The new password again', '', '', 'password')], buttons: [{ label: 'Change it', go: done('savedPw'), primary: true }] }
      };
      return {
        intro: 'You, as autodo knows you: your name, your picture, how autodo looks for you and how you log in.',
        filters: [],
        sheet: s.sheet && sheets[s.sheet] ? sheets[s.sheet] : null, closeSheet: shut,
        groups: [
          { name: 'You', rows: [
            R({ id: 'me1', big: true, face: name[0], photo: !!pic, title: name, line: 'Logs in as alex.', ...(F('savedName') ? { stampText: 'Saved' } : {}), links: [B('Change your name', open('name')), B(pic ? 'Change the picture' : 'Add a picture', open('pic')), ...(pic ? [B('Remove the picture', () => setF('pic', false))] : [])] })
          ] },
          { name: 'Look', rows: [
            R({ id: 'lk1', title: 'Night shift', line: 'The dark version of the page.', pills: ['Follow this device', 'Always', 'Never'].map((v) => P(v, (F('night') || 'Follow this device') === v, () => setF('night', v))) }),
            R({ id: 'lk2', title: 'Text size', line: 'Large makes everything a step bigger.', pills: ['Normal', 'Large'].map((v) => P(v, (F('size') || 'Normal') === v, () => setF('size', v))) }),
            R({ id: 'lk3', title: 'Things move when they change', line: 'Off keeps the page still.', pills: ['On', 'Off'].map((v) => P(v, (F('motion') || 'On') === v, () => setF('motion', v))) })
          ] },
          { name: 'Password', rows: [
            R({ id: 'me2', title: 'Your password', line: 'The backup for your passkeys. It always works, also at a new address.', meta: 'Changed 2 December', ...(F('savedPw') ? { stampText: 'Changed' } : {}), links: [B('Change your password', open('pw'))] })
          ] },
          { name: 'Your passkeys', rows: [
            R({ id: 'pk1', title: 'MacBook · iCloud Keychain', line: 'For autodo-home.local. Added 2 December, last used today.', ...gone('pk1', 'Remove', 'Removed') }),
            R({ id: 'pk2', title: 'Pixel 9 · Google Password Manager', line: 'For autodo-home.local. Added 5 December, last used yesterday.', ...gone('pk2', 'Remove', 'Removed') }),
            R({ id: 'pk3', title: 'Old laptop · Windows Hello', line: 'For autodo.local, an address I am no longer opened at. Added 1 November, last used 20 November.', status: 'Not in use', ...gone('pk3', 'Remove', 'Removed') }),
            R({ id: 'pkadd', line: 'Log in on this device with your fingerprint, face or screen lock. ' + (keys ? 'You have ' + keys + ' in use.' : 'You have none yet.'), ...acting('pkadd', 'Add a passkey on this device', 'Added') })
          ] },
          { name: 'Your phones', rows: [
            R({ id: 'ph1', title: 'Pixel 8', line: 'Gets notifications since 2 December. Last asked for news 9 December at 09:45.', ...(F('x:ph1') ? gone('ph1', 'Remove', 'Removed') : { links: [B('Remove', open('phoneGone'))] }) }),
            R({ id: 'phadd', line: 'Use autodo on your phone with the autodo app. Its notifications tell you when something needs you.', ...(F('phoneAdded') ? { stampText: 'Added' } : { actLabel: 'Add a phone', act: open('phone') }) })
          ] },
          { name: '', rows: [R({ id: 'me9', line: 'Done for now on this device?', links: [A('Log out', 'LogInWide.dc.html')] })] }
        ],
        none: '', foot: []
      };
    }
    const upd = F('update'), rs = F('restart');
    // A newer version (#540). `up` says how this page can update: 'launcher' on the computer autodo runs on, 'nas' with
    // the nightly task, 'steps' anywhere else, 'back' after an update that didn't start.
    const up = s.up, wait = F('up');
    const news = B("What's new", () => setF('o:m4', !F('o:m4')));
    const V = (o) => R({ id: 'm4', title: 'autodo 0.9.2', detail: ['New: buttons on the steps of a todo.', 'Better: opening a paper is faster.', 'Fixed: a mail with two dates made two events.'], ...o });
    const steps = ['On the computer I run on, open a terminal and type: autodo upgrade', 'On a Synology NAS: open Container Manager, Project, autodo, then Action, Stop, and after that Action, Build.'];
    const version = up === 'launcher'
      ? wait === 'busy'
        ? V({ line: 'Your browser asks to open autodo. Allow it, and answer y in the window that opens. This page comes back by itself.', status: 'Waiting for the window…', busy: true, links: [B('Try again', () => {}), B('Stop waiting', () => setF('up', null))] })
        : V({ line: 'Version 0.9.3 is out. I can update now, and then you log in again.', actLabel: 'Update', act: () => setF('up', 'busy'), links: [news] })
      : up === 'nas'
        ? wait === 'tonight'
          ? V({ line: 'I update to version 0.9.3 tonight. Then you log in again.', status: 'Tonight', links: [B("Don't update", () => setF('up', null)), news] })
          : V({ line: 'Version 0.9.3 is out. I can update tonight, and then you log in again.', actLabel: 'Update tonight', act: () => setF('up', 'tonight'), links: [news] })
        : up === 'back'
          ? V({ line: "Last night I tried version 0.9.3, but it didn't start. I went back to 0.9.2, and nothing is lost.", status: 'Not updated', warn: true, actLabel: 'Try again tonight', act: () => this.put({ up: 'nas', f: { ...s.f, up: 'tonight' } }) })
          : up === 'steps'
            ? V({ line: 'Version 0.9.3 is out. You update me on the computer I run on.', detail: steps, links: [B(F('o:m4') ? 'Close' : 'Show me how', () => setF('o:m4', !F('o:m4')))] })
            : R({ id: 'm4', title: 'autodo 0.9.2', line: upd === 'done' ? 'Checked just now. There is nothing newer.' : 'Checked this morning. There is nothing newer.', ...(upd === 'busy' ? { status: 'Looking…', busy: true } : upd === 'done' ? { stampText: 'Up to date' } : { actLabel: 'Check now', act: work('update') }) });
    return {
      intro: 'The computer autodo runs on, and how it is doing.',
      filters: [],
      groups: [
        { name: 'Where I live', rows: [
          R({ id: 'm1', title: 'autodo-home', line: 'The name of this computer on your network.' }),
          R({ id: 'm2', title: 'https://autodo-home.local', line: 'Open me at this address. It works at home, not from outside.', status: 'Home only' }),
          R({ id: 'm3', title: 'The lock on the address', line: 'The certificate is valid until 14 March 2027. I renew it myself.', status: 'Fine' })
        ] },
        { name: 'Version', rows: [version] },
        { name: 'Who can log in', rows: [
          R({ id: 'u1', face: 'A', photo: true, title: 'Alex', line: 'Logs in as alex. A password and 2 passkeys.', links: [A('Open your profile', '__PROFILE__')] }),
          R({ id: 'u2', face: 'S', title: 'Sam', line: 'Logs in as sam. A password and 1 passkey.', links: [B('Set a new password', () => {}), B('Remove', () => {})] }),
          R({ id: 'uadd', line: 'Someone else who uses autodo with you.', actLabel: 'Add a login', act: () => {} })
        ] },
        { name: 'How I am doing', rows: [
          R({ id: 'm5', title: 'Reading mail', meta: 'Last run 4 minutes ago', status: 'Fine' }),
          R({ id: 'm6', title: 'Reading papers', meta: 'Last run today 08:12', status: 'Fine' }),
          R({ id: 'm7', title: 'The morning report', meta: 'Made today at 06:30', status: 'Fine' }),
          R({ id: 'm8', title: 'Room on the disk', line: '41 GB free of 120 GB. Your papers take 2,1 GB.', status: 'Fine' })
        ] },
        { name: 'If something is stuck', rows: [
          R({ id: 'm9', title: 'Restart autodo', line: rs === 'ask' ? 'I will be away for about a minute. Nothing is lost.' : 'Running since 2 December.', ...(rs === 'busy' ? { status: 'Back in a moment…', busy: true } : rs === 'done' ? { stampText: 'Running' } : rs === 'ask' ? { actLabel: 'Yes, restart', act: work('restart', 2200), links: [B('No, leave it', () => setF('restart', null))] } : { links: [B('Restart', () => setF('restart', 'ask'))] }) }),
          R({ id: 'm10', title: 'A report for whoever helps you', line: 'What happened in the last day, without names, amounts or mail.', ...acting('diag', 'Make the report', 'Ready') })
        ] }
      ],
      none: '', foot: []
    };
  }
  // ---- the AI part of Connections: services you connected, the one model, searching by meaning, hiding names
  ai(f) {
    const fresh = (this.props.connections ?? 'Set up') === 'Just started';
    const SV = {
      anthropic: { name: 'Anthropic', online: true, how: 'key', page: 'https://platform.claude.com/settings/keys', pageName: 'Anthropic\'s key page', start: 'sk-ant-', why: 'Anthropic does not let other apps sign in with your Claude account, so this takes a key.' },
      openai: { name: 'OpenAI', online: true, how: 'key', page: 'https://platform.openai.com/api-keys', pageName: 'OpenAI\'s key page', start: 'sk-', why: 'This takes a key from your OpenAI account.' },
      or: { name: 'OpenRouter', online: true, how: 'signin', why: 'Sign in on OpenRouter\'s page and come back. Many models, from Claude to Llama, each with its price.' },
      lms: { name: 'LM Studio', online: false, how: 'look', why: 'Free, and nothing leaves this computer. Slower, and it needs a strong computer.' }
    };
    const MS = [
      { id: 'haiku', name: 'Claude Haiku 5.5', svc: 'anthropic', price: '€ 0,95 per million words read' },
      { id: 'sonnet', name: 'Claude Sonnet 5.5', svc: 'anthropic', price: '€ 2,85 per million words read' },
      { id: 'opus', name: 'Claude Opus 5.5', svc: 'anthropic', price: '€ 4,75 per million words read' },
      { id: 'gpt-mini', name: 'GPT-5 mini', svc: 'openai', price: '€ 0,25 per million words read' },
      { id: 'gpt', name: 'GPT-5', svc: 'openai', price: '€ 1,20 per million words read' },
      { id: 'or-haiku', name: 'Claude Haiku 5.5', svc: 'or', price: '€ 1,00 per million words read' },
      { id: 'or-llama', name: 'Llama 4 Maverick', svc: 'or', price: '€ 0,20 per million words read' },
      { id: 'or-mistral', name: 'Mistral Medium 3', svc: 'or', price: '€ 0,40 per million words read' },
      { id: 'qwen', name: 'Qwen 3.5', svc: 'lms', price: 'Free', note: 'Ready to use' },
      { id: 'gemma', name: 'Gemma 3', svc: 'lms', price: 'Free', note: 'LM Studio starts it the first time I use it' },
      { id: 'nomic', name: 'nomic-embed', svc: 'lms', price: 'Free', search: true, note: 'Ready to use' }
    ];
    const has = (k) => !f['x:' + k] && (f['svc:' + k] === 'done' || (!fresh && (k === 'anthropic' || k === 'lms')));
    const pickable = (m) => !!m && has(m.svc);
    const model = MS.find((m) => m.id === (f.model ?? (fresh ? '' : 'haiku')));
    const emb = MS.find((m) => m.id === (f.emb ?? (fresh ? '' : 'nomic')));
    const useModel = pickable(model) ? model : null, useEmb = pickable(emb) ? emb : null;
    const online = !!useModel && SV[useModel.svc].online;
    return { fresh, SV, MS, has, model: useModel, emb: useEmb, embOn: !!useEmb, ner: f.ner !== false, online,
      where: (m) => (SV[m.svc].online ? 'online, at ' + SV[m.svc].name : 'on this computer, through LM Studio') };
  }
  cur() { return { sec: '__START__', dial: 1, ov: {}, flip: 0, f: {}, ...__STATE__, _view: this.props.view, ...(this.state && this.state._view === this.props.view ? this.state : {}) }; }
  put(patch) { this.setState({ ...this.cur(), ...patch }); }
  renderVals() {
    const s = this.cur();
    const night = s.f.night === 'Always' || (s.f.night !== 'Never' && (this.props.nightShift ?? false));
    const bg = night ? '#121750' : '#FFF6F7', ink = night ? '#FFDDE4' : '#1F2DBA', soft = night ? '#1C2370' : '#FFDDE4';
    const dials = ['I always ask first', 'I act when I am sure', 'I act whenever I can'];
    const says = ['I ask before I file, match or label anything. You decide every time.', 'I do what can be undone and tell you after. Where I am less sure, I ask first.', 'I do everything that can be undone and tell you after, also where I am less sure.'];
    const base = (k) => (s.dial === 0 ? 'ask' : s.dial === 2 ? 'do' : k.sure === false ? 'ask' : 'do');
    const kinds = this.kinds();
    const level = (k) => s.ov[k.id] || base(k);
    const row = (k) => {
      const lv = level(k), changed = !!s.ov[k.id] && s.ov[k.id] !== base(k);
      const set = (v) => () => { const ov = { ...s.ov }; if (v === base(k)) delete ov[k.id]; else ov[k.id] = v; this.put({ ov }); };
      const opt = (v, label) => ({ label, on: lv === v, bg: lv === v ? ink : 'transparent', fg: lv === v ? bg : ink, pick: set(v) });
      return { name: k.name, help: k.help || '', key: k.id, isLocked: !!k.lock, isFree: !k.lock, lock: k.lock || '', why: k.why || '', changed, reset: set(base(k)), opts: [opt('ask', 'I ask first'), opt('do', 'I do it, then tell you')] };
    };
    const groups = ['Mail', 'Papers', 'Money'].map((g) => { const rows = kinds.filter((k) => k.g === g).map(row); return { name: g, rows: rows.map((r, i) => ({ ...r, rule: i === rows.length - 1 ? '0' : '1px solid ' + ink })) }; });
    const free = kinds.filter((k) => !k.lock);
    const nDo = free.filter((k) => level(k) === 'do').length, nLock = kinds.filter((k) => k.lock).length;
    const nChanged = free.filter((k) => s.ov[k.id] && s.ov[k.id] !== base(k)).length;
    const mayState = dials[s.dial] + '. ' + nDo + ' kinds I do without asking, for ' + (free.length - nDo) + ' I ask first, ' + nLock + ' are fixed.';
    const A = this.ai(s.f);
    const aiState = { conn: '3 mailboxes, ' + (A.model ? A.model.name + ' for AI' : 'no AI model yet') + ', backup made at 03:00. Two mailboxes need you.',
      reg: (s.f.lang || 'English') + ', ' + (s.f.clock || '24-hour') + ' time. For everyone on this computer.',
      priv: '€ 3,12 spent on AI this month. ' + (!A.online ? 'Nothing leaves this computer.' : A.ner ? 'Names and numbers are hidden first.' : 'Names are sent as they are.') + (s.f.rec ? ' Recording AI calls until tomorrow.' : '') };
    const sec = this.sections().map((x) => ({ ...x, state: x.id === 'may' ? mayState : aiState[x.id] || x.state }));
    const cur = [...sec, { id: 'me', name: 'Your profile', state: '' }].find((x) => x.id === s.sec);  // Your profile is a page of its own (UIX-027)
    const stamp = night ? '#FF9A90' : '#C2271D';
    const rv = cur && !['may', 'set'].includes(s.sec) ? this.rowsFor(s, ink, stamp, bg) : { intro: '', filters: [], groups: [], foot: [], none: '' };
    // The last row has no line under it: the next group's own line follows (no double lines).
    const ruled = (g) => ({ ...g, hasName: !!g.name, rows: g.rows.map((r, i) => ({ ...r, rule: i === g.rows.length - 1 ? '0' : '1px solid ' + ink })) });
    const rgroups = rv.groups.filter((g) => g.rows.length).map(ruled);
    return {
      hasSheet: !!rv.sheet, sheetTitle: rv.sheet ? rv.sheet.title : '', closeSheet: rv.closeSheet || null,
      sheetLines: rv.sheet ? (rv.sheet.lines || []).map((text) => ({ text })) : [], sheetHasCode: !!(rv.sheet && rv.sheet.code), sheetHasQr: !!(rv.sheet && rv.sheet.qr), sheetCode: rv.sheet ? rv.sheet.code || '' : '',
      sheetFields: rv.sheet ? (rv.sheet.fields || []).map((x) => ({ ...x, isLong: !!x.long, isShort: !x.long })) : [], sheetGroups: rv.sheet ? (rv.sheet.groups || []).filter((g) => g.rows.length).map(ruled) : [],
      sheetLinks: rv.sheet ? rv.sheet.links || [] : [], sheetHasFoot: !!(rv.sheet && rv.sheet.foot), sheetFoot: rv.sheet ? rv.sheet.foot || '' : '', sheetButtons: rv.sheet ? [...(rv.sheet.buttons || []), ...(rv.sheet.back ? [rv.sheet.back] : [])].map((b) => ({ ...b, isPrimary: !!b.primary, isLink: !b.primary })) : [],
      hasTell: false, tell: '', intro: rv.intro, filters: rv.filters, foot: rv.foot, none: rv.none, typeTell: rv.typeTell, tellKey: rv.tellKey, remember: rv.remember, tellOp: rv.tellOp, ...(rv.hasTell ? { hasTell: true, tell: rv.tell } : {}), rgroups, noRows: rgroups.length === 0, stamp,
      bg, ink, soft, hlText: night ? '#FFF04D' : '#1F2DBA', hl: night ? '#3B45C4' : '#FFF04D', act: night ? '#FFDDE4' : '#1F2DBA', actText: night ? '#1C2370' : '#FFF6F7', iconLine: night ? '#FFF04D' : 'currentColor', iconOp: night ? '0' : '1', solidLine: night ? 'currentColor' : '#FFF04D', solidOp: night ? '1' : '0',
      sections: sec.map((x, i) => ({ isLink: x.id === 'set', isBtn: x.id !== 'set', href: '__SET__', name: x.name, state: x.state, on: s.sec === x.id, navBg: s.sec === x.id ? ink : 'transparent', navFg: s.sec === x.id ? bg : ink, line: i ? '1px solid ' + ink : '0', open: () => this.put({ sec: x.id, sheet: null, flip: s.flip + 1 }) })),
      isHome: !cur, isMay: s.sec === 'may', isSet: s.sec === 'set', isRows: !!cur && !['may', 'set'].includes(s.sec),
      secName: cur ? cur.name : '', secState: cur ? cur.state : '', home: () => this.put({ sec: null, flip: s.flip + 1 }), viewCls: s.flip % 2 ? 'a-in' : 'a-in2',
      dials: dials.map((label, i) => ({ label, on: s.dial === i, bg: s.dial === i ? ink : 'transparent', fg: s.dial === i ? bg : ink, pick: () => this.put({ dial: i }) })),
      dialSays: says[s.dial], groups, hasChanged: nChanged > 0, changedLine: nChanged + (nChanged === 1 ? ' kind is' : ' kinds are') + ' set by hand.', resetAll: () => this.put({ ov: {} })
    };
  }
}
