  // The question on Today about an item, on top of its side sheet (#489): the same card, answered here or there.
  // `ask`: { q, why, yes, no }, where `yes` and `no` are the lines an answer leaves.
  askVals(key, ask, s) {
    const got = (s.asked || {})[key];
    const pick = (label) => () => this.put({ asked: { ...(s.asked || {}), [key]: label } });
    return {
      openReview: !!ask, reviewOpen: !!ask && !got, reviewStays: !!ask && !got, reviewDone: !!ask && !!got,
      reviewQ: ask ? ask.q : '', reviewWhy: ask ? ask.why : '', reviewSaid: ask && got ? (got === 'Yes' ? ask.yes : ask.no) : '',
      reviewAnswers: ask ? ['Yes', 'No'].map((label) => ({ label, isArea: false, strong: '', pick: pick(label) })) : [],
      undoReview: () => { const asked = { ...(s.asked || {}) }; delete asked[key]; this.put({ asked }); }
    };
  }
