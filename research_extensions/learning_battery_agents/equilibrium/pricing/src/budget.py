from screen import *
os.environ['ENGINE']='cache/split'
modes=[(0,0,9),(1,1.10,9),(1,1.18,9),(1,1.18,8)]
write('split',[(y,z,*opt) for z in seeds[32:] for y in (11,12) for opt in modes])
