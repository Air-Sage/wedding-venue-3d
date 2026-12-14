"""Seated folds of woven fabric. Yards are cut on the bias, gathered and allowed to skim the floor."""
from math import exp
def drape_grid(cols,rows,point,loop=False):
    stride=cols if loop else cols+1
    vv=[point(i/cols,j/rows) for j in range(rows+1) for i in range(stride)]
    ff=[(j*stride+i,j*stride+(i+1)%stride,(j+1)*stride+(i+1)%stride,(j+1)*stride+i) for j in range(rows) for i in range(cols)]
    return ('mesh',vv,ff)
def section(q,phi):
    # Broad front of a fold, narrow trough. Vary spacing so the fold does not describe a sine wave.
    a=q+.43*sin(.21*q+phi)+.16*sin(1.4667*q+phi)
    return (.82*sin(a)+.202*sin(2*a+.55)+.125*sin(.493*q-.105*phi)+.096*sin(2.87*q+phi))*(1+.22*cos(.33*q))
def sheet(F,u0,u1,z0,z1,d=0.,amp=.035,pitch=.16,flare=0):
    ph=rng.uniform(0,6.28);L=abs(u1-u0);H=z1-z0
    def point(v,t):
        u=u0+(u1-u0)*v
        a=2*pi*u/pitch+ph
        wander=t*.23*cos(2.61*t+3.17*u+ph)+.53*t*t*sin(3.40*u+ph)
        baseline=section(a+wander,ph)
        sag=t**6
        pool=sin(7.7*u+ph)*.7+.4*sin(11.2*u+4.1*t+ph)
        y=d+amp*((1+flare*t*t)*baseline+.156*sin(a*.674+ph+4*t)*t+.064*sin(5.1*a+6.35*t)+.11*sin(43*t+u*4)*sag)
        y+=sag*(.019+.022*pool)+.005*sin(4.6*t+u)
        z=z1-H*t+.006*t**14*(1.07+pool)+.008*sin(2*pi*v)*sin(t*pi)
        return F.p(u+(.008*t*t*sin(.48*a+t)+.008*sin(a*.16+ph)*sin(t*pi))*sin(v*pi),y,max(z0-.0002,z))
    return drape_grid(max(24,int(L/max(.011,pitch/14))),max(19,int(H*9)),point)

def tieback(F,ua,ub,ztop,tie,d=.12,sag=.34,pitch=.13,amp=.058,bulge=.10,NT=16):
    ut,zt=tie;L=abs(ub-ua);far=max(abs(ua-ut),abs(ub-ut),.011);ph=rng.uniform(0,6.28)
    def point(v,j):
        t=.99*j; run=abs(ua+(ub-ua)*v-ut);m=run/far
        track=4*t*(1-t)
        # Carry individual compression ridges from the gather into the more freely falling edge.
        a=(ua+(ub-ua)*v)*2*pi/pitch+ph
        soften=.3*sin(1.33*pi*t+v*6+ph)+.23*sin(2.1*pi*t-.21*a)
        a+=soften*track+.17*sin(2*pi*t+v*3)
        f=section(a,ph)
        fine=.16*sin(2.15*a+t*5+.5*sin(.39*a))+.075*sin(3.85*a-7.77*t)
        x=ua+(ub-ua)*v
        x+=(.021*sin(ph+v*13+t*4)+.012*f)*track
        x=x*(1-t)+ut*t+.009*sin(v*5+ph)*t
        y=d+bulge*sin(pi*t)*m+amp*(1-.63*t)*(f+fine)+.009*cos(8*t+v*19)
        y+=.048*track*(m*m+.28*cos(3.7*v+ph))+.0033*cos(53*t+4*v)*t**5
        z=ztop+(zt-ztop)*t-sag*run*track*(.97+.095*sin(2*pi*v+ph))-.018*sin(6*v+3*t)*track
        z+=.012*(f+.55*fine)*track+.0071*sin(a*.18)*t
        return F.p(x,y,z)
    return drape_grid(max(27,int(L/.007)),max(38,NT),point)

def skirt(loop,n,z_top,z_bot,flare=.05,waves=18,wamp=.035,rows=6):
    ph=rng.uniform(0.,6.28)
    def point(s,t):
        x,y,nx,ny=loop(s)
        a=2*pi*s
        q=a*waves+ph+.46*sin(6*a+ph)+.28*sin(3*a-1.8*t)+t*t*.45*sin(5*a+ph)
        pocket=(.84*sin(q)+.26*sin(q*2-.45)+.24*sin((waves*2+3)*a+1.27*t+ph))
        crease=.18*sin(8.18*t+2*a)*sin(14.36*t+7*a)*sin(3.142*t)
        upper=.007*(1-exp(-20*t))*(1+.78*cos(waves*a))+.003*(1-cos(19*t+a*3))*sin(pi*t)
        off=flare*t+upper+wamp*t**.71*(.91+pocket+.17*sin(8*a+ph+t*3)+crease)
        off+=.013*t**6*(1.2+cos(21*t-11*a+ph))
        lift=(.0038+.005*sin(q)+.004*cos(4*a+ph))*t**9
        return x+nx*off, y+ny*off, max(z_bot+.0001,z_top+(z_bot-z_top)*t+lift)
    return drape_grid(max(198,int(n*1.6)),max(rows,18),point,True)
