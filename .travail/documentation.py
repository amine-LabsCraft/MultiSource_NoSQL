from pathlib import Path
from markdown_it import MarkdownIt
import base64,re,zipfile,xml.etree.ElementTree as ET
from html.parser import HTMLParser
from urllib.parse import unquote
from collections import Counter
root=Path.cwd()
md=Path('README.md').read_text(encoding='utf8')
html=MarkdownIt('commonmark',{'html':True}).enable('table').render(md)
images=[]
class Links(HTMLParser):
 def handle_starttag(self,tag,attrs):
  q=dict(attrs)
  if tag=='img':
   images.append(q['src'])
   assert len(q['alt'])>20
  if tag=='a' and 'href' in q:
   link=q['href']
   if link.startswith('#'):
    assert ('id="'+link[1:]+'"') in html,link
   elif not link.startswith('https://'): links.add(unquote(link))
links=set()
Links().feed(html)
assert len(images)==len(set(images))==9
for p in images:
 data=Path(p).read_bytes()
 tree=ET.fromstring(data)
 assert tree.find('{http://www.w3.org/2000/svg}title') is not None
 assert tree.find('{http://www.w3.org/2000/svg}desc') is not None
 assert not re.search(rb'<script|href=|<foreignObject',data)
 html=html.replace('src="'+p+'"','src="data:image/svg+xml;base64,'+base64.b64encode(data).decode()+'"')
print(len(links),'liens et',len(images),'SVG')
assert all(Path(p).exists() for p in links)
head="""<!doctype html>
<html lang="fr"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>MultiMarket | Architecture des ventes multicanales</title>
<style>
*{box-sizing:border-box}body{margin:0;color:#1b374e;font:17px/1.62 "Segoe UI",Arial,sans-serif;border-top:7px solid #007663}
main{max-width:1060px;margin:auto;padding:2.6rem 4% 5rem}
h1,h2,h3{line-height:1.25;color:#0e253d;letter-spacing:-.025em}h1{font-size:clamp(29px,4.5vw,41px);margin:0}
h2{font-size:27px;margin:38px 0 18px}h3{margin-top:28px}a{color:#1657ac;text-decoration-thickness:1px;text-underline-offset:3px}
a:hover{color:#007663}a[id]{scroll-margin-top:1rem}
img{width:100%;height:auto;display:block}a[href^="docs/architecture"] img{cursor:zoom-in}img[height]{width:auto;display:inline-block;margin:4px}summary{cursor:pointer;color:#007663}
em{color:#455f77;font-size:15px}li{padding:3px 0}
code{font: .91em Consolas,monospace;color:#16566c;background:#edf5f7;padding:.1em .28em;border-radius:4px;overflow-wrap:anywhere}
pre{background:#0e253d;padding:18px 24px;border-radius:10px;overflow:auto}pre code{color:#aff6de;background:none;padding:0;line-height:1.6}
table{border-spacing:0;width:100%;font-variant-numeric:tabular-nums;font-size:16px}
th,td{padding:10px 14px;text-align:left;border-bottom:1px solid #dce7ec;vertical-align:top}tr:nth-child(2n){background:#f3f7fb}
th{background:#0e253d;color:white;font-weight:600}th:first-child{border-radius:8px 0 0 0}th:last-child{border-radius:0 8px 0 0}
.scroll{overflow-x:auto;margin:20px 0}td[style]{white-space:nowrap}
dialog{background:transparent;max-width:97vw;padding:0;border:0;overflow:auto}dialog::backdrop{background:#051525e6}dialog img{width:min(96vw,150vh);min-width:730px;cursor:zoom-out}
button{display:block;font:inherit;font-weight:600;border:0;padding:6px 16px;background:#fff;color:#0e253d;border-radius:5px;cursor:pointer;margin:0 0 10px}
@media(max-width:680px){main{padding-top:1.75rem}body{font-size:16px}table{min-width:610px}h2{font-size:23px}}
@media print{img,table,pre,tr{break-inside:avoid}h2,h3{break-after:avoid}main{padding:0}body{font-size:12px}table{font-size:12px}body{print-color-adjust:exact}}
</style></head><body><main>"""
tail="""</main>
<dialog aria-label="Schéma agrandi"><button type="button">Fermer</button><img alt=""></dialog>
<script>
const zoom=document.querySelector('dialog'),large=zoom.querySelector('img');
for(const pic of document.querySelectorAll('main a[href^="docs/architecture"] img')){
 pic.parentElement.addEventListener('click',e=>{
 if(e.ctrlKey||e.metaKey||e.shiftKey)return;
 e.preventDefault();large.src=pic.src;large.alt=pic.alt;zoom.showModal();zoom.scrollLeft=0;
 });
}
zoom.onclick=()=>zoom.close();
</script></body></html>"""
Path('README.html').write_text(head+html.replace('<table>','<div class="scroll"><table>').replace('</table>','</table></div>')+tail,encoding='utf8')
z=Path('MultiMarket.zip')
replacement=Path('.travail/doc-multimarket.zip')
updates={'MultiMarket/'+n:Path(n).read_bytes() for n in ['README.md','README.html','LICENSE']+images}
with zipfile.ZipFile(z) as original,zipfile.ZipFile(replacement,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=7) as out:
 assert original.testzip() is None
 original_crc={a.filename:a.CRC for a in original.infolist() if a.filename not in updates}
 for info in original.infolist():
  if info.filename not in updates:out.writestr(info,original.read(info))
 for n,v in updates.items():out.writestr(n,v)
with zipfile.ZipFile(replacement) as a:
 assert a.testzip() is None
 names=set(a.namelist())
 assert len(names)==len(a.namelist()) and len(names)==len(original_crc)+len(updates)
 assert all(a.getinfo(n).CRC==crc for n,crc in original_crc.items())
 for link in links:
  p='MultiMarket/'+link
  assert p in names or any(n.startswith(p.rstrip('/')+'/') for n in names),p
 for n,v in updates.items():assert a.read(n)==v
 print('ZIP vérifié',len(names),'éléments, dont',len(original_crc),'inchangés')
replacement.replace(z)

