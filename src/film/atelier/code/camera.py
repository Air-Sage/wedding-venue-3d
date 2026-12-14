"""An editable eight-shot edit. Inputs in seconds / metres / degrees. The 21-second fourth shot is continuous."""
from bisect import bisect_right
FPS=24
CAMERAS=collection('00 | 电影机位 · 60s')
class Rail:
    # Natural cubic through knots with nonuniform timings, continuous velocity and acceleration.
    def __init__(self,points):
        self.t=[p[0] for p in points]; self.values=[p[1:] for p in points]; n=len(points)
        h=[b-a for a,b in zip(self.t,self.t[1:])]
        assert min(h)>0
        self.sec=[]
        for vs in zip(*self.values):
            diag=[1.]*n; rhs=[0.]*n
            for i in range(1,n-1):
                diag[i]=2*(h[i-1]+h[i]); rhs[i]=6*((vs[i+1]-vs[i])/h[i]-(vs[i]-vs[i-1])/h[i-1])
                if i>1:
                    r=h[i-1]/diag[i-1]; diag[i]-=r*h[i-1];rhs[i]-=r*rhs[i-1]
            for i in range(n-2,0,-1):rhs[i]=(rhs[i]-h[i]*rhs[i+1])/diag[i]
            self.sec.append(rhs)
    def __call__(self,t):
        i=max(0,min(len(self.t)-2,bisect_right(self.t,t)-1))
        h=self.t[i+1]-self.t[i];b=(t-self.t[i])/h;a=1-b
        return tuple(a*x+b*y+h*h/6*((a*a*a-a)*v[i]+(b*b*b-b)*v[i+1]) for x,y,v in zip(self.values[i],self.values[i+1],self.sec))

def quat(heading,elev,bank):
    return Quaternion((0,0,1),radians(heading))@Quaternion((1,0,0),pi/2+radians(elev))@Quaternion((0,0,1),radians(bank))
def look(loc,target,bank):
    d=Vector(target)-Vector(loc)
    return quat(math.degrees(math.atan2(-d.x,d.y)),math.degrees(math.asin(d.normalized().z)),bank)
shots=[]; records=[]
def take(name, start, end, stop, path, aim, lens, focus=None, angles=False):
    pos=Rail(path);target=Rail(aim); glass=Rail(lens)
    fd=Rail(focus) if focus else None
    first=round(start*FPS)+1; last=round(end*FPS)
    camdata=bpy.data.cameras.new(name)
    shot=bpy.data.objects.new(name,camdata);CAMERAS.objects.link(shot);shot.rotation_mode='QUATERNION'
    shot.show_in_front=False;camdata.display_size=.18;camdata.clip_start=.035;camdata.clip_end=80;camdata.passepartout_alpha=1
    camdata.dof.use_dof=True;camdata.dof.aperture_fstop=stop
    camdata.dof.aperture_blades=9;camdata.dof.aperture_ratio=1.045
    camdata.sensor_width=36;camdata.sensor_fit='HORIZONTAL'
    shots.append(shot)
    marker=scene.timeline_markers.new(name,frame=first);marker.camera=shot
    prev=None
    for f in range(first-2,last+3):
        t=(f-1)/FPS-start
        pp=pos(t);tt=target(t)
        qq=quat(*tt) if angles else look(pp,tt[:3],tt[3] if len(tt)>3 else 0)
        if prev is not None and qq.dot(prev)<0:qq.negate()
        prev=qq.copy();shot.location=pp;shot.rotation_quaternion=qq
        camdata.lens=glass(t)[0]
        if fd:dist=fd(t)[0]
        else:dist=(Vector(tt[:3])-Vector(pp)).length
        camdata.dof.focus_distance=max(.1,dist)
        if first<=f<=last:records.append((f,name,pp,tuple(qq),camdata.lens,dist))
        # 8 knots/sec, with overscan keys on both sides of the cut for a centred shutter.
        if (f-first)%3==0 or f in (first-2,last+2):
            shot.keyframe_insert(data_path='location',frame=f);shot.keyframe_insert(data_path='rotation_quaternion',frame=f)
            camdata.keyframe_insert(data_path='lens',frame=f);camdata.keyframe_insert(data_path='dof.focus_distance',frame=f)
    for owner in (shot,camdata):
        for layer in owner.animation_data.action.layers:
            for strip in layer.strips:
                for bag in strip.channelbags:
                    for curve in bag.fcurves:
                        for kf in curve.keyframe_points:
                            kf.interpolation='BEZIER';kf.handle_left_type=kf.handle_right_type='AUTO_CLAMPED'
                        curve.update()

# 01: macro rail, moving from the groom's gold band to the solitaire.
def ringpoint(t,du,dv,h):
    X,Y,Z=RING_ORIGIN
    return (t,X+dv,Y+du,Z+h)
take('01  约定 | The rings',0,4.5,9.8,
    [ringpoint(0,-.074,.104,.079),ringpoint(1.6,-.037,.127,.079),ringpoint(3.12,.021,.137,.074),ringpoint(4.5,.064,.143,.069)],
    [ringpoint(0,-.0067,0,.043),ringpoint(1.93,.0002,.002,.0435),ringpoint(3.22,.004,.003,.044),ringpoint(4.5,.006,.003,.045)],
    [(0,67),(4.5,68)],[(0,.127),(1,.1317),(1.62,.135),(2.45,.1287),(2.95,.1312),(3.5,.1351),(4.5,.146)])
# 02: lace backdrop. Pull away on a shallow arc, with a mild change of perspective.
take('02  相逢 | Portrait alcove',4.5,10.5,2.82,
    [(0,11.85,-10.57,1.92),(2.5,10.26,-11.86,1.65),(4.6,9.47,-13.0,1.38),(6,9.27,-13.64,1.32)],
    [(0,14.73,-12.92,1.63,-.35),(3,14.64,-13.02,1.56,0),(6,14.6,-13.02,1.49,.2)],
    [(0,32),(3,28.9),(6,27.4)])
# 03: guestbook, gold pen and nameplate by the entrance.
take('03  落笔 | Welcome',10.5,15,2.5,
    [(0,9.61,-18.57,1.162),(2.2,9.93,-19.47,1.24),(4.5,10.46,-20.46,1.40)],
    [(0,8.68,-19.04,.91,-.4),(1.5,8.524,-19.45,.966,.1),(3.26,8.30,-20.42,1.375,.32),(4.5,8.3,-20.58,1.408,0)],
    [(0,41),(2,37),(4.5,38)],
    [(0,1.198),(1.45,1.21),(2.75,1.695),(4.5,2.155)])
# 04: one rail through a 1.8-m opening. Left arc behind the floral portal, align on the centre runner.
take('04  入席 | Through the doors',15,36,2.57,
    [(0,12.96,-18.85,1.52),(1.6,12.39,-20.33,1.41),(2.9,11.37,-21.96,1.30),
     (4,9.48,-22.62,1.21),(5.26,7.02,-22.79,1.26),(6.28,5.0,-23.36,1.43),
     (7.32,3.05,-24.48,1.54),(8.23,1.55,-24.94,1.41),(9.08,.45,-24.55,1.24),
     (10,0,-23.29,1.10),(11.42,-.14,-20.72,1.05),(13.52,.11,-16.93,1.29),
     (15,0,-14.35,1.22),(16.58,-.12,-11.67,.85),(18.22,.12,-8.98,.74),
     (19.75,.215,-6.87,1.10),(21,.10,-5.79,1.48)],
    [(0,101,-4,.15),(1.4,98,-3,-.7),(2.85,88,-1.4,-1.4),(4,89,-.2,.15),
     (5.2,83.5,1.15,1.15),(6.48,68.7,1.23,1.89),(7.6,51.7,.81,2),(8.74,26.3,2.19,1.55),
     (9.85,4.5,3.68,.3),(11,-.8,1.25,-.3),(13.4,-.7,-.1,.12),(15,.6,.65,.45),
     (16.9,.31,4.6,-.24),(18.3,-1.91,6.33,-.52),(19.2,-6.73,6.36,-.94),(20.3,-22.6,7.12,-1.2),(21,-35.7,6.6,-.61)],
    [(0,26.5),(2,24.3),(4,21.5),(6,20.5),(8.9,18.5),(10.5,20),(13.7,24.2),(15.8,26),(18.6,24.5),(19.65,27.2),(21,37.3)],
    [(0,4.9),(3.7,3.6),(5.6,4.2),(8.9,3.1),(10,5.6),(12.2,10),(15.7,7),(18.76,5.84),(19.75,4.01),(20.65,2.30),(21,1.85)],angles=True)
# 05: dinner setting, close glide across stemware and candle, focus into the glass.
take('05  琥珀 | Tablescape',36,40.5,3.38,
    [(0,-4.03,-5.63,1.07),(1.9,-3.54,-5.77,1.03),(3.3,-3.17,-5.81,1.02),(4.5,-2.86,-5.79,1.04)],
    [(0,-3.63,-5.21,.861,0),(1.9,-3.47,-5.045,.89,.34),(3.3,-3.26,-4.9,.925,.15),(4.5,-3.14,-4.70,.965,0)],
    [(0,48),(4.5,56)],[(0,.56),(1.4,.59),(2.2,.73),(3.4,.86),(4.5,1.05)])
# 06: the fully dressed room through a break in the table rows.
take('06  越花 | Parallax',40.5,45,2.40,
    [(0,-4.46,-13.92,1.19),(1.65,-3.77,-12.43,1.58),(3.4,-2.96,-11.21,2.18),(4.5,-2.17,-10.54,2.49)],
    [(0,-2.26,-9.49,1.44,.33),(1.6,-1.3,-6.76,1.59,1.12),(3.15,.63,-4.67,1.53,.95),(4.5,.78,-3.83,1.37,.45)],
    [(0,36),(2,32),(4.5,28)],[(0,3.41),(1.7,3.35),(3.5,7.6),(4.5,8.53)])
# 07: reverse the axis from the stage to show the portal and the ribbons crossing above.
take('07  回望 | Reverse',45,51,2.61,
    [(0,1.84,-1.18,1.43),(2,1.24,-2.76,1.81),(3.9,.33,-5.28,1.83),(6,-.27,-8.35,1.08)],
    [(0,-.87,-8.25,1.69,-.6),(2,-.74,-10.69,1.55,.25),(4.3,.14,-14.44,1.57,.33),(6,.34,-21,1.32,0)],
    [(0,25.5),(3.5,22.5),(6,26)],[(0,5.5),(6,8.4)])
# 08: final centred rising dolly; let the camera and the musical cadence come to rest together.
take('08  良辰 | Vows',51,60,2.94,
    [(0,1.76,-19.47,2.69),(2.25,.48,-16.66,1.80),(4.5,-.17,-13.61,1.10),(6.88,-.071,-11.67,1.14),(8.20,-.006,-11.26,1.255),(8.65,0,-11.24,1.264),(9,0,-11.239,1.264)],
    [(0,-.18,-6.75,1.48,.6),(3,0,-5.46,1.47,.22),(5,0,-3.77,1.64,0),(9,0,-2.23,1.67,0)],
    [(0,26),(2.1,28),(5,32),(8.22,34.7),(8.65,34.75),(9,34.75)],
    [(0,10),(3,10.4),(6.6,9.4),(9,9.5)])
scene.camera=shots[0]
scene.frame_set(1)
(LAB/'proof'/'camera.json').write_text(json.dumps(records,ensure_ascii=False))
for sc in bpy.data.screens:
    for area in sc.areas:
        if area.type=='VIEW_3D':
            space=area.spaces.active
            space.overlay.show_overlays=False
            space.region_3d.view_perspective='CAMERA'
            space.region_3d.view_camera_zoom=10
            space.shading.color_type='MATERIAL'
            space.clip_end=100
