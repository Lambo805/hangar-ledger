"""Livery, avionics, mining and weapon tabs, at the sizes people play at. Four at a time."""
import sys,os,pathlib,tempfile
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0,'src');import scanner
from PIL import Image
f=pathlib.Path(os.environ['LOCALAPPDATA'])/'HangarLedger/scans'
t=pathlib.Path(tempfile.mkdtemp(prefix='hltabs-'))
S=lambda n,x:[x]*n
WANT={'164516':('F7',None,['Flight Blade','Ecouter']),'164750':('Idris','Idris Sharktooth',[]),'164843':('F8C','F8C Lightning Shock Wave',[]),
 '165042':('MOLE','MOLE Dolivine',[]),'165118':('MOLE',None,['Flight Blade','Surveyor']),
 '165103':('MOLE',None,['Helix II Mining Laser']+S(2,'Rieger-C3 Module')+['Focus III Module','Klein-S2 Mining Laser','Focus III Module','Arbor MH2 Mining Laser','Focus III Module']),
 '164413':('F7',None,(['MSD-442 Missile Rack']+S(4,'Ignite Missile'))*2),
 '164924':('F8C',None,['VariPuck S2 Gimbal Mount','Tarantula GT-870 Mark 2 Cannon']*2+['VariPuck S3 Gimbal Mount','NDB-30 Repeater','Anvil Lightning F8C Turret']+S(2,'CF-227 Badger Repeater')+['VariPuck S3 Gimbal Mount'])}
SIZES={'5120':(None,None),'2560':((1320,0,3880,1440),None),'1080':((1320,0,3880,1440),(1920,1080)),'2160':((1320,0,3880,1440),(3840,2160))}
def one(a):
    s,z=a;box,size=SIZES[z];i=Image.open(f/f'20261224-{s}-loadout.png').convert('RGB')
    if box:i=i.crop(box)
    if size:i=i.resize(size,Image.LANCZOS)
    d=t/(s+z);d.mkdir();i.save(d/'src.png');r=scanner.scan('loadout',d,s,d/'src.png')['result']
    ship,liv,items=WANT[s];got=[c['item'] for c in r['comps']]
    ok=ship in (r['ship'] or '') and r['livery']==liv and got==items
    return f"{'OK ' if ok else 'BAD'} {s} {z}"+('' if ok else f" | {r['ship']} | {r['livery']} | {got}")
with ThreadPoolExecutor(4) as p:
    for x in p.map(one,[(s,z) for s in WANT for z in SIZES]):print(x)
