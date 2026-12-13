class Component extends DCLogic {
  kinds() {
    // sure: false = a kind where autodo is more often unsure, so "Mostly" still asks
    return [
      { g: 'Mail', id: 'mail.file', name: 'File a mail in a folder', help: 'Moves it out of your inbox. Put it back from the receipt.' },
      { g: 'Mail', id: 'mail.read', name: 'Mark a mail as read', help: 'Only for mail that is put away.' },
      { g: 'Mail', id: 'mail.card', name: 'Make a card on Today from a mail', help: 'When a mail asks something of you.', sure: false },
      { g: 'Mail', id: 'mail.unsub', name: 'Unsubscribe from a newsletter', lock: 'I always ask', why: 'It tells the sender something, and that cannot be taken back.' },
      { g: 'Mail', id: 'mail.send', name: 'Send a reply', lock: 'I always ask', why: 'I write the draft. You send it.' },
      { g: 'Papers', id: 'paper.file', name: 'File a paper in a folder', help: 'Put it back from the receipt.' },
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
      { id: 'did', name: 'What I did', state: '38 things since yesterday. Nothing was put back.' },
      { id: 'may', name: 'What I may do', state: '' },
      { id: 'know', name: 'What I know', state: '212 facts and 18 rules. 2 learned this week.' },
      { id: 'conn', name: 'Connections', state: '2 mailboxes, 2 AI models, backup made at 03:00. One mailbox needs you.' },
      { id: 'priv', name: 'Privacy', state: '€ 3,12 spent on AI this month. Names and numbers are masked first.' },
      { id: 'comp', name: 'This computer', state: 'autodo-home, version 0.9.2. Up to date.' },
      { id: 'set', name: 'Settings', state: '3 settings differ from how they came.' }
    ];
  }
  // ---- the five sections that are lists of rows: What I did, What I know, Connections, Privacy, This computer
  rowsFor(s, ink, stamp, bg) {
    const F = (k) => s.f[k], setF = (k, v) => this.put({ f: { ...this.cur().f, [k]: v } });
    const work = (k, ms) => () => { setF(k, 'busy'); setTimeout(() => setF(k, 'done'), ms || 1400); };
    const acting = (k, label, done) => (F(k) === 'busy' ? { status: 'Working…', busy: true } : F(k) === 'done' ? { stampText: done } : { actLabel: label, act: work(k) });
    const B = (label, go) => ({ label, go, isBtn: true, isA: false, href: '' }), A = (label, href) => ({ label, href, isA: true, isBtn: false });
    const more = (id, label) => B(F('o:' + id) ? 'Close' : label, () => setF('o:' + id, !F('o:' + id)));
    const R = (o) => {
      const open = !!F('o:' + o.id);
      return { title: '', line: '', meta: '', status: '', stampText: '', actLabel: '', act: null, links: [], strike: 'none', op: 1, ...o,
        hasTitle: !!o.title, hasLine: !!o.line, hasMeta: !!o.meta, hasForm: !!o.form, form: o.form || [], saveLabel: o.saveLabel || 'Save', save: o.save || null, hasStatus: !!o.status, statusColor: o.warn ? stamp : ink, blink: o.busy ? 'a-blink' : '', hasStamp: !!o.stampText, hasAct: !!o.actLabel,
        isOpen: (open || !!o.shown) && !!(o.detail || o.mono), detail: (o.detail || []).map((text) => ({ text })), hasMono: !!o.mono, mono: o.mono || '', hasLinks: (o.links || []).length > 0 };
    };
    const P = (label, on, pick) => ({ label, on, bg: on ? ink : 'transparent', fg: on ? bg : ink, pick });
    const gone = (id, doLabel, stampText) => (F('x:' + id) ? { strike: 'line-through', op: 0.6, stampText, links: [B('Undo', () => setF('x:' + id, false))] } : { links: [B(doLabel, () => setF('x:' + id, true))] });
    const sec = s.sec;
    if (sec === 'did') {
      const all = [
        { id: 'd1', day: 'Today', t: '08:12', place: 'Mail', own: true, text: 'Filed "Your bill for November" from Eneco under Bills, Energy.', why: 'A rule you confirmed on 3 November: mail from Eneco with a bill goes to Bills, Energy.' },
        { id: 'd2', day: 'Today', t: '08:12', place: 'Papers', own: true, text: 'Read the bill: € 142,10, to be paid by 22 December.', why: 'I read the amount and the dates from every paper I file. You can correct them on the paper.' },
        { id: 'd3', day: 'Today', t: '08:13', place: 'Money', own: true, text: 'Matched the payment of € 142,10 to that bill.', why: 'The amount is the same and the reference on the payment is on the bill.' },
        { id: 'd4', day: 'Today', t: '07:52', place: 'Mail', own: false, text: 'Made a card on Today from "School trip: reply by Friday".', why: 'The mail asks for a reply before a date. I asked at 07:40 and you said yes at 07:52.' },
        { id: 'd5', day: 'Today', t: '07:31', place: 'Mail', own: true, text: 'Put 14 newsletters in Newsletters.', why: 'They ask nothing of you, and you have not opened mail from these senders in three months.' },
        { id: 'd6', day: 'Yesterday', t: '16:05', place: 'Papers', own: false, text: 'Renamed "scan_0042.pdf" to "2026-12-07 Parking permit".', why: 'I was not sure about the name, so I asked. The original name is kept.' },
        { id: 'd7', day: 'Yesterday', t: '11:20', place: 'Money', own: false, text: 'Marked the payment from Studio Vos as Business.', why: 'It changes your VAT, so I always ask at this level. You said yes.' },
        { id: 'd8', day: 'Yesterday', t: '09:02', place: 'Mail', own: true, text: 'Marked 6 mails that were put away as read.', why: 'Mail that is put away does not need to stay unread.' }
      ];
      const place = s.dp || 'Everything', how = s.dh || 'Either';
      const rows = all.filter((d) => (place === 'Everything' || d.place === place) && (how === 'Either' || (how === 'On my own') === d.own));
      return {
        intro: 'Everything I did, newest first, with the reason. The receipt is the short version of this.',
        filters: [
          { label: 'Where', opts: ['Everything', 'Mail', 'Papers', 'Money'].map((l) => P(l, place === l, () => this.put({ dp: l }))) },
          { label: 'How', opts: ['Either', 'On my own', 'After asking'].map((l) => P(l, how === l, () => this.put({ dh: l }))) }
        ],
        groups: [...new Set(rows.map((d) => d.day))].map((day) => ({ name: day, rows: rows.filter((d) => d.day === day).map((d) => { const g = gone(d.id, 'Put it back', 'Put back'); return R({ id: d.id, title: d.text, meta: d.t + ' · ' + d.place + ' · ' + (d.own ? 'on my own' : 'after asking'), detail: [d.why], ...g, links: [more(d.id, 'Why?'), ...g.links] }); }) })),
        none: 'Nothing like that since yesterday.', foot: [{ pre: 'Only want what was put away?', label: 'Open the receipt', href: '__REC__' }]
      };
    }
    if (sec === 'know') {
      const tab = s.kt || 'People and things';
      const people = [
        { id: 'k1', title: 'Eneco', line: 'Energy supplier · Household', meta: '3 papers · 12 mails · 12 payments', detail: ['Sends a bill around the 1st of each month. It is paid by direct debit around the 8th.', 'The contract runs until 31 December 2026.'] },
        { id: 'k2', title: 'Noor', line: 'Your daughter · Household', meta: '2 papers · 9 mails', detail: ['Goes to De Regenboog, group 6. Mail from the school is about her.', 'Swimming lessons are on Wednesday.'] },
        { id: 'k3', title: 'Studio Vos', line: 'Client · Business', meta: '4 invoices · 7 mails · 4 payments', detail: ['Pays invoices within about 20 days.', 'Invoices to them carry 21% VAT.'] }
      ];
      const rules = [
        { id: 'k4', title: 'Mail from Eneco with a bill goes to Bills, Energy.', meta: 'You confirmed this on 3 November' },
        { id: 'k5', title: 'Mail from the school gets a card on Today when it asks for a reply.', meta: 'I learned this after you did it 4 times' },
        { id: 'k6', title: 'Payments from Studio Vos are Business.', meta: 'You told me on 12 October' },
        { id: 'k7', title: 'Newsletters you have not opened in three months are put away unread.', meta: 'It came like this' }
      ];
      const told = (s.told || []).map((t, i) => ({ id: 't' + i, title: t, meta: 'You told me just now', fresh: true }));
      const facts = [...told,
        { id: 'k8', title: 'The energy contract ends on 31 December 2026.', meta: 'From the paper "Eneco, contract 2026"' },
        { id: 'k9', title: 'VAT is due at the end of January, April, July and October.', meta: 'You told me on 12 October' },
        { id: 'k10', title: 'The parking permit has to be renewed every December.', meta: 'From the paper "Parking permit"' }
      ];
      const tabs = { 'People and things': people, Rules: rules, Facts: facts };
      const tell = (s.tell || '').trim();
      const remember = () => { if (tell) this.put({ told: [tell, ...(s.told || [])], tell: '', kt: 'Facts' }); };
      return {
        intro: 'What I have learned about your household and your business. Everything here says where it comes from, and you can make me forget any of it.',
        hasTell: true, tell: s.tell || '', typeTell: (e) => this.put({ tell: e.target.value }), tellKey: (e) => { if (e.key === 'Enter') remember(); }, remember, tellOp: tell ? 1 : 0.5,
        filters: [{ label: 'What', opts: Object.keys(tabs).map((l) => P(l + ' (' + tabs[l].length + ')', tab === l, () => this.put({ kt: l }))) }],
        groups: [{ name: '', rows: tabs[tab].map((k) => { const g = gone(k.id, 'Forget this', 'Forgotten'); return R({ ...k, ...g, stampText: g.stampText || (k.fresh ? 'Remembered' : ''), links: [...(k.detail ? [more(k.id, 'What I know')] : []), ...g.links] }); }) }],
        none: '', foot: []
      };
    }
    if (sec === 'conn') {
      const fixed = F('signin') === 'done';
      const mode = this.props.connections ?? 'Set up', fresh = mode === 'Just started';
      // Change: the add form, filled in, in place of the row's links. An empty password or key keeps the stored one.
      const field = (k, label, value, hint, type) => ({ label, hint: hint || '', type: type || 'text', value: F('v:' + k) ?? value, edit: (e) => setF('v:' + k, e.target.value) });
      const changing = (id, fields) => (F('ch:' + id)
        ? { form: fields, saveLabel: 'Save', save: () => this.put({ f: { ...this.cur().f, ['ch:' + id]: false, ['saved:' + id]: true } }), links: [B('Cancel', () => setF('ch:' + id, false))] }
        : {});
      const change = (id) => B('Change', () => setF('ch:' + id, true));
      const saved = (id) => (F('saved:' + id) && !F('ch:' + id) ? { stampText: 'Saved' } : {});
      const box = (id, title, line, server, extra) => {
        const ch = changing(id, [field(id + 'u', 'User name', title), field(id + 'p', 'Password', '', 'Leave empty to keep it', 'password'), field(id + 'h', 'Server', server), field(id + 'o', 'Port', '993')]);
        return R({ id, title, line, ...extra, ...saved(id), links: [change(id), more(id, 'What I may do there'), B('Remove', () => {})], detail: ['I may read mail, move it to a folder and mark it as read. I may not send or delete.'], ...ch });
      };
      const model = (id, title, line, meta, name, online) => {
        const ch = changing(id, [field(id + 'n', 'Name', title), field(id + 'm', 'Model', name), ...(online ? [field(id + 'k', 'Key', '', 'Leave empty to keep it', 'password')] : [])]);
        return R({ id, title, line, meta, status: 'Fine', ...saved(id), links: [B('Switch it off', () => {}), change(id), B('Remove', () => {})], ...ch });
      };
      const cloud = F('cloud');
      const keptHere = fresh && cloud !== 'done';
      return {
        intro: 'Everything I am connected to, and whether it works. Passwords and keys are kept locked, and I never show them.',
        filters: [],
        groups: [
          { name: 'Mailboxes', rows: [
            box('c1', 'alex@example.com', 'Gmail · Household', 'imap.gmail.com', { meta: 'Read 4 minutes ago', status: 'Fine' }),
            box('c2', 'studio@example.com', 'Outlook · Business', 'outlook.office365.com', { meta: fixed ? 'Read just now' : 'Last read 2 days ago', ...(fixed ? { stampText: 'Connected' } : F('signin') === 'busy' ? { status: 'Waiting for you to sign in…', busy: true } : { status: 'Needs you', warn: true, actLabel: 'Sign in again', act: work('signin', 1600) }) })
          ] },
          { name: 'Bank', rows: fresh
            ? [R({ id: 'c3', line: 'No bank account yet. Put a statement file from your bank in Papers and I read it. Connecting to your bank directly comes later.' })]
            : [R({ id: 'c3', title: 'Fakebank, current account', line: 'You give me the statements as files. I can only look.', meta: 'Last statement: 8 December', status: 'Fine' })] },
          { name: 'AI models', rows: [
            model('c4', 'A large model, online', 'For reading mail and papers, and for writing drafts. Names and numbers are masked first.', 'Used 214 times this month', 'large-1', true),
            model('c5', 'A small model, on this computer', 'For sorting and for masking. Nothing it reads leaves this computer.', 'Used 1.902 times this month', 'small-1', false)
          ] },
          { name: 'Papers and backups', rows: keptHere
            ? [R({ id: 'c7', title: 'Kept on this computer only', line: 'If this computer breaks, everything is lost.', meta: 'No copy made yet',
                ...(cloud === 'code' ? { status: 'Waiting for you to sign in…', busy: true, shown: true, detail: ['Open google.com/device and enter this code:'], mono: 'ABCD-EFGH', links: [B('Done, I signed in', () => { this.put({ f: { ...this.cur().f, cloud: 'done', backup: 'busy' } }); setTimeout(() => setF('backup', 'done'), 1800); }), B('Cancel', () => setF('cloud', null))] }
                  : cloud === 'pick' ? { status: 'Needs you', warn: true, shown: true, detail: ['Every night I put a copy of everything in online storage of yours, locked so that only autodo can read it.'], links: [B('Sign in at Google Drive', () => setF('cloud', 'code')), B('Sign in at Proton Drive', () => setF('cloud', 'code')), B('Not now', () => setF('cloud', null))] }
                  : { status: 'Needs you', warn: true, actLabel: 'Keep a copy in the cloud', act: () => setF('cloud', 'pick') }) })]
            : [
              ...(fresh ? [] : [R({ id: 'c6', title: 'Papers are kept in your Google Drive', line: '1.284 papers, 2,1 GB, in a folder of their own.', status: 'Fine' })]),
              R({ id: 'c7', title: 'Backup, to your Google Drive', line: 'Every night at 3, kept for 30 days. Locked, so only autodo can read it.',
                ...(mode === 'Copy failed' && !F('backup') ? { meta: 'The last copy failed last night', status: 'Needs you', warn: true, actLabel: 'Try again', act: work('backup') }
                  : { meta: F('backup') === 'done' ? 'Last made just now' : fresh ? 'First copy being made' : 'Last made today at 03:00', ...acting('backup', 'Make one now', 'Made') }) })
            ] }
        ],
        none: '', foot: [{ pre: 'How often I look, and how long I keep things:', label: 'see All settings', href: '__SET__' }]
      };
    }
    if (sec === 'priv') {
      const mask = F('mask') !== false;
      const sent = [
        { id: 'p1', title: 'Summarise a mail', meta: 'Today 08:12 · 412 words · 6 names and 2 amounts masked', mono: 'From: [COMPANY 1]\nDear [PERSON 1], your bill for November is ready.\nThe amount of [AMOUNT 1] will be taken from your\naccount ending in [NUMBER 1] on [DATE 1].' },
        { id: 'p2', title: 'Read the facts from a paper', meta: 'Today 08:12 · 1 page · 4 names masked', mono: '[COMPANY 1] · Invoice [NUMBER 1]\nTo: [PERSON 1], [ADDRESS 1]\nPeriod: November 2026 · Total: [AMOUNT 1]' },
        { id: 'p3', title: 'Decide if a mail asks something of you', meta: 'Today 07:40 · 96 words · 3 names masked', mono: 'From: [ORGANISATION 1]\nSchool trip: please reply by Friday whether\n[PERSON 1] is coming.' }
      ];
      return {
        intro: 'What leaves this computer, and what it costs. The rest stays here.',
        filters: [],
        groups: [
          { name: 'This month', rows: [R({ id: 'p0', title: '€ 3,12 of € 10 spent on AI', line: 'Mostly on reading mail. At this pace it will be about € 4,60 by the end of the month. At € 10 I stop and tell you on Today.' })] },
          { name: 'Before anything is sent', rows: [R({ id: 'pm', title: 'Names and numbers are masked first', line: mask ? 'The AI service sees [PERSON 1] and [AMOUNT 1], not the real thing. I put them back when the answer comes in.' : 'Off. The AI service now sees real names, amounts and account numbers.', status: mask ? 'On' : 'Off', warn: !mask, links: [B(mask ? 'Turn it off' : 'Turn it back on', () => setF('mask', !mask))] })] },
          { name: 'What was sent last', rows: sent.map((x) => R({ ...x, links: [more(x.id, 'Show what was sent')] })) },
          { name: 'What never leaves', rows: [
            R({ id: 'p4', title: 'Passwords and keys' }), R({ id: 'p5', title: 'The papers themselves', line: 'Only the text I read from a page is sent, masked.' }), R({ id: 'p6', title: 'Your bank statements', line: 'I work these out on this computer.' })
          ] },
          { name: 'Yours to take or remove', rows: [
            R({ id: 'p7', title: 'A copy of everything', line: 'All mail summaries, papers, payments and what I know, as files you can open without me.', ...acting('copy', 'Make a copy', 'Ready') }),
            R({ id: 'p8', title: 'Delete everything', line: 'Removes all of it from this computer. Your mail stays in your mailbox.', status: 'Asks twice' })
          ] }
        ],
        none: '', foot: [{ pre: 'The limit and the masking are also settings:', label: 'see All settings', href: '__SET__' }]
      };
    }
    const upd = F('update'), rs = F('restart');
    return {
      intro: 'The computer autodo runs on, and how it is doing.',
      filters: [],
      groups: [
        { name: 'Where I live', rows: [
          R({ id: 'm1', title: 'autodo-home', line: 'The name of this computer on your network.' }),
          R({ id: 'm2', title: 'https://autodo-home.local', line: 'Open me at this address. It works at home, not from outside.', status: 'Home only' }),
          R({ id: 'm3', title: 'The lock on the address', line: 'The certificate is valid until 14 March 2027. I renew it myself.', status: 'Fine' })
        ] },
        { name: 'Version', rows: [R({ id: 'm4', title: 'autodo 0.9.2', line: upd === 'done' ? 'Checked just now. There is nothing newer.' : 'Checked this morning. There is nothing newer.', ...(upd === 'busy' ? { status: 'Looking…', busy: true } : upd === 'done' ? { stampText: 'Up to date' } : { actLabel: 'Check now', act: work('update') }) })] },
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
  cur() { return { sec: '__START__', dial: 1, ov: {}, flip: 0, f: {}, ...(this.state || {}) }; }
  put(patch) { this.setState({ ...this.cur(), ...patch }); }
  renderVals() {
    const night = this.props.nightShift ?? false;
    const s = this.cur();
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
    const groups = ['Mail', 'Papers', 'Money'].map((g) => ({ name: g, rows: kinds.filter((k) => k.g === g).map(row) }));
    const free = kinds.filter((k) => !k.lock);
    const nDo = free.filter((k) => level(k) === 'do').length, nLock = kinds.filter((k) => k.lock).length;
    const nChanged = free.filter((k) => s.ov[k.id] && s.ov[k.id] !== base(k)).length;
    const mayState = dials[s.dial] + '. ' + nDo + ' kinds I do on my own, for ' + (free.length - nDo) + ' I ask first, ' + nLock + ' are fixed.';
    const sec = this.sections().map((x) => ({ ...x, state: x.id === 'may' ? mayState : x.state }));
    const cur = sec.find((x) => x.id === s.sec);
    const stamp = night ? '#FF9A90' : '#C2271D';
    const rv = cur && !['may', 'set'].includes(s.sec) ? this.rowsFor(s, ink, stamp, bg) : { intro: '', filters: [], groups: [], foot: [], none: '' };
    const rgroups = rv.groups.filter((g) => g.rows.length).map((g) => ({ ...g, hasName: !!g.name }));
    return {
      hasTell: false, tell: '', intro: rv.intro, filters: rv.filters, foot: rv.foot, none: rv.none, typeTell: rv.typeTell, tellKey: rv.tellKey, remember: rv.remember, tellOp: rv.tellOp, ...(rv.hasTell ? { hasTell: true, tell: rv.tell } : {}), rgroups, noRows: rgroups.length === 0, stamp,
      bg, ink, soft, hlText: '#1F2DBA',
      sections: sec.map((x, i) => ({ isLink: x.id === 'set', isBtn: x.id !== 'set', href: '__SET__', name: x.name, state: x.state, on: s.sec === x.id, navBg: s.sec === x.id ? ink : 'transparent', navFg: s.sec === x.id ? bg : ink, line: i ? '1px solid ' + ink : '0', open: () => this.put({ sec: x.id, flip: s.flip + 1 }) })),
      isHome: !cur, isMay: s.sec === 'may', isDid: s.sec === 'did', isSet: s.sec === 'set', isRows: !!cur && !['may', 'set'].includes(s.sec),
      secName: cur ? cur.name : '', secState: cur ? cur.state : '', home: () => this.put({ sec: null, flip: s.flip + 1 }), viewCls: s.flip % 2 ? 'a-in' : 'a-in2',
      dials: dials.map((label, i) => ({ label, on: s.dial === i, bg: s.dial === i ? ink : 'transparent', fg: s.dial === i ? bg : ink, pick: () => this.put({ dial: i }) })),
      dialSays: says[s.dial], groups, hasChanged: nChanged > 0, changedLine: nChanged + (nChanged === 1 ? ' kind is' : ' kinds are') + ' set by hand.', resetAll: () => this.put({ ov: {} })
    };
  }
}
