const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');

for (const [filename, amount, unit] of [
  ['workflow_n8n_odoo_demo.json', 1, 'minutes'],
  ['workflow_n8n_odoo.json', 3, 'days'],
]) {
  const workflow = JSON.parse(fs.readFileSync(`workflows/${filename}`, 'utf8'));
  const nodes = new Map(workflow.nodes.map((node) => [node.name, node]));
  const code = nodes.get('Valider et normaliser').parameters.jsCode;
  const valid = {
    'Nom complet': ' Ahmed ', 'E-mail': 'AHMED@example.test',
    'Entreprise': 'Tech Solutions', 'Service demandé': 'IA',
    'Budget estimé (DH)': 15000, 'Urgence': 'Urgent',
    submittedAt: '2026-11-28T12:00:00.000Z',
  };
  const run = (form) => vm.runInNewContext(`(function () { ${code} })()`, {
    $input: {first: () => ({json: form})},
  })[0].json;
  const normalized = run(valid);
  assert.equal(normalized.submission_id, run(valid).submission_id);
  assert.equal(normalized.email, 'ahmed@example.test');
  for (const [field, value] of [
    ['Nom complet', '\n'], ['Budget estimé (DH)', -1],
    ['Budget estimé (DH)', ''], ['submittedAt', 'invalid'],
  ]) assert.throws(() => run({...valid, [field]: value}));

  assert.equal(nodes.get('Attendre avant relance').parameters.amount, amount);
  assert.equal(nodes.get('Attendre avant relance').parameters.unit, unit);
  assert.equal(workflow.settings.saveDataSuccessExecution, 'none');
  assert.equal(workflow.settings.saveDataErrorExecution, 'none');
  assert.equal(Object.keys(workflow.pinData).length, 0);
  assert.match(nodes.get('Relancer ?').parameters.conditions.conditions[0].leftValue, /sd_handled/);
  assert.match(nodes.get('Relancer ?').parameters.conditions.conditions[0].leftValue, /sd_opt_out/);
  assert.equal(nodes.get('Relire le statut à échéance').alwaysOutputData, true);
  assert.equal(nodes.get('Notifier les commerciaux').onError, 'continueErrorOutput');
}
console.log('Deux exports n8n : validation, délais et garde de relance OK.');
