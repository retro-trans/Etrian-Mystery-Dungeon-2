"""tour.py [NAME ...]: open the town menus one by one on the current build; goes back to the town map before each one"""
import subprocess,sys
D='work/emulator/runs/'
dn=lambda n:['down 0.12','wait 0.6']*n
START=['wait 12','a*5 1.8','wait 10','b*14 1.6','wait 5']
def go(town,visit=True):
    """from Hot Spring to a building, and get its first-visit talk out of the way"""
    return START+dn(town)+(['a','wait 6','b*22 1.4','wait 4'] if visit else [])
def leaf(path,acts,key='a'):
    s=['b*7 0.9','wait 3',key,'wait 4']
    for i in path: s+=dn(i)+['a','wait 2.2']
    return s+acts
look=['down 0.12','wait 1.2','down 0.12','wait 1.2']
pick=look+['a','wait 2.2','down 0.12','wait 1','a','wait 2.2']
yes=['a','wait 2.2','left 0.12','wait 0.8','a','wait 3','a','wait 3']
T={}
T['inn']=go(0)+leaf([0,1],yes)+leaf([1,4],yes)+leaf([1,3],pick)+leaf([2],yes+['wait 4'])+leaf([3],['a*8 2'])+leaf([4],look+['a','wait 2','a','wait 2'])
T['studio']=go(1)+sum([leaf([0,i],pick+yes) for i in range(4)],[])+sum([leaf([1,i],pick) for i in range(2)],[])+leaf([4],look+['a','wait 2','a','wait 2'])
T['forge']=go(1)+leaf([2,0],pick+yes)+leaf([2,1],pick)+leaf([3,0],pick+yes)+leaf([3,1],pick)
T['ale']=go(2)+leaf([0],(['down 0.12','wait 1.4']*9)+['a','wait 2.5','left 0.12','wait 1','a','wait 3','a','wait 3'])+leaf([1],pick+yes)+leaf([2],look+['a','wait 2','a','wait 2'])
T['guild']=go(3)+sum([leaf([0,0,0,i],['wait 1']+look+['a','wait 2.5']) for i in (0,1,4,5)],[])+leaf([0,1],look+['a','wait 3'])+leaf([0,2],look+['a','wait 3'])+leaf([1,1],yes)+leaf([1,2],yes)
T['guild2']=go(3)+leaf([2],(['right 0.12','wait 1.6']*2+['down 0.12','wait 1.6'])*5+['a','wait 3'])+leaf([3],pick+yes)+leaf([5],look+['a','wait 2','a','wait 2'])
T['advice']=go(3)+leaf([4],(['down 0.12','wait 1.4']*12)+['a','wait 3','a*8 2'])+leaf([4],look+['a','wait 3','a*8 2'])
T['party']=START+sum([leaf([i],['wait 1']+look+['a','wait 2.5','r','wait 2','r','wait 2'],'x') for i in (0,1)],[])+sum([leaf([2,i],['wait 1']+look+['a','wait 2.5'],'x') for i in range(4)],[])
T['notes']=START+sum([leaf([3,i],['wait 1']+look+['a','wait 2.5','r','wait 2']+look,'x') for i in range(6)],[])
T['system']=START+sum([leaf([4,i],['wait 1']+look+['r','wait 2','r','wait 2','r','wait 2','a','wait 2.5'],'x') for i in range(4)],[])
talk=['b*18 1.2','wait 3']      # first-time talk of a menu item
fac=['wait 3','a','wait 3']
def tabs(xs,y): return sum([['touch %d %d'%(x,y),'wait 2','down 0.12','wait 1.2','down 0.12','wait 1.2'] for x in xs],[])
T['fac1']=go(0)+leaf([4],fac)+leaf([1,0],['a','wait 2'])
T['fac2']=go(1)+leaf([4],fac)+leaf([2],talk)+leaf([2,0],pick+['a','wait 2'])+leaf([2,1],['wait 1','x','wait 2','b','wait 1.5','a','wait 2','a','wait 2'])+leaf([3],talk)+leaf([3,0],pick+['a','wait 2']*3)+leaf([1],['wait 2'])
T['fac3']=go(2)+leaf([2],fac)+leaf([1],['wait 1','a','wait 2.5'])
T['sub']=go(3)+leaf([3],talk)+leaf([3],['wait 1','a','wait 2.5']+(['down 0.12','wait 1.4']*4)+['right 0.12','wait 1.4','a','wait 3','left 0.12','wait 1','a','wait 3','a','wait 3'])+leaf([0,0,0,3],['wait 4','a','wait 2','touch 180 40','wait 2','touch 240 40','wait 2'])+leaf([0,0,0,1],['wait 2','down 0.12','wait 1.4','down 0.12','wait 1.4','a','wait 2.5'])
T['opt']=START+leaf([4,3],['wait 1']+tabs((70,123,182,233),23),'x')+leaf([3,1],['wait 1']+tabs((25,75,120),78)+['x','wait 2','x','wait 2'],'x')+leaf([3,2],['wait 1']+tabs((25,55,85,112,138),78)+['x','wait 2','x','wait 2'],'x')+leaf([3,4],['wait 2'],'x')+leaf([3,5],['wait 2','down 0.12','wait 2'],'x')
tb=lambda k: [k,'wait 2']
T['opt2']=START+leaf([4,1],['wait 1']+tb('r 0.3')+tb('start+right 0.3')+tb('right 0.3')+tb('touch 123 23 0.4')+tb('touch 110 14 0.4')+tb('touch 110 32 0.4')+tb('y 0.2')+tb('x 0.2')+tb('l 0.3')+['up 0.12','wait 1','right 0.3','wait 2'],'x')+leaf([3,1],['wait 1']+tb('start+right 0.3')+tb('r 0.3')+tb('right 0.3')+tb('touch 75 78 0.4'),'x')+['b*7 0.9','wait 3']+dn(3)+['a','wait 6','b*22 1.4','wait 4']+leaf([0,0,0,2],['wait 6','a','wait 2'])
d1=['down 0.12','wait 1.5']
T['opt3']=START+leaf([4,1],['wait 1']+tb('start+right 0.3')+d1*3+tb('start+right 0.3')+d1*3+tb('start+right 0.3')+d1*4,'x')+leaf([3,1],['wait 1']+tb('start+right 0.3')+tb('start+right 0.3'),'x')+leaf([3,1],['wait 1']+tb('start+right 0.3')*4,'x')
T['tome']=START+leaf([3,1],['wait 1']+d1*3+['up 0.12','wait 3'],'x')
if __name__=='__main__':
    for n in sys.argv[1:] or T:
        open(D+'tour.txt','w',encoding='utf-8').write('\n'.join(T[n])+'\n')
        r=subprocess.run([sys.executable,'tools/playtest.py','run',D+'tour.txt',D+'q_'+n,'--from','town','--build','work/emulator/testmod'],stdout=subprocess.PIPE,universal_newlines=True)
        print(n,r.returncode,r.stdout.strip()[-60:],flush=True)
