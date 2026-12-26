  // What happened to an item, newest first (#450): who did what, autodo's reason, and whether it learned it. A
  // reason the place line above it (`shown`) already gives is left out.
  // `lines`: { when, who: 'autodo' | 'You' | a name, what, why?, learned?, back? }. Closed
  // until opened; a line autodo can undo has Put it back, after which it is struck through and stamped.
  histVals(key, lines, shown) {
    const s = this.cur();
    const open = !!(s.histOpen || {})[key];
    const fix = !!(s.fixOpen || {})[key] || !!s.mailMoving || !!s.moving;
    const back = s.histBack || {};
    const rows = (lines || []).map((l, i) => {
      const id = key + ':' + i;
      const isBack = !!back[id];
      const [day, time] = l.when.split(', ');
      const why = l.why && !(shown && shown.includes(l.why)) ? l.why : '';
      return { when: l.when, day, time: time || '', who: l.who, what: l.what, why, hasWhy: !!why, learned: !!l.learned,
        canBack: !!l.back && !isBack, isBack, deco: isBack ? 'line-through' : 'none', op: 1,
        mine: l.who !== 'autodo', dot: l.who === 'autodo' ? 'solid' : 'hollow',
        putBack: () => this.put({ histBack: { ...back, [id]: true } }),
        undoBack: () => { const next = { ...back }; delete next[id]; this.put({ histBack: next }); } };
    });
    rows.reverse();
    return {
      hasHistory: rows.length > 0, histOpen: open, histOpenNot: !open, histRows: rows,
      fixOpen: fix, fixOpenNot: !fix,
      toggleFix: () => this.put({ mailMoving: false, moving: false, fixOpen: { ...(s.fixOpen || {}), [key]: !fix } }),
      toggleHist: () => this.put({ histOpen: { ...(s.histOpen || {}), [key]: !open } })
    };
  }
