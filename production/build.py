import re,json,subprocess,shutil
from pathlib import Path
from html import escape as esc
from html.parser import HTMLParser
from datetime import date,timedelta

root=Path(__file__).resolve().parent
out=root/'dist'; src=root/'templates'
keys=sorted((p.stem for p in root.glob('????-??-??.json')),reverse=True)
d={k:json.loads((root/f'{k}.json').read_text()) for k in keys}
show='Previously in Data Platforms'
description='Short, independent briefings on Databricks, Microsoft Fabric, Snowflake, and what to check before you roll out a change.'
qa='https://learn.microsoft.com/en-us/power-bi/visuals/power-bi-visualization-q-and-a'
oldtg=['#a5b9ff','#0d1522','#1b283b','#3b4b64','#b9c8dc','#f3f7ff','#1a2a41']
newtg=['#f5a8db','#181322','#2a2037','#584463','#d2c3dc','#fff5fc','#352243']
def label(k): return date.fromisoformat(k).strftime('%b %-d, %Y')
def ep(k): return f'episodes/{k}/'
def audio(k): return f'previously-in-data-platforms-{k}.mp3'
def time(s): return f'{int(s)//60}:{int(s)%60:02d}'
def sub(pattern, repl, s):
    ret,n=re.subn(pattern,lambda m:repl(m) if callable(repl) else repl,s,flags=re.S)
    assert n==1, (pattern,n)
    return ret
def shared(s):
    s=re.sub(r'<link rel="canonical" href="[^"]+">','',s)
    s=s.replace('Previously in <span>IaC</span>','Previously in <span>Data Platforms</span>').replace('Previously in IaC',show)
    s=s.replace('Terraform, OpenTofu, Bicep and provider changes. What changed and what to check next.',description).replace('Terraform, OpenTofu, Bicep and provider changes',description)
    for a,b in zip(oldtg,newtg):s=s.replace(a,b)
    card='<li><a class="series-card" style="--series-card-accent:#a5b9ff" href="https://cterpening.github.io/previously-in-iac/"><strong>Previously in IaC</strong><small>Infrastructure as code, CI/CD, and GitOps</small></a></li>'
    return s.replace('</a></li></ul></section><section id="about"','</a></li>'+card+'</ul></section><section id="about"').replace('</a></li></ul></section></main>','</a></li>'+card+'</ul></section></main>')
def audio_source(k):
    fresh=root/f'{k}.mp3'
    return fresh if fresh.is_file() else out/audio(k)
def check_audio(k):
    path=audio_source(k); assert path.is_file() and path.stat().st_size<5_000_000
    subprocess.run(['ffmpeg','-nostdin','-v','error','-i',str(path),'-f','null','-'],check=True)
    j=json.loads(subprocess.check_output(['ffprobe','-v','error','-show_chapters','-show_format','-of','json',str(path)]))
    dur=float(j['format']['duration'])
    assert 70<=dur<=320 and j['format']['tags']['title']==d[k]['title']
    assert [c['tags']['title'] for c in j['chapters']]==[s[0] for s in d[k]['chapters']]
    return dur,[float(c['start_time']) for c in j['chapters']]
dur={k:check_audio(k) for k in keys}
k=keys[0]
oldtitle='Field note: Make a Bicep snapshot fail on purpose'
homepage=shared((src/'index.html').read_text())
head,rest=homepage.split('<section id="highlights"',1)
head=head.replace('Latest episode · Dec 8, 2026','Latest episode · '+label(k)).replace('episodes/2026-12-08/',ep(k)).replace(oldtitle,esc(d[k]['title'])).replace('previously-in-iac-2026-12-08.mp3',audio(k)).replace('1:44 · AI-generated narration',time(dur[k][0])+' · AI-generated narration')
homepage=head+'<section id="highlights"'+rest
homepage=sub(r'(<ul class="series-highlights">).*?(</ul>)',lambda m:m[1]+''.join(f'<li><a href="{ep(k)}#transcript">{esc(x)}</a></li>' for x in d[k]['highlights'])+m[2],homepage)
watch=f'<p><strong>February 2027:</strong> Legacy Power BI Q&amp;A goes away. Check reports for Q&amp;A visuals or buttons. <a href="{qa}">Microsoft’s current Power BI guidance</a>.</p>'
homepage=homepage.replace('<p class="series-watch-empty">No retirement items currently featured.</p>',watch)
homepage=homepage.replace('A short briefing for the start of the day. The narration is AI-generated. Episode pages link directly to the original sources.','A short briefing for the start of the day. Each episode explains a change in data engineering, governance, or reporting and gives you something practical to check. The narration is AI-generated. Coverage dates can precede publication dates.')
archive=shared((src/'archive.html').read_text())
def listing(keys):
    return '\n'+''.join(f'<li><time datetime="{k}">{label(k)}</time><a href="{ep(k)}">{esc(d[k]["title"])}</a></li>\n' for k in keys)
for name,page,keep in [('index.html',homepage,[j for j in keys if date.fromisoformat(k)-date.fromisoformat(j)<=timedelta(days=6)]),('archive.html',archive,keys)]:
    page=sub(r'(<ol class="series-episodes">).*?(</ol>)',lambda m:m[1]+listing(keep)+m[2],page)
    (out/name).write_text(page)
for k in keys:
    item=d[k]; body=shared((src/'episodes_2026-12-08_index.html').read_text())
    body=body.replace(oldtitle,esc(item['title'])).replace('A practical offline regression check for Bicep refactors, and what to leave to Azure what-if.',esc(item['summary'],quote=True))
    body=body.replace('Dec 8, 2026 · 1:44',f'Coverage: {label(k)} · {time(dur[k][0])}').replace('previously-in-iac-2026-12-08.mp3',audio(k)).replace('../../#archive','../../archive.html')
    body=body.replace(' · '+time(dur[k][0])+'</p><h1>',' · '+time(dur[k][0])+'</p><p class="series-muted">Published '+esc(item.get('published','Dec. 9, 2026'))+'</p><h1>',1)
    tr='<h2>Transcript</h2>'
    for i,((h,spoken),t) in enumerate(zip(item['chapters'],dur[k][1])):
        tr+=f'<h3>{time(t)} · {esc(h)}</h3>'
        tr+=''.join(f'<p>{esc(p)}</p>' for p in spoken.split('\n\n'))
        if i==0:tr+='<p><em>[Short original 8-bit cue]</em></p>'
    refs='<h2>Sources</h2><ul>'+''.join(f'<li><a href="{esc(url,quote=True)}">{esc(name)}</a></li>' for name,url in item['sources'])+'</ul>'
    body=sub(r'(<section class="show-text" id="transcript">).*?(</section><section class="show-text" id="sources">).*?(</section></article>)',lambda m:m[1]+tr+m[2]+refs+m[3],body)
    # Use explicit index.html paths for compatibility with both hosts.
    path=out/ep(k); path.mkdir(parents=True,exist_ok=True)
    (path/'index.html').write_text(body)
    if audio_source(k) != out/audio(k): shutil.copyfile(audio_source(k),out/audio(k))
    assert re.findall(r'<section class="show-text" id="transcript">(.+?)</section>',body,re.S)==[tr]
    assert body.count(audio(k))==2
    assert len({tuple(x) for x in item['sources']})==len(item['sources'])
for p in out.rglob('*.html'):
    html=p.read_text()
    assert 'Bicep snapshot fail' not in html and 'AI-generated narration' in html
    for href in re.findall(r'(?:href|src)="([^"]+)"',html):
        if href.startswith(('https://','#')):continue
        local=p.parent/href.split('#')[0]
        assert local.exists(),(p,href,local)
    assert re.findall(r'<html lang="en">',html)
print(json.dumps({k:{'duration':round(dur[k][0],2),'audio_bytes':(out/audio(k)).stat().st_size,'sources':len(d[k]['sources'])} for k in keys},indent=2))
