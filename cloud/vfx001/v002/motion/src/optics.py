"""Project conventions. DX,DY point right and UP. Frame numbering starts at 1."""
from math import pi
W,H=1920,1080
CX,CY=86.,67.
RX,RY=335.,290.
GAIN=1.65
D=2560.
TILT=-.104
GUARD=.825
ANCHORS=(48,112,192)
TEST=(47,48,49,111,112,113,190,191,192)
def ease(t):
    t=min(1.,max(0.,t))
    return t**3*(10-15*t+6*t*t)
def strength(f):
    if f<=112:
        x=(f-1)/111.
        return ease(x+.20*x*(1-x))*GAIN
    return (1-ease((f-112)/80.))*GAIN
def pose(f):
    # constant slow pan and tilt with no translations or roll
    return (pi/2+TILT+.006*(f-112)/191,0,-.043*(f-112)/191)
