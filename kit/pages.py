"""The three pages a kit run writes: review.html (the team's one review page), held.html (the list for court
staff) and report.html (how every sentence was checked). Each is one file with no outside requests."""
import html
import json

CSS = r"""
:root{--ink:#000F5D;--ink-2:#3d4870;--muted:#5c6685;--line:#dfe3ef;--soft:#f7f8fb;--gold:#FEB903;--gold-ink:#855207;--gold-soft:#fff4d6;--staff:#5b3fa0;--staff-bg:#f3efff;--good:#0b6b0b;--good-bg:#e7f3e7;--bad:#a4161a;--bad-bg:#fdecec}
*{box-sizing:border-box}
body{margin:0;font:16px/26px "Public Sans",system-ui,-apple-system,"Segoe UI",sans-serif;color:var(--ink);background:#fff}
main{max-width:1080px;margin:0 auto;padding:36px 24px 120px}
.eyebrow{margin:0 0 6px;font-size:13px;line-height:18px;font-weight:700;letter-spacing:.08em;text-transform:uppercase;color:var(--gold-ink)}
h1{margin:0;font-size:36px;line-height:44px;font-weight:800;letter-spacing:-.015em}
.lead{margin:10px 0 0;font-size:18px;line-height:29px;color:var(--ink-2);max-width:72ch}
h2{margin:48px 0 6px;padding-bottom:8px;border-bottom:2px solid var(--ink);font-size:24px;line-height:32px;font-weight:800}
h2 small{font-size:15px;font-weight:600;color:var(--muted);margin-left:8px}
.sub{margin:0 0 14px;color:var(--ink-2);max-width:80ch}
p{margin:0 0 10px}
table{border-collapse:collapse;width:100%;margin:0 0 14px;font-size:15px;line-height:23px}
th,td{text-align:left;vertical-align:top;padding:8px 10px;border-bottom:1px solid var(--line)}
th{font-size:12.5px;letter-spacing:.04em;text-transform:uppercase;color:var(--muted);border-bottom:2px solid var(--ink)}
.tw{overflow-x:auto}
.num{font-variant-numeric:tabular-nums;white-space:nowrap}
.tiles{display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:12px;margin:20px 0 0}
.tile{border:1px solid var(--line);border-radius:6px;padding:12px 14px}
.tile b{display:block;font-size:28px;line-height:34px;font-weight:800}
.tile span{font-size:14px;line-height:20px;color:var(--ink-2)}
.card{border:1px solid var(--line);border-radius:6px;padding:14px 16px;margin:0 0 12px;background:#fff}
.card.done{border-color:var(--good);background:var(--good-bg)}
.pair{display:grid;grid-template-columns:1fr 1fr;gap:14px}
.pair h3{margin:0 0 4px;font-size:12.5px;line-height:18px;letter-spacing:.06em;text-transform:uppercase;color:var(--muted)}
.pair p{margin:0;font-size:16px;line-height:25px}
.where{font-size:13.5px;color:var(--muted);margin:6px 0 0}
.says{margin:10px 0 0;padding:8px 10px;background:var(--soft);border-radius:4px;font-size:14.5px;line-height:22px}
.says b{font-weight:700}
.v-different{color:var(--bad);font-weight:700}.v-minor{color:var(--gold-ink);font-weight:700}.v-same{color:var(--good);font-weight:700}
.reason{margin:8px 0 0;font-size:14.5px;line-height:22px;color:var(--ink-2)}
.choose{display:flex;flex-wrap:wrap;gap:6px 18px;align-items:center;margin:12px 0 0;padding-top:10px;border-top:1px solid var(--line);font-size:15px}
.choose label{display:inline-flex;gap:6px;align-items:center;cursor:pointer}
textarea,input[type=text]{font:inherit;font-size:15px;line-height:23px;color:var(--ink);border:1.5px solid #b9c0d6;border-radius:6px;padding:7px 10px;width:100%}
textarea{min-height:64px;resize:vertical}
.field{margin:10px 0 0}.field span{display:block;font-size:13.5px;font-weight:700;margin-bottom:3px}
button{font:inherit;font-size:15px;font-weight:700;border:2px solid var(--ink);background:var(--ink);color:#fff;border-radius:6px;padding:9px 18px;cursor:pointer}
button.ghost{background:#fff;color:var(--ink)}
button:focus-visible,textarea:focus-visible,input:focus-visible{outline:3px solid var(--gold);outline-offset:2px}
.bar{position:fixed;left:0;right:0;bottom:0;background:var(--ink);color:#fff;padding:12px 24px;display:flex;flex-wrap:wrap;gap:10px 18px;align-items:center;z-index:5}
.bar input{width:220px;border-color:#fff}
.bar button{background:var(--gold);border-color:var(--gold);color:var(--ink)}
.bar .count{margin-left:auto;font-size:15px}
.tag{display:inline-block;font-size:12px;line-height:18px;font-weight:800;letter-spacing:.04em;border-radius:999px;padding:1px 9px;white-space:nowrap}
.tag.bad{background:var(--bad-bg);color:var(--bad)}.tag.ok{background:var(--good-bg);color:var(--good)}.tag.c{background:var(--staff-bg);color:var(--staff)}.tag.p{background:var(--gold-soft);color:var(--gold-ink)}
details{margin:0 0 12px}summary{cursor:pointer;font-weight:700;padding:6px 0}
.note{background:var(--gold-soft);border-radius:6px;padding:12px 14px;margin:14px 0;max-width:80ch}
.box{display:inline-block;width:15px;height:15px;border:1.5px solid var(--ink);border-radius:3px;vertical-align:-2px;margin-right:6px}
@media (max-width:760px){.pair{grid-template-columns:1fr}h1{font-size:30px;line-height:36px}}
@media print{.bar{display:none}main{padding:0}.card{break-inside:avoid}}
"""


def esc(s):
    return html.escape("" if s is None else str(s), quote=True)


def head(title, eyebrow, h1, lead):
    return ("<!doctype html>\n<html lang=\"en\"><head><meta charset=\"utf-8\"><meta name=\"viewport\" content=\"width=device-width,initial-scale=1\">"
            "<title>%s</title><style>%s</style></head><body><main>\n<p class=\"eyebrow\">%s</p><h1>%s</h1><p class=\"lead\">%s</p>\n"
            % (esc(title), CSS, esc(eyebrow), esc(h1), lead))


def where(ctx, e):
    q = ctx["quotes"][e["key"]]
    d = ctx["pack"]["documents"].get(e["document"], {})
    page = q.get("found_page") or q.get("page")
    return "%s, %s%s" % (d.get("name", e["document"]), d.get("title", ""), (", page %s" % page) if page else "")


def none(s):
    return not s or str(s).strip().lower().rstrip(".") == "none"


def said(e):
    """What each reader said about a pair, in one block."""
    out = []
    for who in sorted(e["readings"]):
        r = e["readings"][who]
        v = str(r.get("verdict", "")).lower()
        notes = "; ".join("%s: %s" % (f, r[f]) for f in ("adds", "drops", "changes") if not none(r.get(f)))
        out.append("<b>%s</b> <span class=\"v-%s\">%s</span>%s" % (esc(who), esc(v), {"same": "same meaning", "minor": "a small difference", "different": "a different meaning"}.get(v, esc(v)), (". " + esc(notes)) if notes and v != "same" else ""))
    for who in sorted(e["information"]):
        r = e["information"][who]
        bits = []
        if str(r.get("kind", "")).lower() == "legal definition":
            bits.append("a definition set by law")
        if not none(r.get("line")):
            bits.append("%s (%s)" % (r.get("line"), r.get("why", "")))
        if bits:
            out.append("<b>%s</b>, against the court's guide: %s" % (esc(who), esc("; ".join(bits))))
    return "<div class=\"says\">%s</div>" % "<br>".join(out) if out else ""


def tiles(f):
    t = [(f["quotations"], "quotations"), (f["matched"], "found in the court's documents word for word"), (f["shown"], "with a simpler version to show"),
         (f["held"], "held for court staff"), (f["court_words_only"], "in the court's words only"), (f["reviewed"], "approved by a person so far")]
    if f["dropped"]:
        t.append((f["dropped"], "not found in the court's document"))
    if f["unread"]:
        t.append((f["unread"], "with no current reading"))
    return "<div class=\"tiles\">%s</div>" % "".join("<div class=\"tile\"><b>%s</b><span>%s</span></div>" % (n, esc(s)) for n, s in t)


def sources_table(ctx):
    rows = []
    for did, d in ctx["pack"]["documents"].items():
        got = ctx["docs"].get(did)
        lock = ctx["lock"].get(did, {})
        if got:
            state = "<span class=\"tag bad\">changed since the last run</span>" if got["changed"] else "<span class=\"tag ok\">read</span>"
            detail = "%d page(s), %s, fingerprint %s" % (len(got["pages"]), "saved " + got["fetched"] if got["fetched"] else "saved earlier", got["sha256"][:12])
        else:
            why = dict(ctx["refused"]).get(did, "not read")
            state, detail = "<span class=\"tag bad\">refused</span>", esc(why)
        n = sum(1 for e in ctx["entries"] if e["document"] == did)
        rows.append("<tr><td><b>%s</b><br>%s</td><td><a href=\"%s\" rel=\"noopener\">%s</a></td><td>%s</td><td>%s</td><td class=\"num\">%d</td></tr>"
                    % (esc(d.get("name", did)), esc(d.get("title", "")), esc(d["url"]), esc(d["url"].split("//")[-1][:58]), state, detail, n))
    return ("<div class=\"tw\"><table><thead><tr><th>Document</th><th>Address</th><th>This run</th><th>Saved copy</th><th>Quotations</th></tr></thead><tbody>%s</tbody></table></div>" % "".join(rows))


def found_part(ctx):
    """What find.py found from the name of the process: the notices first, then every document with what it is for."""
    s = ctx.get("found")
    if not s:
        return ("<p class=\"sub\">The list of every document the court publishes for this process has not been made yet. "
                "Run <code>python -I kit/find.py</code> on the pack.</p>")
    docs = s["documents"]
    inc = [r for r in docs if r["included"]]
    out = ["<h3>Found from the name of the process</h3><p class=\"sub\">On %s the kit looked for pages whose address names the process (%s) among the %s pages %s lists, "
           "followed their links one step inside the court's site, and read every PDF they link to. It found %d page(s) and %d document(s), and proposes %d for the filer. "
           "A rule proposes what each document is for from its title. To change one, add a line to <code>sources_decisions</code> in pack.json and run again.</p>"
           % (esc(s.get("found_on", "")), esc(" and ".join("\"%s\"" % w for w in s["words_looked_for"])), "{:,}".format(s["site_pages_listed"]) if s["site_pages_listed"] else "the",
              esc(s["site"].split("//")[-1]), len(s["pages"]), len(docs), len(inc))]
    if s["notices"]:
        out.append("<div class=\"card\"><b>%d to look at first</b><ul>%s</ul></div>" % (len(s["notices"]), "".join("<li><b>%s.</b> %s</li>" % (esc(n["kind"].capitalize()), esc(n["text"])) for n in s["notices"])))
    else:
        out.append("<p>Nothing was reported: every form a document names is on the list, and every document was read and sorted.</p>")
    rows = []
    for r in sorted(docs, key=lambda r: (not r["included"], r["role"], r["name"])):
        tag = "<span class=\"tag ok\">for the filer</span>" if r["included"] else "<span class=\"tag\">left out</span>"
        why = r.get("decision_reason") or r["reason"]
        by = "" if r["decided_by"] == "rule" else " <small>(decided by %s)</small>" % esc(r["decided_by"])
        title = "" if r["title"] == r["name"] else "<br>" + esc(r["title"])
        rows.append("<tr><td><a href=\"%s\" rel=\"noopener\"><b>%s</b></a>%s</td><td>%s</td><td>%s%s<br><small>%s</small></td><td><small>%s</small></td><td class=\"num\">%s</td></tr>"
                    % (esc(r["url"]), esc(r["name"]), title, tag, esc(r["role"].capitalize()), by, esc(why),
                       esc("; ".join(f.replace("https://www.", "") for f in r["found_by"])), r.get("pages", "")))
    out.append("<details open><summary>All %d documents</summary><div class=\"tw\"><table><thead><tr><th>Document</th><th>Proposed</th><th>What it is for, and why</th><th>How it was found</th><th>Pages</th></tr></thead><tbody>%s</tbody></table></div></details>" % (len(docs), "".join(rows)))
    out.append("<details><summary>The %d page(s) about the process</summary><ul>%s</ul></details>" % (len(s["pages"]), "".join("<li><a href=\"%s\" rel=\"noopener\">%s</a>: %s</li>" % (esc(p["url"]), esc(p["heading"] or p["url"]), esc(p["found_by"])) for p in s["pages"])))
    res = ctx.get("resources") or []
    if res:
        out.append("<details><summary>The %d outside sites the court's pages link to</summary><p class=\"sub\">Each name is the court's own link text. The kit records these and does not read them. The same list is in <code>out/resources.json</code>.</p><ul>%s</ul></details>"
                   % (len(res), "".join("<li><a href=\"%s\" rel=\"noopener\">%s</a> <small>%s</small></li>" % (esc(x["url"]), esc(x["name"]), esc(x["url"].split("//")[-1].split("/")[0])) for x in res)))
    return "".join(out)


# ---- review.html ---------------------------------------------------------------------------------------------

REVIEW_JS = r"""
const DATA = __DATA__;
const KEY = 'court-text-kit:' + DATA.process;
let saved = {};
try { saved = JSON.parse(localStorage.getItem(KEY) || '{}'); } catch (e) { saved = {}; }
const state = { plain: Object.assign({}, DATA.review.plain || {}, saved.plain || {}), questions: Object.assign({}, DATA.review.questions || {}, saved.questions || {}) };
const who = document.getElementById('who');
try { who.value = localStorage.getItem(KEY + ':who') || ''; } catch (e) {}
const today = new Date().toISOString().slice(0, 10);

function stamp(o) { o.by = who.value.trim(); o.on = today; return o; }
function keep() {
  try { localStorage.setItem(KEY, JSON.stringify(state)); localStorage.setItem(KEY + ':who', who.value); } catch (e) {}
  const p = Object.keys(state.plain).length, q = Object.keys(state.questions).length;
  document.getElementById('count').textContent = p + ' of ' + DATA.need + ' sentences decided, ' + q + ' of ' + DATA.questions + ' questions approved';
}
function paint(card) {
  const k = card.dataset.key, d = state.plain[k];
  const current = d && d.for === card.dataset.for;
  card.classList.toggle('done', !!current);
  card.querySelectorAll('input[type=radio]').forEach(r => { r.checked = !!current && r.value === d.decision; });
  const t = card.querySelector('textarea.edit'), r = card.querySelector('textarea.why');
  if (current && d.decision === 'edit' && t) t.value = d.text;
  if (current && d.reason && r) r.value = d.reason;
}
function decide(card, decision) {
  const k = card.dataset.key, o = { decision: decision, for: card.dataset.for };
  const t = card.querySelector('textarea.edit'), r = card.querySelector('textarea.why');
  if (decision === 'edit') { if (!t || !t.value.trim() || t.value.trim() === card.dataset.plain) { alert('Change the simpler sentence first, then choose this.'); paint(card); return; } o.text = t.value.trim(); }
  if (r && r.value.trim()) o.reason = r.value.trim();
  if (decision === 'approve' && card.dataset.needs === 'reason' && !o.reason) { alert('A reader marked this sentence. Write the reason it is kept, then approve.'); paint(card); return; }
  state.plain[k] = stamp(o); paint(card); keep();
}
document.querySelectorAll('.card[data-key]').forEach(card => {
  paint(card);
  card.querySelectorAll('input[type=radio]').forEach(r => r.addEventListener('change', () => decide(card, r.value)));
  const clear = card.querySelector('button.clear');
  if (clear) clear.addEventListener('click', () => { delete state.plain[card.dataset.key]; paint(card); keep(); });
});
document.querySelectorAll('button[data-all]').forEach(b => b.addEventListener('click', () => {
  if (!who.value.trim()) { alert('Write your name in the bar at the bottom first.'); who.focus(); return; }
  let n = 0;
  document.querySelectorAll('.card[data-part="' + b.dataset.all + '"]').forEach(card => {
    const d = state.plain[card.dataset.key];
    if (d && d.for === card.dataset.for) return;
    state.plain[card.dataset.key] = stamp({ decision: 'approve', for: card.dataset.for }); paint(card); n++;
  });
  keep(); b.textContent = 'Approved ' + n + ' more';
}));
document.querySelectorAll('input[data-q]').forEach(c => {
  c.checked = !!state.questions[c.dataset.q];
  c.addEventListener('change', () => { if (c.checked) state.questions[c.dataset.q] = stamp({ decision: 'approve' }); else delete state.questions[c.dataset.q]; keep(); });
});
document.getElementById('all-q').addEventListener('click', () => {
  document.querySelectorAll('input[data-q]').forEach(c => { if (!c.checked) { c.checked = true; state.questions[c.dataset.q] = stamp({ decision: 'approve' }); } });
  keep();
});
document.getElementById('save').addEventListener('click', () => {
  if (!who.value.trim()) { alert('Write your name first. It is saved with each decision.'); who.focus(); return; }
  Object.values(state.plain).concat(Object.values(state.questions)).forEach(o => { if (!o.by) o.by = who.value.trim(); });
  const blob = new Blob([JSON.stringify(state, null, 1) + '\n'], { type: 'application/json' });
  const a = document.createElement('a'); a.href = URL.createObjectURL(blob); a.download = 'review.json'; document.body.appendChild(a); a.click(); a.remove();
  document.getElementById('saved').textContent = 'Saved as review.json. Put it in the pack folder and run the kit again.';
});
who.addEventListener('input', keep);
keep();
"""


def card(ctx, e, part, needs=""):
    """One pair with its choices. data-for is the fingerprint the decision is saved against."""
    k = e["key"]
    plain = e["plain"] or ""
    choices = ["<label><input type=\"radio\" name=\"d-%s\" value=\"approve\"> Approve the simpler wording</label>" % esc(k),
               "<label><input type=\"radio\" name=\"d-%s\" value=\"court_words\"> Keep the court's words</label>" % esc(k),
               "<label><input type=\"radio\" name=\"d-%s\" value=\"edit\"> Use my edit below</label>" % esc(k)]
    return ("<div class=\"card\" data-key=\"%s\" data-for=\"%s\" data-part=\"%s\" data-needs=\"%s\" data-plain=\"%s\">"
            "<div class=\"pair\"><div><h3>The court</h3><p>%s</p><p class=\"where\">%s</p></div>"
            "<div><h3>Simpler wording</h3><p>%s</p><p class=\"where\">Reading grade %s to %s</p></div></div>%s%s"
            "<div class=\"choose\">%s<button type=\"button\" class=\"ghost clear\">Clear</button></div>"
            "<label class=\"field\"><span>Edit the simpler wording (it is checked again on the next run)</span><textarea class=\"edit\">%s</textarea></label>"
            "<label class=\"field\"><span>Reason%s</span><textarea class=\"why\">%s</textarea></label></div>"
            % (esc(k), esc(e["checked_for"]), part, needs, esc(plain), esc(e["court"]), esc(where(ctx, e)), esc(plain) or "<i>None written</i>",
               e["grade_court"], e["grade_plain"] if e["grade_plain"] is not None else "none", said(e),
               ("<p class=\"reason\"><b>Why it is where it is:</b> %s</p>" % esc(e["reason"])) if e["reason"] else "",
               "".join(choices), esc(plain), " (needed to approve: a reader marked this sentence)" if needs else " (optional)", ""))


def review_page(ctx):
    f, pack = ctx["figures"], ctx["pack"]
    es = ctx["entries"]
    # what the rule would hold and the pack has not sent to court staff: a person decides each one
    pack_held = ctx["plain_pack"].get("held", {})
    differ = [e for e in es if e["matched"] and e["plain"] and e["status"] in ("shown", "held") and e["rule_status"] == "held" and e["key"] not in pack_held]
    dk = set(e["key"] for e in differ)
    held = [e for e in es if e["status"] == "held" and e["key"] not in dk]
    read = [e for e in es if e["status"] == "shown" and e["key"] not in dk]
    rank = {"minor": 0, "same": 1, "": 2}

    def worst(e):
        v = [str(r.get("verdict", "")).lower() for r in e["readings"].values()]
        return "minor" if "minor" in v else "same" if v else ""
    read.sort(key=lambda e: rank[worst(e)])
    minor = sum(1 for e in read if worst(e) == "minor")
    other = [e for e in es if e["status"] in ("court_words_only", "unread", "dropped")]
    out = [head("Review: " + pack["process"], "Court text kit, review page, %s" % ctx["today"], pack["process"] + ", " + pack.get("state", ""),
                "Everything below was written or sorted by a script. Nothing is final until a person decides it here. "
                "Work down the page, write your name in the bar at the bottom, and press <b>Save decisions</b>. "
                "Put the saved file in the pack folder and run the kit again.")]
    out.append(tiles(f))
    out.append("<h2>1. Sources <small>%d document(s)</small></h2><p class=\"sub\">Each document the quotations come from, as read on this run. A changed document means the court replaced the file: quotations that no longer match are listed under part 5.</p>%s%s" % (len(pack["documents"]), sources_table(ctx), found_part(ctx)))
    out.append("<h2>2. Needs a decision <small>%d</small></h2><p class=\"sub\">A reader marked each of these: a different meaning, a definition set by law, or a line the court's guide draws. Approve it with a reason, edit it, or keep the court's words.</p>%s"
               % (len(differ), "".join(card(ctx, e, "decide", "reason") for e in differ) or "<p>None.</p>"))
    out.append("<h2>3. Held for court staff <small>%d</small></h2><p class=\"sub\">These show the court's words until someone at the court approves a simpler version. The same list is in <a href=\"held.html\">held.html</a>, to send to them. Record their answer here, with their name in the reason.</p><details><summary>Open the %d held sentences</summary>%s</details>"
               % (len(held), len(held), "".join(card(ctx, e, "held") for e in held) or "<p>None.</p>"))
    out.append("<h2>4. To read and approve <small>%d</small></h2><p class=\"sub\">%d pairs where a reader noted a small difference come first, with the note. Then %d that every reader called the same. Fix any by hand, then approve the rest together.</p>"
               "<p><button type=\"button\" data-all=\"read\">Approve all I have not changed</button></p>%s"
               % (len(read), minor, len(read) - minor, "".join(card(ctx, e, "read") for e in read) or "<p>None.</p>"))
    rows = "".join("<tr><td>%s</td><td>%s</td><td>%s</td><td>%s</td></tr>" % (esc(e["key"]), esc(e["court"]), esc(where(ctx, e)),
                   "<span class=\"tag bad\">not in the document</span>" if e["status"] == "dropped" else esc(e["reason"])) for e in other)
    out.append("<h2>5. In the court's words only <small>%d</small></h2><p class=\"sub\">Quotations with no simpler version to show, and why. A quotation that is not in its document is not used at all.</p><details><summary>Open the list</summary><div class=\"tw\"><table><thead><tr><th>Key</th><th>The court</th><th>Where</th><th>Why</th></tr></thead><tbody>%s</tbody></table></div></details>" % (len(other), rows))
    qs = "".join("<tr><td><input type=\"checkbox\" data-q=\"%s\" aria-label=\"Approve this question\"></td><td><b>%s</b><br><span class=\"where\">%s</span></td><td>%s</td><td>%s</td></tr>"
                 % (esc(g["question"]), esc(g["question"]), esc(g["belongs_to"]), esc(g["lead"]), esc(", ".join(g["quotations"]))) for g in ctx["guide"])
    out.append("<h2>6. Guide questions <small>%d</small></h2><p class=\"sub\">Each entry is a question, a fixed lead-in, and the court's sentences it shows. The guide never answers in words of its own.</p><p><button type=\"button\" id=\"all-q\">Approve all the questions</button></p><div class=\"tw\"><table><thead><tr><th>Approve</th><th>Question</th><th>Lead-in</th><th>Quotations shown</th></tr></thead><tbody>%s</tbody></table></div>" % (len(ctx["guide"]), qs))
    data = {"process": pack["process"], "review": ctx["review"], "need": len(differ) + len(held) + len(read), "questions": len(ctx["guide"])}
    js = REVIEW_JS.replace("__DATA__", json.dumps(data, ensure_ascii=False).replace("</", "<\\/"))
    out.append("</main><div class=\"bar\"><label>Your name <input type=\"text\" id=\"who\" autocomplete=\"off\"></label><button type=\"button\" id=\"save\">Save decisions</button><span id=\"saved\"></span><span class=\"count\" id=\"count\"></span></div><script>%s</script></body></html>\n" % js)
    return "\n".join(out)


# ---- held.html -----------------------------------------------------------------------------------------------

def held_page(ctx):
    pack = ctx["pack"]
    held = ctx["by"]["held"]
    out = [head("For court staff: " + pack["process"], "For court staff, %s" % ctx["today"], "Sentences waiting for the court's approval",
                "Each of these %d sentences is quoted from a court document for the process \"%s\". A simpler version has been drafted for some. "
                "Until someone at the court approves a simpler version, the public sees the court's words alone. "
                "For each one, mark one box and write any change." % (len(held), esc(pack["process"])))]
    out.append("<div class=\"note\"><b>How the simpler versions were made.</b> Each was drafted ahead of time, checked by rule (every number kept, no advice added), and read by two AI models that did not write it. A reading by a model is a second opinion. Whether a restatement is permitted is for the court to decide.</div>")
    for i, e in enumerate(held, 1):
        out.append("<div class=\"card\"><p class=\"where\">%d of %d · %s</p><div class=\"pair\"><div><h3>The court</h3><p>%s</p></div><div><h3>Proposed simpler wording</h3><p>%s</p></div></div>%s"
                   "<p class=\"reason\"><b>Why it is held:</b> %s</p><p class=\"choose\"><span><span class=\"box\"></span>Approve the simpler wording</span><span><span class=\"box\"></span>Approve with this change:</span><span><span class=\"box\"></span>Keep the court's words</span></p></div>"
                   % (i, len(held), esc(where(ctx, e)), esc(e["court"]), esc(e["plain"]) if e["plain"] else "<i>None written. The court's words are shown.</i>", said(e), esc(e["reason"])))
    out.append("</main></body></html>\n")
    return "\n".join(out)


# ---- report.html ---------------------------------------------------------------------------------------------

def report_page(ctx):
    f, pack, es = ctx["figures"], ctx["pack"], ctx["entries"]
    out = [head("Report: " + pack["process"], "Court text kit, report, %s" % ctx["today"], "How every sentence was checked",
                "The process is \"%s\", %s. This page is written by the run itself; no figure on it is typed." % (esc(pack["process"]), esc(pack.get("state", ""))))]
    out.append(tiles(f))
    out.append("<h2>The sources</h2>%s" % sources_table(ctx))
    if ctx["refused"]:
        out.append("<div class=\"note\"><b>Refused on this run:</b> %s</div>" % "; ".join("%s (%s)" % (esc(a), esc(b)) for a, b in ctx["refused"]))
    g = "<tr><td>Middle reading grade of the shown sentences</td><td class=\"num\">%s to %s</td></tr><tr><td>Shown sentences that score as easier to read</td><td class=\"num\">%d of %d</td></tr>" % (
        "%.1f" % f["grade_court"] if f["grade_court"] is not None else "none", "%.1f" % f["grade_plain"] if f["grade_plain"] is not None else "none", f["easier"], f["shown"])
    for w, t in f["readers"].items():
        g += "<tr><td>%s: same meaning, a small difference, a different meaning</td><td class=\"num\">%d, %d, %d</td></tr>" % (esc(w), t["same"], t["minor"], t["different"])
    g += "<tr><td>Sentences where the rule alone and the pack's recorded decision agree</td><td class=\"num\">%d of %d</td></tr>" % (f["rule_agrees"], f["quotations"])
    out.append("<h2>The checks</h2><div class=\"tw\"><table><thead><tr><th>What was counted</th><th>Result</th></tr></thead><tbody>%s</tbody></table></div>" % g)

    faults = [e for e in es if e["rule_faults"]]
    out.append("<h2>Rule faults <small>%d</small></h2>%s" % (len(faults), "".join("<div class=\"card\"><b>%s</b>: %s<p class=\"where\">%s</p></div>" % (esc(e["key"]), esc("; ".join(e["rule_faults"])), esc(e["plain"])) for e in faults) or "<p>No simpler sentence breaks a rule.</p>"))
    dropped = ctx["by"]["dropped"]
    out.append("<h2>Quotations not found in their document <small>%d</small></h2>%s" % (len(dropped), "".join("<div class=\"card\"><b>%s</b> (%s)<p>%s</p></div>" % (esc(e["key"]), esc(where(ctx, e)), esc(e["court"])) for e in dropped) or "<p>Every quotation is in its document word for word.</p>"))
    pages_off = [(e, ctx["quotes"][e["key"]]) for e in es if ctx["quotes"][e["key"]].get("found_page") and ctx["quotes"][e["key"]].get("page") and ctx["quotes"][e["key"]]["found_page"] != ctx["quotes"][e["key"]]["page"]]
    out.append("<h2>Page numbers that differ from the pack <small>%d</small></h2>%s" % (len(pages_off), "<div class=\"tw\"><table><thead><tr><th>Key</th><th>Pack says</th><th>Found on</th><th>The court</th></tr></thead><tbody>%s</tbody></table></div>" % "".join("<tr><td>%s</td><td class=\"num\">%s</td><td class=\"num\">%s</td><td>%s</td></tr>" % (esc(e["key"]), q["page"], q["found_page"], esc(e["court"][:110])) for e, q in pages_off) if pages_off else "<p>Every page number in the pack matches the page the sentence was found on.</p>"))

    marked = [e for e in es if e["status"] == "shown" and any(str(r.get("verdict", "")).lower() in ("minor", "different") for r in e["readings"].values())]
    marked.sort(key=lambda e: 0 if any(str(r.get("verdict", "")).lower() == "different" for r in e["readings"].values()) else 1)
    out.append("<h2>Shown sentences a reader marked <small>%d</small></h2><p class=\"sub\">Different meaning first. A sentence marked different is shown only with a recorded reason.</p><details><summary>Open the list</summary>%s</details>"
               % (len(marked), "".join("<div class=\"card\"><div class=\"pair\"><div><h3>The court</h3><p>%s</p></div><div><h3>Simpler wording</h3><p>%s</p></div></div>%s%s</div>"
                                       % (esc(e["court"]), esc(e["plain"]), said(e), ("<p class=\"reason\"><b>Reason it is shown:</b> %s</p>" % esc(e["reason"])) if e["reason"] else "") for e in marked)))
    apart = [e for e in es if e["rule_status"] != e["status"]]
    out.append("<h2>Where the rule and the recorded decision differ <small>%d</small></h2><p class=\"sub\">The rule sorts a sentence from the checks alone. The pack records what people decided. Where they differ, the recorded decision is used.</p><details><summary>Open the list</summary><div class=\"tw\"><table><thead><tr><th>Key</th><th>The rule says</th><th>Recorded</th><th>Recorded reason</th></tr></thead><tbody>%s</tbody></table></div></details>"
               % (len(apart), "".join("<tr><td>%s</td><td>%s<br><span class=\"where\">%s</span></td><td>%s</td><td>%s</td></tr>" % (esc(e["key"]), esc(e["rule_status"]), esc(e["rule_reason"]), esc(e["status"]), esc(e["reason"])) for e in apart)))
    if ctx["bad_guide"]:
        out.append("<h2>Guide questions left out</h2>%s" % "".join("<p><b>%s</b>: names %s</p>" % (esc(a), esc(", ".join(b))) for a, b in ctx["bad_guide"]))
    out.append("</main></body></html>\n")
    return "\n".join(out)


# ---- the page each part writes when it is run alone ----------------------------------------------------------

def sources_page(ctx):
    """out/sources.html: part 1 alone. The pack's documents as read, and every document found for the process."""
    pack = ctx["pack"]
    out = [head("Sources: " + pack.get("process", ""), "Court text kit, part 1: sources", pack.get("process", "The sources"),
                "The documents this pack uses, as read on this run, and every document the court publishes for the process. Nothing here is reworded.")]
    out.append("<h2>The pack's documents <small>%d</small></h2>%s" % (len(pack.get("documents", {})), sources_table(ctx)))
    out.append("<h2>Every document found for the process</h2>%s" % found_part(ctx))
    out.append("</main></body></html>\n")
    return "\n".join(out)


def questions_page(r):
    """out/questions.html: part 2 alone. Each quotation with proof it is the court's, and each guide question with
    the court's sentences that answer it."""
    pack, quotes, guide = r["pack"], r["quotes"], r["guide"]
    by_key = {q["key"]: q for q in quotes}
    docs = pack.get("documents", {})
    dropped = [q for q in quotes if not q["matched"]]
    out = [head("Questions and answers: " + pack.get("process", ""), "Court text kit, part 2: questions and answers", pack.get("process", "Questions and answers"),
                "Every sentence quoted from the court, with proof it is in the court's document word for word, and every question an interactive guide may answer with those sentences. "
                "Nothing here is reworded: an answer is the court's own sentences.")]
    out.append("<div class=\"tiles\">%s</div>" % "".join("<div class=\"tile\"><b>%s</b><span>%s</span></div>" % t for t in [
        (len(quotes), "sentences quoted from the court"), (len(quotes) - len(dropped), "found in the court's documents word for word"),
        (len(dropped), "not found, and not used"), (len(guide), "questions a guide may answer"), (len(r["bad_guide"]), "questions left out"),
        (len(r["refuse"]), "questions a guide must decline")]))
    if dropped:
        out.append("<h2>Not found in the court's document <small>%d</small></h2>%s" % (len(dropped), "".join("<div class=\"card\"><b>%s</b> (%s)<p>%s</p></div>" % (esc(q["key"]), esc(docs.get(q["document"], {}).get("name", q["document"])), esc(q["text"])) for q in dropped)))
    if r["bad_guide"]:
        out.append("<h2>Questions left out <small>%d</small></h2>%s" % (len(r["bad_guide"]), "".join("<p><b>%s</b>: names %s</p>" % (esc(a), esc(", ".join(b))) for a, b in r["bad_guide"])))
    rows = []
    for g in guide:
        ans = "".join("<p>%s <span class=\"where\">%s%s</span></p>" % (esc(by_key[k]["text"]), esc(docs.get(by_key[k]["document"], {}).get("name", by_key[k]["document"])),
                                                                     (", page %s" % (by_key[k].get("found_page") or by_key[k].get("page"))) if (by_key[k].get("found_page") or by_key[k].get("page")) else "") for k in g["quotations"])
        rows.append("<tr><td><b>%s</b>%s</td><td>%s</td><td>%s</td></tr>" % (esc(g["question"]), ("<br><small>%s</small>" % esc(g["belongs_to"])) if g.get("belongs_to") else "", esc(g["lead"]), ans))
    out.append("<h2>Questions a guide may answer <small>%d</small></h2><p class=\"sub\">Each answer is a fixed lead-in followed by the court's own sentences.</p><div class=\"tw\"><table><thead><tr><th>Question</th><th>Lead-in</th><th>The court's sentences shown</th></tr></thead><tbody>%s</tbody></table></div>" % (len(guide), "".join(rows)))
    out.append("<h2>Questions a guide must decline <small>%d</small></h2><p class=\"sub\">Answering these would be advice.</p><ul>%s</ul>" % (len(r["refuse"]), "".join("<li>%s</li>" % esc(x if isinstance(x, str) else x.get("question", str(x))) for x in r["refuse"])))
    qrows = "".join("<tr><td>%s</td><td>%s%s</td><td>%s</td><td>%s</td></tr>" % (esc(q["key"]), esc(docs.get(q["document"], {}).get("name", q["document"])),
                    (", page %s" % (q.get("found_page") or q.get("page"))) if (q.get("found_page") or q.get("page")) else "",
                    "<span class=\"tag ok\">found</span>" if q["matched"] else "<span class=\"tag bad\">not found</span>", esc(q["text"])) for q in quotes)
    out.append("<h2>Every sentence quoted <small>%d</small></h2><details><summary>Open the list</summary><div class=\"tw\"><table><thead><tr><th>Key</th><th>Where</th><th>Word for word</th><th>The court's sentence</th></tr></thead><tbody>%s</tbody></table></div></details>" % (len(quotes), qrows))
    out.append("</main></body></html>\n")
    return "\n".join(out)


def proposed_page(pack, r, hand):
    """out/proposed.html: what the model proposed for part 2, for a person to accept or leave."""
    docs = pack.get("documents", {})
    a = r["against_the_persons_list"]
    q_of = {e["quotations"][0]: e["question"] for e in r["entries"]}
    out = [head("Proposed sentences and questions: " + pack.get("process", ""), "Court text kit, part 2: proposed by a model, not in use",
                "Sentences worth quoting, and the question each answers",
                "A model on this computer (%s) read each page and copied out the sentences a person filing needs. Each one below was then found on the page word for word; "
                "The question beside each sentence is the model's wording. Nothing is dropped out of sight: the %d sentences and questions that were not kept are listed at the end, each with the reason. "
                "Nothing here is in use until a person moves it into the pack."
                % (esc(r["model"]), len(r["set_aside"])))]
    items_of = {}
    for q in r["quotations"]:
        if q.get("under"):
            items_of.setdefault(q["under"], []).append(q)
    tiles_ = [(len(r["quotations"]), "sentences proposed, each found word for word"), (sum(len(v) for v in items_of.values()), "of them are items of a list, kept with the sentence that introduces it"),
              (len(r["entries"]), "questions written"), (len(r["set_aside"]), "set aside, each with its reason")]
    if a["chosen_by_a_person"]:
        tiles_ += [("%d of %d" % (a["also_proposed"], a["chosen_by_a_person"]), "of the sentences a person chose were also proposed"),
                   (len(a["proposed_and_not_chosen"]), "proposed that the person did not choose")]
    out.append("<div class=\"tiles\">%s</div>" % "".join("<div class=\"tile\"><b>%s</b><span>%s</span></div>" % t for t in tiles_))
    new = set(a["proposed_and_not_chosen"])

    def rows(items):
        def sentence(q):
            listed = items_of.get(q["key"], [])
            return esc(q["text"]) + ("<ul>%s</ul>" % "".join("<li>%s</li>" % esc(x["text"]) for x in listed) if listed else "")
        return "".join("<tr><td>%s, page %s%s</td><td>%s</td><td>%s</td></tr>" % (
            esc(docs.get(q["document"], {}).get("name", q["document"])), q["page"], "" if q["key"] in new or not a["chosen_by_a_person"] else "<br><span class=\"tag ok\">also chosen by a person</span>",
            sentence(q), esc(q_of.get(q["key"], "")) or "<span class=\"where\">none: see the set-aside list</span>") for q in items if not q.get("under"))

    th = "<thead><tr><th>Where</th><th>The court's sentence</th><th>The question it answers (the model's wording)</th></tr></thead>"
    if a["chosen_by_a_person"]:
        mine = [q for q in r["quotations"] if q["key"] in new]
        both = [q for q in r["quotations"] if q["key"] not in new]
        out.append("<h2>Proposed, and not in the person's list <small>%d</small></h2><p class=\"sub\">Either the person passed over these, or the model found something worth adding.</p><div class=\"tw\"><table>%s<tbody>%s</tbody></table></div>" % (len(mine), th, rows(mine)))
        out.append("<h2>Proposed, and also chosen by a person <small>%d</small></h2><details><summary>Open the list</summary><div class=\"tw\"><table>%s<tbody>%s</tbody></table></div></details>" % (len(both), th, rows(both)))
        missed = [hand[k] for k in a["missed"] if k in hand]
        out.append("<h2>Chosen by a person, and not proposed <small>%d</small></h2><p class=\"sub\">What the model would have left out.</p><details><summary>Open the list</summary><div class=\"tw\"><table><thead><tr><th>Where</th><th>The court's sentence</th></tr></thead><tbody>%s</tbody></table></div></details>"
                   % (len(missed), "".join("<tr><td>%s</td><td>%s</td></tr>" % (esc(docs.get(q["document"], {}).get("name", q["document"])), esc(q["text"])) for q in missed)))
    else:
        out.append("<h2>Proposed <small>%d</small></h2><div class=\"tw\"><table>%s<tbody>%s</tbody></table></div>" % (len(r["quotations"]), th, rows(r["quotations"])))
    if r["set_aside"]:
        groups = {}
        for t in r["set_aside"]:
            groups.setdefault((t["kind"], t["reason"].split(" (")[0]), []).append(t)
        out.append("<h2>Set aside, and why <small>%d</small></h2><p class=\"sub\">Everything the model gave that was not kept. A person can put any of these back by hand.</p>" % len(r["set_aside"]))
        for (kind, why), ts in sorted(groups.items(), key=lambda kv: -len(kv[1])):
            body = "".join("<div class=\"card\">%s%s<p class=\"where\">%s, page %s. %s</p></div>" % (
                esc(t["text"]) or "<span class=\"where\">(nothing written)</span>", ("<p class=\"reason\">For the court's sentence: %s</p>" % esc(t["for"])) if t.get("for") else "",
                esc(docs.get(t["document"], {}).get("name", t["document"])), t["page"], esc(t["reason"][:1].upper() + t["reason"][1:])) for t in ts)
            out.append("<details%s><summary>%d %s: %s</summary>%s</details>" % (" open" if len(ts) <= 12 else "", len(ts), "sentence(s)" if kind == "sentence" else "question(s)", esc(why), body))
    out.append("</main></body></html>\n")
    return "\n".join(out)
