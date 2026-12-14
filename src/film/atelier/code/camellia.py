"""Couture camellia. Wired bias-cut silk with gathered bases, fluted rims and clusters of twisted gold stamens."""
def silk_camellia(seed):
    from math import exp,cos,sin,pi
    rgen=random.Random(seed); vv=[];ff=[]
    def surface(nx,ny,fn):
        verts=[fn(i/nx,j/ny) for j in range(ny+1) for i in range(nx+1)]
        faces=[(k,k+1,k+nx+2,k+nx+1) for j in range(ny) for k in range((nx+1)*j,(nx+1)*j+nx)]
        return ('mesh',verts,faces)
    def add(mesh):
        first=len(vv)
        vv.extend(mesh[1])
        ff.extend([tuple(first+i for i in face) for face in mesh[2]])
    for layer,(count,bottom,tip,height,ampl,hw,curl) in enumerate([(8,.073,.981,.076,.108,.545,-.079),(8,.081,.831,.239,.083,.578,-.046),(7,.062,.673,.327,.056,.627,.058),(6,.052,.458,.401,.038,.683,.097),(6,.038,.267,.394,.031,.631,.161)]):
        offset=rgen.uniform(0,6.28)
        for j in range(count):
            phase=offset+j*2*pi/count+rgen.uniform(-.083,.083)
            q=rgen.uniform(-.11,.10);aq=rgen.uniform(-.173,.157);pitch=rgen.uniform(.83,1.185)
            length=tip*rgen.uniform(.882,1.076)
            def fabric(t,x):
                b=x*2.-1
                a=phase+b*hw*(.467+.621*sin(pi*(.147+.652*t))) +.077*sin(phase+pi*t**.72)+.107*q+aq*t*t
                # Round petal shoulders, scalloped margins and an irregular cleft.
                b3=b*b*b
                edge=1.-.28*abs(b)**2.65-.052*exp(-35.*(b-q)**2)
                edge+=.027*sin(10*b+phase)+.009*sin(25*b+phase*7)
                rr=bottom+(length*edge-bottom)*t**.846
                z=height*t + .078*sin(t*pi)*(1.-b*b)+q*t*.671
                z+=ampl*t*(.7*b*b+.68*b+.53*sin(7.1*b+phase+.658*t)+.218*sin(14*b-3*t+phase)+.137*sin(25*b*pitch+t))
                z+=.014*t*t*sin(32*b+.11*phase+5*t)+curl*t**4*(.9+.41*b)
                z+=.027*sin(2.0*phase+3.44*t+b)+.0076*t**.6*sin(42*b+2*t)
                return (rr*cos(a),rr*sin(a),z)
            add(surface(18,30,fabric))
    # Folded silk lips and exposed inner corolla at the centre of the flower.
    heads=[]
    for j in range(96):
        a=j*2.399963
        dist=.016+.152*(j/96.)**.55
        p0=Vector((dist*.4*cos(a),dist*.4*sin(a),.201))
        p1=Vector((dist*cos(a),dist*sin(a),rgen.uniform(.326,.428)-.12*dist))
        add(pipe([p0,.5*p0+.5*p1+Vector((.012*cos(a),.015*sin(a),0)),p1],.0034,4))
        heads.append(sph(*p1,rgen.uniform(.0094,.0174),8,6))
    idx=len(ff)
    for h in heads:add(h)
    return vv,ff,idx
for idx,key in enumerate(['organza','organza_a','organza_b']):
    va,fa,sp=silk_camellia(74781+idx*106)
    make_proto(key,va,fa,[M_ORGANZA,M_CENTRE],sp)
