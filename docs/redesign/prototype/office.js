class Component extends DCLogic {
  kinds() {
    // sure: false = a kind where autodo is more often unsure, so "Mostly" still asks
    return [
      { g: 'Mail', id: 'mail.file', name: 'File a mail in a folder', help: 'Moves it out of your inbox. Put it back from the receipt.' },
      { g: 'Mail', id: 'mail.read', name: 'Mark a mail as read', help: 'Only for mail that is put away.' },
      { g: 'Mail', id: 'mail.card', name: 'Make a card on Today from a mail', help: 'When a mail asks something of you.', sure: false },
      { g: 'Mail', id: 'mail.unsub', name: 'Unsubscribe from a newsletter', lock: 'Always asks', why: 'It tells the sender something, and that cannot be taken back.' },
      { g: 'Mail', id: 'mail.send', name: 'Send a reply', lock: 'Always asks', why: 'I write the draft. You send it.' },
      { g: 'Papers', id: 'paper.file', name: 'File a paper in a folder', help: 'Put it back from the receipt.' },
      { g: 'Papers', id: 'paper.read', name: 'Read the facts from a paper', help: 'Amount, date, who. You can fix what I read.' },
      { g: 'Papers', id: 'paper.name', name: 'Give a paper a clear name', help: 'The original name is kept.', sure: false },
      { g: 'Papers', id: 'paper.dup', name: 'Throw away a double', lock: 'Always asks', why: 'A paper that is gone is gone.' },
      { g: 'Money', id: 'money.match', name: 'Match a payment to a paper', help: 'Same amount and date, or a reference that fits.' },
      { g: 'Money', id: 'money.cat', name: 'Put a payment in a category', help: 'Groceries, energy, costs and so on.' },
      { g: 'Money', id: 'money.area', name: 'Decide if a payment is home or business', help: 'It changes your VAT, so I am careful.', sure: false },
      { g: 'Money', id: 'money.pay', name: 'Pay a bill or move money', lock: 'Never', why: 'I can only look at your accounts. That is built in and cannot be changed.' }
    ];
  }
  sections() {
    return [
      { id: 'did', name: 'What I did', state: '38 things since yesterday. Nothing was put back.' },
      { id: 'may', name: 'What I may do', state: '' },
      { id: 'know', name: 'What I know', state: '212 facts and 18 rules. 2 learned this week.' },
      { id: 'conn', name: 'Connections', state: '2 mailboxes, 1 AI model, backup made at 03:00. All fine.' },
      { id: 'priv', name: 'Privacy', state: '€ 3,12 spent on AI this month. Names and numbers are masked first.' },
      { id: 'comp', name: 'This computer', state: 'autodo-home, version 0.9.2. Up to date.' },
      { id: 'set', name: 'Settings', state: '3 settings differ from how they came.' }
    ];
  }
  cur() { return { sec: '__START__', dial: 1, ov: {}, flip: 0, ...(this.state || {}) }; }
  put(patch) { this.setState({ ...this.cur(), ...patch }); }
  renderVals() {
    const night = this.props.nightShift ?? false;
    const s = this.cur();
    const bg = night ? '#121750' : '#FFF6F7', ink = night ? '#FFDDE4' : '#1F2DBA', soft = night ? '#1C2370' : '#FFDDE4';
    const dials = ['Carefully', 'Mostly', 'As much as you can'];
    const says = ['I ask before I file, match or label anything. You decide every time.', 'I do what can be undone and tell you after. Where I am less sure, I ask first.', 'I do everything that can be undone and tell you after, also where I am less sure.'];
    const base = (k) => (s.dial === 0 ? 'ask' : s.dial === 2 ? 'do' : k.sure === false ? 'ask' : 'do');
    const kinds = this.kinds();
    const level = (k) => s.ov[k.id] || base(k);
    const row = (k) => {
      const lv = level(k), changed = !!s.ov[k.id] && s.ov[k.id] !== base(k);
      const set = (v) => () => { const ov = { ...s.ov }; if (v === base(k)) delete ov[k.id]; else ov[k.id] = v; this.put({ ov }); };
      const opt = (v, label) => ({ label, on: lv === v, bg: lv === v ? ink : 'transparent', fg: lv === v ? bg : ink, pick: set(v) });
      return { name: k.name, help: k.help || '', key: k.id, isLocked: !!k.lock, isFree: !k.lock, lock: k.lock || '', why: k.why || '', changed, reset: set(base(k)), opts: [opt('ask', 'Asks first'), opt('do', 'Does it, tells you after')] };
    };
    const groups = ['Mail', 'Papers', 'Money'].map((g) => ({ name: g, rows: kinds.filter((k) => k.g === g).map(row) }));
    const free = kinds.filter((k) => !k.lock);
    const nDo = free.filter((k) => level(k) === 'do').length, nLock = kinds.filter((k) => k.lock).length;
    const nChanged = free.filter((k) => s.ov[k.id] && s.ov[k.id] !== base(k)).length;
    const mayState = dials[s.dial] + '. ' + nDo + ' kinds on my own, ' + (free.length - nDo) + ' ask first, ' + nLock + ' are fixed.';
    const sec = this.sections().map((x) => ({ ...x, state: x.id === 'may' ? mayState : x.state }));
    const cur = sec.find((x) => x.id === s.sec);
    return {
      bg, ink, soft, hlText: '#1F2DBA',
      sections: sec.map((x, i) => ({ name: x.name, state: x.state, on: s.sec === x.id, navBg: s.sec === x.id ? ink : 'transparent', navFg: s.sec === x.id ? bg : ink, line: i ? '1px solid ' + ink : '0', open: () => this.put({ sec: x.id, flip: s.flip + 1 }) })),
      isHome: !cur, isMay: s.sec === 'may', isDid: s.sec === 'did', isSet: s.sec === 'set', isOther: !!cur && !['may', 'did', 'set'].includes(s.sec),
      secName: cur ? cur.name : '', secState: cur ? cur.state : '', home: () => this.put({ sec: null, flip: s.flip + 1 }), viewCls: s.flip % 2 ? 'a-in' : 'a-in2',
      dials: dials.map((label, i) => ({ label, on: s.dial === i, bg: s.dial === i ? ink : 'transparent', fg: s.dial === i ? bg : ink, pick: () => this.put({ dial: i }) })),
      dialSays: says[s.dial], groups, hasChanged: nChanged > 0, changedLine: nChanged + (nChanged === 1 ? ' kind is' : ' kinds are') + ' set by hand.', resetAll: () => this.put({ ov: {} })
    };
  }
}
