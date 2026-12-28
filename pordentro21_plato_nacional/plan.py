# tramos (mundo, cuadro inicial, cuadro final) con 3 cuadros extra por lado para fundir
SEG=[('terraza',0,347),('mapa',348,407),('puchero',408,457),('mapa',458,498),('habana',499,657),('campo',658,702),('mapa',703,797),('campo',798,990),('cocina',991,1300),('terraza',1301,1475)]
PAD=3
def ext(i): w,a,b=SEG[i]; return w,max(0,a-PAD),min(1475,b+PAD)
if __name__=='__main__':
    for i in range(len(SEG)): print(i,*ext(i))
