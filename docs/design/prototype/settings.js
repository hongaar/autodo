class Component extends DCLogic {
  defs() {
    return [
      { g: 'You', key: 'you.name', type: 'text', def: 'Alex', name: 'What I call you', help: 'Used in the report and in drafts. Also in Your profile.', w: 7 },
      { g: 'Look', key: 'look.night_shift', type: 'choice', def: 'Follow this device', opts: ['Follow this device', 'Always', 'Never'], name: 'Night shift', help: 'The dark version of the page. Also in Your profile.' },
      { g: 'Look', key: 'look.text_size', type: 'choice', def: 'Normal', opts: ['Normal', 'Large'], name: 'Text size', help: 'Large makes everything a step bigger.' },
      { g: 'Look', key: 'look.motion', type: 'bool', def: true, name: 'Things move when they change', help: 'Off keeps the page still.' },
      { g: 'Regional settings', key: 'region.language', type: 'choice', def: 'English', opts: ['English', 'Nederlands'], name: 'Language', help: 'The screens, and what I write and ask the AI in, for everyone on this computer.' },
      { g: 'Regional settings', key: 'region.time_format', type: 'choice', def: '24-hour', opts: ['24-hour', '12-hour'], name: 'Time format', help: '13:30 or 1:30 PM, on every screen.' },
      { g: 'Trust', key: 'trust.level', type: 'choice', def: 'I act when I am sure', opts: ['I always ask first', 'I act when I am sure', 'I act whenever I can'], name: 'How much I do on my own', help: 'What I do without asking first. Also in What I may do.' },
      { g: 'Trust', key: 'trust.raise_after', type: 'num', def: 20, min: 5, max: 200, unit: 'actions', name: 'Propose more after this many kept actions', help: 'How many actions you kept before I ask to do more on my own.' },
      { g: 'Trust', key: 'trust.step_down_undos', type: 'num', def: 3, min: 1, max: 20, unit: 'undos', name: 'Step down after this many undos', help: 'How many put-backs make me ask first again.' },
      { g: 'Trust', key: 'trust.step_down_window', type: 'num', def: 20, min: 5, max: 200, unit: 'actions', name: 'Among the last this many actions', help: 'The undos above are counted among this many of my last actions.' },
      { g: 'AI', key: 'ai.model', type: 'choice', def: 'model-a', opts: ['model-a', 'chat-7b'], name: 'The model I use', help: 'The one AI model that does all my work. Also in Connections.' },
      { g: 'AI', key: 'ai.hide_names', type: 'bool', def: true, name: 'Hide names and numbers first', help: 'Before anything goes to an online AI service. IDs like IBANs are always hidden.' },
      { g: 'AI', key: 'ai.monthly_limit', type: 'text', def: '10.00', name: 'Most I may spend on AI in a month', help: 'When it is reached I stop and tell you. Empty is no limit. Also in Connections.', w: 5 },
      { g: 'AI', key: 'ai.currency', type: 'text', def: 'EUR', name: 'Currency of AI costs', help: 'The three letters of the currency your AI services bill in.', w: 4 },
      { g: 'AI', key: 'ai.threshold', type: 'text', def: '0.70', name: 'How sure an answer must be', help: 'Below this I leave the decision to you.', w: 4 },
      { g: 'AI', key: 'ai.thinking', type: 'bool', def: false, name: 'The model thinks first', help: 'Slower and dearer, sometimes better.' },
      { g: 'Mail', key: 'mail.check_minutes', type: 'num', def: 15, min: 5, max: 120, unit: 'minutes', name: 'How often I look for new mail', help: 'Shorter is quicker, and costs a little more.' },
      { g: 'Mail', key: 'mail.follow_up_days', type: 'choice', def: '5 days', opts: ['Off', '3 days', '5 days', '7 days', '14 days'], name: 'Follow up on mail you sent', help: 'When a mail you sent asks something and no answer comes in this time, I put a todo on Today. Off: I stop waiting for answers.' },
      { g: 'Papers', key: 'papers.inbox_area', type: 'choice', def: 'Household', opts: ['Household', 'Business'], name: 'Area for files in the inbox', help: 'Where a file goes when I cannot tell its area.' },
      { g: 'Papers', key: 'backup.every_minutes', type: 'num', def: 60, min: 15, max: 1440, unit: 'minutes', name: 'How often I make a backup', help: 'I upload a copy only when something changed since the last one.' },
      { g: 'Money', key: 'money.exchange_rates', type: 'bool', def: false, name: 'Fetch exchange rates', help: 'Daily rates from the ECB, to show amounts in other currencies.' },
      { g: 'Updates', key: 'updates.release_check', type: 'bool', def: false, name: 'Look for new versions', help: 'Once a day I ask autodo.now which version is the newest. Nothing else is sent.' },
      { g: 'Updates', key: 'updates.channel', type: 'choice', def: 'Stable', opts: ['Stable', 'Next'], name: 'Which versions', help: 'Stable, or next to try versions before they are stable.' },
      { g: 'This installation', key: 'computer.name', type: 'text', def: 'autodo', name: 'Name of this computer', help: 'Shown in the audit log and when you share with another computer.', w: 8 },
      { g: 'This installation', key: 'computer.lan', type: 'bool', def: false, name: 'Open on the home network', help: 'Off: only this computer can open autodo.' },
      { g: 'This installation', key: 'computer.tailnet', type: 'bool', def: false, name: 'Open on your tailnet', help: 'On: your devices on your Tailscale network open me at autodo.example-tailnet.ts.net, from anywhere, with your login. Needs the Tailscale key in Connections.' },
      { g: 'This installation', key: 'computer.hostnames', type: 'text', def: 'autodo.local', name: 'Names on the certificate', help: 'Host names or addresses other devices use to reach autodo. Use local names, such as laptop.local: any other name makes a new certificate, which each device must trust again. Takes effect after a restart.', w: 12 }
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
  cur() { return { view: 'all', v: {}, draft: {}, q: '', changedOnly: false, text: null, saved: false, flip: 0, ...__STATE__, _view: this.props.view, ...(this.state && this.state._view === this.props.view ? this.state : {}) }; }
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
    // the full table
    const q = s.q.trim().toLowerCase();
    const rows = defs.filter((d) => (!s.changedOnly || d.key in s.v) && (!q || (d.name + ' ' + d.help + ' ' + d.key).toLowerCase().includes(q)));
    const tgroups = [...new Set(rows.map((d) => d.g))].map((g) => ({ name: g, rows: rows.filter((d) => d.g === g).map((d) => ({ ...ctl(d), help: d.help })) }));
    // as text
    const base = this.doc(s), text = s.text ?? base, res = this.check(s, text), nNext = Object.keys(res.next).length;
    const badLines = new Set(res.errors.map((e) => e.n));
    const canSave = res.errors.length === 0 && nNext > 0;
    const go = (view) => () => this.put({ view, text: null, saved: false, flip: s.flip + 1 });
    return {
      bg, ink, soft, stamp, hlText: night ? '#FFF04D' : '#1F2DBA', hl: night ? '#3B45C4' : '#FFF04D', act: night ? '#FFDDE4' : '#1F2DBA', actText: night ? '#1C2370' : '#FFF6F7', iconLine: night ? '#FFF04D' : 'currentColor', iconOp: night ? '0' : '1', solidLine: night ? 'currentColor' : '#FFF04D', solidOp: night ? '1' : '0', viewCls: s.flip % 2 ? 'a-in' : 'a-in2',
      isAll: s.view === 'all', isText: s.view === 'text',
      goText: go('text'), goTable: go('all'),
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
      saved: s.saved, saveBg: canSave ? ink : 'transparent', saveFg: canSave ? (night ? '#1C2370' : '#FFF6F7') : ink, saveBorder: canSave ? '2px solid ' + ink : '2px dashed ' + ink, saveOp: canSave ? 1 : 0.55, cantSave: !canSave,
      save: () => { if (!canSave) return; const v = { ...s.v }; Object.entries(res.next).forEach(([k, val]) => { const d = defs.find((x) => x.key === k); if (val === d.def) delete v[k]; else v[k] = val; }); this.put({ v, text: null, saved: true, draft: {} }); },
      edited: s.text !== null && s.text !== base, discard: () => this.put({ text: null })
    };
  }
}
