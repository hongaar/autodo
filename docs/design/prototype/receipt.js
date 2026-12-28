class Component extends DCLogic {
  lines() {
    return [
      { id: 'trip-mail', day: 'Today, Wed 9 Dec', time: '11:42', kind: 'Mail', area: 'Household', n: 1, text: 'Put away the mail from De Regenboog about the museum trip, and made a todo for the form.' },
      { id: 'trip-pdf', day: 'Today, Wed 9 Dec', time: '11:42', kind: 'Papers', area: 'Household', n: 1, text: 'Put away Trip-form.pdf under School.' },
      { id: 'vos-match', asked: true, day: 'Today, Wed 9 Dec', time: '10:15', kind: 'Money', area: 'Business', n: 1, text: 'Matched € 1.210,00 from Studio Vos to invoice 2026-029.' },
      { id: 'news', day: 'Today, Wed 9 Dec', time: '08:05', kind: 'Mail', area: 'Household', n: 14, text: 'Put 14 newsletters and notifications under For reading.', subs: ['NS: Your travel summary for November', 'Coolblue: How was your order?', 'LinkedIn: 3 notifications', 'Gemeente: Newsletter December', 'and 10 more'] },
      { id: 'event', day: 'Today, Wed 9 Dec', time: '07:52', kind: 'Other', area: 'Household', n: 1, text: 'Put the museum trip in your calendar, on 15 December.' },
      { id: 'dentist-mail', day: 'Yesterday, Tue 8 Dec', time: '17:20', kind: 'Mail', area: 'Household', n: 1, text: 'Put away the reminder from Tandartspraktijk Linde with its bill, and made a card for today.' },
      { id: 'eneco-bill', day: 'Yesterday, Tue 8 Dec', time: '16:02', kind: 'Papers', area: 'Household', n: 1, text: 'Put away the Eneco bill for November under Energy.' },
      { id: 'eneco-match', day: 'Yesterday, Tue 8 Dec', time: '16:02', kind: 'Money', area: 'Household', n: 1, text: 'Matched the Eneco direct debit of € 142,10 to that bill.' },
      { id: 'orders', day: 'Yesterday, Tue 8 Dec', time: '14:30', kind: 'Mail', area: 'Business', n: 5, text: 'Put away 5 order confirmations with their receipts.', subs: ['Kantoorhal: Order 48213', 'Drukwerkdeal: Your order is on its way', 'Transip: Invoice December', 'and 2 more'] },
      { id: 'receipts', day: 'Yesterday, Tue 8 Dec', time: '14:30', kind: 'Papers', area: 'Business', n: 2, text: 'Put away 2 receipts under Costs.', subs: ['Kantoorhal, € 64,90', 'Drukwerkdeal, € 121,00'] },
      { id: 'cards', day: 'Yesterday, Tue 8 Dec', time: '14:31', kind: 'Money', area: 'Business', n: 4, text: 'Matched 4 card payments to their receipts.', subs: ['Kantoorhal, € 64,90', 'Drukwerkdeal, € 121,00', 'Transip, € 9,68', 'NS, € 27,40'] },
      { id: 'smit', day: 'Yesterday, Tue 8 Dec', time: '11:05', kind: 'Mail', area: 'Household', n: 1, text: 'Put away the mail from Garage Smit about free slots in January.' },
      { id: 'beer', asked: true, day: 'Yesterday, Tue 8 Dec', time: '09:10', kind: 'Mail', area: 'Household', n: 1, text: 'Put away the renewal mail from De Kleine Beer and made a todo for the contract.' }
    ];
  }
  cur() { return { area: 'Everything', tab: 'All', how: 'Everything', back: {}, open: {}, fresh: null, flip: 0, ...__STATE__, _view: this.props.view, ...(this.state && this.state._view === this.props.view ? this.state : {}) }; }
  put(patch) { this.setState({ ...this.cur(), ...patch }); }
  renderVals() {
    const night = this.props.nightShift ?? false;
    const wide = this.props.wide ?? false;
    const s = this.cur();
    const stocks = { Everything: '#FFDDE4', Household: '#CFF3DD', Business: '#CFE6FF' };
    const sheets = { Everything: '#FFF6F7', Household: '#F3FCF6', Business: '#F3F9FF' };
    const paper = night ? '#121750' : stocks[s.area];
    const sheet = night ? '#1C2370' : sheets[s.area];
    const ink = night ? '#FFDDE4' : '#1F2DBA';
    const stamp = night ? '#FF9A90' : '#C2271D';
    const inArea = this.lines().filter((l) => s.area === 'Everything' || !l.area || l.area === s.area);
    const count = (kind) => inArea.filter((l) => l.kind === kind && !s.back[l.id]).reduce((a, l) => a + l.n, 0);
    const mails = count('Mail'), papers = count('Papers'), pays = count('Money');
    const plural = (n, one, many) => n + ' ' + (n === 1 ? one : many);
    const HOW = ['Everything', 'Without asking', 'After asking'];
    const visible = inArea.filter((l) => (s.tab === 'All' || l.kind === s.tab) && (s.how === 'Everything' || (s.how === 'After asking') === !!l.asked));
    const days = [];
    visible.forEach((l) => {
      let d = days[days.length - 1];
      if (!d || d.label !== l.day) { d = { label: l.day, rows: [] }; days.push(d); }
      const back = !!s.back[l.id];
      d.rows.push({
        meta: l.time + ' · ' + l.kind + (l.area ? ' · ' + l.area : '') + (l.asked ? ' · after asking' : ' · without asking'), text: l.text, deco: back ? 'line-through' : 'none', fade: back ? 0.55 : 1,
        line: d.rows.length ? '1px solid ' + ink : '0', strip: s.area === 'Everything' && l.area ? ({ Household: '#2FC27D', Business: '#4A9DFF' })[l.area] : 'transparent',
        isBack: back, btn: back ? 'Undo' : (l.n > 1 ? 'Put them back' : 'Put it back'),
        stampCls: s.fresh === l.id ? 'a-thump' : '',
        toggle: () => { const b = { ...s.back }; if (back) delete b[l.id]; else b[l.id] = true; this.put({ back: b, fresh: back ? null : l.id }); },
        hasSubs: !!l.subs, subsOpen: !!s.open[l.id], subsLabel: s.open[l.id] ? 'Hide them' : 'Show them',
        toggleSubs: () => this.put({ open: { ...s.open, [l.id]: !s.open[l.id] }, fresh: null }),
        subs: (l.subs || []).map((text) => ({ text }))
      });
    });
    const tab = (label, n) => ({ label, count: n === null ? '' : String(n), on: s.tab === label, bg: s.tab === label ? ink : 'transparent', fg: s.tab === label ? paper : ink, pick: () => this.put({ tab: label, fresh: null, flip: s.flip + 1 }) });
    return {
      paper, sheet, ink, stamp, hlText: night ? '#FFF04D' : '#1F2DBA', hl: night ? '#3B45C4' : '#FFF04D', act: night ? '#FFDDE4' : '#1F2DBA', actText: night ? '#1C2370' : '#FFF6F7', iconLine: night ? '#FFF04D' : 'currentColor', iconOp: night ? '0' : '1', solidLine: night ? 'currentColor' : '#FFF04D', solidOp: night ? '1' : '0', bar: night ? '#FFDDE4' : '#1F2DBA', barText: night ? '#121750' : stocks[s.area],
      summary: 'Since yesterday I put away ' + plural(mails, 'mail', 'mails') + ' and ' + plural(papers, 'paper', 'papers') + ', and matched ' + plural(pays, 'payment', 'payments') + '.',
      mails: String(mails), papers: String(papers), pays: String(pays),
      days, isEmpty: days.length === 0, listCls: s.flip % 2 ? 'a-in' : 'a-in2',
      hows: HOW.map((label) => ({ label, on: s.how === label, bg: s.how === label ? ink : 'transparent', fg: s.how === label ? paper : ink, pick: () => this.put({ how: label, fresh: null, flip: s.flip + 1 }) })),
      tabs: [tab('All', null), tab('Mail', mails), tab('Papers', papers), tab('Money', pays)],
      topScroll: (e) => this.topScroll(e), shutMenu: (e) => { e.currentTarget.closest('details').open = false; },
      areas: ['Everything', 'Household', 'Business'].map((label) => ({ label: label === 'Everything' ? 'All' : label, longLabel: label === 'Everything' ? 'All areas' : label, find: label === 'Everything' ? 'Find or ask' : 'Find in ' + label + ', or ask', dot: stocks[label], strong: ({ Everything: '#FF6F91', Household: '#2FC27D', Business: '#4A9DFF' })[label], ring: s.area === label ? '#FFF04D' : 'transparent', weight: s.area === label ? 600 : 400, on: s.area === label, bg: s.area === label ? ink : 'transparent', fg: s.area === label ? paper : ink, pick: () => this.put({ area: label, fresh: null, flip: s.flip + 1 }) }))
    };
  }
}
