class Component extends DCLogic {
  cur() { return { os: 'Linux', copied: false, ...(this.state || {}) }; }
  put(patch) { this.setState({ ...this.cur(), ...patch }); }
  renderVals() {
    const night = this.props.nightShift ?? false, s = this.cur();
    const paper = night ? '#121750' : '#FFDDE4', sheet = night ? '#1C2370' : '#FFF6F7', ink = night ? '#FFDDE4' : '#1F2DBA', stamp = night ? '#FF9A90' : '#C2271D';
    const cmds = { Linux: 'curl -fsSL https://autodo.now/install.sh | sh', Windows: 'irm https://autodo.now/install.ps1 | iex' };
    const needs = { Linux: 'Needs Docker or Podman.', Windows: 'Needs WSL 3.0.5 or later. No Docker Desktop, no administrator rights.' };
    return {
      paper, sheet, ink, stamp, band: night ? '#FFDDE4' : '#1F2DBA', bandText: night ? '#121750' : '#FFDDE4', bandStamp: night ? '#C2271D' : '#FF9A90',
      cmd: cmds[s.os], needs: needs[s.os], copyLabel: s.copied ? 'Copied' : 'Copy', copyCls: s.copied ? 'a-pop' : '',
      copy: () => { try { navigator.clipboard.writeText(cmds[s.os]).catch(() => {}); } catch (e) {} this.put({ copied: true }); setTimeout(() => this.put({ copied: false }), 1600); },
      oses: ['Linux', 'Windows'].map((label) => ({ label, on: s.os === label, bg: s.os === label ? ink : 'transparent', fg: s.os === label ? paper : ink, pick: () => this.put({ os: label, copied: false }) })),
      words: [['All clear', 'Nothing needs you.'], ['Mostly clear', 'A few things, none urgent.'], ['Clouding over', 'Something is due soon.'], ['Rain today', 'Something is due today or late.'], ['Foggy', "I can't see everything: a mailbox or model is down."]].map(([w, t], i) => ({ w, t, line: i ? '1px solid ' + ink : '0' })),
      does: [['Mail', 'I read your mailbox, sort what needs you from what doesn\'t, and file the rest. I flag and label. I never send or delete on my own.'], ['Things to do', 'Bills, appointments and requests become cards with the mail they came from, each with one next step.'], ['Find or ask', 'Ask about your admin in plain words. I answer, name my sources, and show exactly what I did and why.'], ['Areas', 'Household, business, a club: describe each in your own words and I keep their context and rules apart.'], ['Your choice of AI', 'A local model, a hosted one, or both. Account and ID numbers are removed before anything leaves your computer.'], ['A copy in your own cloud', 'An encrypted copy in your own Google Drive or Proton Drive, every 15 minutes, and a printed recovery sheet.']].map(([title, text], i) => ({ title, text, edge: ['#2FC27D', '#4A9DFF', '#FF6F91'][i % 3] })),
      coming: [['Deadlines and a calendar feed', 'Tax dates, renewals and payment terms in one list, in the calendar you already use.'], ['Papers', 'Drop in letters, contracts and receipts. I file them and find them again when you ask.'], ['Money', 'Bank exports, spending by category, the ledger and the Dutch VAT return, ready for your accountant. I can only look.'], ['Two computers', 'Run me on two computers over one encrypted folder, one writing at a time.']].map(([title, text]) => ({ title, text })),
      nevers: ['move money. I read bank exports. I can\'t pay, transfer or trade.', 'phone home. No update checks, no telemetry.', 'send your account or ID numbers to a cloud model. They are removed first, always.', 'keep your data unencrypted outside your computer.'].map((text) => ({ text })),
      steps: [['Install me on your computer.', 'One command starts me in a container. There is no account to make and no cloud service behind me.'], ['Connect what you already use.', 'Your mailbox, a folder of papers, an AI model of your choice. Everything is set up in the browser.'], ['Let me work, and stay in charge.', 'I sort, file and suggest. What I do is on a receipt and can be put back. Nothing that can\'t be undone happens without your yes.']].map(([title, text], i) => ({ n: String(i + 1), title, text })),
      isLinux: s.os === 'Linux', isWindows: s.os === 'Windows'
    };
  }
}
