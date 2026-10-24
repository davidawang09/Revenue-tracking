"""Inline engine.js and ui.js into page.html -> hyperscaler-credit-scenarios.html (single-file artifact)."""
import pathlib
d = pathlib.Path(__file__).parent
page = (d / 'page.html').read_text()
page = page.replace('/*__ENGINE__*/', (d / 'engine.js').read_text())
page = page.replace('/*__UI__*/', (d / 'ui.js').read_text())
(d / 'hyperscaler-credit-scenarios.html').write_text(page)
print('built', len(page), 'bytes')
