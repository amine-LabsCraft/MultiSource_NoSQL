from reportlab.pdfgen import canvas
from reportlab.lib.colors import HexColor as color
c=canvas.Canvas("tmp/pdfs/mm.pdf",pagesize=(1440,900),bottomup=0)
c.setLineCap(1);c.setLineJoin(1)
def fill(box,r,col):
 c.setFillColor(color(col));c.roundRect(*box,r,stroke=0,fill=1)
def circ(x,y,r,col):
 c.setFillColor(color(col));c.circle(x,y,r,stroke=0,fill=1)
def stroke(col,w):
 c.setLineWidth(w);c.setStrokeColor(color(col))
def path(pts):
 p=c.beginPath();p.moveTo(*pts[0])
 for pos in pts[1:]:p.lineTo(*pos)
 c.drawPath(p)
def line(*pt):c.line(*pt)
fill((0,0,1440,900),0,"#EDF2F7")
fill((0,0,1440,186),0,"#0E253D")
for i in range(28):
 stroke("#1C425D",1.15);c.bezier(573+i*5,-22,791+i*4,36,694+i*3,135,1090+i*6,179)
# Marque inspirée d'un sac à trois bandes
fill((34,32,54,54),15,"#6FE2CC")
stroke("#0E253D",3.4)
c.roundRect(47,51,28,23,4,stroke=1,fill=0)
c.bezier(54,54,54,38,68,38,68,54)
for i in range(3):line(55+i*6,67,55+i*6,65-i*3)
stroke("#48627A",1.2);line(352,35,352,82)
for x in (944,1186):fill((x,22,220,74),10,"#FFFFFF")
for x,y,w,h in [(32,118,1376,126),(32,264,858,338),(910,264,498,606),(32,622,324,248),(376,622,514,248)]:
 fill((x,y+3,w,h),17,"#DFE7F0");fill((x,y,w,h),17,"#FFFFFF")
for x in (438,756,1072):
 stroke("#DCE5EB",1.4);line(x,148,x,214)
for x,bg,ink,i in [(93,"#D8F7EF","#007C69",0),(497,"#E6EFFF","#375ECC",1),(816,"#F0EAFE","#7646BA",2),(1130,"#FFEBE2","#C24B21",3)]:
 y=181;circ(x,y,30,bg);stroke(ink,2.6)
 c.saveState();c.translate(x,y)
 if i==0:
  c.roundRect(-15,-10,30,20,3);c.circle(0,0,5);line(-10,0,-10,0);line(10,0,10,0)
 if i==1:
  c.roundRect(-12,-11,24,25,3);fill((-7,-15,14,8),3,bg);c.roundRect(-7,-15,14,8,3);path([(-6,3),(-1,8),(7,-1)])
 if i==2:
  path([(0,-16),(14,-8),(14,8),(0,16),(-14,8),(-14,-8),(0,-16)]);path([(-14,-8),(0,0),(14,-8)]);line(0,0,0,16);line(-7,-12,7,-4)
 if i==3:
  c.circle(0,0,14);line(-5,-5,5,5);line(-5,5,5,-5)
 c.restoreState()
for x,y,col in [(32,291,"#365CCA"),(910,291,"#0D8A78"),(32,649,"#DF6928"),(376,649,"#7651BB")]:
 fill((x,y-5,5,24),2,col)
c.showPage();c.save()
