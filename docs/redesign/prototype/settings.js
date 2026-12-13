class Component extends DCLogic {
  defs() {
    const paper = [{ label: 'Pink', sw: '#FFDDE4' }, { label: 'Mint', sw: '#CFF3DD' }, { label: 'Sky', sw: '#CFE6FF' }, { label: 'Butter', sw: '#FFF1B8' }];
    return [
      { g: 'You', key: 'you.name', type: 'text', def: 'Alex', name: 'What I call you', help: 'Used in the report and in drafts.', w: 7 },
      { g: 'You', key: 'you.language', type: 'choice', def: 'English', opts: ['English', 'Nederlands'], name: 'Language', help: 'The language I write in.' },
      { g: 'You', key: 'you.week_starts', type: 'choice', def: 'Monday', opts: ['Monday', 'Sunday'], name: 'First day of the week', help: 'For "this week" and "next week".' },
      { g: 'Areas', key: 'areas.household.paper', type: 'choice', def: 'Mint', opts: paper, name: 'Paper for Household', help: 'The colour of the page when you look at Household.' },
      { g: 'Areas', key: 'areas.business.on', type: 'bool', def: true, name: 'I keep a Business area', help: 'Off hides Business, VAT and invoices. Nothing is thrown away.' },
      { g: 'Areas', key: 'areas.business.paper', type: 'choice', def: 'Sky', opts: paper, name: 'Paper for Business', help: 'The colour of the page when you look at Business.' },
      { g: 'Trust', key: 'trust.level', type: 'choice', def: 'I act when I am sure', opts: ['I always ask first', 'I act when I am sure', 'I act whenever I can'], name: 'How much I do on my own', help: 'Sets every kind of action that can be undone. For the rest I always ask.' },
      { g: 'Trust', key: 'trust.undo_days', type: 'num', def: 30, min: 7, max: 365, unit: 'days', name: 'How long you can put things back', help: 'After this, a line on the receipt can no longer be undone.' },
      { g: 'Today', key: 'today.soon_days', type: 'num', def: 7, min: 2, max: 30, unit: 'days', name: 'What "soon" means', help: 'How far ahead Today looks.' },
      { g: 'Today', key: 'today.tomorrow_hour', type: 'num', def: 7, min: 0, max: 23, unit: "o'clock", name: 'When "Tomorrow" comes back', help: 'A card you move to tomorrow returns at this hour.' },
      { g: 'Today', key: 'today.report_by_mail', type: 'bool', def: false, name: 'I mail you the report', help: 'One mail each morning with the headline and what needs you.' },
      { g: 'Mail', key: 'mail.check_minutes', type: 'num', def: 15, min: 5, max: 120, unit: 'minutes', name: 'How often I look for new mail', help: 'Shorter is quicker, and costs a little more.' },
      { g: 'Mail', key: 'mail.noise_folder', type: 'text', def: 'Newsletters', name: 'Folder for newsletters', help: 'Where mail that asks nothing of you goes.', w: 11 },
      { g: 'Papers', key: 'papers.name_pattern', type: 'text', def: '{date} {who} {what}', name: 'How I name a paper', help: 'Use {date}, {who}, {what} and {amount}.', w: 18 },
      { g: 'Papers', key: 'papers.keep_original_name', type: 'bool', def: true, name: 'Remember the original name', help: 'So you can still find a paper by the name it came with.' },
      { g: 'Money', key: 'money.match_days', type: 'num', def: 5, min: 0, max: 30, unit: 'days', name: 'How far apart a payment and its paper may be', help: 'Further apart, and I ask before I match them.' },
      { g: 'Money', key: 'money.vat_percent', type: 'num', def: 21, min: 0, max: 100, unit: '%', name: 'VAT I set aside', help: 'Used for the "set aside" sentence on Money.' },
      { g: 'AI and privacy', key: 'ai.monthly_limit', type: 'num', def: 10, min: 0, max: 200, unit: 'euro', name: 'Most I may spend on AI in a month', help: 'When it is reached I stop and tell you on Today.' },
      { g: 'AI and privacy', key: 'ai.hide_names', type: 'bool', def: true, name: 'Hide names and numbers first', help: 'Before anything goes to an online AI model. ID numbers like IBANs are always hidden.' },
      { g: 'Backup', key: 'backup.hour', type: 'num', def: 3, min: 0, max: 23, unit: "o'clock", name: 'When I make the backup', help: 'Once a day, at this hour.' },
      { g: 'Backup', key: 'backup.keep_days', type: 'num', def: 30, min: 7, max: 365, unit: 'days', name: 'How long I keep backups', help: 'Older ones are removed.' },
      { g: 'Look', key: 'look.night_shift', type: 'choice', def: 'Follow this device', opts: ['Follow this device', 'Always', 'Never'], name: 'Night shift', help: 'The dark version of the page.' },
      { g: 'Look', key: 'look.text_size', type: 'choice', def: 'Normal', opts: ['Normal', 'Large'], name: 'Text size', help: 'Large makes everything a step bigger.' },
      { g: 'Look', key: 'look.motion', type: 'bool', def: true, name: 'Things move when they change', help: 'Off keeps the page still.' }
    ];
  }
  easy() {
    return [
      { g: 'You', s: [['I call you', '@you.name', 'and write in', '@you.language']] },
      { g: 'Areas', s: [['Household is on', '@areas.household.paper', 'paper.'], ['I keep a Business area:', '@areas.business.on', '.'], ['Business is on', '@areas.business.paper', 'paper.']] },
      { g: 'Trust', s: [['How much I do on my own:', '@trust.level'], ['For what cannot be undone I always ask first, whatever you pick.'], ['I can put things back for', '@trust.undo_days', 'days.']] },
      { g: 'Today', s: [['"Soon" means the next', '@today.soon_days', 'days.'], ['What I move to tomorrow comes back at', '@today.tomorrow_hour', "o'clock."]] },
      { g: 'Look', s: [['Night shift:', '@look.night_shift'], ['Text is', '@look.text_size'], ['Things move when they change:', '@look.motion', '.']] },
      { g: 'Cost', s: [['I spend at most', '@ai.monthly_limit', 'euro a month on AI.']] }
    ];
  }
  optLabels(d) { return d.opts.map((o) => (typeof o === 'string' ? o : o.label)); }
  parse(d, raw) {
    const t = String(raw).trim();
    if (d.type === 'text') return t ? { ok: true, value: t } : { ok: false, why: 'This cannot be empty.' };
    if (d.type === 'num') {
      if (!/^\d+$/.test(t)) return { ok: false, why: 'This has to be a whole number from ' + d.min + ' to ' + d.max + '.' };
      const n = Number(t);
      return n < d.min || n > d.max ? { ok: false, why: 'This has to be from ' + d.min + ' to ' + d.max + '.' } : { ok: true, value: n };
    }
    if (d.type === 'bool') return /^(on|off)$/i.test(t) ? { ok: true, value: t.toLowerCase() === 'on' } : { ok: false, why: 'This is on or off.' };
    const hit = this.optLabels(d).find((o) => o.toLowerCase() === t.toLowerCase());
    return hit ? { ok: true, value: hit } : { ok: false, why: 'This has to be one of: ' + this.optLabels(d).join(', ') + '.' };
  }
  show(d, v) { return d.type === 'bool' ? (v ? 'on' : 'off') : String(v); }
  cur() { return { view: 'easy', v: {}, draft: {}, q: '', changedOnly: false, text: null, saved: false, flip: 0, ...__STATE__, _view: this.props.view, ...(this.state && this.state._view === this.props.view ? this.state : {}) }; }
  put(patch) { this.setState({ ...this.cur(), ...patch }); }
  val(s, d) { return d.key in s.v ? s.v[d.key] : d.def; }
  doc(s) {
    const out = ['# autodo settings. One setting on a line: key = value', '# A line you leave out keeps the value it has.'];
    let g = null;
    this.defs().forEach((d) => { if (d.g !== g) { g = d.g; out.push('', '# ' + g); } out.push(d.key + ' = ' + this.show(d, this.val(s, d))); });
    return out.join('\n');
  }
  check(s, text) {
    const defs = this.defs(), errors = [], next = {}, seen = {};
    text.split('\n').forEach((line, i) => {
      const t = line.trim();
      if (!t || t[0] === '#') return;
      const m = t.match(/^([^=\s]+)\s*=\s*(.*)$/);
      const bad = (why) => errors.push({ n: i + 1, line: t, why });
      if (!m) return bad('I cannot read this line. Write it as key = value.');
      const d = defs.find((x) => x.key === m[1]);
      if (!d) {
        const near = defs.find((x) => x.key.split('.')[0] === m[1].split('.')[0] && (x.key.includes(m[1].split('.').pop()) || m[1].includes(x.key.split('.').pop())));
        return bad('I do not know a setting called ' + m[1] + '.' + (near ? ' Did you mean ' + near.key + '?' : ''));
      }
      if (seen[d.key]) return bad('This setting is also on line ' + seen[d.key] + '. Keep one.');
      seen[d.key] = i + 1;
      const r = this.parse(d, m[2]);
      if (!r.ok) return bad(r.why);
      if (r.value !== this.val(s, d)) next[d.key] = r.value;
    });
    return { errors, next };
  }
  renderVals() {
    const s = this.cur(), defs = this.defs();
    const night = (this.props.nightShift ?? false) || this.val(s, defs.find((d) => d.key === 'look.night_shift')) === 'Always';
    const bg = night ? '#121750' : '#FFF6F7', ink = night ? '#FFDDE4' : '#1F2DBA', soft = night ? '#1C2370' : '#FFDDE4', stamp = night ? '#FF9A90' : '#C2271D';
    const setVal = (d, value) => { const v = { ...s.v }, draft = { ...s.draft }; delete draft[d.key]; if (value === d.def) delete v[d.key]; else v[d.key] = value; this.put({ v, draft, saved: false }); };
    const ctl = (d) => {
      const value = this.val(s, d), drafting = d.key in s.draft, raw = drafting ? s.draft[d.key] : this.show(d, value);
      const r = drafting ? this.parse(d, raw) : { ok: true };
      const type = (e) => { const t = e.target.value, p = this.parse(d, t); if (p.ok && this.show(d, p.value) === t) setVal(d, p.value); else this.put({ draft: { ...s.draft, [d.key]: t } }); };
      const blur = () => { if (d.key in s.draft) { const p = this.parse(d, s.draft[d.key]); if (p.ok) setVal(d, p.value); } };
      return {
        key: d.key, label: d.name, isField: d.type === 'text' || d.type === 'num', isChoice: d.type === 'choice', isBool: d.type === 'bool',
        raw, type, blur, mode: d.type === 'num' ? 'numeric' : 'text', width: (d.type === 'num' ? 3.4 : d.w || 8) + 'em', line: r.ok ? ink : stamp,
        hasBad: !r.ok, bad: r.ok ? '' : r.why + ' I kept ' + this.show(d, value) + '.',
        opts: d.type === 'choice' ? d.opts.map((o) => { const label = typeof o === 'string' ? o : o.label, on = value === label, sw = typeof o === 'string' ? null : o.sw; return { label, on, bg: on ? (sw || ink) : 'transparent', fg: on ? (sw ? '#1F2DBA' : bg) : ink, pick: () => setVal(d, label) }; }) : [],
        on: value === true, boolText: value ? 'on' : 'off', boolBg: value ? ink : 'transparent', boolFg: value ? bg : ink, toggle: () => setVal(d, !value),
        changed: d.key in s.v, reset: () => setVal(d, d.def), was: 'It came as ' + this.show(d, d.def) + '.'
      };
    };
    const changed = defs.filter((d) => d.key in s.v);
    // the short list: sentences made of words and controls
    const groups = this.easy().map((g) => ({
      name: g.g,
      lines: g.s.map((parts) => {
        const items = [], bads = [];
        parts.forEach((p, i) => {
          if (p === '.') return;
          const dot = (parts[i + 1] || '') === '.', tight = '.34em';
          if (p[0] === '@') { const c = ctl(defs.find((d) => d.key === p.slice(1))); if (c.hasBad) bads.push(c.bad); items.push({ ...c, isWord: false, gap: tight, after: dot ? '.' : '' }); }
          else p.split(' ').forEach((w, j, all) => items.push({ isWord: true, word: w, isField: false, isChoice: false, isBool: false, after: '', gap: j === all.length - 1 ? tight : '.3em' }));
        });
        return { items, hasBad: bads.length > 0, bad: bads.join(' ') };
      })
    }));
    // the full table
    const q = s.q.trim().toLowerCase();
    const rows = defs.filter((d) => (!s.changedOnly || d.key in s.v) && (!q || (d.name + ' ' + d.help + ' ' + d.key).toLowerCase().includes(q)));
    const tgroups = [...new Set(rows.map((d) => d.g))].map((g) => ({ name: g, rows: rows.filter((d) => d.g === g).map((d) => ({ ...ctl(d), help: d.help })) }));
    // as text
    const base = this.doc(s), text = s.text ?? base, res = this.check(s, text), nNext = Object.keys(res.next).length;
    const badLines = new Set(res.errors.map((e) => e.n));
    const canSave = res.errors.length === 0 && nNext > 0;
    const go = (view) => () => this.put({ view, text: null, saved: false, flip: s.flip + 1 });
    const tab = (id, label) => ({ label, on: s.view === id || (id === 'all' && s.view === 'text'), bg: (s.view === id || (id === 'all' && s.view === 'text')) ? ink : 'transparent', fg: (s.view === id || (id === 'all' && s.view === 'text')) ? bg : ink, pick: go(id) });
    return {
      bg, ink, soft, stamp, hlText: '#1F2DBA', viewCls: s.flip % 2 ? 'a-in' : 'a-in2',
      tabs: [tab('easy', 'The short list'), tab('all', 'All settings')],
      isEasy: s.view === 'easy', isAll: s.view === 'all', isText: s.view === 'text',
      groups, goAll: go('all'), goText: go('text'), goTable: go('all'),
      q: s.q, typeQ: (e) => this.put({ q: e.target.value }), hasQ: !!s.q, clearQ: () => this.put({ q: '' }),
      changedOnly: s.changedOnly, toggleChanged: () => this.put({ changedOnly: !s.changedOnly }), chBg: s.changedOnly ? ink : 'transparent', chFg: s.changedOnly ? bg : ink,
      changedLabel: 'Changed only (' + changed.length + ')',
      countLine: rows.length === defs.length ? defs.length + ' settings. ' + (changed.length ? changed.length + ' differ from how they came.' : 'All as they came.') : rows.length + ' of ' + defs.length + ' settings.',
      tgroups, noRows: rows.length === 0, noRowsLine: s.changedOnly && !q ? 'Nothing is changed. Everything is as it came.' : 'No setting with those words.',
      hasChanged: changed.length > 0, resetAll: () => this.put({ v: {}, draft: {} }),
      text, typeText: (e) => this.put({ text: e.target.value, saved: false }), rowsN: text.split('\n').length + 1,
      gutter: text.split('\n').map((_, i) => ({ n: i + 1, color: badLines.has(i + 1) ? stamp : ink, weight: badLines.has(i + 1) ? 700 : 400, op: badLines.has(i + 1) ? 1 : 0.5 })),
      hasErrors: res.errors.length > 0, errors: res.errors.map((e) => ({ where: 'Line ' + e.n, line: e.line, why: e.why })),
      errorHead: res.errors.length === 1 ? 'I cannot save this yet. One line is wrong:' : 'I cannot save this yet. ' + res.errors.length + ' lines are wrong:',
      isClean: res.errors.length === 0 && nNext === 0 && !s.saved, isReady: canSave, readyLine: nNext === 1 ? 'One setting changes. Nothing is applied until you save.' : nNext + ' settings change. Nothing is applied until you save.',
      saved: s.saved, saveBg: canSave ? '#FFF04D' : 'transparent', saveFg: canSave ? '#1F2DBA' : ink, saveBorder: canSave ? '2px solid #FFF04D' : '2px dashed ' + ink, saveOp: canSave ? 1 : 0.55, cantSave: !canSave,
      save: () => { if (!canSave) return; const v = { ...s.v }; Object.entries(res.next).forEach(([k, val]) => { const d = defs.find((x) => x.key === k); if (val === d.def) delete v[k]; else v[k] = val; }); this.put({ v, text: null, saved: true, draft: {} }); },
      edited: s.text !== null && s.text !== base, discard: () => this.put({ text: null })
    };
  }
}
