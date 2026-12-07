"""Validate the generated static site without network calls or third-party packages."""
from pathlib import Path
from html.parser import HTMLParser
from urllib.parse import urlparse, unquote, urljoin
import argparse, json, re

ROOT=Path(__file__).resolve().parents[1]

class Page(HTMLParser):
    def __init__(self,text):
        super().__init__(convert_charrefs=True)
        self.ids=set();self.links=[];self.resources=[];self.metas={};self.canonical=None
        self.title='';self.text=[];self.html={};self.english=False;self.graphs=[]
        self.in_title=False;self.script=None;self.script_text='';self.hidden=0;self.forms=[];self.inputs={}
        self.feed(text)
    def handle_starttag(self,tag,attrs):
        a=dict(attrs)
        if tag in ['p','div','section','article','h1','h2','h3','li','ul','nav','header','footer','main','details','summary','br']:
            self.text.append(' ')
        if 'id' in a:self.ids.add(a['id'])
        if tag=='html':self.html=a
        if a.get('lang')=='en' and a.get('dir')=='ltr':self.english=True
        if tag=='title':self.in_title=True
        if tag=='meta':self.metas[a.get('name',a.get('property'))]=a.get('content')
        if tag=='link' and a.get('rel')=='canonical':self.canonical=a.get('href')
        if tag=='a':self.links.append(a.get('href',''))
        if tag=='form':self.forms.append(a)
        if tag in ['input','textarea'] and a.get('name'):self.inputs[a['name']]=a
        if tag in ['iframe','video','audio']:raise AssertionError('Embedded media requires explicit review')
        if tag=='img':
            assert 'alt' in a,'Image missing alt text'
        if tag in ['script','img','source'] and a.get('src'):self.resources.append(a['src'])
        if tag=='link' and a.get('rel')=='stylesheet':self.resources.append(a['href'])
        if tag=='script':
            assert a.get('type')=='application/ld+json','Unexpected executable script'
            self.script=tag;self.script_text=''
    def handle_endtag(self,tag):
        if tag in ['p','div','section','article','h1','h2','h3','li','ul','nav','header','footer','main','details','summary']:
            self.text.append(' ')
        if tag=='title':self.in_title=False
        if tag=='script' and self.script:
            self.graphs.append(json.loads(self.script_text));self.script=None
    def handle_data(self,data):
        if self.in_title:self.title+=data
        elif self.script:self.script_text+=data
        else:self.text.append(data)
    @property
    def visible(self):return ' '.join(''.join(self.text).split())

def validate(output):
    settings=json.loads((ROOT/'content/settings.json').read_text(encoding='utf-8'))
    links=json.loads((ROOT/'content/links.json').read_text(encoding='utf-8'))
    profile=json.loads((ROOT/'content/profile.json').read_text(encoding='utf-8'))
    lectures=json.loads((ROOT/'content/lectures.json').read_text(encoding='utf-8'))
    field_copy=json.loads((ROOT/'content/artificial-intimacy.json').read_text(encoding='utf-8'))
    base=settings['base_url'].rstrip('/')+'/'
    expected=['index.html','what-is-artificial-intimacy.html','about.html','lectures.html','intimacy.html','cv.html','publications.html','docs/index.html','404.html','thanks.html']
    lecture_pages={item['slug']: 'lecture-' + item['slug'] + '.html' for item in lectures}
    expected += list(lecture_pages.values())
    pages={name:Page((output/name).read_text(encoding='utf-8')) for name in expected}
    titles=set(); permitted={links[k] for k in ['youtube','spotify','apple','tiktok','linkedin']}
    def graph_check(value):
        if isinstance(value,dict):
            assert value.get('@type')!='FAQPage','FAQ must remain hidden until approved'
            if 'sameAs' in value:
                values=value['sameAs'] if isinstance(value['sameAs'],list) else [value['sameAs']]
                assert set(values)<=permitted,'Unapproved sameAs URL'
            if value.get('@type')=='Person':
                assert value['name']==profile['name_he']
                assert value['alternateName']==profile['name_en']
                assert value['email']==links['email']
                assert value['description']==profile['short_he']
            for item in value.values():graph_check(item)
        elif isinstance(value,list):
            for item in value:graph_check(item)
    for name,page in pages.items():
        assert page.html.get('lang')=='he' and page.html.get('dir')=='rtl',name
        assert page.title and page.title not in titles,('Title',name)
        titles.add(page.title)
        for field in ['description','og:title','og:description','og:type','og:url','og:locale']:
            assert page.metas.get(field),('Missing metadata',name,field)
        suffix='' if name=='index.html' else ('docs/' if name=='docs/index.html' else name)
        assert page.canonical==base+suffix,('Canonical',name,page.canonical)
        assert page.metas['og:url']==page.canonical
        assert page.metas['og:locale']=='he_IL'
        assert '{{' not in (output/name).read_text(encoding='utf-8')
        for resource in page.resources:
            assert not urlparse(resource).scheme and not resource.startswith('//'),('External resource',resource)
        for href in page.links+page.resources:
            assert href,('Empty link',name)
            parsed=urlparse(href)
            if parsed.scheme=='mailto':
                assert parsed.path==links['email'],('Private email',name)
                continue
            if parsed.scheme or href.startswith('//'):continue
            target=unquote(parsed.path)
            destination=(output/target.lstrip('/')) if target.startswith('/') else (output/name).parent/target
            if not target:destination=output/name
            elif destination.is_dir():destination=destination/'index.html'
            assert destination.exists(),('Broken local link',name,href,str(destination))
            if parsed.fragment and destination.suffix=='.html':
                target_page=Page(destination.read_text(encoding='utf-8'))
                assert parsed.fragment in target_page.ids,('Missing anchor',name,href)
        emails=set(re.findall(r'[\w.+-]+@[\w.-]+\.[A-Za-z]{2,}',(output/name).read_text(encoding='utf-8')))
        assert emails<={links['email']},('Private email',name,emails)
        for graph in page.graphs:graph_check(graph)
    about=pages['about.html'].visible
    for field in ['short_he','about_intro_he','about_outro_he','extended_he','lecture_leadin_he','short_en','about_intro_en','about_outro_en','extended_en','lecture_leadin_en']:
        assert ' '.join(profile[field].split()) in about,('Missing approved text',field)
    assert pages['about.html'].english,'English block needs language and direction'
    for name,page in pages.items():
        expected_names = 1 if name in ['index.html','about.html'] else 0
        assert page.visible.count(profile['name_he']) == expected_names,('Repeated visible name',name)
        assert profile['name_en'] not in page.visible,('Repeated English name',name)
    catalog=pages['lectures.html']
    assert 'מי אנחנו נהיים כשאנחנו מדברים עם AI?' in catalog.visible
    assert 'contact' in catalog.ids and 'mailto:'+links['email'] in catalog.links
    assert 'lectures.html' in pages['index.html'].links
    assert base+'lectures.html' in (output/'sitemap.xml').read_text(encoding='utf-8')
    home_title=profile['name_he']+' | '+profile['brand']
    assert pages['index.html'].title==home_title
    assert pages['index.html'].metas['og:title']==home_title
    last_entry = -1
    for lecture in lectures:
        start = catalog.visible.index(lecture['he'])
        assert start > last_entry and lecture['summary_he'] in catalog.visible
        name = lecture_pages[lecture['slug']]
        assert name in catalog.links
        page = pages[name]
        assert lecture['he'] in page.visible and lecture['summary_he'] in page.visible
        assert page.metas['description'] == lecture['summary_he']
        assert name not in page.links
        assert set(lecture_pages.values()) - {name} <= set(page.links)
        assert {'lectures.html', 'index.html', 'index.html#contact', '#contact', 'mailto:'+links['email']} <= set(page.links)
        assert base+name in (output/'sitemap.xml').read_text(encoding='utf-8')
        last_entry = start
        assert lecture['he'] in pages['index.html'].visible
        assert lecture['he'] in about and lecture['en'] in about
    field_path = 'what-is-artificial-intimacy.html'
    assert field_copy['intro'] in pages['index.html'].visible
    assert 'field' in pages['index.html'].ids and field_path in pages['index.html'].links
    for paragraph in field_copy['paragraphs']:
        assert paragraph.replace('*','') in pages[field_path].visible
    assert 'index.html#contact' in pages[field_path].links
    assert base+field_path in (output/'sitemap.xml').read_text(encoding='utf-8')
    assert profile['tagline'] == pages['index.html'].metas['description']
    assert 'intimacy.html' not in pages['index.html'].links
    homepage = pages['index.html']
    assert 'organizations' in homepage.ids
    assert 'בין הארגונים שעבדתי איתם' in homepage.visible
    for name, image in [
        ('אוניברסיטת חיפה', 'organization-haifa.svg'),
        ('מכללת אורנים', 'organization-oranim.png'),
        ('תוכנית חותם', 'organization-hotam.svg'),
    ]:
        assert name in homepage.visible
        assert 'images/' + image in homepage.resources

    home_source = (output/'index.html').read_text(encoding='utf-8')
    assert re.search(r'<section class="hero".*?id="field".*?href="what-is-artificial-intimacy.html".*?</section>', home_source, flags=re.S)
    assert profile['tagline'] in pages['intimacy.html'].visible
    for name in ['index.html','intimacy.html']:
        for k in ['youtube','spotify','apple','tiktok']:
            assert links[k] in pages[name].links,('Missing official URL',name,k)
        for icon in ['spotify','applepodcasts','youtube','tiktok']:
            assert 'icons/'+icon+'.svg' in pages[name].resources,('Missing platform logo',name,icon)
        form=pages[name].forms
        assert len(form)==1 and form[0]['method']=='POST'
        assert form[0]['action']=='https://formsubmit.co/'+links['email']
        fields=pages[name].inputs
        for field in ['name','email','message']:
            assert 'required' in fields[field],('Missing required contact field',name,field)
        assert fields['email']['type']=='email' and fields['phone']['type']=='tel'
        assert 'required' not in fields['phone'],'Phone must remain optional'
        assert fields['_next']['value']==base+'thanks.html'
        assert fields['_captcha']['value']=='false' and '_honey' in fields
        assert 'מוזמנים גם לפנות אליי ישירות במייל' in pages[name].visible
    assert 'noindex' in pages['thanks.html'].metas['robots']
    for name in ['index.html','about.html','intimacy.html']:
        assert pages[name].graphs,('Missing structured data',name)
    assert not (output/'articles.html').exists()
    assert not (output/'articles').exists()
    assert not (output/'docs/קורות חיים אורי גביש (9).pdf').exists()
    assert not (output/'docs/1) פרטים ביוגרפיים ומקצועיים.pdf').exists()
    for name in ['linkedin samples.pdf','writing sample.pdf']:
        assert (output/'docs'/name).read_bytes()==(ROOT/'docs'/name).read_bytes()
    assert (output/'assets/documents/cv-public.pdf').is_file()
    assert 'articles/' not in (output/'sitemap.xml').read_text(encoding='utf-8')
    assert '404.html' not in (output/'sitemap.xml').read_text(encoding='utf-8')
    assert 'thanks.html' not in (output/'sitemap.xml').read_text(encoding='utf-8')
    assert base in (output/'robots.txt').read_text(encoding='utf-8')
    print(f'PASS: {len(pages)} pages; approved text, links, metadata, JSON-LD, originals and privacy checks.')

if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--output',type=Path,default=ROOT/'_site')
    validate(parser.parse_args().output.resolve())
