"Plan de tomas: (nombre, inicio, fin, transicion de entrada, medio solape en cuadros)"
FPS=24
SH=[('s1a',0,2.35,None,0),('s1b',2.35,4.35,'polvo',5),('s1c',4.35,6.2,'polvo',4),('s1d',6.2,9.2,'humo',5),
('s2a',9.2,12.1,'arena',7),('s2b',12.1,15.0,'tela',6),('s2c',15.0,17.1,'humo',4),('s2d',17.1,19.3,'humo',5),
('s3p',19.3,20.55,'pagina',7),('s3a',20.55,21.75,'oro',5),('s3b',21.75,22.95,'tela',4),('s3c',22.95,24.6,'tela',4),('s3d',24.6,26.2,'polvo',4),
('s4',26.2,30.1,'polvo',5),('s5a',30.1,32.95,'iris',6),('s5b',32.95,34.65,'humo',5),('s5c',34.65,36.9,'pagina',7),
('s6a',36.9,38.6,'humo',5),('s6b',38.6,40.95,'humo',5),('s7a',40.95,43.1,'arena',7),('s7b',43.1,45.05,'polvo',5),('s7c',45.05,46.75,'arena',6),
('s8a',46.75,48.65,'oro',6),('s8b',48.65,51.3,'pagina',7),('s9a',51.3,55.25,'llama',6),('s9b',55.25,57.4,'llama',6),('s9c',57.4,59.5,'humo',5),
('s10',59.5,63.6,'pagina',7),('s11',63.6,70.5,'oro',9)]
END=70.5
def rng(i):
    n,a,b,tr,h=SH[i]; h2=SH[i+1][4] if i+1<len(SH) else 0; return max(0,round(a*FPS)-h),round(b*FPS)+h2-1
if __name__=='__main__':
    import sys; T=0
    for i,s in enumerate(SH): a,b=rng(i); T+=b-a+1; print(s[0],f'{a}-{b}')
    print('#',T,file=sys.stderr)
