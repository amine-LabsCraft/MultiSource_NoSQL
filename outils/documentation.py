"""Reconstruire le guide HTML avec ses images SVG et PNG (pip install markdown-it-py)."""
import base64
import json
import re
from pathlib import Path
from html.parser import HTMLParser
from xml.etree import ElementTree as ET

from markdown_it import MarkdownIt

RACINE = Path(__file__).resolve().parents[1]
ENTETE = """<!doctype html>
<html lang="fr"><head>
<meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>MultiMarket · Guide de l’entrepôt MongoDB</title>
<style>
:root{--ink:#102b47;--sub:#425c75;--line:#dae4ee;--green:#006c5b;--blue:#234fac}
*{box-sizing:border-box}
body{margin:0;background:white;font:17px/1.6 "Segoe UI",Arial,sans-serif;color:var(--ink)}
a{color:var(--blue);text-decoration-thickness:1px;text-underline-offset:.17em}
a:hover{color:var(--green)}
:focus-visible{outline:3px solid #db741a;outline-offset:4px}
.wrap{max-width:1360px;display:grid;grid-template-columns:235px minmax(0,1fr);gap:clamp(22px,4vw,62px);margin:auto;padding:0 3%}
aside{height:100vh;overflow:auto;position:sticky;top:0;padding:38px 18px 25px 0;border-right:1px solid var(--line)}
.brand{display:flex;align-items:center;gap:10px;font-size:23px;font-weight:750;letter-spacing:-.8px;color:var(--ink);text-decoration:none}
.brand svg{width:38px;flex:none}
aside p{font-size:14px;color:var(--sub);margin:15px 0 29px}
nav a{display:block;color:#38516b;padding:8px 10px;font-size:16px;text-decoration:none;border-left:3px solid transparent}
nav a[aria-current]{color:var(--green);font-weight:650;border-color:#008773;background:#e7f7f3}
aside footer{margin-top:32px;padding-top:14px;font-size:14px;line-height:1.9;border-top:1px solid var(--line);color:var(--sub)}
main{min-width:0;padding:35px 0 66px}
main p{margin:14px 0}
h1,h2,h3{line-height:1.25;letter-spacing:-.02em;margin-bottom:.55em}
h1{font-size:clamp(28px,3vw,41px);margin:0}
h1+p{font-size:18px;max-width:88ch;color:var(--sub)}
h2{font-size:29px;margin-top:30px}
h3{font-size:22px;margin-top:29px}
a[id]{display:block;padding-top:15px}
a[id]+h2{border-top:1px solid var(--line);padding-top:32px;margin-top:12px}
blockquote,details{background:#f0f6fa;border-left:4px solid #95b4cb;padding:12px 18px;margin:20px 0}
blockquote p{margin:0}details{border-color:#178774;background:#eff9f6}summary{cursor:pointer;color:var(--green)}
img{display:block;width:100%;height:auto}a img{cursor:zoom-in}img[height]{max-width:98%;display:inline-block;width:auto;cursor:pointer;margin:3px}
ul,ol{padding-left:24px}li{margin:.5em 0}
code{font: .92em Consolas,monospace;color:#144e62;background:#edf4f8;border-radius:4px;padding:.13em .28em;overflow-wrap:anywhere}
pre{padding:18px 22px;background:#0e253d;border-radius:9px;overflow:auto}
pre code{background:none;color:#b3f6e8;padding:0;line-height:1.55}
.scroll{overflow-x:auto;margin:22px 0}
table{width:100%;border-collapse:collapse;font-size:16px;font-variant-numeric:tabular-nums}
th,td{text-align:left;vertical-align:top;padding:11px 14px;border-bottom:1px solid var(--line)}
th{background:#122f49;color:white;font-weight:600}tr:nth-child(2n){background:#f5f8fb}
td[style]{white-space:nowrap}
dialog{border:none;background:transparent;padding:0;max-width:98vw;max-height:98vh;overflow:auto}
dialog::backdrop{background:#081e33ed}dialog img{width:min(96vw,136vh);min-width:780px;cursor:zoom-out}
button{position:sticky;left:0;top:0;background:white;color:var(--ink);font:inherit;font-weight:650;border:none;border-radius:7px;margin-bottom:9px;padding:7px 17px;cursor:pointer}
@media(min-width:961px){.menu{display:none}}
@media(max-width:960px){aside{display:none}.wrap{display:block;padding:0 4%}main{padding-top:25px}.menu{padding:12px 0;line-height:2;font-size:16px}}
@media(max-width:660px){body,h1+p{font-size:16px}h2{font-size:24px}table{min-width:570px}th,td{padding:9px}main{overflow-wrap:anywhere}}
@media print{aside,.menu{display:none}.wrap{display:block}main{padding-top:0}img,tr,pre,table{break-inside:avoid}h1,h2,h3{break-after:avoid}body,table{font-size:12px}*{print-color-adjust:exact}}
</style></head>
<body id="debut"><div class="wrap">
<aside><a class="brand" href="#debut"><svg viewBox="0 0 44 44" aria-hidden="true"><rect width="44" height="44" rx="12" fill="#81edce"/><path d="M10 15h24v20H10z M16 18v-4a6 6 0 0 1 12 0v4M17 29v-3m5 3v-6m5 6v-9" stroke="#102B47" fill="none" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round"/></svg>MultiMarket</a>
<p>Guide du projet MongoDB<br>ENSA Khouribga</p>
<nav aria-label="Sommaire"><a href="#debut">Vue d’ensemble</a>__LIENS__</nav>
<footer>Amine Ait Ali<br>Jeu de référence de 2025</footer></aside><main>"""
FIN = """</main></div>
<dialog aria-label="Schéma agrandi"><button type="button">Fermer</button><img alt=""></dialog>
<script>
const zoom=document.querySelector('dialog'),large=zoom.querySelector('img');
for(const pic of document.querySelectorAll('main a[href^="docs/architecture/"] img, main a[href^="docs/interface/"] img')){
 pic.parentElement.addEventListener('click',e=>{
  if(e.ctrlKey||e.metaKey||e.shiftKey)return;
  e.preventDefault();large.src=pic.src;large.alt=pic.alt;zoom.showModal();zoom.scrollTo(0,0);
 });
}
zoom.onclick=()=>zoom.close();
const anchors=[...document.querySelectorAll('nav a')];
function section(){
 const current=anchors.filter(a=>document.querySelector(a.hash).getBoundingClientRect().top<110).pop()||anchors[0];
 anchors.forEach(a=>a===current?a.setAttribute('aria-current','location'):a.removeAttribute('aria-current'));
}
addEventListener('scroll',section,{passive:true});section();
</script></body></html>"""


class References(HTMLParser):
    def __init__(self):
        super().__init__()
        self.images = set()
        self.liens = set()
        self.ancres = set()

    def handle_starttag(self, tag, attrs):
        d = dict(attrs)
        if 'id' in d:
            self.ancres.add(d['id'])
        if tag == 'img':
            if not d.get('alt'):
                raise ValueError("Image sans alternative textuelle")
            self.images.add(d['src'])
        if tag == 'a' and 'href' in d:
            self.liens.add(d['href'])


def generer_flux():
    exemples = []
    for dossier in ("site_web", "application_mobile", "boutique_physique"):
        archives = RACINE / "data" / "archive" / dossier
        lot = sorted(archives.glob("MM-2025-*-?????.json"))[:8]
        if len(lot) != 8:
            raise ValueError(f"Archives incomplètes pour {dossier}")
        exemples.append([json.loads(p.read_text(encoding="utf-8")) for p in lot])
    commandes = [doc for trio in zip(*exemples) for doc in trio]
    donnees = json.dumps(commandes, ensure_ascii=False).replace("<", r"\u003c")
    schema = (RACINE / "docs/architecture/streaming.svg").read_text(encoding="utf-8")
    page = (RACINE / "reporting/flux.html").read_text(encoding="utf-8")
    page = page.replace("__SCHEMA__", schema).replace("__EXEMPLES__", donnees)
    (RACINE / "Flux.html").write_text(page, encoding="utf-8")


def generer():
    generer_flux()
    md = (RACINE / "README.md").read_text(encoding="utf-8")
    corps = MarkdownIt("commonmark", {"html": True}).enable("table").render(md)
    refs = References()
    refs.feed(corps)
    for lien in sorted(refs.liens):
        if lien.startswith('#'):
            if lien[1:] not in refs.ancres:
                raise ValueError(f"Ancre absente {lien}")
        elif not lien.startswith('https://') and not (RACINE / lien).exists():
            raise FileNotFoundError(lien)

    for fichier in sorted(refs.images):
        image = (RACINE / fichier).read_bytes()
        if fichier.endswith('.svg'):
            mime = 'image/svg+xml'
            arbre = ET.fromstring(image)
            for element in ('title', 'desc'):
                if arbre.find('{http://www.w3.org/2000/svg}' + element) is None:
                    raise ValueError(f"{fichier} sans {element}")
        elif fichier.endswith('.png') and image.startswith(b'\x89PNG\r\n\x1a\n'):
            mime = 'image/png'
        else:
            raise ValueError(f"Format d’image invalide ou non pris en charge : {fichier}")
        code = base64.b64encode(image).decode('ascii')
        corps = corps.replace(f'src="{fichier}"', f'src="data:{mime};base64,{code}"')
    menu = next(p for p in corps.splitlines() if p.startswith('<p><a href="#resultats"'))
    liens = ''.join(re.findall(r'<a href="#[^"]+">[^<]+</a>', menu))
    corps = corps.replace(menu, menu.replace('<p>', '<p class="menu">'))
    corps = corps.replace('<table>', '<div class="scroll"><table>').replace('</table>', '</table></div>')
    (RACINE / "README.html").write_text(ENTETE.replace('__LIENS__', liens) + corps + FIN, encoding='utf-8')
    print(f"README.html généré avec {len(refs.images)} images et {len(refs.liens)} liens distincts.")


if __name__ == "__main__":
    generer()
