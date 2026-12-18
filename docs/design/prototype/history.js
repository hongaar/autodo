  // What happened to an item, newest first (#450): who did what, autodo's reason, and whether it learned it. A
  // reason the place line above it (`shown`) already gives is left out.
  // `lines`: { when, who: 'autodo' | 'You' | a name, what, why?, learned?, back? }. Folded to the latest line
  // until opened; a line autodo can undo has Put it back, after which it is struck through and stamped.
  histVals(key, lines, shown) {
    const s = this.cur();
    const open = !!(s.histOpen || {})[key];
    const back = s.histBack || {};
    const rows = (lines || []).map((l, i) => {
      const id = key + ':' + i;
      const isBack = !!back[id];
      const [day, time] = l.when.split(', ');
      const why = l.why && !(shown && shown.includes(l.why)) ? l.why : '';
      return { when: l.when, day, time: time || '', who: l.who, what: l.what, why, hasWhy: !!why, learned: !!l.learned,
        canBack: !!l.back && !isBack, isBack, deco: isBack ? 'line-through' : 'none', op: isBack ? 0.7 : 1,
        mine: l.who !== 'autodo', dot: l.who === 'autodo' ? 'solid' : 'hollow',
        putBack: () => this.put({ histBack: { ...back, [id]: true } }),
        undoBack: () => { const next = { ...back }; delete next[id]; this.put({ histBack: next }); } };
    });
    rows.reverse();
    const last = rows[0];
    return {
      hasHistory: rows.length > 0, fine: (this.props.nightShift ?? false) ? '#2c2e44' : '#ececef', fineInk: (this.props.nightShift ?? false) ? '#d6d6de' : '#2e2e34', histMore: rows.length > 1, histOpen: open, histShut: !open,
      histRows: open ? rows : [], histLast: last ? [last] : [],
      histToggle: open ? 'Show less' : 'Show all ' + rows.length + ' steps',
      toggleHist: () => this.put({ histOpen: { ...(s.histOpen || {}), [key]: !open } })
    };
  }
