"""Real UDP sockets, open-loop workload. Optional two-host ReCefore host_apps adapter."""
from pathlib import Path
import csv,json,sys,threading,selectors,socket,time,subprocess,os
root=Path(__file__).resolve().parents[1]
port=32400
def trace(m,force):
    rows=[]
    forced=False
    for r in csv.reader(open(root/f'results/packets{m}.csv')):
        day,j,i,kind,got,ack,q=r
        x=(int(j),int(i),kind,int(got),int(ack),int(q))
        if force and not forced and kind=='grant' and int(ack):
            rows.append((*x[:4],0,x[5]));forced=True
        rows.append(x)
    assert not force or forced
    return rows
def serve(host,ready=None,finish=None,out=None):
    sel=selectors.DefaultSelector(); ledger={};dups=0
    sockets=[]
    for i in range(256):
        s=socket.socket(socket.AF_INET,socket.SOCK_DGRAM)
        s.bind((host,port+i));sel.register(s,selectors.EVENT_READ,i);sockets.append(s)
    if ready:ready.set()
    if out:(out/'endpoint').write_text(host)
    while not finish or not finish.is_set():
        for ev,_ in sel.select(.025):
            packet,source=ev.fileobj.recvfrom(8192)
            seq,k,j,i,kind,got,ack,q=json.loads(packet)
            assert ev.data==i
            if not got:continue
            key=f'{k}/{j}/{i}/{kind}'
            if kind in ('grant','prep'):
                if key in ledger:
                    assert ledger[key]==q;dups+=1
                else:ledger[key]=q
            ev.fileobj.sendto(packet,source)
            if out and kind in ('grant','prep'):
                (out/'ledger.json').write_text(json.dumps([ledger,dups]))
    for s in sockets:s.close()
    return ledger,dups
def send(host,out):
    s=socket.socket(socket.AF_INET,socket.SOCK_DGRAM);stats=[];seq=0;expected={};duplicates=0
    for m in (9,11):
        for force in (0,1):
            rows=trace(m,force)
            for j in [-1,0,1,2,3]:
                start=time.monotonic();nt=lost=unexpected=0
                for t,i,kind,got,ack,q in rows:
                    if t!=j:continue
                    seq+=1;key=str(m)+'-'+str(force)
                    packet=json.dumps([seq,key,j,i,kind,got,ack,q]).encode()
                    if got and kind in ('grant','prep'):
                        token=f'{key}/{j}/{i}/{kind}'
                        if token in expected:duplicates+=1
                        expected[token]=q
                    deadline=time.monotonic()+.050
                    s.sendto(packet,(host,port+i));nt+=1
                    arrived=False
                    while time.monotonic()<deadline:
                        s.settimeout(max(.00001,deadline-time.monotonic()))
                        try:data,addr=s.recvfrom(8192)
                        except socket.timeout:break
                        if data!=packet:continue
                        arrived=True;nt+=1
                        if ack:break
                    unexpected+=int(arrived!=bool(got));lost+=not ack
                elapsed=time.monotonic()-start
                stats.append([m,force,j,nt,lost,unexpected,round(elapsed,6)])
    s.close()
    with open(out/'udp.csv','w') as f:
        w=csv.writer(f,lineterminator='\n');w.writerow('rank forced slot sends timeouts unexpected seconds'.split());w.writerows(stats)
    (out/'expected.json').write_text(json.dumps([expected,duplicates]))
    return expected,duplicates
if __name__=='__main__':
    if len(sys.argv)>1:
        # A fresh private shared output directory is required for every invocation.
        role,out=sys.argv[1],Path(sys.argv[2])
        if role=='server':
            ip=json.loads(subprocess.check_output(['ip','-j','-4','addr','show','scope','global']))
            serve(ip[0]['addr_info'][0]['local'],out=out)
        else:
            until=time.monotonic()+60
            while not (out/'endpoint').exists() and time.monotonic()<until:time.sleep(.2)
            time.sleep(2);send((out/'endpoint').read_text(),out)
            assert json.loads((out/'ledger.json').read_text())==json.loads((out/'expected.json').read_text())
            (out/'complete').write_text('check unexpected column for packet outcomes')
    else:
        ready,finish=threading.Event(),threading.Event();results=[]
        th=threading.Thread(target=lambda:results.append(serve('127.0.0.1',ready,finish)),daemon=True)
        th.start();assert ready.wait(5)
        want=send('127.0.0.1',root/'results')
        finish.set();th.join(5)
        assert results[0]==want
        print('Matched',len(want[0]),'distinct prep or grant entries;',want[1],'duplicate receptions')
