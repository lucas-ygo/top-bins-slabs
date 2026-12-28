"""Save a small front photo for each football cert. Usage: python3 get_thumbs.py export.csv thumbs (needs Pillow)"""
import csv,os,io,sys,time,urllib.error,urllib.request,concurrent.futures as F
from PIL import Image
out=sys.argv[2];os.makedirs(out,exist_ok=True)
rows=list(csv.DictReader(open(sys.argv[1])))
cs=[r['cert'] for r in rows if r['sport_guess']=='soccer' or r['cert'] in('1510719','1436846')]
cs.sort(key=lambda c:-int(c))
def one(c):
    p=f'{out}/{c}.webp'
    if os.path.exists(p):return 'have'
    err=''
    for k in range(3):
        try:
            b=urllib.request.urlopen(f'https://collectible-images.ams3.cdn.digitaloceanspaces.com/public/collectible/{c}/{c}_front.webp',timeout=40).read()
            i=Image.open(io.BytesIO(b)).convert('RGBA');i=i.resize((400,round(400*i.height/i.width)),Image.LANCZOS)
            i.save(p+'.tmp','WEBP',quality=60,method=3);os.replace(p+'.tmp',p);return 'ok'
        except urllib.error.HTTPError as e:
            err=str(e.code)
            if e.code in(403,404):break
        except Exception as e:err=type(e).__name__
        time.sleep(1+k*3)
    return f'FAIL {c} {err}'
n=0;t=time.time();bad=[]
with F.ThreadPoolExecutor(8) as ex:
    for r in ex.map(one,cs):
        n+=1
        if r[0]=='F':bad.append(r)
        if n%200==0:print(n,len(cs),len(bad),round(time.time()-t),flush=True)
open('no_photo.txt','w').write('\n'.join(bad));print('DONE',n,len(bad),flush=True)
