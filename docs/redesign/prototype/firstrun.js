class Component extends DCLogic {
  cur() { return { step: 0, name: '', lang: 'English', provider: 'Gmail', mail: 'none', store: 'here', trust: 0, read: 0, flip: 0, ...(this.state || {}) }; }
  put(patch) { this.setState({ ...this.cur(), ...patch }); }
  go(step) {
    this.put({ step, flip: this.cur().flip + 1, read: 0 });
    if (step === 5) [1, 2, 3, 4].forEach((n) => setTimeout(() => { if (this.cur().step === 5) this.put({ read: n }); }, n * 750));
  }
  signIn() { this.put({ mail: 'connecting' }); setTimeout(() => { if (this.cur().mail === 'connecting') this.put({ mail: 'done' }); }, 1600); }
  renderVals() {
    const night = this.props.nightShift ?? false, s = this.cur();
    const paper = night ? '#121750' : '#FFDDE4', sheet = night ? '#1C2370' : '#FFF6F7', ink = night ? '#FFDDE4' : '#1F2DBA', stamp = night ? '#FF9A90' : '#C2271D';
    const name = s.name.trim(), hasMail = s.mail === 'done';
    const pick = (key, value, extra) => ({ on: s[key] === value, bg: s[key] === value ? ink : sheet, fg: s[key] === value ? sheet : ink, pick: () => this.put({ [key]: value, ...(extra || {}) }) });
    const canNext = s.step !== 1 || !!name;
    const names = ['You', 'Mail', 'Papers', 'Trust', 'First report'];
    const stores = [
      { id: 'here', title: 'Only on this computer', line: 'In a folder here. Nothing leaves the house.', open: 'Yes, on this computer', broken: 'Gone, unless you make backups' },
      { id: 'sync', title: 'In a folder that is copied for you', line: 'A folder that an app like iCloud Drive or Dropbox already copies to your other devices.', open: 'Yes, on your phone too', broken: 'Safe' },
      { id: 'cloud', title: 'In online storage, locked', line: 'I put them online myself, scrambled so that nobody there can read them.', open: 'Only through autodo', broken: 'Safe' }
    ];
    const trusts = [
      { title: 'Ask me first', line: 'I ask before I file, match or label anything.', tag: 'A good start' },
      { title: 'When you are sure', line: 'I do what can be undone and tell you after. Where I am less sure, I ask.', tag: '' },
      { title: 'Whenever you can', line: 'I do everything that can be undone and tell you after.', tag: '' }
    ];
    const reading = hasMail
      ? ['Reading your mail. 212 mails in the last month.', 'Found 9 papers in them, and filed them.', 'Put 38 mails away. 3 things need you.']
      : ['Looking for mail. There is no mailbox yet.', 'Looking for papers. Nothing yet.', 'That was quick.'];
    return {
      paper, sheet, ink, stamp, hlText: '#1F2DBA', viewCls: s.flip % 2 ? 'a-in' : 'a-in2',
      isS0: s.step === 0, isS1: s.step === 1, isS2: s.step === 2, isS3: s.step === 3, isS4: s.step === 4, isS5: s.step === 5,
      isQuestion: s.step >= 1 && s.step <= 4, stepLine: 'Question ' + s.step + ' of 4',
      steps: names.map((n, i) => ({ name: n, isDone: s.step > i + 1, isNow: s.step === i + 1, op: s.step >= i + 1 ? 1 : 0.55, weight: s.step === i + 1 ? 600 : 400, mark: s.step > i + 1 ? (i === 1 && !hasMail ? '–' : '✓') : String(i + 1) })),
      start: () => this.go(1), back: () => this.go(s.step - 1), next: () => { if (canNext) this.go(s.step + 1); },
      nextOp: canNext ? 1 : 0.4, cantNext: !canNext,
      name: s.name, typeName: (e) => this.put({ name: e.target.value }), nameKey: (e) => { if (e.key === 'Enter' && name) this.go(2); },
      langs: ['English', 'Nederlands'].map((l) => ({ label: l, ...pick('lang', l) })),
      hello: name ? 'Hello, ' + name + '.' : '',
      providers: ['Gmail', 'Outlook', 'iCloud', 'Another'].map((l) => ({ label: l, ...pick('provider', l, { mail: 'none' }) })),
      mailNone: s.mail === 'none' || s.mail === 'skipped', mailConnecting: s.mail === 'connecting', mailDone: hasMail,
      signIn: () => this.signIn(), signInLabel: s.provider === 'Another' ? 'Sign in at your mail provider' : 'Sign in at ' + s.provider,
      waitLine: 'Waiting for you to sign in at ' + (s.provider === 'Another' ? 'your provider' : s.provider) + '…',
      later: () => { this.put({ mail: 'skipped' }); this.go(3); }, disconnect: () => this.put({ mail: 'none' }),
      stores: stores.map((x) => ({ ...x, hasFacts: true, hasTag: false, ...pick('store', x.id) })),
      trusts: trusts.map((x, i) => ({ ...x, hasFacts: false, hasTag: !!x.tag, ...pick('trust', i) })),
      reading: reading.slice(0, s.read).map((text) => ({ text })), isReading: s.read < 3, isReport: s.read >= 4,
      word: hasMail ? 'Mostly clear' : 'Foggy', who: name ? ', ' + name + '.' : '.',
      reportLine: hasMail ? '3 things need you this week. The other 38 are put away, and you can see every one of them on the receipt.' : 'I cannot see your mail yet, so there is not much I can tell you. Connect a mailbox and I will look again.',
      hasMail, noMail: !hasMail, toMail: () => this.go(2), again: () => { this.put({ name: '', mail: 'none', store: 'here', trust: 0 }); this.go(0); }
    };
  }
}
