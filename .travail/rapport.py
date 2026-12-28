from reportlab.pdfgen import canvas
from reportlab.lib.colors import HexColor
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from pathlib import Path
from reportlab.lib.utils import simpleSplit
import json
out=Path("output/pdf")
out.mkdir(parents=True,exist_ok=True)
for fname,font in [('segoeui','ui'),('seguisb','sem'),('segoeuib','bold'),('consola','code')]:
 pdfmetrics.registerFont(TTFont(font,'C:/Windows/Fonts/'+fname+'.ttf'))
W,H=980,660
c=canvas.Canvas(str(out/"MultiMarket.pdf"),pagesize=(W,H))
c.setTitle("MultiMarket | Simulation de commandes multicanales")
c.setAuthor("MultiMarket")
navy,teal,blue,orange,grey,light,white='#0E253D','#007965','#385FD0','#BB4C14','#49647D','#EDF3F8','#FFFFFF'
def box(x,y,w,h,col,r=0):
 c.setFillColor(HexColor(col));c.roundRect(x,H-y-h,w,h,r,fill=1,stroke=0)
def txt(x,y,s,size=15,font='ui',col=navy,align='left'):
 s=str(s)
 c.setFont(font,size);c.setFillColor(HexColor(col))
 (c.drawRightString if align=='right' else c.drawString)(x,H-y,s)
def para(x,y,s,w,size=15,col=grey,step=22):
 for a in simpleSplit(s,'ui',size,w):
  txt(x,y,a,size,'ui',col);y+=step
 return y
def page(i,title,sub):
 box(0,0,W,51,navy);box(35,16,18,18,'#6FE2CC',4)
 txt(65,32,'MultiMarket',17,'bold',white)
 txt(945,32,'Data Warehouse et Big Data Warehouse    /    ENSA Khouribga',13,'sem','#C9E4EE','right')
 txt(35,100,title,31,'bold');txt(36,128,sub,15,'ui',grey)
 box(35,615,910,1,'#DAE3EC')
 txt(35,640,'MongoDB    /    Commandes simulées de janvier à décembre 2025',12,'ui',grey)
 txt(945,640,f'Partie {i}   /   4',13,'sem',teal,'right')
def table(x,y,cols,rows,width,step=30,sz=13):
 box(x,y,width,step,navy,4)
 for j,row in enumerate(rows):
  if j>0 and j%2==1:box(x,y+j*step,width,step,light)
  for i,v in enumerate(row):
   txt(x+cols[i],y+j*step+step*.67,str(v),sz,'sem' if i==0 or j==0 else 'ui',white if j==0 else navy,'left' if i==0 else 'right')
def section(x,y,s):txt(x,y,s,18,'sem')
page(1,'Simuler les commandes de trois canaux','Chaque canal dépose un fichier JSON par achat. Le lot initial couvre douze mois pour permettre la comparaison.')
for x,name,script,info,col in [(35,'Site web','site_web.py','Adresse de livraison',blue),(345,'Application mobile','application_mobile.py','Adresse de livraison',orange),(655,'Boutique physique','boutique_physique.py','Achat sur place',teal)]:
 box(x,158,290,132,light,9);box(x,158,6,132,col,3)
 txt(x+22,187,name,18,'sem');txt(x+22,215,'500 commandes',17,'bold',col);txt(x+22,240,script,14,'code');txt(x+22,268,info,14,'ui',grey)
section(35,335,'Deux modes de génération')
para(35,369,'Le lot historique utilise un identifiant stable comme graine aléatoire. Relancer l’initialisation conserve les mêmes commandes.',402)
para(35,454,'En direct, chaque simulateur attend entre 2 et 5 secondes avant la commande suivante. Les trois flux fonctionnent en parallèle.',402)
box(35,548,409,42,navy,6);txt(51,575,'python projet.py direct',15,'code',white)
section(480,335,'Extrait d’une commande web')
box(480,353,465,236,navy,9)
code=['{','  "order_id": "MM-2025-WEB-00001",','  "client_id": "C0304",','  "canal": "web",','  "date_commande": "2025-02-20T09:00:31+01:00",','  "statut_commande": "payée",','  "produits": [ … ],','  "livraison": { "ville": "Fès", … }','}']
for i,s in enumerate(code):txt(498,381+i*23,s,14,'code','#B8F1E9')
c.showPage()
page(2,'Intégrer les fichiers dans MongoDB','Le collecteur parcourt les trois répertoires toutes les 2 secondes. Il peut aussi effectuer un seul passage.')
for i,(a,b) in enumerate([('Dépôt','data/sources/'),('Validation','JSON et règles métier'),('Insertion','multi_market.commandes'),('Archivage','data/archive/')]):
 x=35+i*231
 box(x,161,216,78,navy if i==2 else light,8);txt(x+15,192,a,18,'sem',white if i==2 else navy);txt(x+15,218,b,13,'code','#9CF4DF' if i==2 else grey)
 if i<3:box(x+216,198,15,3,teal)
section(35,285,'Comment le collecteur traite les incidents')
for i,(a,b) in enumerate([('Fichier en cours','Le simulateur écrit un fichier .part, puis le renomme en .json une fois fermé.'),('JSON invalide','Le fichier et la raison du rejet sont conservés sous data/rejets/.'),('Commande rejouée','L’index unique sur order_id empêche une deuxième insertion. Un contenu divergent est isolé.'),('MongoDB indisponible','Le fichier reste dans la source et le collecteur réessaie lors du prochain passage.')]):
 y=307+i*45
 if not i%2:box(35,y,910,45,light)
 txt(48,y+28,a,14,'sem');txt(241,y+28,b,13.5,'ui',grey)
box(35,510,910,81,'#E4F6F1',9);txt(51,540,'1 500 fichiers archivés     /     1 500 commandes distinctes     /     0 rejet dans le lot initial',17,'sem',teal)
txt(51,570,'Les cinq tests ont réussi, dont un test en direct avec neuf commandes dans une base temporaire.',14,'ui',navy)
c.showPage()
page(3,'Comparer les ventes et les annulations','Les quatre agrégations MongoDB sont contrôlées à partir des fichiers JSON archivés. Tous les montants sont en MAD.')
def get(k):return json.loads(Path('reporting/Charts/'+k+'.json').read_text(encoding='utf-8'))
fmt=lambda v:f"{v:,.2f}".replace(',',' ').replace('.',',')
mois=['Janv.','Févr.','Mars','Avr.','Mai','Juin','Juil.','Août','Sept.','Oct.','Nov.','Déc.']
data=get('ca_mensuel')
r=[['Mois','Web','Mobile','Boutique','Total']]
for m,nom in enumerate(mois,1):
 d={a['canal']:a['ca_mad'] for a in data if a['mois']==f'2025-{m:02}'}
 r.append([nom,*[fmt(d[k]) for k in ['web','mobile','boutique']],fmt(sum(d.values()))])
section(35,167,'Chiffre d’affaires mensuel')
table(35,182,[10,149,247,350,464],r,476,22.5,12.3)
section(537,167,'Top 10 en unités vendues')
for i,a in enumerate(get('top_produits')):
 y=204+27*i
 txt(537,y,a['nom'],13,'sem');box(689,y-11,200*a['quantite']/484,12,teal,2);txt(942,y,a['quantite'],13,'sem',navy,'right')
box(35,491,910,1,'#DAE3EC')
txt(35,517,'Canal',13,'sem',grey);txt(151,517,'Payées',13,'sem',grey);txt(260,517,'Annulées',13,'sem',grey);txt(397,517,'Taux',13,'sem',grey);txt(538,517,'CA encaissé',13,'sem',grey);txt(739,517,'Panier moyen',13,'sem',grey)
for i,(a,b) in enumerate(zip(get('panier_moyen'),get('annulations'))):
 y=542+i*24
 for x,s in zip([35,151,260,397,538,739],[a['canal'].capitalize(),a['payees'],b['annulees'],fmt(b['taux_pct'])+' %',fmt(a['ca_mad']),fmt(a['panier_mad'])]):txt(x,y,s,14,'sem' if x==35 else 'ui')
c.showPage()
page(4,'Explorer le rapport Power BI','Les deux filtres permettent de vérifier un canal ou un mois. Le classement est recalculé pour la sélection.')
# Présenter uniquement la zone du rapport dans la mise en page.
x,y,w=35,158,652
scale=w/2250
c.saveState();p=c.beginPath();p.rect(x,H-y-1406*scale,w,1406*scale);c.clipPath(p,stroke=0)
c.drawImage("tmp/pbi.png",x,H-y-(1617-105)*scale,width=2752*scale,height=1617*scale);c.restoreState()
for y,a,b in [(176,'1 655 505,60 MAD','Les 1 364 commandes payées représentent 4 129 unités.'),(284,'Novembre en tête','Les trois canaux cumulent 170 969,90 MAD en novembre. Le web contribue à hauteur de 60 784,60 MAD.'),(434,'10 points d’écart','Le mobile compte 65 annulations sur 500 commandes, contre 15 en boutique. Les taux sont de 13 % et 3 %.')]:
 txt(711,y,a,18,'sem',teal);para(711,y+27,b,233,14,grey,20)
txt(35,594,'Pour Atlas Charts, le modèle et les quatre exports sont préparés. L’import dans Atlas reste à valider.',14,'ui',grey)
c.showPage();c.save()
