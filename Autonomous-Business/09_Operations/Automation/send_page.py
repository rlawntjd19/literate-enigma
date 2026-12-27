"""Turn an outreach batch into a private page whose buttons open finished emails in the business mailbox.

Usage: python send_page.py 06_Sales/Outreach/Batch_1.md outdir. The page never sends anything itself.
"""
import html, json, pathlib, re, sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
cfg = json.loads((ROOT / "05_Website/Source_Code/config.json").read_text())
who = json.loads((ROOT / "06_Sales/sender.json").read_text())  # private file
sender = who["postal_address"]
ADDRESS = "[Postal address required by CAN-SPAM]"
batch, out = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2])
mails = []
for block in re.split(r"\n## \d+\. ", batch.read_text())[1:]:
    head, body = block.split("\nHello,", 1)
    field = lambda k: re.search(rf"- {k}: (.*)", head).group(1).strip()
    mails.append({"firm": head.splitlines()[0], "to": field("To"), "subject": field("Subject"), "body": "Hello," + body.rstrip()})
assert all("[Sender name]" in m["body"] and ADDRESS in m["body"] for m in mails)
rows = "".join(f"""<li data-i="{i}"><div><h3>{html.escape(m['firm'])}</h3><p>{html.escape(m['subject'])}</p><p class="to">{html.escape(m['to'])}</p>
<details><summary>Read the email</summary><pre></pre></details></div><div class="act"><a class="btn" target="_blank" rel="noopener">{'Open in Gmail' if '@' in m['to'] else 'Open contact form'}</a><label><input type="checkbox"> Sent</label></div></li>""" for i, m in enumerate(mails))
half = 10
data = json.dumps({"from": cfg["contactEmail"], "mails": mails}).replace("<", "\\u003c")
page = f"""<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>PencilScreen outreach</title><style>
:root{{color-scheme:light dark;--i:light-dark(#23252b,#eceef2);--m:light-dark(#5a5f6b,#a9afbb);--l:light-dark(#d9dce1,#3b3f48);--s:light-dark(#f3f4f6,#26292f)}}*{{box-sizing:border-box}}
body{{font:16px/1.5 system-ui,sans-serif;color:var(--i);background:light-dark(#fff,#1b1d22);max-width:46rem;margin:0 auto;padding:2rem 1rem 4rem}}h1{{font-size:1.7rem;line-height:1.2;margin:0 0 .5rem}}h3{{font-size:1.05rem;margin:0}}p{{margin:.15rem 0}}.to,.hint{{color:var(--m);overflow-wrap:anywhere}}
form{{background:var(--s);padding:1rem;margin:1.5rem 0;display:grid;gap:.9rem}}form label{{display:grid;gap:.25rem;font-weight:600}}form input{{font:inherit;padding:.6rem;border:1px solid var(--m);background:transparent;color:inherit;width:100%}}
ol{{list-style:none;padding:0;margin:0}}li{{display:grid;grid-template-columns:1fr auto;gap:1rem;padding:1rem 0;border-top:1px solid var(--l)}}.act{{display:grid;gap:.5rem;align-content:start;justify-items:end}}.act label{{display:flex;gap:.4rem;align-items:center;min-height:2rem}}
.btn{{background:#f6be1a;color:#23252b;font-weight:650;text-decoration:none;padding:.6rem .9rem;white-space:nowrap}}.btn[aria-disabled=true]{{background:var(--s);color:var(--m)}}pre{{white-space:pre-wrap;font:inherit;background:var(--s);padding:1rem;overflow-wrap:anywhere}}summary{{cursor:pointer;padding:.3rem 0}}
:focus-visible{{outline:3px solid #f6be1a;outline-offset:2px}}.day{{font-size:1.2rem;margin:2rem 0 .5rem}}@media(max-width:480px){{li{{grid-template-columns:1fr}}.act{{display:flex;justify-content:space-between;align-items:center}}}}</style></head><body><main>
<h1>{len(mails)} emails, ready to send</h1><p>Each button opens a finished email from <b>{html.escape(cfg['contactEmail'])}</b>. Check it, then press Send in Gmail. Sign in to that mailbox first.</p>
<form><label for="name">Your name, as brokers will see it<input id="name" autocomplete="name" required value="{html.escape(who.get("sender_name", ""))}"></label><label for="addr">Postal address where you can receive mail<input id="addr" value="{html.escape(sender)}"></label></form>
<p class="hint" id="state" aria-live="polite"></p><h2 class="day">Day 1</h2><ol>{rows.split('<li data-i="' + str(half) + '"')[0]}</ol><h2 class="day">Day 2</h2><ol>{'<li data-i="' + str(half) + '"' + rows.split('<li data-i="' + str(half) + '"')[1] if len(mails) > half else ''}</ol>
</main><script>const D={data},K='ps-send-1',$=i=>document.getElementById(i),L=[...document.querySelectorAll('li')];let S={{}};try{{S=JSON.parse(localStorage.getItem(K))||{{}}}}catch{{}}
if(S.name)$('name').value=S.name;if(S.addr)$('addr').value=S.addr;S.sent=S.sent||[];
function draw(){{const n=$('name').value.trim(),a=$('addr').value.trim(),ok=n&&a;L.forEach(li=>{{const i=+li.dataset.i,m=D.mails[i],b=m.body.replace('[Sender name]',()=>n||'[Your name]').replace('{ADDRESS}',()=>a||'[Postal address]'),k=li.querySelector('.btn');li.querySelector('pre').textContent=b;li.querySelector('input').checked=S.sent.includes(i);
const url=m.to.includes('@')?'https://mail.google.com/mail/?authuser='+encodeURIComponent(D.from)+'&view=cm&fs=1&to='+encodeURIComponent(m.to)+'&su='+encodeURIComponent(m.subject)+'&body='+encodeURIComponent(b):m.to.match(/https?:\\S+/)[0];
if(ok){{k.href=url;k.removeAttribute('aria-disabled')}}else{{k.removeAttribute('href');k.setAttribute('aria-disabled','true')}}}});$('state').textContent=ok?S.sent.length+' of '+D.mails.length+' marked as sent.':'Fill in your name and address to turn the buttons on.';try{{localStorage.setItem(K,JSON.stringify({{name:n,addr:a,sent:S.sent}}))}}catch{{}}}}
document.querySelector('form').addEventListener('submit',e=>e.preventDefault());document.querySelector('form').addEventListener('input',draw);L.forEach(li=>li.querySelector('input').addEventListener('change',e=>{{const i=+li.dataset.i;S.sent=S.sent.filter(x=>x!==i);if(e.target.checked)S.sent.push(i);draw()}}));draw()</script></body></html>"""
out.mkdir(parents=True, exist_ok=True)
(out / "index.html").write_text(page)
final = [{**m, "body": m["body"].replace("[Sender name]", who["sender_name"]).replace(ADDRESS, sender)} for m in mails]
(out / "final.json").write_text(json.dumps(final, indent=1))
print(len(mails), "emails")
