const {test} = require('node:test');
const assert = require('node:assert/strict');
const {readFileSync} = require('node:fs');
const {join} = require('node:path');
const check = require('../docs/claim.js');

const data = readFileSync(join(__dirname, '../docs/records.js'), 'utf8');
const audit = JSON.parse(data.replace(/^const audit = /, '').replace(/;\s*$/, ''));
function verdict(input, unit = 'pct', mode = 'best', task = 'All') {
  return check(input, unit, audit.tasks[task].values, mode, task === 'All' ? audit.aggregation[mode] : null).kind;
}

test('the same 13 changes meaning with the unit and the denominator', () => {
  assert.equal(verdict('12%'), 'different');
  assert.equal(verdict('13'), 'unit');
  assert.equal(verdict('13', 'pp'), 'match');
  assert.equal(verdict('13 个百分点', 'pp', 'avg'), 'match');
  assert.equal(verdict('16.67', 'pp'), 'unit');
  assert.equal(verdict('16.67', 'pct', 'avg'), 'stat');
  assert.equal(verdict('16.88', 'pct'), 'stat');
  assert.equal(verdict('16.88', 'pct', 'avg'), 'match');
});

test('equal task weights give a different answer from All', () => {
  assert.equal(verdict('13.17', 'pp'), 'aggregation');
  assert.equal(verdict('16.33', 'pp', 'avg'), 'aggregation');
  assert.equal(verdict('16.33', 'pp', 'avg', 'Look'), 'different');
  assert.equal(verdict('16.33', 'pct', 'avg'), 'different');
});

test('round once at the precision supplied, including half-up at 737.5', () => {
  for (const input of ['17', '16.7', '16.67', ' １６．６７％ ']) assert.equal(verdict(input), 'match');
  for (const input of ['17.00', '16.6', '16.66', '16.68']) assert.equal(verdict(input), 'different');
  assert.equal(verdict('738', 'pct', 'avg', 'Pick 2'), 'match');
  assert.equal(verdict('737', 'pct', 'avg', 'Pick 2'), 'different');
  assert.equal(verdict('737.50', 'pct', 'avg', 'Pick 2'), 'match');
});

test('all 7 tasks and both statistics agree with both AVA outputs', () => {
  assert.equal(Object.keys(audit.tasks).length, 7);
  for (const [task, {values}] of Object.entries(audit.tasks)) {
    for (const [mode, label] of [['best', 'best'], ['avg', 'average']]) {
      assert.equal(verdict(String(values['tuning_' + label + '_gap_pp']), 'pp', mode, task), 'match');
      assert.equal(verdict(values['tuning_' + label + '_relative_pct'].toFixed(2), 'pct', mode, task), 'match');
    }
  }
});

test('missing, zero, invalid syntax and conflicting units stay distinct', () => {
  assert.equal(verdict('  ', 'pct', 'best', 'Pick'), 'empty');
  assert.equal(verdict('0', 'pct', 'best', 'Pick'), 'match');
  assert.equal(verdict('0', 'pp', 'best', 'Pick'), 'match');
  for (const input of ['13.', '1e2', 'NaN', '-3', '16.667', '12 3', '%', '13个百分点', '<img>', '1,300']) {
    assert.equal(verdict(input), 'invalid');
  }
  assert.equal(verdict('13%', 'pp'), 'invalid');
  assert.equal(check('0', 'pct', {tuning_best:0, ltc_best:20}, 'best', null).kind, 'undefined');
});
