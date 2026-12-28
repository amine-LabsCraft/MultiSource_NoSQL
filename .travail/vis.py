import json
from pathlib import Path
rep=Path('reporting/PowerBI/MultiMarket.Report')
page=rep/'definition/pages/6af10075392843c4b86b'
def read(f):
    return json.loads(f.read_text(encoding="utf-8-sig"))
def write(f,d):
    f.parent.mkdir(exist_ok=True,parents=True)
    f.write_text(json.dumps(d,ensure_ascii=False,indent=2),encoding="utf-8")
def expr(v):
    if isinstance(v,str) and v.startswith("#"):return {"solid":{"color":expr(v[1:].join(["hex",""]))}}
    if type(v) is bool:s=str(v).lower()
    elif type(v) is int:s=str(v)+"D"
    elif v.startswith("hex"):s="'#"+v[3:]+"'"
    else:s="'"+v.replace("'","''")+"'"
    return {"expr":{"Literal":{"Value":s}}}
def props(**kw):return [{"properties":{k:expr(v) for k,v in kw.items()}}]
teal,navy,blue,orange,grey,ice="#007F79","#102F41","#3658B3","#C26021","#526C78","#EFF4F6"
d=read(page/"page.json");d.update(width=1440,height=890,objects={"background":props(color=ice,transparency=0)})
write(page/"page.json",d)
def fld(n):
    t,c=n.split('.') if "." in n else ("Activite",n)
    return {"Column" if "." in n else "Measure":{"Expression":{"SourceRef":{"Entity":t}},"Property":c}}
def projection(n):
    n,_,alias=n.partition("|")
    field=fld(n)
    r={"field":field,"queryRef":n if "." in n else "Activite."+n,"nativeQueryRef":alias or n.split(".")[-1]}
    if alias:r["displayName"]=alias
    r["active"]=True
    return r
def add(i,t,pos,title="",roles=None,sort=None,desc=False,objects=None,bg="#FFFFFF",hide=False):
    name=f"0fc0eed27a3991f034{i:02d}"
    x,y,w,h=pos
    v={"$schema":"https://developer.microsoft.com/json-schemas/fabric/item/report/definition/visualContainer/2.5.0/schema.json","name":name,
       "position":{"x":x,"y":y,"z":1000*i,"height":h,"width":w,"tabOrder":i},
       "visual":{"visualType":t,"drillFilterOtherVisuals":True}}
    vis=v["visual"]
    if roles:
        vis["query"]={"queryState":{r:{"projections":[projection(k) for k in (ns if type(ns)==list else [ns])]} for r,ns in roles.items()}}
        if sort:vis["query"]["sortDefinition"]={"sort":[{"field":fld(sort),"direction":"Descending" if desc else "Ascending"}]}
    vis["visualContainerObjects"]={
        "title":props(show=bool(title),text=title,fontSize=14,fontColor=navy,fontFamily="Segoe UI Semibold",alignment="left"),
        "subTitle":props(show=False),"background":props(show=not hide,color=bg,transparency=0),
        "border":props(show=False),"dropShadow":props(show=False),
        "padding":props(left=14,right=14,top=10,bottom=10)}
    if objects:vis["objects"]=objects
    write(page/"visuals"/name/"visual.json",v)
def run(s,size,col,bold=False):return {"value":s,"textStyle":{"fontFamily":"Segoe UI Semibold" if bold else "Segoe UI","fontSize":f"{size}pt","color":col}}
navy,grey,teal,orange,blue="#102B47","#4B637C","#008977","#DF6824","#385FD0"
# L'arrière-plan est embarqué dans le PBIP et le PBIX, sans appel réseau.
resource="MultiMarket_2025.png"
report=read(rep/"definition/report.json")
report["resourcePackages"]=[r for r in report["resourcePackages"] if r["name"]!="RegisteredResources"]+[{"name":"RegisteredResources","type":"RegisteredResources","items":[{"name":resource,"path":resource,"type":"Image"}]}]
write(rep/"definition/report.json", report)
d=read(page/"page.json")
d.update(width=1440,height=900,objects={"background":props(color="#EDF2F7",transparency=0)})
d["objects"]["background"][0]["properties"]["image"]={"image":{"name":expr(resource),"url":{"expr":{"ResourcePackageItem":{"PackageName":"RegisteredResources","PackageType":1,"ItemName":resource}}},"scaling":expr("Fit")}}
write(page/"page.json",d)
def obj(i):
    return page/"visuals"/f"0fc0eed27a3991f034{i:02d}"/"visual.json"
def edit(i,callback):
    f=obj(i);v=read(f);callback(v["visual"]);write(f,v)
def txt(i,rect,runs):
    add(i,"textbox",rect,objects={"general":[{"properties":{"paragraphs":[{"textRuns":runs}]}}]},hide=True)
    edit(i,lambda v:v["visualContainerObjects"].update(padding=props(left=0,right=0,top=0,bottom=0)))
txt(1,(103,31,250,65),[run("MultiMarket",27,"#FFFFFF",True)])
txt(12,(376,37,500,61),[run("Ventes multicanales",21,"#C6E7F0",True)])
for i,col,left in [(2,"Canaux.Canal",950),(3,"Periodes.Mois",1192)]:
    add(i,"slicer",(left,21,208,78),roles={"Values":col},objects={"data":props(mode="Dropdown"),"header":props(show=True,fontColor=navy,textSize=12),"items":props(fontColor=navy,textSize=12)},hide=True)
    edit(i,lambda v:v["visualContainerObjects"].update(padding=props(left=9,right=9,top=5,bottom=4)))
for i,(m,lab,x,w) in enumerate([("CA en MAD","Chiffre d’affaires (MAD)",126,295),("Commandes payées","Commandes payées",531,214),("Unités vendues","Unités vendues",847,213),("Taux d'annulation","Taux d’annulation",1164,224)],4):
    add(i,"card",(x,131,w,98),roles={"Values":m+"|"+lab},objects={"labels":props(labelDisplayUnits=1,fontSize=26,color=navy,fontFamily="Segoe UI Semibold"),"categoryLabels":props(show=True,fontSize=13,color=grey)},hide=True)
    edit(i,lambda v:v["visualContainerObjects"].update(padding=props(left=0,right=0,top=0,bottom=0)))
def couleur(chan,color):
    return {"properties":{"fill":expr(color)},"selector":{"data":[{"scopeId":{"Comparison":{"ComparisonKind":0,"Left":fld("Canaux.Canal"),"Right":{"Literal":{"Value":"'"+chan+"'"}}}}}]}}
canaux=[couleur(chan,color) for chan,color in [("boutique",teal),("mobile",orange),("web",blue)]]
add(8,"lineChart",(40,272,842,322),"Chiffre d’affaires mensuel  ·  MAD",{"Category":"Periodes.Mois","Series":"Canaux.Canal","Y":"CA en MAD"},"Periodes.Mois",objects={
    "lineStyles":props(lineChartType="linear",showMarker=True,markerSize=7,strokeWidth=3),
    "legend":props(show=True,position="Top",showTitle=False,fontSize=12,labelColor=grey),
    "categoryAxis":props(fontSize=11,showAxisTitle=False,labelColor=grey),
    "valueAxis":props(showAxisTitle=False,start=0,fontSize=11,labelColor=grey,gridlineColor="#DFE7EE",gridlineStyle="dashed"),
    "dataPoint":canaux},hide=True)
def bars(color):return {"labels":props(show=True,labelDisplayUnits=1,labelPosition="OutsideEnd",fontSize=12,color=navy,fontFamily="Segoe UI Semibold"),"dataPoint":props(defaultColor=color),"categoryAxis":props(showAxisTitle=False,fontSize=12,innerPadding=48,labelColor=navy),"valueAxis":props(show=False,showAxisTitle=False)}
add(9,"clusteredBarChart",(918,272,482,590),"Top 10 des produits  ·  unités vendues",{"Category":"Produits.Nom","Y":"Top 10 en unités"},"Top 10 en unités",True,bars(teal),hide=True)
cols=bars(orange);cols["dataPoint"]=canaux
cols["categoryAxis"]=props(showAxisTitle=False,fontSize=12,innerPadding=32,labelColor=navy)
cols["labels"]=props(show=True,labelDisplayUnits=1,labelPrecision=1,labelPosition="OutsideEnd",fontSize=12,color=navy,fontFamily="Segoe UI Semibold")
add(10,"clusteredColumnChart",(40,630,308,232),"Taux d’annulation",{"Category":"Canaux.Canal","Y":"Taux d'annulation","Tooltips":["Annulations","Commandes"]},"Taux d'annulation",True,cols,hide=True)
widths=[{"properties":{"value":expr(w)},"selector":{"metadata":ref}} for ref,w in [("Canaux.Canal",99),("Activite.Commandes payées",76),("Activite.CA en MAD",133),("Activite.Panier moyen en MAD",137)]]
add(11,"tableEx",(384,630,498,232),"Panier moyen par canal  ·  MAD",{"Values":["Canaux.Canal","Commandes payées|Payées","CA en MAD|CA (MAD)","Panier moyen en MAD|Panier (MAD)"]},"Panier moyen en MAD",True,{"columnWidth":widths,"grid":props(rowPadding=5,gridHorizontal=True,gridHorizontalColor="#E5EDF4"),"columnHeaders":props(fontSize=12,fontColor=grey),"values":props(fontSize=12,fontColorPrimary=navy,fontColorSecondary=navy,backColorSecondary="#F5F8FC"),"total":props(totals=True,fontSize=12,fontColor=navy)},hide=True)
for i in [8,9,10,11]:
    edit(i,lambda v:v["visualContainerObjects"].update(padding=props(top=12,left=14,right=14,bottom=8)))
edit(11,lambda v:v["objects"].update(grid=props(rowPadding=3,gridHorizontal=True,gridHorizontalColor="#E5EDF4")))
edit(10,lambda v:v["visualContainerObjects"].update(padding=props(top=12,left=12,right=8,bottom=12)))

