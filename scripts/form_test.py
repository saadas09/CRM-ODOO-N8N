"""Headless real form submission for isolated acceptance fixtures."""
from playwright.sync_api import sync_playwright
from setup import env_values

def submit(path, name, email, budget='5000'):
    with sync_playwright() as pw:
        browser = pw.chromium.launch(headless=True, executable_path=__import__('os').environ.get('SD_CHROMIUM') or None)
        page = browser.new_page()
        page.goto('http://127.0.0.1:' + env_values().get('N8N_PORT','5678') + '/form/' + path)
        page.get_by_role('textbox', name='Nom complet *', exact=True).fill(name)
        page.get_by_role('textbox', name='E-mail *', exact=True).fill(email)
        page.get_by_role('combobox', name='Service demandé *', exact=True).select_option(label='Conseil')
        page.get_by_role('spinbutton').fill(budget)
        page.get_by_role('combobox', name='Urgence *', exact=True).select_option(label='Normal')
        page.get_by_role('button', name='Envoyer ma demande').click()
        page.wait_for_timeout(1000)
        browser.close()
