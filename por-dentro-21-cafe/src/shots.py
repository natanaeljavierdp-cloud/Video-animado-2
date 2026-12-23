"""Guion: (nombre, inicio, fin) en segundos de voz + transición de entrada"""
FPS=24;DUR=58.64;N=round(DUR*FPS)
def make():
    import scenes as A,scenes2 as B,scenes3 as D
    S_CO=(-.42,.88,.27);S_HN=(.46,.84,.42)
    return dict(
    s01=(lambda:A.Branch(),0,6.45),s02=(lambda:A.ThreeFlags('rise'),6.45,8.95),s03=(lambda:A.Inside('open'),8.95,17.0),
    s05=(lambda:A.FlagLand('co',2,S_CO,A.SKY_CO,'co',A.FOG_CO),17.0,18.95),s06=(lambda:B.Depulper(),18.95,20.25),s07=(lambda:B.Tank(),20.25,21.6),s08=(lambda:B.Channel('co'),21.6,24.85),
    s09=(lambda:D.Patio('fly'),24.85,27.0),s10=(lambda:D.Patio('low'),27.0,30.35),s11=(lambda:D.Patio('wide'),30.35,33.4),
    s12=(lambda:A.FlagLand('hn',13,S_HN,A.SKY_HN,'hn',A.FOG_HN),33.4,35.65),s13=(lambda:B.Channel('hn'),35.65,36.5),s14=(lambda:D.Beds(),36.5,37.45),s15=(lambda:A.FlagLand('hn',13,S_HN,A.SKY_HN,'hero',A.FOG_HN),37.45,39.75),
    s16=(lambda:D.Roaster('in'),39.75,42.95),s17=(lambda:D.Roaster('mix'),42.95,44.95),s18=(lambda:D.Crack(),44.95,46.25),s19=(lambda:D.Sacks(),46.25,49.35),s20=(lambda:A.ThreeFlags('vote'),49.35,55.95),s21=(lambda:A.Inside('close'),55.95,DUR))
HAND=.21  # segundos de solape a cada lado
