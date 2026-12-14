"""Compact, accessible overhead route that stays beside the film in the local player."""
from pathlib import Path
import math,json
home=Path(__file__).resolve().parent
def build_path(records):
    track=[]
    for f,_,pos,q,mm,_ in records[360:864]:
        assert f==361+len(track)
        x,y,z=pos
        w,a,b,c=q
        # Blender's camera looks down the negative local Z axis. The plan has north up.
        yaw=math.degrees(math.atan2(-2*(a*c+w*b),2*(w*a-b*c)))
        track.append([round(77+x*10,3),round(8-y*10,3),round(yaw,2),round(z,3),round(mm,2)])
    assert len(track)==504
    assert abs(track[0][2]+101)<.01 and abs(track[-1][2]-35)<2
    return track
def seating():
    seats=[]
    for sign in (-1,1):
        for u,d in [(3.3,4.8+5.2*i) for i in range(4)]+[(5.25,7.4+5.2*i) for i in range(3)]:
            seats.append('<g transform="translate(%.2f %.2f)"><circle r="9.1" fill="#533d32" stroke="#ba9070" stroke-width=".86"/><circle r="11.0" stroke-width="1.8" stroke="#b19279" stroke-dasharray="1.15 5.76" stroke-linecap="round"/><circle r="2.6" fill="#d3ab88" stroke="none"/></g>'%(77+u*10*sign,8+10*d))
    return ''.join(seats)
def render_page(template,camera):
    track=build_path(camera)
    path="M"+" L".join("%.3f,%.3f"%(x,y) for x,y,*_ in track)
    view=(home/'camera_strip.html').read_text()
    css,html,js=view.split('<!-- cut -->')
    out=template.replace('@FOLLOW_CSS@',css).replace('@FOLLOW_VIEW@',html).replace('@FOLLOW_JS@',js)
    out=out.replace('@SEATS@',seating()).replace('@DOLLY@',json.dumps(track,separators=(',',':'))).replace('@CAMERAPATH@',path)
    assert '@FOLLOW_' not in out and '@SEATS@' not in out and '@DOLLY@' not in out
    return out
