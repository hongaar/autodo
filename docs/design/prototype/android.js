class Component extends DCLogic {
  // The autodo app on Android: its own few screens around the server's frontend (connect by a code or an address,
  // can't reach autodo, share to autodo, This phone, notifications). After connecting, the app shows the
  // server's own screens, starting at Log in.
  cur() { return { screen: 'connect', err: null, shared: false, notify: true, note: 'needs', ...__STATE__, _view: this.props.view, ...(this.state && this.state._view === this.props.view ? this.state : {}) }; }
  put(patch) { this.setState({ ...this.cur(), ...patch }); }
  renderVals() {
    const night = this.props.nightShift ?? false, s = this.cur();
    const paper = night ? '#121750' : '#FFDDE4', sheet = night ? '#1C2370' : '#FFF6F7', ink = night ? '#FFDDE4' : '#1F2DBA', stamp = night ? '#FF9A90' : '#C2271D';
    const go = (screen, more) => () => this.put({ screen, err: null, ...(more || {}) });
    return {
      paper, sheet, ink, stamp, act: night ? '#FFDDE4' : '#1F2DBA', actText: night ? '#1C2370' : '#FFF6F7', iconLine: night ? '#FFF04D' : 'currentColor', iconOp: night ? '0' : '1', solidLine: night ? 'currentColor' : '#FFF04D', solidOp: night ? '1' : '0',
      isConnect: s.screen === 'connect', isScan: s.screen === 'scan', isType: s.screen === 'type', isAway: s.screen === 'away',
      isShare: s.screen === 'share', isMine: s.screen === 'mine', isPhone: s.screen === 'phone', isNote: s.screen === 'note',
      toScan: go('scan'), toType: go('type'), toConnect: go('connect'), toPhone: go('phone'), toMine: go('mine'),
      hasErr: !!s.err, errText: s.err === 'http' ? 'The address has to start with https://. I only open autodo over a locked connection.'
        : s.err === 'cert' ? 'autodo.example-tailnet.ts.net shows a certificate this phone does not trust, so I do not open it. Scan the code in autodo instead: it tells me which certificate to expect.' : '',
      refuseHttp: () => this.put({ err: 'http' }), refuseCert: () => this.put({ err: 'cert' }),
      shared: s.shared, notShared: !s.shared, putIn: () => this.put({ shared: true }),
      notify: s.notify, notifyLine: s.notify ? 'On. I look every 15 minutes, or later when the phone is saving power. autodo last answered on 9 December at 09:45.' : 'Off. Open the app to see what needs you.',
      notifyLabel: s.notify ? 'Turn off' : 'Turn on', flipNotify: () => this.put({ notify: !s.notify }),
      noteHref: s.note === 'locked' ? 'LogIn.dc.html' : 'Today.dc.html', isNeeds: s.note === 'needs', isLocked: s.note === 'locked',
      noteTitle: s.note === 'locked' ? 'autodo is locked' : '2 things need you',
      noteLine: s.note === 'locked' ? 'It waits for someone to unlock it. Tap to unlock.' : 'Open autodo to see what.'
    };
  }
}
