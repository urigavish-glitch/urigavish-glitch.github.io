"""Deterministic homepage design preview; no network access or publication."""
from pathlib import Path
from html import escape
import argparse, json, re, shutil
from structured_data import entity_graph
from components import platform_links, paragraphs, tiktok_link, contact_section

ROOT = Path(__file__).resolve().parents[1]

def render(output):
    read = lambda name: json.loads((ROOT/'content'/f'{name}.json').read_text(encoding='utf-8'))
    p, links, lectures, settings, episodes = [read(n) for n in ['profile','links','lectures','settings','episodes']]
    base = settings['base_url'].rstrip('/') + '/'
    graph = entity_graph(p, links, base)
    values = {k:escape(str(v), quote=True) for k,v in {**p,**links,'base_url':base,'title':p['name_he']+' | '+p['brand'],'mailto':'mailto:'+links['email']}.items()}
    values['structured_data'] = json.dumps({'@context':'https://schema.org','@graph':graph},ensure_ascii=False).replace('<','\\u003c')
    verification = settings.get('google_site_verification', '')
    values['site_verification'] = '<meta name="google-site-verification" content="'+escape(verification, quote=True)+'">' if verification else ''
    values['theme_color'] = re.search(r'--cream:\s*(#[0-9a-fA-F]{6})', (ROOT/'assets/theme.css').read_text(encoding='utf-8'))[1]
    values['field_intro'] = escape(read('artificial-intimacy')['intro'])
    values['background_paragraphs'] = paragraphs(p['extended_he'])
    values['platform_links'] = platform_links(links)
    values['tiktok_link'] = tiktok_link(links)
    values['contact_section'] = contact_section(links, read('contact'), base)
    values['lecture_items'] = ''.join('<li>'+escape(v['he'])+'</li>' for v in lectures)
    approved = [e for e in episodes if e.get('approved') is True]
    values['episodes'] = ''
    if approved:
        rows = []
        for e in approved:
            assert e['url'].startswith('https://'), 'Episode URL must use https'
            rows.append('<li><a href="'+escape(e['url'],quote=True)+'">'+escape(e['title'])+'</a></li>')
        values['episodes'] = '<div class="container episode-list"><h3>פרקי הפודקאסט</h3><ul>'+''.join(rows)+'</ul></div>'
    template = (ROOT/'templates/home.html').read_text(encoding='utf-8')
    html = re.sub(r'\{\{(\w+)\}\}', lambda m:values[m[1]], template)
    assert '{{' not in html
    output.mkdir(parents=True,exist_ok=True)
    (output/'index.html').write_text(html,encoding='utf-8')
    shutil.copyfile(ROOT/'assets/theme.css',output/'theme.css')
    (output/'images').mkdir(exist_ok=True)
    for image in (ROOT/'assets/images').glob('*.png'):
        shutil.copyfile(image,output/'images'/image.name)
    shutil.copyfile(ROOT/'assets/images/ai-va-chaverim-132.jpg',output/'images/ai-va-chaverim-132.jpg')
    for logo in ['organization-haifa.svg', 'organization-hotam.svg']:
        shutil.copyfile(ROOT/'assets/images'/logo,output/'images'/logo)
    (output/'icons').mkdir(exist_ok=True)
    for icon in (ROOT/'assets/icons').glob('*.svg'):
        shutil.copyfile(icon,output/'icons'/icon.name)
    print(f'Homepage preview: {output / "index.html"}')

if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--output',type=Path,default=ROOT/'_preview')
    render(parser.parse_args().output.resolve())
