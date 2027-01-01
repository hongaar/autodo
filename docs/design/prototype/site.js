class Component extends DCLogic {
  cur() { return { os: 'Linux', ...(this.state || {}) }; }
  put(patch) { this.setState({ ...this.cur(), ...patch }); }
  renderVals() {
    const night = this.props.nightShift ?? false, stable = this.props.stable ?? true, s = this.cur();
    const paper = night ? '#121750' : '#FFDDE4', sheet = night ? '#1C2370' : '#FFF6F7', ink = night ? '#FFDDE4' : '#1F2DBA', stamp = night ? '#FF9A90' : '#C2271D';
    const cmds = stable
      ? { Linux: 'curl -fsSL https://autodo.now/install.sh | sh', Windows: 'irm https://autodo.now/install.ps1 | iex' }
      : { Linux: 'curl -fsSL https://autodo.now/install.sh | sh -s -- --channel next', Windows: '& ([scriptblock]::Create((irm https://autodo.now/install.ps1))) --channel next' };
    const needs = { Linux: 'Needs Docker or Podman.', Windows: 'Needs WSL 3.0.5 or later. No Docker Desktop, no administrator rights.' };
    return {
      paper, sheet, ink, stamp, hl: night ? '#3B45C4' : '#FFF04D', hlText: night ? '#FFF04D' : '#1F2DBA', act: night ? '#FFDDE4' : '#1F2DBA', actText: night ? '#1C2370' : '#FFF6F7', iconLine: night ? '#FFF04D' : 'currentColor', iconOp: night ? '0' : '1', solidLine: night ? 'currentColor' : '#FFF04D', solidOp: night ? '1' : '0', band: night ? '#FFDDE4' : '#1F2DBA', bandText: night ? '#121750' : '#FFDDE4', bandStamp: night ? '#C2271D' : '#FF9A90',
      cmd: cmds[s.os], termCmd: cmds.Linux, version: stable ? '1.1.0' : '1.0.0-rc.8', needs: needs[s.os], stable, preview: !stable,
      oses: ['Linux', 'Windows', 'NAS'].map((label) => ({ label, on: s.os === label, bg: s.os === label ? ink : 'transparent', fg: s.os === label ? paper : ink, pick: () => this.put({ os: label }) })),
      coming: [['The VAT return', 'The Dutch VAT return of a business area, every box explained, ready for your accountant.'], ['A server at home', "Run me on a NAS that's always on, and reach me from your laptop and phone, wherever you are."], ['On your phone', 'An Android app that pairs with me at home: unlock with your fingerprint, and scan a letter with the camera.'], ['On a Mac', 'The same one-command install on macOS as on Linux and Windows.']].map(([title, text]) => ({ title, text })),
      nevers: ['move money. I read bank exports. I can\'t pay, transfer or trade.', 'tell anyone about you. No telemetry. My one call home asks which release is newest, and you can switch it off.', 'send your account or ID numbers to a cloud model. They are removed first, always.', 'put your data outside your computer unencrypted, unless you ask me for a readable copy of your papers.'].map((text) => ({ text })),
      isLinux: s.os === 'Linux', isWindows: s.os === 'Windows', isNas: s.os === 'NAS', hasCmd: s.os !== 'NAS'
    };
  }
}
