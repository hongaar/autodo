class Component extends DCLogic {
  cur() { return { step: 0, name: '', lang: 'English', provider: 'Gmail', mail: 'none', drive: 'Google Drive', bk: 'none', store: null, folder: '~/autodo/papers', trust: 1, read: 0, flip: 0, ...__STATE__, _view: this.props.view, ...(this.state && this.state._view === this.props.view ? this.state : {}) }; }
  put(patch) { this.setState({ ...this.cur(), ...patch }); }
  go(step) {
    this.put({ step, flip: this.cur().flip + 1, read: 0 });
    if (step === 6) [1, 2, 3, 4].forEach((n) => setTimeout(() => { if (this.cur().step === 6) this.put({ read: n }); }, n * 750));
  }
  signIn() { this.put({ mail: 'connecting' }); setTimeout(() => { if (this.cur().mail === 'connecting') this.put({ mail: 'done' }); }, 1600); }
  bkSignIn() { this.put({ bk: 'connecting' }); setTimeout(() => { if (this.cur().bk === 'connecting') this.put({ bk: 'done' }); }, 1600); }
  renderVals() {
    const night = this.props.nightShift ?? false, s = this.cur();
    const paper = night ? '#121750' : '#FFDDE4', sheet = night ? '#1C2370' : '#FFF6F7', ink = night ? '#FFDDE4' : '#1F2DBA', stamp = night ? '#FF9A90' : '#C2271D';
    const name = s.name.trim(), hasMail = s.mail === 'done';
    const pick = (key, value, extra) => ({ on: s[key] === value, bg: s[key] === value ? ink : sheet, fg: s[key] === value ? sheet : ink, pick: () => this.put({ [key]: value, ...(extra || {}) }) });
    const canNext = s.step !== 1 || !!name;
    const names = ['You', 'Mail', 'Backup', 'Papers', 'Trust', 'First report'];
    const hasBk = s.bk === 'done', store = s.store || (hasBk ? 'drive' : 'here');
    const stores = [
      hasBk ? { id: 'drive', title: 'In your ' + s.drive, line: 'In a folder of their own, next to the backup. You can open them there yourself, on your phone too.' }
        : { id: 'drive', title: 'In online storage', line: 'Google Drive, Dropbox or Proton Drive. Connect one at the backup question first; press here to go back to it.' },
      { id: 'here', title: 'In a folder on this computer', line: 'A folder you pick. You can open them there yourself.' }
    ];
    const trusts = [
      { title: 'I always ask first', line: 'I ask before I file, match or label anything.', tag: '' },
      { title: 'I act when I am sure', line: 'I do what can be undone and tell you after. Where I am less sure, I ask.', tag: 'A good start' },
      { title: 'I act whenever I can', line: 'I do everything that can be undone and tell you after.', tag: '' }
    ];
    const reading = hasMail
      ? ['Reading your mail. 212 mails in the last month.', 'Found 9 papers in them, and filed them.', 'Put 38 mails away. 3 things need you.']
      : ['Looking for mail. There is no mailbox yet.', 'Looking for papers. Nothing yet.', 'That was quick.'];
    return {
      paper, sheet, ink, stamp, hlText: night ? '#FFF04D' : '#1F2DBA', hl: night ? '#3B45C4' : '#FFF04D', act: night ? '#FFDDE4' : '#1F2DBA', actText: night ? '#1C2370' : '#FFF6F7', iconLine: night ? '#FFF04D' : 'currentColor', iconOp: night ? '.3' : '1', solidLine: night ? 'currentColor' : '#FFF04D', solidOp: night ? '1' : '.3', viewCls: s.flip % 2 ? 'a-in' : 'a-in2',
      isS0: s.step === 0, isS1: s.step === 1, isS2: s.step === 2, isS3: s.step === 3, isS4: s.step === 4, isS5: s.step === 5, isS6: s.step === 6,
      isQuestion: s.step >= 1 && s.step <= 5, stepLine: 'Question ' + s.step + ' of 5',
      steps: names.map((n, i) => ({ name: n, isDone: s.step > i + 1, isNow: s.step === i + 1, op: s.step >= i + 1 ? 1 : 0.55, weight: s.step === i + 1 ? 600 : 400, mark: s.step > i + 1 ? ((i === 1 && !hasMail) || (i === 2 && !hasBk) ? '–' : '✓') : String(i + 1) })),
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
      drives: ['Google Drive', 'Dropbox', 'Proton Drive'].map((l) => ({ label: l, ...pick('drive', l, { bk: 'none' }) })),
      bkNone: s.bk === 'none' || s.bk === 'skipped', bkConnecting: s.bk === 'connecting', bkDone: hasBk, bkSignIn: () => this.bkSignIn(), bkLabel: 'Sign in at ' + s.drive, bkWait: 'Waiting for you to sign in at ' + s.drive + '…',
      bkTitle: s.drive + ' of alex@example.com', bkLater: () => { this.put({ bk: 'skipped' }); this.go(4); }, bkOff: () => this.put({ bk: 'none', store: null }),
      stores: stores.map((x) => ({ ...x, hasFacts: false, hasTag: false, on: store === x.id, bg: store === x.id ? ink : sheet, fg: store === x.id ? sheet : ink, pick: () => { if (x.id === 'drive' && !hasBk) this.go(3); else this.put({ store: x.id }); } })),
      isHere: store === 'here', folder: s.folder, typeFolder: (e) => this.put({ folder: e.target.value }),
      trusts: trusts.map((x, i) => ({ ...x, hasFacts: false, hasTag: !!x.tag, ...pick('trust', i) })),
      reading: reading.slice(0, s.read).map((text) => ({ text })), isReading: s.read < 3, isReport: s.read >= 4,
      word: hasMail ? 'Mostly clear' : 'Foggy', who: name ? ', ' + name + '.' : '.',
      reportLine: hasMail ? '3 things need you this week. The other 38 are put away, and you can see every one of them on the receipt.' : 'I cannot see your mail yet, so there is not much I can tell you. Connect a mailbox and I will look again.',
      hasMail, noMail: !hasMail, toMail: () => this.go(2), again: () => { this.put({ name: '', mail: 'none', bk: 'none', store: null, trust: 1 }); this.go(0); }
    };
  }
}
