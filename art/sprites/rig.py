"""Walk-cycle rigs shared by every unit.

Frames 0-5 are a six-step walk toward the viewer; frame 6 is the unit's action
pose (cast, swing, dash or brace). Coordinates are final pixels in the frame.
"""
import math
from dataclasses import dataclass, field

WALK_FRAMES = 6
ACTION = WALK_FRAMES  # index of the action frame
FRAMES = WALK_FRAMES + 1


@dataclass
class Pose:
    theta: float
    action: bool
    bob: float = 0.0
    sway: float = 0.0
    legs: dict = field(default_factory=dict)   # side -> (hip, knee, ankle, lift, fwd)
    arms: dict = field(default_factory=dict)   # side -> swing


def walk(frame):
    if frame == ACTION:
        return Pose(theta=0.0, action=True)
    th = frame * 2 * math.pi / WALK_FRAMES
    return Pose(theta=th, action=False)


def leg_joints(cx, hip_y, foot_y, spread, side, th, lift_px=4.0, stride_px=2.0, knee_out=0.6):
    """Front-view leg: side=-1 (screen left) or +1. Returns hip, knee, ankle, lift."""
    s = 1 if side < 0 else -1  # opposite phase per leg
    fwd = s * math.cos(th)
    lift = max(0.0, s * math.sin(th))
    hx = cx + side * spread * 0.55
    ax = cx + side * spread + side * 0.4 * lift
    ay = foot_y + fwd * stride_px - lift * lift_px
    hy = hip_y
    kx = (hx + ax) / 2 + side * knee_out * (1 + lift)
    ky = (hy + ay) / 2 - lift * 1.2
    return (hx, hy), (kx, ky), (ax, ay), lift, fwd


def bob(th, amount=1.2):
    return -abs(math.sin(th)) * amount


def arm_swing(th, side):
    s = 1 if side < 0 else -1
    return -s * math.cos(th)  # opposite to the leg on the same side
