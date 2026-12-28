import sys,base64,os
p,i=sys.argv[1],int(sys.argv[2]);C=836000;n=os.path.getsize(p);N=-(-n//C);f=open(p,'rb')
for o,k in((sys.stdout,2*i),(sys.stderr,2*i+1)):
    if k<N: f.seek(k*C); o.write('@@%s@%d@%d@%s@@'%(os.path.basename(p),k,N,base64.b85encode(f.read(C)).decode().replace('@','"')))

sys.stdout.write('.'*200000 if N-2*i<=1 else '')
