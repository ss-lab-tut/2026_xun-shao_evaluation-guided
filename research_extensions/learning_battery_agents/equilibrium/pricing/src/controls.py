from screen import *
def worker(job):
    y,seed,mode,price,rank,prep=job
    return invoke(y,seed,mode,price,rank,prep=prep)[0]+','+str(prep)
if __name__=='__main__':
    fields.append('gate')
    modes=[(1,1.10,8,2300),(1,1.18,9,2400),(0,0.,9,2400),(1,1.10,9,2400),(1,1.02,9,2300)]
    write('controls',[(y,z,*opt) for z in seeds for y in (11,12) for opt in modes],worker)
