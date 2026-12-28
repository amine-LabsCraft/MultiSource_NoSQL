import zipfile, tempfile,subprocess,sys,os
from pathlib import Path
from uuid import uuid4
from pymongo import MongoClient
z=Path('MultiMarket.zip')
with zipfile.ZipFile(z,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=7) as a:
 for f in sorted(Path('.').rglob('*')):
  if not f.is_file() or f.parts[0] in {'tmp','__pycache__','.git'} or '.pbi' in f.parts:continue
  if f.parts[0]=='data':
   if f.parts[1]!='archive' or f.suffix!='.json':continue
   target=Path('data/sources')/f.relative_to('data/archive')
  elif f.parts[0] in {'resultats','pipelines','reporting','output'} or f.suffix in {'.py','.md','.html','.txt'}:target=f
  else:continue
  a.write(f,Path('MultiMarket')/target)
with zipfile.ZipFile(z) as a:
 assert a.testzip() is None
 assert sum('/data/sources/' in p for p in a.namelist())==1500
 print(len(a.namelist()),'fichiers ZIP vérifiés',z.stat().st_size,flush=True)
 with tempfile.TemporaryDirectory() as d:
  a.extractall(d)
  root=Path(d)/'MultiMarket'
  db='mm_zip_'+uuid4().hex
  with MongoClient('mongodb://127.0.0.1:27017/') as client:
   client[db].create_collection('commandes')
   try:
    code='from projet import historique_initial;from verifier import controle;from commun import connexion;db=connexion()["'+db+'"];historique_initial(db);controle(db);historique_initial(db);controle(db)'
    subprocess.run([sys.executable,'-c',code],cwd=root,check=True)
    assert len(list((root/'data/archive').rglob('*.json')))==1500
    assert (root/'Tableau_de_bord.html').stat().st_size>60000
   finally:
    client.drop_database(db)
