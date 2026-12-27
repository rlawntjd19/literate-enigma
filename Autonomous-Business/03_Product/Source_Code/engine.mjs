// PencilScreen rules engine. Pure functions, no I/O: the website and the paid report both import this file.
// Rule source: SBA SOP 50 10 8.1 (Technical Policy Updates, effective 2026-10-01), Appendix 15,
// as revised by SBA Procedural Notice 5000-883564 (effective 2026-11-11).
export const RULES = {
  version: 'SOP 50 10 8.1 (effective 2026-10-01), as revised by Procedural Notice 5000-883564',
  minDSC: { initial: 1.25, expansion: 1.15, buyout: 1.25, esop: 1.25 },
  equityPct: 0.10,
  limitedEquityShare: 0.5,
  veteran: { limitedEquityShare: 1, from: '2026-11-11', until: '2027-09-30' }, // by date the SBA loan number is issued
  qoeThreshold: 3_000_000,
  internalValuationMax: 350_000,
  loanCap: 5_000_000,
  businessTermYears: 10,
  consultingMaxMonths: 24,
};
// PencilScreen's own screening tolerances. These are NOT SBA rules.
export const HOUSE = { taxVsBooksTol: 0.02, depositsTol: 0.05, revenueDrop: -0.05 };
export const TYPE_LABEL = { initial: 'Initial Acquisition', expansion: 'Business Expansion', buyout: 'Owner Buyout', esop: 'ESOP / Cooperative' };

const n = (x) => (x === undefined || x === null || x === '' ? 0 : Number(x));
const given = (x) => x !== undefined && x !== null && x !== '';

// The credit standards that apply, which can differ from the label the client chose (App. 15, B).
export function creditType(d) {
  if (d.type === 'expansion') {
    const mismatch = given(d.buyerNaics) && given(d.targetNaics) && String(d.buyerNaics).slice(0, 4) !== String(d.targetNaics).slice(0, 4);
    if (mismatch || (given(d.buyerOperatingYears) && n(d.buyerOperatingYears) < 2)) return 'initial';
  }
  if (d.type === 'buyout' && given(d.newOwnerMonths) && n(d.newOwnerMonths) < 24 && d.newOwnerControls !== false) return 'initial';
  return d.type;
}

// Veterans owning at least half after closing may fill the whole injection from limited sources, for a limited time
// (App. 15, C.2.a.ii.c). loanDate is the expected SBA loan number date; without one, today is used.
export function veteranRule(d) {
  if (!d.veteranBuyer) return 'no';
  const on = given(d.loanDate) ? String(d.loanDate).slice(0, 10) : new Date().toISOString().slice(0, 10);
  return on >= RULES.veteran.from && on <= RULES.veteran.until ? 'applies' : 'outside dates';
}
export const limitedShare = (d) => (veteranRule(d) === 'applies' ? RULES.veteran.limitedEquityShare : RULES.limitedEquityShare);

export function annualPayment(principal, rate, years) {
  if (principal <= 0) return 0;
  const m = years * 12, r = rate / 12;
  return 12 * (r === 0 ? principal / m : (principal * r) / (1 - Math.pow(1 + r, -m)));
}

export function validate(input) {
  const e = [], d = input?.deal ?? {}, y = input?.years ?? [];
  if (!RULES.minDSC[d.type]) e.push('Transaction type must be initial, expansion, buyout or esop.');
  if (!(n(d.price) > 0)) e.push('Purchase price must be greater than zero.');
  if (n(d.realEstateValue) >= n(d.price) && n(d.price) > 0) e.push('Real estate value must be less than the total price.');
  if (!(n(d.rate) > 0 && n(d.rate) < 0.3)) e.push('Interest rate must be a decimal between 0 and 0.30, for example 0.1025.');
  if (y.length < 1) e.push('At least one full fiscal year is required.');
  y.forEach((v, i) => { for (const k of ['revenue', 'netIncome']) if (!given(v[k])) e.push(`Year ${i + 1}: ${k} is required.`); });
  const walk = (o, p) => Object.entries(o ?? {}).forEach(([k, v]) => {
    if (v && typeof v === 'object') walk(v, `${p}${k}.`);
    else if (typeof v === 'number' && !Number.isFinite(v)) e.push(`${p}${k} is not a number.`);
  });
  walk(input, '');
  if (given(d.loanDate) && (!/^\d{4}-\d{2}-\d{2}/.test(String(d.loanDate)) || Number.isNaN(Date.parse(String(d.loanDate).slice(0, 10))))) e.push('Expected SBA loan approval date must look like 2027-03-01.');
  for (const k of ['workingCapital', 'closingCosts', 'realEstateValue', 'buyerCash', 'minorityEquity', 'existingDebtService'])
    if (n(d[k]) < 0) e.push(`${k} cannot be negative.`);
  if (n(d.sellerNote?.amount) < 0) e.push('Seller note cannot be negative.');
  (input.addbacks ?? []).forEach((a, i) => {
    if (!['A', 'B', 'C'].includes(a.evidence)) e.push(`Add-back ${i + 1}: evidence must be A, B or C.`);
    if ((a.amounts ?? []).length !== y.length) e.push(`Add-back ${i + 1}: needs one amount per fiscal year.`);
  });
  return e;
}

// Which cases a positive add-back counts in, and why it was left out. Amounts that lower earnings always count:
// thin paperwork is a reason to doubt a gain, never a reason to ignore a reduction.
export function classifyAddback(a) {
  const hits = (a.amounts ?? []).filter((x) => n(x) > 0).length;
  if (hits === 0) return { documented: true, strict: true, reason: '' };
  if (a.category === 'unreported_cash') return { documented: false, strict: false, reason: 'Income that is not on the tax return cannot be verified against IRS transcripts.' };
  if (a.category === 'one_time' && hits >= 2) return { documented: false, strict: false, reason: `Labelled one-time but appears in ${hits} fiscal years.` };
  if (a.evidence === 'C') return { documented: false, strict: false, reason: 'No supporting document.' };
  if (a.evidence === 'B') return { documented: true, strict: false, reason: 'Partly documented; excluded from the strict case.' };
  return { documented: true, strict: true, reason: '' };
}

export function earnings(input) {
  const rep = n(input.replacementSalary), cls = (input.addbacks ?? []).map((a) => ({ ...a, ...classifyAddback(a) }));
  const years = input.years.map((y, i) => {
    const reported = n(y.netIncome) + n(y.interest) + n(y.taxes) + n(y.depreciation) + n(y.amortization);
    const comp = n(y.ownerComp) - rep; // blank seller pay is zero, so the new owner's salary still comes out
    const rent = n(input.deal.realEstateValue) > 0 ? n(y.rentToSeller) : 0;
    const buyerEbitda = creditType(input.deal) === 'expansion' ? n(y.buyerEbitda) : 0;
    const sum = (f) => cls.reduce((s, a) => { const x = n(a.amounts[i]); return s + (x < 0 || f(a) ? x : 0); }, 0);
    const base = reported + comp + rent + buyerEbitda;
    return { label: y.label ?? `FY${i + 1}`, revenue: n(y.revenue), reported, comp, rent, buyerEbitda,
      marketed: base + sum(() => true), documented: base + sum((a) => a.documented), strict: base + sum((a) => a.strict) };
  });
  return { years, addbacks: cls };
}

export function structure(deal) {
  const price = n(deal.price), re = n(deal.realEstateValue), wc = n(deal.workingCapital), cc = n(deal.closingCosts);
  const uses = price + wc + cc, bpp = price - re, note = deal.sellerNote ?? {}, noteAmt = n(note.amount);
  const standby = note.standby === 'full', minority = n(deal.minorityEquity);
  const eqBase = creditType(deal) === 'buyout' ? price : uses;
  const required = deal.type === 'esop' ? 0 : RULES.equityPct * eqBase;
  const limited = (standby ? noteAmt : 0) + minority;
  const limitedCounted = Math.min(limited, required * limitedShare(deal));
  const cashNeeded = required - limitedCounted;
  const cash = given(deal.buyerCash) ? n(deal.buyerCash) : cashNeeded;
  const loan = Math.max(0, uses - cash - noteAmt - minority);
  // Weighted on uses, before equity, rounded to the nearest full year (App. 15 B.1).
  const reTerm = Math.min(n(deal.realEstateTermYears) || 25, 25);
  const term = re > 0 ? Math.round((re * reTerm + (uses - re) * RULES.businessTermYears) / uses) : RULES.businessTermYears;
  const loanDS = annualPayment(loan, n(deal.rate), term);
  const noteTerm = note.interestOnly ? Math.min(n(note.termYears) || 10, 10) : n(note.termYears) || 10;
  const noteDS = standby ? 0 : annualPayment(noteAmt, n(note.rate), noteTerm);
  const existingDS = n(deal.existingDebtService);
  return { price, uses, bpp, required, limitedShare: limitedShare(deal), limited, limitedCounted, cashNeeded, cash, minority, noteAmt, standby, loan, term, loanDS, noteDS, existingDS, totalDS: loanDS + noteDS + existingDS };
}

export function coverage(years, key, ds) {
  const last = years.at(-1)[key], prev = years.length > 1 ? years.at(-2)[key] : null;
  const avg2 = prev === null ? null : (last + prev) / 2;
  const div = (x) => (x === null ? null : ds > 0 ? x / ds : Infinity);
  const best = avg2 === null ? last : Math.max(last, avg2);
  return { last, avg2, dscLast: div(last), dscAvg2: div(avg2), bestEarnings: best, dsc: div(best), basis: avg2 !== null && avg2 > last ? 'two-year average' : 'last fiscal year' };
}

// Highest price that still meets the minimum DSC, holding the seller note's share of price constant. Buyer cash stays at the
// amount entered; if none was entered, the buyer puts in the minimum at each price.
export function maxPrice(input, bestEarnings) {
  const d = input.deal, min = RULES.minDSC[creditType(d)], hard = creditType(d) === 'initial', share = n(d.sellerNote?.amount) / n(d.price), floor = n(d.realEstateValue) + 1;
  const ok = (p) => {
    const s = structure({ ...d, price: p, sellerNote: { ...(d.sellerNote ?? {}), amount: share * p } });
    return s.loan <= RULES.loanCap && (!hard || s.cash + 0.5 >= s.cashNeeded) && bestEarnings >= min * s.totalDS;
  };
  if (bestEarnings <= 0 || !ok(floor)) return 0;
  let lo = floor, hi = Math.max(n(d.price) * 5, 20_000_000);
  if (ok(hi)) return hi;
  for (let i = 0; i < 80; i++) { const m = (lo + hi) / 2; ok(m) ? (lo = m) : (hi = m); }
  return Math.floor(lo / 1000) * 1000;
}

export function screen(input) {
  const errors = validate(input);
  if (errors.length) return { ok: false, errors };
  const d = input.deal, min = RULES.minDSC[creditType(d)], s = structure(d), E = earnings(input), cases = {};
  for (const k of ['marketed', 'documented', 'strict']) {
    const c = coverage(E.years, k, s.totalDS);
    const affordable = Math.max(0, (c.bestEarnings / min - s.noteDS - s.existingDS) / annualPayment(1, n(d.rate), s.term));
    cases[k] = { ...c, pass: c.dsc >= min, maxPrice: maxPrice(input, c.bestEarnings), equityGap: Math.max(0, s.loan - affordable), cushion: c.bestEarnings - min * s.totalDS };
  }
  const stress = [0, -0.1, -0.2].map((e) => ({ earnings: e, dsc: [0, 0.01, 0.02].map((r) => {
    const x = structure({ ...d, rate: n(d.rate) + r }); return (cases.documented.bestEarnings * (1 + e)) / x.totalDS; }) }));
  let global = null;
  if (given(input.buyer?.personalObligations)) {
    const g = (cases.documented.bestEarnings + n(input.replacementSalary) + n(input.buyer.otherIncome)) / (s.totalDS + n(input.buyer.personalObligations));
    global = { dsc: g, pass: g >= 1 };
  }
  const flags = findFlags(input, s, E, cases, global, min);
  const blocked = flags.some((f) => f.level === 'blocker');
  const verdict = blocked ? 'restructure' : cases.strict.pass ? 'pencils' : cases.documented.pass ? 'pencils_if_supported' : cases.marketed.pass ? 'marketed_only' : 'does_not_pencil';
  return { ok: true, rules: RULES.version, creditType: creditType(d), min, structure: s, earnings: E, cases, stress, global, flags, verdict, qoeRequired: qoe(d, s) };
}

const qoe = (d, s) => ['initial', 'expansion'].includes(creditType(d)) && !d.specialPurpose && s.bpp >= RULES.qoeThreshold;

function findFlags(input, s, E, cases, global, min) {
  const d = input.deal, f = [], $ = (x) => '$' + Math.round(x).toLocaleString('en-US'), pc = (x) => (x * 100).toFixed(1) + '%';
  const add = (level, title, detail, cite) => f.push({ level, title, detail, cite });
  if (d.earnout) add('blocker', 'Earnout in the deal terms', 'Seller earnouts are prohibited. A rebate from seller to buyer is allowed, and must pay down the 7(a) principal.', 'App. 15, A (Seller earnouts/buyer rebates)');
  if (d.sellerStays && ['initial', 'expansion'].includes(d.type)) add('blocker', 'Seller stays on after closing', 'In this category the seller may not remain as officer, director, stockholder or employee. A consulting agreement is allowed.', 'App. 15, A');
  if (n(d.consultingMonths) > RULES.consultingMaxMonths) add('blocker', 'Consulting period too long', `${d.consultingMonths} months planned; the limit is 24 in aggregate, including extensions.`, 'App. 15, A');
  if (d.type === 'expansion') {
    if (given(d.buyerNaics) && given(d.targetNaics)) { if (String(d.buyerNaics).slice(0, 4) !== String(d.targetNaics).slice(0, 4)) add('fix', 'Does not qualify as a Business Expansion', 'Buyer and target are in different four-digit NAICS groups. This report tests the deal as an Initial Acquisition, at 1.25x.', 'App. 15, B'); }
    else add('watch', 'Expansion status not confirmed', 'The 1.15x minimum needs a matching four-digit NAICS group. Provide both codes.', 'App. 15, B');
    if (given(d.buyerOperatingYears) && n(d.buyerOperatingYears) < 2) add('fix', 'Buyer has under two full fiscal years', 'A Business Expansion needs at least two full fiscal years of operation under current ownership. This report tests the deal as an Initial Acquisition, at 1.25x.', 'App. 15, B');
    if (creditType(d) === 'expansion') {
      const own = input.years.some((y) => n(y.buyerEbitda) !== 0);
      if (own) add('watch', 'Coverage uses combined earnings', 'The buyer’s own EBITDA is included. The lender may combine the two when the acquired business will operate independently after the purchase, and has to justify it.', 'App. 15, C.2.b');
      else if (n(d.existingDebtService) > 0) add('fix', 'Buyer’s debt counted without its earnings', 'Yearly debt service that stays is in the test, but the buyer’s own EBITDA was not supplied. Coverage may be understated.', 'App. 15, C.2.b');
    }
  }
  if (d.type === 'buyout') {
    if (creditType(d) === 'initial') add('fix', 'Initial Acquisition credit standards apply', 'The incoming owner has worked there for under 24 months and will hold half or more, or the largest share. Minimum coverage, equity and the Quality of Earnings rule follow Initial Acquisition. The seller may still stay.', 'App. 15, B');
    else if (!given(d.newOwnerMonths)) add('watch', 'Incoming owner’s 24 months not confirmed', 'If the incoming owner has worked there for under 24 months and will hold half or more, stricter Initial Acquisition standards apply. That includes a Quality of Earnings report at $3,000,000.', 'App. 15, B');
  }
  if (s.loan > RULES.loanCap) add('blocker', '7(a) loan above the program maximum', `${$(s.loan)} is needed; the maximum is $5,000,000.`, '7(a) program limit');
  if (s.cash + 0.5 < s.cashNeeded) {
    const soft = ['expansion', 'buyout'].includes(creditType(d));
    add(soft ? 'fix' : 'blocker', 'Buyer cash below the minimum', `${$(s.cashNeeded)} needed from unlimited sources; ${$(s.cash)} shown.` + (soft ? ' The lender may reduce or waive this if liquidity is adequate, but then the loan cannot include permanent working capital.' : ' For an Initial Acquisition this cannot be reduced or waived.'), 'App. 15, C.2.a');
  }
  if (s.limited > s.limitedCounted + 0.5 && s.required > 0) add('watch', 'Standby or minority money over the cap', `Only ${$(s.limitedCounted)} of ${$(s.limited)} counts, because limited sources may supply no more than ${limitedShare(d) === 1 ? 'the required injection' : 'half the required injection'}.` + (d.veteranBuyer ? '' : ' If veterans will own at least half of the business, they can supply all of it until September 30, 2027.'), 'App. 15, C.2.a');
  if (veteranRule(d) === 'applies' && s.limited > 0) add('watch', 'Veteran buyer rule used', 'Standby notes and minority investors may supply the whole injection. Veterans must own at least 50% after closing, and the loan needs its SBA number by September 30, 2027. The lender must record veteran status, and may still ask for cash.', 'App. 15, C.2.a.ii.c; Notice 5000-883564');
  if (veteranRule(d) === 'outside dates') add('fix', 'Veteran buyer rule does not apply on this date', 'It covers loans that receive an SBA loan number from November 11, 2026 through September 30, 2027. The usual limit of half is used here.', 'App. 15, C.2.a.ii.c; Notice 5000-883564');
  if (s.noteAmt > 0 && !s.standby) add('watch', 'Seller note counts as debt', `The note is not on full standby for the life of the 7(a) loan, so ${$(s.noteDS)} a year is in debt service and none of it counts as equity.`, 'App. 15, C.2');
  if (qoe(d, s)) add('fix', 'Lender Quality of Earnings required', `Business Purchase Price of ${$(s.bpp)} is at or above $3,000,000. The QoE must include a cash proof for the trailing 12 months and last two fiscal years, and cannot be prepared by or for the seller. Allow time for it.`, 'App. 15, C.1.b');
  if (s.bpp <= RULES.internalValuationMax) add('watch', 'Lender may value the business itself', 'Allowed at $350,000 or less, unless buyer and seller have a close relationship.', 'App. 15, C.1.a');
  else add('watch', 'Independent valuation required', 'Ordered by and prepared for the lender. A valuation prepared for the buyer or seller cannot be used.', 'App. 15, C.1.a');
  if (given(d.valuation)) {
    const v = n(d.valuation), debt = s.loan + (s.standby ? 0 : s.noteAmt);
    if (s.bpp > v) add('fix', 'Price above valuation', `${$(s.bpp - v)} over the supplied value must be covered by equity.`, 'App. 15, C.1.a');
    if (!n(d.realEstateValue) && debt > v) add('fix', 'Debt above valuation', `Eligible debt of ${$(debt)} exceeds the ${$(v)} valuation.`, 'App. 15, A');
  }
  if (cases.marketed.pass && !cases.documented.pass) add('fix', 'Coverage depends on unsupported add-backs', `Coverage falls from ${cases.marketed.dsc.toFixed(2)}x as marketed to ${cases.documented.dsc.toFixed(2)}x on supported earnings. Document the excluded items or reprice.`, 'App. 15, C.2.b (Adjusted DSC)');
  E.addbacks.forEach((a) => { if (!a.strict && a.reason) add(a.documented ? 'watch' : 'fix', `Add-back: ${a.name}`, a.reason, 'App. 15, C.2.b'); });
  input.years.forEach((y) => {
    if (given(y.booksRevenue) && n(y.revenue) > 0) { const v = (n(y.booksRevenue) - n(y.revenue)) / n(y.revenue); if (Math.abs(v) > HOUSE.taxVsBooksTol) add('fix', `${y.label}: books do not match the tax return`, `Revenue on the P&L is ${pc(v)} ${v > 0 ? 'above' : 'below'} the return. Prepare a reconciliation.`.replace('-', ''), 'PencilScreen tolerance: 2%'); }
    if (given(y.deposits) && n(y.revenue) > 0) { const v = (n(y.deposits) - n(y.revenue)) / n(y.revenue); if (Math.abs(v) > HOUSE.depositsTol) add('fix', `${y.label}: bank deposits do not match revenue`, `Net deposits are ${pc(Math.abs(v))} ${v > 0 ? 'above' : 'below'} reported revenue. Sales tax, transfers, loans and accrual timing are the usual causes.`, 'PencilScreen tolerance: 5%'); }
  });
  if (E.years.length > 1) { const a = E.years.at(-2).revenue, b = E.years.at(-1).revenue, g = a ? b / a - 1 : 0; if (g < HOUSE.revenueDrop) add('watch', 'Revenue fell in the last fiscal year', `Down ${pc(-g)}. Expect the lender to ask why, even where the two-year average passes.`, 'PencilScreen tolerance: 5%'); }
  if (given(input.ttmRevenue)) { const g = n(input.ttmRevenue) / E.years.at(-1).revenue - 1; if (g < HOUSE.revenueDrop) add('watch', 'Trailing revenue is below the last fiscal year', `Down ${pc(-g)}. Interim statements are part of the lender's review.`, 'App. 15, C.2.b'); }
  if (E.years.length < 3) add('fix', 'Fewer than three fiscal years supplied', 'The lender analyses the three most recent year-ends.', 'App. 15, C.2.b');
  if (global && !global.pass) add('blocker', 'Global coverage below 1.00x', `Business and household cash flow covers ${global.dsc.toFixed(2)}x of all obligations.`, 'App. 15, C.2.b');
  if (!global && n(input.replacementSalary) > 0) add('watch', 'Buyer household cash flow not tested', 'Owner-compensation adjustments need a global cash flow of at least 1:1.', 'App. 15, C.2.b');
  if (n(input.replacementSalary) === 0 && input.years.some((y) => n(y.ownerComp) > 0)) add('fix', 'No salary allowed for the new owner', 'All seller pay was added back and nothing set aside for the buyer. The new owner’s pay must cover their obligations and living costs.', 'App. 15, C.2.b');
  if (n(input.replacementSalary) > 0 && input.years.some((y) => !given(y.ownerComp))) add('fix', 'Seller pay left blank', 'It was treated as zero, so the new owner’s salary was deducted in full. Enter the seller’s pay from the return, or 0 if the seller took only distributions.', 'App. 15, C.2.b');
  if (d.specialPurpose) add('watch', 'Special purpose property', 'Projections and a different valuation route may apply. This screen tests historical coverage only.', 'App. 15, C.2.b');
  const rank = { blocker: 0, fix: 1, watch: 2 };
  return f.sort((a, b) => rank[a.level] - rank[b.level]);
}
