class Component extends DCLogic {
  // The screens before the report: Log in, a new password, setting up this computer, the certificate page.
  cur() { return { screen: 'login', step: 'token', refused: false, start: 'fresh', ...__STATE__, _view: this.props.view, ...(this.state && this.state._view === this.props.view ? this.state : {}) }; }
  put(patch) { this.setState({ ...this.cur(), ...patch }); }
  renderVals() {
    const night = this.props.nightShift ?? false, s = this.cur();
    const paper = night ? '#121750' : '#FFDDE4', sheet = night ? '#1C2370' : '#FFF6F7', ink = night ? '#FFDDE4' : '#1F2DBA', stamp = night ? '#FF9A90' : '#C2271D';
    const steps = ['token', 'start', 'machine', 'user', 'sheet'];
    const at = steps.indexOf(s.step);
    const go = (step) => () => this.put({ step, refused: false });
    const pick = (value) => ({ on: s.start === value, bg: s.start === value ? ink : sheet, fg: s.start === value ? sheet : ink, pick: () => this.put({ start: value }) });
    return {
      paper, sheet, ink, stamp, hlText: '#1F2DBA',
      isLogin: s.screen === 'login', isRecovery: s.screen === 'recovery', isSetup: s.screen === 'setup', isTls: s.screen === 'tls',
      refused: s.refused, refuse: () => this.put({ refused: true }), forgot: () => this.put({ screen: 'recovery', refused: false }),
      toLogin: () => this.put({ screen: 'login', refused: false }),
      isToken: s.step === 'token', isStart: s.step === 'start', isMachine: s.step === 'machine', isUser: s.step === 'user', isSheet: s.step === 'sheet',
      stepLine: 'Step ' + (at + 1) + ' of ' + steps.length,
      next: go(steps[Math.min(at + 1, steps.length - 1)]), back: go(steps[Math.max(at - 1, 0)]), hasBack: at > 0,
      fresh: pick('fresh'), existing: pick('existing'),
      groups: ['K7QF', 'M2XD', 'P9WA', 'C4TN', 'H8LZ', 'R3VB'].map((g) => ({ g }))
    };
  }
}
