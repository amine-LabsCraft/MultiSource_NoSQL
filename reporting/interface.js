"use strict";
const el = id => document.getElementById(id);
const node = (tag, texte, classe) => {
  const n = document.createElement(tag);
  n.textContent = texte;
  if (classe) n.className = classe;
  return n;
};
const canaux = {web:"Web", mobile:"Mobile", boutique:"Boutique"};
const sources = {web:"site_web.py", mobile:"application_mobile.py", boutique:"boutique_physique.py"};
const montant = x => x.toLocaleString("fr-FR", {minimumFractionDigits:2,maximumFractionDigits:2});
const entier = x => x.toLocaleString("fr-FR");
const json = x => JSON.stringify(x, null, 2);
function message(id, valeur="") {
  el(id).textContent = valeur;
  el(id).hidden = !valeur;
}
async function api(action, corps={}) {
  const rep = await fetch("/api/"+action, {
    method:"POST", headers:{"Content-Type":"application/json","X-MultiMarket":"1"},
    body:JSON.stringify(corps), signal:AbortSignal.timeout(9000)
  });
  const donnee = await rep.json();
  if (!rep.ok) throw new Error(donnee.erreur || "Requête refusée.");
  return donnee;
}
let page = 0, ordre = 0, minuterie, occupation = false;
function afficherDoc(doc) {
  const {montant_panier,...original} = doc;
  el("nomDoc").textContent = doc.order_id;
  el("brut").textContent = json(original);
  el("fiche").showModal();
}
el("fermer").onclick = () => el("fiche").close();
function dessiner({canaux:groupes,lignes}) {
  const somme = champ => groupes.reduce((s,g)=>s+g[champ],0);
  const total = somme("total"), annulees = somme("annulees"), ca = somme("ca");
  el("total").textContent = entier(total);
  el("payees").textContent = entier(total-annulees);
  el("ca").textContent = montant(ca);
  el("taux").textContent = total ? montant(annulees*100/total)+" %" : "—";
  el("chart").replaceChildren();
  for (const [cle, nom] of Object.entries(canaux)) {
    const g = groupes.find(x=>x._id===cle) || {ca:0,total:0};
    const btn = node("button","",cle);
    btn.title = "Filtrer sur "+nom;
    const titre = node("div","","row");
    titre.append(node("b",nom,"channel"),node("span",montant(g.ca)+" MAD"));
    const axe = node("i",""), barre = node("span","");
    const part = ca ? g.ca*100/ca : 0;
    barre.style.width = part+"%";
    axe.append(barre);
    btn.append(titre,axe,node("small",entier(g.total)+" commande"+(g.total===1?"":"s")+" · "+montant(part)+" % du CA"));
    btn.onclick = () => { el("canal").value = el("canal").value===cle ? "" : cle; filtrer(); };
    el("chart").append(btn);
  }
  const body = el("documents").tBodies[0];
  body.replaceChildren();
  for (const doc of lignes) {
    const tr = body.insertRow();
    const cle = doc.order_id;
    const btn = node("button",cle.length>26 ? cle.slice(0,18)+"…"+cle.slice(-5) : cle,"id");
    btn.title = cle;
    tr.insertCell().append(btn);
    tr.onclick = () => afficherDoc(doc);
    const date = doc.date_commande;
    tr.insertCell().textContent = date.slice(0,10).split("-").reverse().join("/")+"  "+date.slice(11,19);
    tr.insertCell().append(node("span",canaux[doc.canal],"channel "+doc.canal));
    tr.insertCell().textContent = doc.client_id;
    tr.insertCell().textContent = doc.produits.reduce((s,p)=>s+p.quantite,0);
    const payee = doc.statut_commande==="payée";
    tr.insertCell().append(node("span",payee?"Payée":"Annulée",payee?"badge":"badge annulee"));
    tr.insertCell().textContent = montant(doc.montant_panier);
  }
  if (!lignes.length) {
    const cell = body.insertRow().insertCell();
    cell.colSpan=7;
    cell.textContent="Aucune commande pour ces filtres.";
  }
  el("pagination").textContent = total ? (page*10+1)+" – "+(page*10+lignes.length)+" sur "+entier(total) : "0 document";
  el("prec").disabled = page===0;
  el("suiv").disabled = (page+1)*10>=total;
  el("maj").textContent = "Mis à jour à "+new Date().toLocaleTimeString("fr-FR");
}
let dernierRendu = "";
async function lire(forcer=false) {
  const id = ++ordre;
  try {
    const rep = await api("explorer",{page,canal:el("canal").value,statut_commande:el("statut").value,recherche:el("recherche").value});
    if (ordre!==id) return;
    const nouvelle = JSON.stringify(rep);
    if (forcer || dernierRendu!==nouvelle) dessiner(rep);
    dernierRendu=nouvelle;
    el("connexion").textContent = "MongoDB connecté";
    el("connexion").dataset.ok = "oui";
    message("erreur");
  } catch(e) {
    if (ordre!==id) return;
    el("connexion").textContent = "Connexion indisponible";
    el("connexion").dataset.ok = "non";
    message("erreur",e.message+" Les données affichées peuvent être anciennes.");
  }
}
function filtrer() { page=0; lire(true); }
el("refresh").onclick = ()=>lire(true);
el("prec").onclick = ()=>{page--;lire(true)};
el("suiv").onclick = ()=>{page++;lire(true)};
el("canal").onchange = el("statut").onchange = filtrer;
el("recherche").oninput = ()=>{clearTimeout(minuterie);minuterie=setTimeout(filtrer,250)};
el("reset").onclick = ()=>{
  for (const cle of ["recherche","statut","canal"]) el(cle).value="";
  filtrer();
};

for (const [cle,nom] of Object.entries(canaux)) {
  const bloc=node("article","","panel "+cle), titre=node("div","","row");
  const badge=node("span","À l’arrêt","badge off"), btn=node("button","Démarrer");
  badge.id="badge-"+cle; btn.id="btn-"+cle; btn.disabled=true;
  titre.append(node("h3",nom),badge);
  btn.onclick=()=>commander(cle,btn.dataset.action);
  bloc.append(titre,node("p",sources[cle]),btn);
  el("sources").append(bloc);
}
function etatSources({actifs,collecte,erreurs}) {
  el("actifs").textContent = actifs.length ? " ("+actifs.length+")" : "";
  el("collecte").textContent = collecte?"Collecteur actif":"Collecteur en veille";
  el("collecte").className = collecte?"badge":"badge off";
  for (const cle in canaux) {
    const actif = actifs.includes(cle), btn=el("btn-"+cle), badge=el("badge-"+cle);
    badge.textContent=actif?"En cours":"À l’arrêt";
    badge.className=actif?"badge":"badge off";
    btn.textContent=actif?"Arrêter":"Démarrer";
    btn.className=actif?"stop":"";
    btn.disabled=false;
    btn.dataset.action=actif?"arreter":"demarrer";
  }
  el("lancer").disabled = actifs.length===3;
  el("stopper").disabled = !actifs.length;
  if (Object.keys(erreurs).length) message("erreurGen",Object.values(erreurs).join(" "));
}
let revision=0;
async function verifierSources() {
  if(occupation)return;
  const version=revision;
  try {
    const etat=await api("etat");
    if(version===revision)etatSources(etat);
  } catch(e) { message("erreurGen","Interface indisponible. Vérifiez le serveur Python."); }
}
async function commander(canal,action) {
  if(occupation)return;
  const nombre=action==="arreter" || el("continu").checked ? null : el("nombre").valueAsNumber;
  if(nombre!==null && (!Number.isInteger(nombre)||nombre<1||nombre>500)){
    message("erreurGen","Choisissez de 1 à 500 fichiers par canal.");return;
  }
  occupation=true;revision++;message("erreurGen");
  try {
    etatSources(await api("generateurs",{canal,action,nombre}));
  }catch(e){message("erreurGen",e.message)}
  finally {occupation=false}
}
el("continu").onchange=()=>el("nombre").disabled=el("continu").checked;
el("lancer").onclick=()=>commander("tous","demarrer");
el("stopper").onclick=()=>commander("tous","arreter");
el("flux").onload=()=>{
  const d=el("flux").contentDocument;
  if(!d?.querySelector("#circuit"))return;
  d.head.append(node("style","header,h1,#intro,#aide{display:none}body{background:transparent}main{width:100%;max-width:none;padding:0}.bar{margin:12px 0;justify-content:flex-end}.grid{margin-bottom:0}"));
  new ResizeObserver(()=>el("flux").style.height=Math.ceil(d.body.getBoundingClientRect().bottom+22)+"px").observe(d.body);
};

const exemples = {
  "Paniers web payés": el("editeur").value,
  "Une commande par identifiant": 'db.commandes.findOne({"order_id": "MM-2025-WEB-00001"})',
  "Compter les annulations": 'db.commandes.countDocuments({"statut_commande": "annulée"})',
  "Commandes par canal": 'db.commandes.aggregate([\n  {"$group": {"_id": "$canal", "commandes": {"$sum": 1}}},\n  {"$sort": {"commandes": -1}}\n])',
  "Dix dernières commandes": 'db.commandes.aggregate([\n  {"$sort": {"date_commande": -1}},\n  {"$limit": 10},\n  {"$project": {"_id": 0, "order_id": 1, "canal": 1, "date_commande": 1}}\n])',
  "Ventes mensuelles": "db.v_ca_mensuel.find({})",
  "Produits les plus vendus": "db.v_top_produits.find({})",
  "Taux d’annulation": "db.v_annulations.find({})",
  "Panier moyen": "db.v_panier_moyen.find({})"
};
let retour;
function vider() {
  retour=null;el("export").disabled=true;el("duree").textContent="";
  el("sortie").replaceChildren();message("erreurReq");
}
for(const [titre,code] of Object.entries(exemples)) {
  const btn=node("button",titre);
  btn.onclick=()=>{el("editeur").value=code;vider();el("editeur").focus()};
  el("exemples").append(btn);
}
function resultats(){
  if(!retour)return;
  const zone=el("sortie"), lignes=retour.lignes;
  zone.replaceChildren();
  if(el("modeVue").value==="JSON"){zone.append(node("pre",json(lignes)));return}
  if(!lignes.length){zone.append(node("p","Aucun document renvoyé.","empty"));return}
  const table=document.createElement("table"), colonnes=[...new Set(lignes.flatMap(Object.keys))];
  const h=table.createTHead().insertRow();
  for(const c of colonnes)h.append(node("th",c));
  const b=table.createTBody();
  for(const doc of lignes){
    const tr=b.insertRow();
    for(const c of colonnes){
      const cell=tr.insertCell(), v=Object.hasOwn(doc,c)?doc[c]:null;
      if(v && typeof v==="object"){
        if(v.$numberDecimal || v.$oid || v.$date)cell.textContent=v.$numberDecimal || v.$oid || v.$date;
        else cell.append(node("code",json(v)));
      }else cell.textContent=v??"—";
    }
  }
  zone.append(table);
}
el("modeVue").onchange=resultats;
el("editeur").oninput=vider;
async function executer(){
  if(el("executer").disabled)return;
  vider();el("executer").disabled=true;
  const texte=el("editeur").value;
  try{
    const rep=await api("requete",{texte});
    if(el("editeur").value!==texte)return;
    retour=rep;
    el("duree").textContent=retour.lignes.length+" résultat"+(retour.lignes.length>1?"s":"")+" · "+retour.duree+" ms"+(retour.tronque?" · Extrait limité":"");
    el("export").disabled=false;
    resultats();
  }catch(e){message("erreurReq",e.message)}
  finally{el("executer").disabled=false}
}
el("executer").onclick=executer;
el("editeur").onkeydown=e=>{if((e.ctrlKey||e.metaKey)&&e.key==="Enter"){e.preventDefault();executer()}};
el("export").onclick=()=>{
  const a=document.createElement("a");
  a.href=URL.createObjectURL(new Blob([json(retour.lignes)],{type:"application/json"}));
  a.download="MultiMarket-resultats.json";a.click();setTimeout(()=>URL.revokeObjectURL(a.href),1000);
};
function naviguer(){
  const vue=["#generateurs","#requetes"].includes(location.hash)?location.hash.slice(1):"donnees";
  for(const lien of document.querySelectorAll("nav a")){
    const id=lien.hash.slice(1);
    el(id).hidden=id!==vue;
    if(id===vue)lien.setAttribute("aria-current","page");else lien.removeAttribute("aria-current");
  }
  if(vue==="generateurs"&&!el("flux").hasAttribute("src"))el("flux").src="/flux";
  if(vue==="donnees")lire();
  verifierSources();
  window.scrollTo(0,0);
}
window.onhashchange=naviguer;
naviguer();
if(el("donnees").hidden)lire();
const suiviSources=setInterval(()=>{if(!document.hidden)verifierSources()},1500);
const suiviDonnees=setInterval(()=>{if(!document.hidden)lire()},5000);
el("quitter").onclick=async()=>{
  if(!confirm("Arrêter les générateurs et fermer le serveur MultiMarket pour tous les onglets ? MongoDB restera en marche."))return;
  try{
    await api("quitter");
    clearInterval(suiviSources);clearInterval(suiviDonnees);
    window.onhashchange=null;
    document.body.replaceChildren(node("p","Interface arrêtée. Pour la relancer, exécutez python projet.py interface.","empty"));
  }catch(e){message("erreur",e.message)}
};
