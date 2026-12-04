#!/usr/bin/env node
/*
 * Runs the confidential-value check (src/confidential.js) over a folder of filings in the database's
 * shape (answer_text.csv + confidential_text.csv) and prints counts. With a second argument it also
 * writes one line per flag to that file: field names only, never a value.
 *
 *   node tools/confidential_scan.js db/samples
 *   node tools/confidential_scan.js db/samples flags.csv
 */
'use strict';
const fs = require('fs');
const path = require('path');
const { check } = require('../src/confidential.js');

function parseCSV(text) {
  const rows = []; let row = []; let f = ''; let q = false;
  for (let i = 0; i < text.length; i++) {
    const ch = text[i];
    if (q) {
      if (ch === '"' && text[i + 1] === '"') { f += '"'; i++; }
      else if (ch === '"') q = false;
      else f += ch;
    } else if (ch === '"') q = true;
    else if (ch === ',') { row.push(f); f = ''; }
    else if (ch === '\n' || ch === '\r') {
      if (ch === '\r' && text[i + 1] === '\n') i++;
      row.push(f); f = ''; if (row.some(x => x !== '')) rows.push(row); row = [];
    } else f += ch;
  }
  if (f !== '' || row.length) { row.push(f); rows.push(row); }
  const head = rows.shift();
  return rows.map(r => Object.fromEntries(head.map((h, i) => [h, r[i]])));
}

const dir = process.argv[2] || '.';
const pub = parseCSV(fs.readFileSync(path.join(dir, 'answer_text.csv'), 'utf8'));
const conf = parseCSV(fs.readFileSync(path.join(dir, 'confidential_text.csv'), 'utf8'));

const ids = [...new Set(pub.map(r => r.filing_id).concat(conf.map(r => r.filing_id)))]
  .sort((a, b) => a - b);

const all = [];
for (const id of ids) {
  const flags = check({
    public: pub.filter(r => r.filing_id === id),
    confidential: conf.filter(r => r.filing_id === id)
  });
  flags.forEach(f => all.push({ filing_id: id, ...f }));
}

const flagged = new Set(all.map(f => f.filing_id));
console.log(`Filings checked: ${ids.length}`);
console.log(`Filings with at least one flag: ${flagged.size}`);
console.log(`Total flags: ${all.length}`);
const byKind = {};
all.forEach(f => { const k = `${f.kind} (${f.confidence})`; byKind[k] = (byKind[k] || 0) + 1; });
Object.entries(byKind).forEach(([k, n]) => console.log(`  ${k}: ${n}`));
const byField = {};
all.forEach(f => { byField[f.public_field] = (byField[f.public_field] || 0) + 1; });
console.log('By public field:', byField);

const outFile = process.argv[3];
if (outFile) {
  const out = ['filing_id,public_field,row_index,matches_field,kind,confidence']
    .concat(all.map(f => [f.filing_id, f.public_field, f.row_index, f.matches_field, f.kind, f.confidence].join(',')));
  fs.writeFileSync(outFile, out.join('\n') + '\n');
  console.log('Wrote ' + outFile + ' (field names only, no confidential values).');
}
