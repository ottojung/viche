import tempfile,subprocess,os,time,pathlib
from loose_pack import batch
with tempfile.TemporaryDirectory() as d:
 r=pathlib.Path(d)/'repo.git';subprocess.run(['git','init','--bare',str(r)],check=True,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
 g=['git','--git-dir='+str(r)];ids=[]
 for i in range(40):
  a=('common shared text\n'*30000+str(i)).encode()
  oid=subprocess.check_output(g+['hash-object','-w','--stdin'],input=a).decode().strip();ids.append(oid)
  p=r/'objects'/oid[:2]/oid[2:];os.utime(p,(time.time()-1200,)*2)
 x=batch(r,False,True);assert x['count']==40 and x['status']=='dry-run'
 z=batch(r,True,True);print(z)
 assert z['status']=='packed'
 for oid in ids:
  assert subprocess.check_output(g+['cat-file','-t',oid],text=True).strip()=='blob'
  assert not (r/'objects'/oid[:2]/oid[2:]).exists()
 print('40 unreachable objects independently readable after packing; dry run and exact membership passed')
