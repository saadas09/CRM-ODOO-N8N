function category(score) {
  return score >= 70 ? 'Chaud' : score >= 40 ? 'Tiède' : 'Froid';
}
function scoreLead(lead) {
  const breakdown = {
    budget: lead.budget_mad >= 10000 ? 40 : 0,
    urgency: lead.urgent === true ? 30 : 0,
    service: ['IA', 'Développement web'].includes(lead.service) ? 20 : 0,
    company: lead.company.trim() ? 10 : 0,
  };
  const score = Object.values(breakdown).reduce((a, b) => a + b, 0);
  return { score, category: category(score), breakdown };
}
function normalizeSubmission(form) {
  const clean = (value) => {
    const text = String(value ?? '');
    if (/[\x00-\x1f\x7f]/.test(text)) throw new Error('Caractère de contrôle interdit');
    return text.trim().replace(/\s+/g, ' ');
  };
  const full_name = clean(form['Nom complet']);
  const email = clean(form['E-mail']).toLowerCase();
  const company = clean(form['Entreprise']);
  const service = clean(form['Service demandé']);
  const rawBudget = form['Budget estimé (DH)'];
  const budget_mad = Number(rawBudget);
  const urgency = clean(form['Urgence']);
  const submittedAt = form.submittedAt;
  const received = new Date(submittedAt);

  if (!full_name || full_name.length > 200) {
    throw new Error('Nom invalide');
  }
  if (email.length > 254 || !/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email)) {
    throw new Error('E-mail invalide');
  }
  if (company.length > 200) {
    throw new Error('Entreprise invalide');
  }
  if (rawBudget === '' || rawBudget == null || !Number.isFinite(budget_mad) || budget_mad < 0 || budget_mad > 1e12) {
    throw new Error('Budget invalide');
  }
  if (!['IA', 'Développement web', 'Application mobile', 'Conseil'].includes(service)) {
    throw new Error('Service invalide');
  }
  if (!['Urgent', 'Normal'].includes(urgency)) {
    throw new Error('Urgence invalide');
  }
  if (typeof submittedAt !== 'string' || !/^\d{4}-\d{2}-\d{2}T/.test(submittedAt) || !Number.isFinite(received.getTime())) {
    throw new Error('Horodatage de soumission invalide');
  }
  return {
    submission_id: 'form-' + submittedAt + ':' + email,
    received_at: received.toISOString(),
    full_name, email, company, service, budget_mad,
    urgent: urgency === 'Urgent',
    source: 'formulaire web'
  };
}
if (typeof module !== 'undefined') module.exports = { category, scoreLead, normalizeSubmission };
