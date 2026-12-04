/**
 * The static demo page - the same screen, with no server behind it.
 *
 * `docs/demo/index.html` is generated from this file by `scripts/build-static.ts`, and every
 * byte it shows comes from `bundle.js`: the parser, the reconciler, the BAI2 reader, the L3
 * template narrator and the L4 register all run in the tab. No request leaves the page after
 * the two files load, which is what makes the claim "nothing is uploaded" checkable instead of
 * a promise.
 */
import { PAGE_CSS } from '../web/css.js';

/** Styles only the static surface needs (the scenario rail and the L4 panel). */
const STATIC_CSS = `
  .scenarios { display: grid; gap: 6px; }
  .scenario {
    display: grid; grid-template-columns: 26px 1fr 38px; gap: 8px; align-items: center;
    background: var(--panel); border: 1px solid var(--line); border-radius: 8px;
    padding: 7px 9px; cursor: pointer; text-align: left; color: var(--ink); font-size: 12px;
  }
  .scenario:hover { border-color: var(--accent); }
  .scenario.on { border-color: var(--hl); background: #211b0d; }
  .scenario .id { font-family: var(--mono); color: var(--muted); }
  .scenario .nm { font-family: var(--mono); font-size: 11px; }
  .scenario .exp { font-size: 10px; letter-spacing: 0.06em; }
  .scenario .exp.pass { color: #79d492; }
  .scenario .exp.fail { color: #ff9c94; }
  .banner {
    display: flex; gap: 4px 10px; align-items: baseline; flex-wrap: wrap; padding: 5px 16px; font-size: 11.5px;
    background: #101c28; border-bottom: 1px solid #25405a; color: #9dc7ea;
  }
  .banner b { color: #cfe6fb; font-weight: 600; white-space: nowrap; }
  .banner span { flex: 1 1 320px; min-width: 0; }
  .l4 { border-top: 1px solid var(--line); margin-top: 14px; padding-top: 10px; }
  .l4 table { font-size: 11px; }
  .l4 .st { font-family: var(--mono); font-size: 10px; padding: 1px 6px; border-radius: 999px; border: 1px solid; }
  .l4 .st.OPEN { color: #ff9c94; border-color: #5c2a26; background: #2a1513; }
  .l4 .st.WAIVED { color: #79d492; border-color: #2b5a3a; background: #10241a; }
  .l4 .st.EXPIRED { color: #e2b33c; border-color: #4a3a16; background: #2a2010; }
  .l4 .st.RELEASED { color: #9dc7ea; border-color: #25405a; background: #101c28; }
  .l4 form { display: grid; grid-template-columns: 1fr 1fr; gap: 6px; margin-top: 8px; }
  .l4 form input { font-size: 11px; padding: 5px 6px; }
  .l4 form .full { grid-column: 1 / span 2; }
  .l4 .chain { font-family: var(--mono); font-size: 10px; color: var(--muted); margin-top: 8px; word-break: break-all; }
  .l4 .row2 { display: flex; gap: 6px; margin-top: 8px; align-items: center; }
  .l4 button { padding: 5px 10px; font-size: 11px; }
  .l4 button.ghost { padding: 5px 10px; }
  /* The one-line result, above everything else: a judge reads the answer before the dump. */
  .hero {
    display: flex; gap: 6px 14px; align-items: center; flex-wrap: wrap;
    padding: 10px 16px; background: #0f1a26; border-bottom: 1px solid #25405a;
  }
  .hero .chip { font-size: 14px; padding: 3px 12px; letter-spacing: 0.06em; }
  .hero .hero-body { display: flex; flex-direction: column; gap: 2px; min-width: 0; flex: 1 1 420px; }
  .hero .hero-line { font-family: var(--mono); font-size: 13px; color: var(--ink); }
  .hero .hero-line .lead { color: #cfe6fb; font-weight: 600; }
  .hero .hero-note { font-size: 12px; color: #b9c9d8; }
  .hero .hero-note b { font-family: var(--mono); color: #ffffff; font-weight: 600; }

  /* The ghost bar: the premise, the numbers in plain words, and the two taps that come next.
     Amber on near black, one line of voice and at most two buttons, so the first screen still
     belongs to the verdict and the evidence. */
  .guide {
    display: flex; gap: 6px 12px; align-items: flex-start; flex-wrap: wrap;
    padding: 9px 16px; background: #171310; border-bottom: 1px solid #3a2f1d;
  }
  .guide .ghost-tag {
    font-family: var(--mono); font-size: 10px; letter-spacing: 0.08em; color: #e2b33c;
    border: 1px solid #4a3a16; background: #2a2010; border-radius: 999px; padding: 2px 9px;
    white-space: nowrap; margin-top: 1px;
  }
  .guide .guide-body { display: flex; flex-direction: column; gap: 3px; min-width: 0; flex: 1 1 420px; }
  .guide .guide-line { font-size: 13px; color: #f3e7cd; }
  .guide .guide-line b { font-family: var(--mono); color: #ffffff; font-weight: 600; }
  .guide .guide-note { font-size: 11px; color: #a99672; }
  .guide .guide-note b { color: #d8c39a; font-weight: 600; }
  .guide .guide-actions { display: flex; gap: 6px; flex-wrap: wrap; align-items: center; }
  .guide .guide-actions button { padding: 5px 10px; font-size: 11.5px; }
  .guide .guide-actions button.ghost { border-color: #6b5424; color: #e2b33c; }
  .guide .guide-actions button:hover { border-color: #e2b33c; color: #f3e7cd; }
  .rail-note { margin: -4px 0 10px; }
  .toast { position: fixed; right: 18px; bottom: 64px; background: var(--panel-2); border: 1px solid var(--accent);
    color: var(--ink); padding: 8px 12px; border-radius: 8px; font-size: 12px; opacity: 0; transition: opacity .2s; }
  .toast.on { opacity: 1; }

  .strip.kiro { background: #101c28; border-top: 1px solid #25405a; }
  .strip.kiro .tag { color: #9dc7ea; }
  .strip.kiro .item { color: #a8bcce; }

  /* These rules come after the base ones above, so they win at phone widths. */
  @media (max-width: 1080px) {
    .banner { padding: 5px 12px; font-size: 11px; }
    .hero { padding: 8px 12px; }
    .guide { padding: 8px 12px; }
    .guide .guide-actions { flex: 1 1 100%; }
    .guide .guide-actions button { flex: 1 1 46%; }
    .hero .hero-body { flex: 1 1 260px; }
    .l4 form { grid-template-columns: 1fr; }
    .l4 form .full { grid-column: 1 / -1; }
    .l4 table { font-size: 10.5px; }
  }
  @media (max-width: 620px) {
    .l4 .row2 { flex-wrap: wrap; }
    .l4 .row2 button { flex: 1 1 46%; }
    .scenario { grid-template-columns: 24px 1fr 34px; padding: 7px; }
    .toast { bottom: 12px; }
  }
`;

export function renderStaticPage(): string {
  return `<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width, initial-scale=1" />
<title>「820」: reconciliation workbench (runs in this tab)</title>
<link rel="icon" href="data:," />
<style>
${PAGE_CSS}
${STATIC_CSS}
</style>
</head>
<body>
<header>
  <h1>「820」 resurrection workbench</h1>
  <span class="sub">reads fixed-width bank payment files from a COBOL era, reconciles them against the bank, and keeps a verdict anyone can re-run</span>
  <span class="fingerprint" id="fp">fingerprint -</span>
</header>

<div class="hero" id="hero">
  <span class="chip info" id="heroChip">-</span>
  <div class="hero-body">
    <div class="hero-line" id="heroLine">reading the first file</div>
    <div class="hero-note" id="heroPlain">reading the trailer and the records</div>
  </div>
</div>

<div class="guide" id="guide">
  <span class="ghost-tag">COBOL GHOST</span>
  <div class="guide-body">
    <div class="guide-line" id="guideLine" role="status" aria-live="polite">waking the program that kept these totals</div>
    <div class="guide-note"><b>What is this?</b> A 1980 bank payment file, read to the cent by the copybook that describes it. Built for the back office that still receives them and no longer has anyone who can read them.</div>
  </div>
  <div class="guide-actions" id="guideActions"></div>
</div>

<div class="banner">
  <b>Runs in this tab.</b>
  <span>Nothing is uploaded, nothing is stored on a server. The parser, reconciler, BAI2 reader, explainer and exception register are the same code the CLI runs, compiled for the browser.</span>
  <span>Same parser, measured where the CLI runs: 200,001 records (20.2 MB) with 0 issues in 1.7 s, and 20,001 records (2.02 MB) in 0.15 s, on a 2 vCPU machine.</span>
</div>

<div class="strip top" id="strip-top"><span class="tag">Guaranteed</span><span class="item brief">6 checks: format, layout, arithmetic, references, replay, grounding</span><button type="button" class="strip-toggle" aria-expanded="false">Show all (6)</button><div class="strip-items"><span class="item">loading...</span></div></div>

<main>
  <section class="col col-left">
    <h2>1. Scenario</h2>
    <div class="small muted rail-note">Eight cases: four where both sides agree, four where they do not. Press one and the verdict, the bytes behind it and the register follow.</div>
    <div class="scenarios" id="scenarios"></div>

    <h3>Drop your own file</h3>
    <div class="drop" id="dropFile"><strong>Drop a payment file</strong>bytes are read here, and the file never leaves the tab</div>
    <div class="drop" id="dropCopybook"><strong>Drop its copybook</strong>fixed-width only, and 820.cpy is used otherwise</div>
    <div class="small muted" id="dropped" style="margin-top:6px"></div>
    <div class="row" style="margin-top:8px">
      <select id="selFormat">
        <option value="fixed">dropped file: fixed-width</option>
        <option value="bai2">dropped file: BAI2</option>
      </select>
      <button id="btnDrop" class="ghost">Run dropped</button>
    </div>
    <div class="row" style="margin-top:6px">
      <input id="inpWindow" type="text" value="2026-11-18..2026-11-20" />
    </div>

    <h3>Records as read</h3>
    <ul class="records" id="records"></ul>
  </section>

  <section class="col col-mid">
    <h2>2. Verdict</h2>
    <div class="card">
      <div class="verdict">
        <span class="chip info" id="status">-</span>
        <span class="muted small" id="verdictMeta">pick a scenario</span>
      </div>
      <div class="counters">
        <div class="counter"><div class="n" id="cDet">-</div><div class="k">details</div></div>
        <div class="counter"><div class="n" id="cFind">-</div><div class="k">findings</div></div>
        <div class="counter"><div class="n" id="cMatched">-</div><div class="k">refs matched</div></div>
        <div class="counter"><div class="n" id="cOpen">-</div><div class="k">open exceptions</div></div>
      </div>
      <h3>Control totals (minor units)</h3>
      <div class="tablewrap"><table id="totals"><thead><tr><th>currency</th><th>declared</th><th>summed</th><th>delta</th></tr></thead><tbody></tbody></table></div>
      <div class="row" style="margin-top:10px">
        <button id="btnVerify">Re-derive and compare</button>
      </div>
      <div class="small" id="verifyOut" style="margin-top:6px;font-family:var(--mono)"></div>
    </div>

    <h3>Findings</h3>
    <ul class="findings" id="findings"></ul>
    <div class="empty" id="noFindings">Nothing to haunt: every control total, reference and value date agrees. Press S3 in the left column if you would rather watch it disagree.</div>

    <h3>Parse issues</h3>
    <ul class="issues" id="issues"></ul>

    <div class="l4">
      <h2>4. Exception register (L4): what a human decided</h2>
      <div class="small muted" id="l4note">A waiver records a reason, an owner, a compensating control and an expiry. It never changes the verdict above.</div>
      <div class="tablewrap"><table id="l4table"><thead><tr><th>status</th><th>finding</th><th>owner / reason</th></tr></thead><tbody></tbody></table></div>
      <form id="l4form" autocomplete="off">
        <input id="l4owner" class="full" placeholder="owner (a person, not a team)" />
        <input id="l4reason" class="full" placeholder="reason: why this exception is acceptable" />
        <input id="l4control" placeholder="compensating control" />
        <input id="l4expires" placeholder="expires YYYY-MM-DD (required)" />
        <div class="full row2">
          <button type="button" id="btnWaive">Waive selected finding</button>
          <button type="button" id="btnRelease" class="ghost">Release selected waiver</button>
          <button type="button" id="btnLedger" class="ghost">Check ledger</button>
          <button type="button" id="btnDownload" class="ghost">Download ledger.json</button>
        </div>
      </form>
      <div class="chain" id="chain"></div>
    </div>
  </section>

  <section class="col col-right">
    <h2>3. Evidence: the bytes this decision rests on</h2>
    <div class="card">
      <div class="small muted" id="evidenceNote">Select a finding to highlight its field.</div>
      <div class="ruler" id="ruler"></div>
      <div class="bytes" id="bytes"></div>
      <div id="fieldmeta"></div>
      <div id="explain"></div>
    </div>
  </section>
</main>

<div class="strip kiro" id="strip-kiro"><span class="tag">Built with Kiro</span><span class="item brief">33 EARS requirements, five steering files, three hooks, a reviewer agent over MCP</span><button type="button" class="strip-toggle" aria-expanded="false">Show all (6)</button><div class="strip-items"><span class="item">Spec: .kiro/specs/edi820-importer holds 33 EARS requirements, a design with a decision log, and tasks T0.1 to T9.5.</span><span class="item">Steering: five files. tech.md is why money is a bigint of minor units and never a float.</span><span class="item">Hooks: three of them, on file save, on stop and on task completion, all firing in the committed session logs.</span><span class="item">Agent: .kiro/agents/reviewer.json reads and greps only, and its cross review found two real defects.</span><span class="item">MCP: five tools over stdio, called by that agent inside the review session.</span><span class="item">Property based testing: 31 properties over generated copybooks and byte streams; one of them found an encoder bug.</span></div></div>

<div class="strip not" id="strip-not"><span class="tag">What this is not</span><span class="item brief">not the ANSI X12 transaction set (ST*820), not a COBOL translator, not a payment receipt</span><button type="button" class="strip-toggle" aria-expanded="false">Show all (3)</button><div class="strip-items"><span class="item">Not the ANSI X12 transaction set: the input is a positional file with its copybook, or a BAI2 statement. A delimited ANSI X12 transaction set (ST*820*...~), which carries the same 820/823 numbers, is not parsed: there is no segment parser in this build and it is a roadmap item.</span><span class="item">Not a COBOL translator: it reads the file the copybook describes and never converts COBOL source code.</span><span class="item">Not a payment receipt: an 823 is read here as the bank side remittance and lockbox confirmation, not as a receipt saying a payment was made.</span></div></div>
<div class="strip bottom" id="strip-bottom"><span class="tag">Not guaranteed: a human decides</span><span class="item brief">6 limits: legal adequacy, exception sign-off, unmodelled clauses, source authenticity, ANSI X12 transaction sets, tamper proof history</span><button type="button" class="strip-toggle" aria-expanded="false">Show all (6)</button><div class="strip-items"><span class="item">loading...</span></div></div>
<div class="toast" id="toast"></div>

<script src="bundle.js"></script>
</body>
</html>`;
}
