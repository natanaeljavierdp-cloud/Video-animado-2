import cProfile,pstats,sys; from escena import *
setup('5',(540,960)); LU.mats2(); p=cProfile.Profile(); p.enable(); L=getattr(LU,sys.argv[1])(); p.disable(); pstats.Stats(p).sort_stats('tottime').print_stats(14)
