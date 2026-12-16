class Component extends DCLogic {
  // The screens before the report: Log in (a passkey first, name and password as the backup), the offer of a
  // passkey after a password login, a new password, setting up this computer, the certificate page.
  cur() { return { screen: 'login', step: 'token', refused: false, start: 'fresh', mode: 'passkey', ip: false, other: false, asking: false, added: false, ...__STATE__, _view: this.props.view, ...(this.state && this.state._view === this.props.view ? this.state : {}) }; }
  put(patch) { this.setState({ ...this.cur(), ...patch }); }
  renderVals() {
    const night = this.props.nightShift ?? false, s = this.cur();
    const paper = night ? '#121750' : '#FFDDE4', sheet = night ? '#1C2370' : '#FFF6F7', ink = night ? '#FFDDE4' : '#1F2DBA', stamp = night ? '#FF9A90' : '#C2271D';
    const steps = ['token', 'start', 'machine', 'user', 'sheet', 'passkey'];
    const at = steps.indexOf(s.step);
    const go = (step) => () => this.put({ step, refused: false, added: false });
    const pick = (value) => ({ on: s.start === value, bg: s.start === value ? ink : sheet, fg: s.start === value ? sheet : ink, pick: () => this.put({ start: value }) });
    return {
      paper, sheet, ink, stamp, hlText: night ? '#FFF04D' : '#1F2DBA', hl: night ? '#3B45C4' : '#FFF04D', act: night ? '#FFDDE4' : '#1F2DBA', actText: night ? '#1C2370' : '#FFF6F7', iconLine: night ? '#FFF04D' : 'currentColor', iconOp: night ? '.3' : '1', solidLine: night ? 'currentColor' : '#FFF04D', solidOp: night ? '1' : '.3',
      isLogin: s.screen === 'login', isOffer: s.screen === 'offer', isRecovery: s.screen === 'recovery', isSetup: s.screen === 'setup', isTls: s.screen === 'tls',
      refused: s.refused, refuse: () => this.put({ refused: true }), forgot: () => this.put({ screen: 'recovery', refused: false }),
      toLogin: () => this.put({ screen: 'login', mode: 'password', refused: false }),
      isPasskey: s.mode === 'passkey' && !s.ip && !s.other, isPassword: s.mode === 'password' || s.ip || s.other, byIp: s.ip, byOther: s.other && !s.ip, notIp: !s.ip && !s.other,
      usePassword: () => this.put({ mode: 'password', refused: false, asking: false }),
      usePasskey: () => this.put({ mode: 'passkey', refused: false }),
      asking: s.asking, ask: () => this.put({ asking: true }), stopAsking: () => this.put({ asking: false }),
      added: s.added, notAdded: !s.added, add: () => this.put({ added: true }),
      host: s.ip ? '192.168.1.20' : s.other ? 'autodo.example.com' : 'autodo-home.local',
      isToken: s.step === 'token', isStart: s.step === 'start', isMachine: s.step === 'machine', isUser: s.step === 'user', isPasskeyStep: s.step === 'passkey', isSheet: s.step === 'sheet',
      stepLine: 'Step ' + (at + 1) + ' of ' + steps.length,
      next: go(steps[Math.min(at + 1, steps.length - 1)]), back: go(steps[Math.max(at - 1, 0)]), hasBack: at > 0,
      fresh: pick('fresh'), existing: pick('existing'),
      groups: ['K7QF', 'M2XD', 'P9WA', 'C4TN', 'H8LZ', 'R3VB'].map((g) => ({ g }))
    };
  }
}
