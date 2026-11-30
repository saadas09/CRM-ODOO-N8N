const assert = require('node:assert/strict');
const fs = require('node:fs');
const {scoreLead, category, normalizeSubmission} = require('../scripts/scoring.js');
const rows = fs.readFileSync('tests/leads_test.csv','utf8').trim().split(/\r?\n/).slice(1);
for (const row of rows) {
  const [full_name,email,company,service,budget,urgency,expected,expectedCategory] = row.split(',');
  const actual = scoreLead({company,service,budget_mad:Number(budget),urgent:urgency==='Urgent'});
  assert.equal(actual.score,Number(expected),full_name);
  assert.equal(actual.category,expectedCategory,full_name);
}
for (const [value, expected] of [[0,'Froid'],[39,'Froid'],[40,'Tiède'],[69,'Tiède'],[70,'Chaud'],[100,'Chaud']]) assert.equal(category(value),expected);
assert.equal(scoreLead({company:'  ',service:'Conseil',budget_mad:10000,urgent:false}).score,40);
assert.equal(scoreLead({company:'',service:'Application mobile',budget_mad:6000,urgent:true}).score,30);
console.log('Scoring : cinq profils, seuil budget, seuils catégories et entreprise vide OK.');

const submittedAt = '2026-11-28T12:00:00.000Z';
const valid = {
  'Nom complet': '  Ahmed   Benali  ', 'E-mail': ' AHMED@example.test ',
  'Entreprise': ' Tech   Solutions ', 'Service demandé': 'IA',
  'Budget estimé (DH)': '15000', 'Urgence': 'Urgent', submittedAt,
};
const normalized = normalizeSubmission(valid);
assert.equal(normalized.full_name, 'Ahmed Benali');
assert.equal(normalized.email, 'ahmed@example.test');
assert.equal(normalized.company, 'Tech Solutions');
assert.equal(normalized.submission_id, normalizeSubmission(valid).submission_id);
assert.equal(scoreLead(normalized).score, 100);
for (const [field, value] of [
  ['Budget estimé (DH)', ''], ['Budget estimé (DH)', '-1'],
  ['Budget estimé (DH)', 'Infinity'], ['Budget estimé (DH)', '1000000000001'],
  ['Service demandé', 'Autre'], ['Urgence', 'Demain'],
  ['Nom complet', 'A\nB'], ['submittedAt', 'invalid'],
]) {
  assert.throws(() => normalizeSubmission({...valid, [field]: value}), field);
}
console.log('Validation du formulaire : normalisation, clé stable et entrées invalides OK.');
