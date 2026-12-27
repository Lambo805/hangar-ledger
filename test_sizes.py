import sys,os,pathlib,json,copy,tempfile
sys.path.insert(0,'src');import scanner
from PIL import Image
f=pathlib.Path(os.environ['LOCALAPPDATA'])/'HangarLedger/scans'
t=pathlib.Path(tempfile.mkdtemp(prefix='hlscan-'))
WANT=[('Cooler','Glacier'),('Cooler','Glacier'),('Power plant','JS-400'),('Quantum drive','VK-00'),('Shield','FR-66'),('Shield','FR-66'),('Shield','AllStop')]
def show(n,r,want):
    got=[(c['slot'],c['item']) for c in r['comps']]
    print('OK ' if got==want and 'F7 Hornet' in (r['ship'] or '') else 'BAD',n,'|',r['ship'],'|',''.join(c['grade'] or '-' for c in r['comps']),[c['label'] for c in r['comps']],'' if got==want else got)
for s,want in(('20261224-154804',[('Module','Anvil F7C-M Mk II Ball Turret')]),('20261224-154820',WANT)):
    im=Image.open(f/f'{s}-loadout.png').convert('RGB')
    for name,box,size in(('5120x1440',None,None),('3440x1440',(840,0,4280,1440),None),('2560x1440',(1320,0,3880,1440),None),('1920x1080',(1320,0,3880,1440),(1920,1080)),('3840x2160',(1320,0,3880,1440),(3840,2160))):
        i=im.crop(box) if box else im
        if size:i=i.resize(size,Image.LANCZOS)
        src=t/f'{s}-{name}.png';i.save(src)
        (t/name).mkdir(exist_ok=True)
        show(s[-6:]+' '+name,scanner.scan('loadout',t/name,s,src)['result'],want)
# game text without the class/size/grade prefix, and a ship without a Module tab
import re
d=json.loads((f/'20261224-154820-loadout.json').read_text(encoding='utf-8'))
def strip(d,drop=()):
    d=copy.deepcopy(d)
    for v in d.values():
        for l in v:
            m=re.match(r'^\S*/\S*(?: IVA| \S/A)? (.+)$',l['t']) or re.match(r'^M[iI]\S+ (?:IVA )?(.+)$',l['t'])
            if m and l['x']<1900 and l['y']>300:l['t']=m[1]
        v[:]=[l for l in v if l['t'] not in drop]
    return d
show('no prefixes',scanner.parse_loadout(strip(d)),WANT);show('no Module tab',scanner.parse_loadout(strip(d,('Module',))),WANT)
print('not the loadout screen:',scanner.parse_loadout({'raw':[{'t':'MISC Prospector','x':10,'y':10,'w':100,'h':20}]}))
