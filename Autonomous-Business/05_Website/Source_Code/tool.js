import { screen, RULES } from './engine.mjs';
const $ = (i) => document.getElementById(i), KEY = 'ps-screen-v1';
const ids = [...document.querySelectorAll('#deal input,#deal select')].map((e) => e.id);
const start = Object.fromEntries(ids.map((i) => [i, val(i)]));
function val(i) { const e = $(i); return e.type === 'checkbox' ? e.checked : e.value; }
function set(o) { for (const i of ids) if (i in o) { const e = $(i); e.type === 'checkbox' ? (e.checked = o[i]) : (e.value = o[i]); } }
const num = (i) => { const t = $(i).value.replace(/[$,%\s]/g, ''); return t === '' ? undefined : Number(t); };
const usd = (x) => (x < 0 ? '-$' : '$') + Math.abs(Math.round(x)).toLocaleString('en-US');
const TXT = {
  pencils: ['This deal pencils', 'Coverage clears the minimum on documented earnings.'],
  marketed_only: ['It pencils only as marketed', 'Coverage falls short once the undocumented add-backs come out.'],
  does_not_pencil: ['It does not pencil at this price', 'Coverage is short even with every add-back included.'],
  restructure: ['The terms need to change first', 'At least one term conflicts with the SBA rules.'],
};
function input() {
  const good = num('good') ?? 0, soft = num('soft') ?? 0;
  const yr = (l, e) => ({ label: l, revenue: 0, netIncome: e, ownerComp: num('comp') ?? 0 });
  const years = []; if (num('e1') !== undefined) years.push(yr('Prior year', num('e1'))); years.push(yr('Last year', num('e2')));
  return { deal: { type: $('type').value, price: num('price'), realEstateValue: num('re') ?? 0, workingCapital: num('wc') ?? 0, closingCosts: num('cc') ?? 0, rate: (num('rate') ?? 0) / 100, buyerCash: num('cash'),
      sellerNote: { amount: num('note') ?? 0, standby: $('sb').value, rate: 0.06, termYears: 10 }, veteranBuyer: $('vet').checked, earnout: $('earn').checked, sellerStays: $('stay').checked },
    replacementSalary: num('sal') ?? 0, years,
    addbacks: [{ name: 'Documented', category: 'personal', evidence: 'A', amounts: years.map(() => good) }, { name: 'Undocumented', category: 'personal', evidence: 'C', amounts: years.map(() => soft) }] };
}
function chart(r) {
  const c = r.cases, W = innerWidth < 600 ? 400 : 620, H = 236, top = Math.max(r.min * 1.45, c.marketed.dsc * 1.08, 1.6), x = (v) => 8 + Math.max(0, Math.min(v / top, 1)) * (W - 110), m = x(r.min);
  const bar = (y, v, t, ok) => `<text x="8" y="${y - 9}" fill="var(--ink)" font-size="17" font-weight="600">${t}</text><rect x="8" y="${y}" width="${W - 110}" height="34" fill="var(--soft)"/><rect x="8" y="${y}" width="${Math.max(0, x(v) - 8)}" height="34" fill="${ok ? 'var(--bar)' : 'var(--pink)'}"/><text x="${W - 90}" y="${y + 26}" fill="var(--ink)" font-size="26" font-weight="800">${v.toFixed(2)}x</text>`;
  return `<svg viewBox="0 0 ${W} ${H}" role="img" aria-label="Coverage ${c.marketed.dsc.toFixed(2)}x as marketed and ${c.documented.dsc.toFixed(2)}x documented, against a ${r.min.toFixed(2)}x minimum">${bar(44, c.marketed.dsc, 'As marketed', c.marketed.pass)}${bar(122, c.documented.dsc, 'With documents', c.documented.pass)}
  <path d="M${m} 14 C${m + 2.5} 60 ${m - 2.5} 110 ${m} 172" stroke="var(--ink)" stroke-width="3" fill="none" stroke-linecap="round"/><g transform="translate(${m} 172) rotate(24)"><path d="M0 0 L-5 13 L5 13Z" fill="#23252b"/><path d="M-5 13 L-8 21 L8 21 L5 13Z" fill="#eec793"/><rect x="-8" y="21" width="16" height="30" fill="#f6be1a"/><rect x="-3" y="21" width="6" height="30" fill="#d99e07"/></g><text x="${m + 16}" y="26" fill="var(--ink)" font-size="16" font-weight="600">${r.min.toFixed(2)}x minimum</text></svg>`;
}
function draw() {
  let r; try { r = screen(input()); } catch { r = { ok: false, errors: ['Check the numbers entered.'] }; }
  $('msg').textContent = r.ok ? '' : r.errors.join(' ').replace(/Year \d: netIncome is required\./, 'Enter last year’s EBITDA.');
  $('res').hidden = !r.ok; if (!r.ok) return;
  const skip = /Fewer than three|household cash flow|Independent valuation|Lender may value|^Add-back|Coverage depends|Expansion status/, D = r.cases.documented;
  const t = TXT[r.verdict] ?? TXT.pencils; $('vt').textContent = t[0]; $('vs').textContent = t[1]; $('ch').innerHTML = chart(r);
  $('mp').textContent = usd(D.maxPrice); $('gap').textContent = usd(D.equityGap); $('cn').textContent = usd(r.structure.cashNeeded);
  const list = $('fl'); list.replaceChildren(...r.flags.filter((f) => !skip.test(f.title)).slice(0, 4).map((f) => { const li = document.createElement('li'), b = document.createElement('b'); li.className = f.level; b.textContent = f.title; li.append(b, f.detail); return li; }));
}
try { const s = JSON.parse(localStorage.getItem(KEY)); if (s) set(s); } catch {}
$('deal').addEventListener('submit', (e) => e.preventDefault());
$('deal').addEventListener('input', () => { draw(); try { localStorage.setItem(KEY, JSON.stringify(Object.fromEntries(ids.map((i) => [i, val(i)])))); } catch {} });
$('reset').addEventListener('click', () => { set(start); try { localStorage.removeItem(KEY); } catch {} draw(); });
draw(); document.documentElement.dataset.rules = RULES.version;
