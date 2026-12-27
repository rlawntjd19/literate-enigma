import test from 'node:test'; import assert from 'node:assert/strict';
import { screen, structure, annualPayment, classifyAddback, maxPrice, RULES } from '../Source_Code/engine.mjs';
const near = (a, b, t = 0.01) => assert.ok(Math.abs(a - b) <= t, `${a} vs ${b}`);
const base = (o = {}) => ({ replacementSalary: 80000, years: [1, 2, 3].map((i) => ({ label: 'FY' + i, revenue: 1000000, netIncome: 150000, interest: 5000, taxes: 0, depreciation: 25000, amortization: 0, ownerComp: 100000 })), addbacks: [], ...o, deal: { type: 'initial', price: 900000, rate: 0.10, workingCapital: 50000, closingCosts: 50000, ...(o.deal ?? {}) } });
const has = (r, t) => r.flags.some((f) => f.title.includes(t));

test('amortising payment matches the standard published factor', () => { near(annualPayment(100000, 0.10, 10) / 12, 1321.51); near(annualPayment(120000, 0, 10), 12000); assert.equal(annualPayment(0, .1, 10), 0); });
test('minimum DSC by category', () => assert.deepEqual(RULES.minDSC, { initial: 1.25, expansion: 1.15, buyout: 1.25, esop: 1.25 }));
test('base case by hand: 1.0M uses, 100k equity, 900k loan', () => {
  const r = screen(base()); assert.equal(r.structure.loan, 900000); near(r.structure.totalDS, 900000 * 0.0132151 * 12, 2);
  assert.equal(r.cases.strict.last, 150000 + 5000 + 25000 + 20000); near(r.cases.strict.dsc, 200000 / 142723, 0.001); assert.equal(r.verdict, 'pencils'); });
test('full-standby note counts for at most half of equity and adds no debt service', () => {
  const s = structure({ type: 'initial', price: 1000000, rate: .1, sellerNote: { amount: 200000, standby: 'full' } });
  assert.equal(s.required, 100000); assert.equal(s.limitedCounted, 50000); assert.equal(s.cashNeeded, 50000); assert.equal(s.noteDS, 0); assert.equal(s.loan, 750000); });
test('paying note is debt and gives no equity credit; interest-only is amortised at no more than 10 years', () => {
  const s = structure({ type: 'initial', price: 1000000, rate: .1, sellerNote: { amount: 100000, standby: 'none', rate: .06, termYears: 15, interestOnly: true } });
  assert.equal(s.limitedCounted, 0); near(s.noteDS, annualPayment(100000, .06, 10)); });
test('blended term is weighted on uses before equity', () => assert.equal(structure({ type: 'initial', price: 1000000, realEstateValue: 500000, rate: .1 }).term, 18));
test('buyout equity is based on price, not project cost', () => assert.equal(structure({ type: 'buyout', price: 500000, workingCapital: 100000, rate: .1 }).required, 50000));
test('QoE threshold: at 3.0M, by business price, not for buyouts', () => {
  const q = (d) => screen(base({ deal: d })).qoeRequired;
  assert.equal(q({ price: 3000000 }), true); assert.equal(q({ price: 2999999 }), false); assert.equal(q({ price: 3500000, realEstateValue: 600000 }), false);
  assert.equal(q({ price: 4000000, type: 'buyout' }), false); assert.equal(q({ price: 4000000, specialPurpose: true }), false); });
test('add-back rules', () => {
  assert.equal(classifyAddback({ category: 'unreported_cash', evidence: 'A', amounts: [1] }).documented, false);
  assert.equal(classifyAddback({ category: 'one_time', evidence: 'A', amounts: [5, 0, 5] }).documented, false);
  assert.equal(classifyAddback({ category: 'one_time', evidence: 'A', amounts: [0, 0, 5] }).strict, true);
  const b = classifyAddback({ category: 'personal', evidence: 'B', amounts: [5, 5] }); assert.equal(b.documented, true); assert.equal(b.strict, false); });
test('marketed-only verdict when coverage rests on unsupported add-backs', () => {
  const r = screen(base({ deal: { price: 1300000 }, addbacks: [{ name: 'Misc', category: 'personal', evidence: 'C', amounts: [90000, 90000, 90000] }] }));
  assert.equal(r.verdict, 'marketed_only'); assert.ok(has(r, 'unsupported add-backs')); assert.ok(r.cases.documented.equityGap > 0); });
test('two-year average can satisfy DSC when the last year alone does not', () => {
  const i = base(); i.years[1].netIncome = 250000; i.years[2].netIncome = 110000; const r = screen(i);
  assert.ok(r.cases.strict.dscLast < 1.25 && r.cases.strict.dscAvg2 >= 1.25 && r.cases.strict.pass); });
test('max price is the boundary', () => {
  const i = base(), p = screen(i).cases.strict.maxPrice, at = (x) => screen(base({ deal: { price: x } })).cases.strict.dsc;
  assert.ok(at(p) >= 1.25 && at(p + 2000) < 1.25); });
test('equity gap closes the shortfall exactly', () => {
  const r = screen(base({ deal: { price: 1300000 } })), g = r.cases.strict.equityGap; assert.ok(g > 0);
  near(screen(base({ deal: { price: 1300000, buyerCash: r.structure.cash + g } })).cases.strict.dsc, 1.25, 0.0001); });
test('blockers force restructure', () => {
  assert.equal(screen(base({ deal: { earnout: true } })).verdict, 'restructure'); assert.equal(screen(base({ deal: { sellerStays: true } })).verdict, 'restructure');
  assert.equal(screen(base({ deal: { type: 'buyout', sellerStays: true } })).verdict, 'pencils'); assert.equal(screen(base({ deal: { buyerCash: 10000 } })).verdict, 'restructure');
  assert.equal(screen(base({ deal: { consultingMonths: 24 } })).verdict, 'pencils'); assert.equal(screen(base({ deal: { price: 9000000 } })).verdict, 'restructure');
  assert.equal(screen(base({ deal: { type: 'expansion', buyerNaics: '238220', targetNaics: '561730' } })).creditType, 'initial');
  assert.equal(screen(base({ deal: { type: 'expansion', buyerNaics: '238220', targetNaics: '238210' } })).verdict, 'pencils'); });
test('data mismatch flags', () => { const i = base(); i.years[2].booksRevenue = 1100000; i.years[1].deposits = 800000; const r = screen(i); assert.ok(has(r, 'books do not match') && has(r, 'bank deposits')); });
test('invalid input returns errors, never numbers', () => {
  for (const b of [{}, { deal: {} }, base({ deal: { price: 0 } }), base({ deal: { rate: 10 } }), base({ deal: { price: NaN } }), base({ years: [] }), base({ addbacks: [{ name: 'x', evidence: 'A', amounts: [1] }] }), base({ deal: { workingCapital: -5 } }), base({ deal: { loanDate: '3/1/2027' } }), base({ deal: { loanDate: '2027-13-01' } })])
    { const r = screen(b); assert.equal(r.ok, false); assert.ok(r.errors.length); } });
test('loss-making target gives zero max price', () => { const i = base(); i.years.forEach((y) => (y.netIncome = -500000)); const r = screen(i); assert.equal(r.cases.strict.maxPrice, 0); assert.equal(r.verdict, 'does_not_pencil'); });

// Regressions found by the independent review, 2026-12-27.
const deal2 = { price: 1275000, workingCapital: 75000, closingCosts: 60000, rate: 0.1025 };
const yrs = (o) => [1, 2, 3].map((i) => ({ label: 'FY' + i, revenue: 2000000, netIncome: 200000, ...o }));
test('reductions to earnings count in every case, whatever their paperwork', () => {
  for (const evidence of ['A', 'B', 'C']) {
    const r = screen({ replacementSalary: 95000, deal: { type: 'initial', ...deal2 }, years: yrs({ ownerComp: 150000 }), addbacks: [{ name: 'Insurance payout', category: 'one_time', evidence, amounts: [0, -90000, -90000] }] });
    assert.equal(r.verdict, 'does_not_pencil'); near(r.cases.marketed.dsc, 0.81); near(r.cases.strict.dsc, r.cases.marketed.dsc, 1e-9);
  } });
test('strict never exceeds supported, and supported never exceeds marketed', () => {
  for (const category of ['personal', 'one_time', 'unreported_cash']) for (const evidence of ['A', 'B', 'C']) for (const amounts of [[1, -9e4, 5e4], [-3e4, 2e4, 2e4], [-1e4, -1e4, -1e4]]) {
    screen(base({ addbacks: [{ name: 'x', category, evidence, amounts }] })).earnings.years.forEach((y) => assert.ok(y.strict <= y.documented && y.documented <= y.marketed));
  } });
test('blank seller pay still deducts the new owner salary, and says so', () => {
  const run = (o) => screen({ replacementSalary: 95000, deal: { type: 'initial', ...deal2, price: 950000 }, years: yrs(o), addbacks: [] });
  assert.equal(run({}).cases.strict.dsc, run({ ownerComp: 0 }).cases.strict.dsc); assert.equal(run({}).verdict, 'does_not_pencil'); assert.ok(has(run({}), 'Seller pay left blank')); assert.ok(!has(run({ ownerComp: 0 }), 'Seller pay left blank')); });
test('a price that passes is never above the highest price shown', () => {
  for (const cash of [undefined, 178500, 250000, 400000, 600000]) for (const price of [900000, 1300000, 1650000]) {
    const r = screen({ replacementSalary: 95000, deal: { type: 'initial', ...deal2, price, buyerCash: cash }, years: yrs({ netIncome: 230000, ownerComp: 150000 }), addbacks: [] });
    if (r.verdict !== 'restructure') assert.equal(r.cases.strict.pass, r.cases.strict.maxPrice >= price - 1000, `${price} ${cash}`);
  } });
test('an expansion outside its industry group is tested and priced as an Initial Acquisition', () => {
  const run = (o) => screen({ replacementSalary: 95000, deal: { ...deal2, price: 1600000, ...o }, years: yrs({ netIncome: 240000, ownerComp: 150000 }), addbacks: [] });
  const bad = run({ type: 'expansion', buyerNaics: '238220', targetNaics: '561730' }), init = run({ type: 'initial' }); assert.equal(bad.min, 1.25); assert.deepEqual(bad.cases, init.cases); assert.equal(run({ type: 'expansion', buyerNaics: '238220', targetNaics: '238210' }).min, 1.15); });
test('buyer earnings count only in a qualifying expansion', () => {
  const run = (o) => screen(base({ years: base().years.map((y) => ({ ...y, buyerEbitda: 200000 })), deal: { existingDebtService: 150000, buyerNaics: '238220', targetNaics: '238210', ...o } }));
  assert.equal(run({ type: 'expansion' }).cases.strict.last, 400000); assert.equal(run({ type: 'initial' }).cases.strict.last, 200000); assert.equal(run({ type: 'expansion', targetNaics: '561730' }).cases.strict.last, 200000);
  assert.ok(has(screen(base({ deal: { type: 'expansion', existingDebtService: 150000 } })), 'debt counted without its earnings')); });
test('a buyout by a recent employee follows Initial Acquisition credit standards, but the seller may stay', () => {
  const run = (o) => screen(base({ years: base().years.map((y) => ({ ...y, netIncome: 900000 })), deal: { type: 'buyout', price: 3500000, sellerStays: true, ...o } }));
  assert.ok(run({ newOwnerMonths: 6 }).qoeRequired); assert.notEqual(run({ newOwnerMonths: 6 }).verdict, 'restructure'); assert.equal(run({ newOwnerMonths: 6 }).structure.required, 360000);
  assert.ok(!run({ newOwnerMonths: 30 }).qoeRequired); assert.ok(!run({ newOwnerMonths: 6, newOwnerControls: false }).qoeRequired); assert.ok(has(run({}), '24 months not confirmed')); });

// SBA Procedural Notice 5000-883564, effective 2026-11-11.
test('veteran buyers can fill the whole injection from standby notes and minority equity, within the dates', () => {
  const d = (o) => ({ type: 'initial', price: 1000000, rate: .1, veteranBuyer: true, loanDate: '2027-03-01', sellerNote: { amount: 150000, standby: 'full' }, ...o });
  assert.equal(structure(d()).cashNeeded, 0); assert.equal(structure(d()).loan, 850000); assert.equal(structure(d()).required, 100000);
  assert.equal(structure(d({ veteranBuyer: false })).cashNeeded, 50000);
  for (const [loanDate, cash] of [['2026-11-10', 50000], ['2026-11-11', 0], ['2027-09-30', 0], ['2027-10-01', 50000]]) assert.equal(structure(d({ loanDate })).cashNeeded, cash, loanDate);
  assert.equal(structure(d({ sellerNote: { amount: 150000, standby: 'none', rate: .06 } })).cashNeeded, 100000);
  assert.equal(structure(d({ sellerNote: { amount: 40000, standby: 'full' }, minorityEquity: 30000 })).cashNeeded, 30000); });
test('the veteran rule is explained, and its end date is flagged', () => {
  const run = (o) => screen(base({ deal: { veteranBuyer: true, sellerNote: { amount: 120000, standby: 'full' }, buyerCash: 0, ...o } }));
  assert.ok(has(run({ loanDate: '2027-01-15' }), 'Veteran buyer rule used')); assert.notEqual(run({ loanDate: '2027-01-15' }).verdict, 'restructure');
  assert.ok(has(run({ loanDate: '2027-12-01' }), 'does not apply on this date')); assert.equal(run({ loanDate: '2027-12-01' }).verdict, 'restructure'); });
