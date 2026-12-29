"""THROWAWAY SPIKE: camera zoom for SkyClient (64-bit). Needs probe.py beside it.

    python zoom.py               show current camera, change nothing
    python zoom.py --fov 100     hold a new field of view, Ctrl+C restores normal
    python zoom.py --reset       restore normal (if the window was closed instead)

    python zoom.py --pitch 80              look down on the ship (90 = straight down)
    python zoom.py --distance 500          view from further back, 60 (normal) to 1000000
    python zoom.py --pitch 80 --distance 500 --fov 90      any combination

Bigger FOV = zoomed out, smaller = zoomed in. Degrees, vertical.

Distance writes three more floats of the same matrix, which slides the finished view back.
The ship shrinks with distance, so pair very large values with a small FOV:
    python zoom.py --pitch 80 --distance 1000000 --fov 1      flat, map-like view
The real camera stays within the game's 60 units of the ship, so aiming still starts there.

FOV writes two floats, the horizontal and vertical scale of the projection matrix. The
game's own FOV field is left alone, so the normal view can always be recalculated.

Pitch writes three floats: the follow camera's current distance and height, and how far
ahead of the ship it looks. The game keeps pulling these back to its own defaults, which
are left alone, so the normal angle returns by itself when this stops.
"""
import argparse
import math
import struct
import sys
import time

import probe

FOV = 208                       # fov (radians), aspect, near, far
PROJ = 224                      # 4x4 projection matrix
SCALE_X, SCALE_Y = PROJ, PROJ + 20

# Follow camera, from CCamera in ao-4.6 Camera.h laid out for x64. Checked live before use.
EYE, LOOK_AT = 16, 28           # vec3 each
OWN_DISTANCE, OWN_HEIGHT = 384, 388
CAM_TYPE = 409                  # byte, 0 = third person, 1 = first person
DISTANCE, HEIGHT = 460, 464
OLD_HEIGHT, OLD_DISTANCE = 488, 492     # copies the game makes at the end of each update
ORBIT, LOOK_AHEAD, FOLLOW_SPEED = 500, 504, 508
RIG_BYTES = 512
RIG_RADIUS = 300                # the game shortens this to 60 in flight; large = steadier angle
MAX_PITCH = 88                  # at 90 the view direction and the up vector coincide

MIN_FOV, MAX_FOV = 1, 1000    # upside down from 180 to 360, then it repeats every 360
NEAR_DISTANCE, MAX_DISTANCE = 60, 1_000_000
BEHIND = 1000                   # how far behind the real camera things are still drawn
DEPTH = PROJ + 40               # _33
PULL = PROJ + 56                # _43, _44: view-space slide


def close(a, b):
    return abs(a - b) <= 1e-3 * max(1, abs(b))


def slide(near, far, back):
    """(_33, _43, _44) for a view slid back this far. back = 0 gives the game's own values.

    The depth range moves along: the game's far plane (100000) would otherwise cut off
    everything, and a near plane left at the new eye would leave no depth precision.
    """
    n, f = max(near, back - BEHIND), far + back
    depth = f / (f - n)
    return depth, (back - n) * depth, back


def read_lens(blob):
    """(fov, aspect) if blob really is a camera with a perspective matrix, else None."""
    fov, aspect, near, far = struct.unpack_from("<4f", blob, FOV)
    m = struct.unpack_from("<16f", blob, PROJ)
    if not all(map(math.isfinite, (fov, aspect, near, far) + m)):
        return None
    if not (0.2 < fov < 3.0 and 0.5 < aspect < 5 and 0 < near < far):
        return None
    zeros = [m[i] for i in (1, 2, 3, 4, 6, 7, 8, 9, 12, 13)]
    back = m[15]                    # 0 unless --distance is active
    if any(zeros) or not (0 <= back <= MAX_DISTANCE and close(m[11], 1)):
        return None
    depth, shift, _ = slide(near, far, back)
    if not (close(m[10], depth) and close(m[14], shift)):
        return None
    return fov, aspect


def scales(fov, aspect):
    y = 1 / math.tan(fov / 2)
    return y / aspect, y


def read_rig(blob):
    """Follow-camera values if blob matches the expected layout, else None."""
    f = lambda o: struct.unpack_from("<f", blob, o)[0]
    rig = {"own_distance": f(OWN_DISTANCE), "own_height": f(OWN_HEIGHT), "distance": f(DISTANCE),
           "height": f(HEIGHT), "look_ahead": f(LOOK_AHEAD), "first_person": blob[CAM_TYPE] == 1}
    speed, orbit = f(FOLLOW_SPEED), struct.unpack_from("<i", blob, ORBIT)[0]
    if not all(map(math.isfinite, (*rig.values(), speed, f(OLD_DISTANCE), f(OLD_HEIGHT)))):
        return None
    if not (close(f(OLD_DISTANCE), rig["distance"]) and close(f(OLD_HEIGHT), rig["height"])):
        return None
    if not (1 < rig["own_distance"] < 2000 and abs(rig["own_height"]) < 2000 and blob[CAM_TYPE] in (0, 1)
            and orbit in (0, 1) and 0 <= rig["look_ahead"] <= 1 and 0 <= speed <= 10):
        return None
    return rig


class Camera:
    def __init__(self, mem):
        self.mem = mem
        base, size = mem.module()
        image = b"".join(mem.read(base + o, min(probe.CHUNK, size - o)) for o in range(0, size, probe.CHUNK))
        self.vtables = probe.find_vtables(image, base, "CCamera")
        if not self.vtables:
            raise probe.ProbeError("Camera class name not found in the client.")
        self.find()

    def find(self):
        found = probe.find_objects(self.mem, {"CCamera": self.vtables})["CCamera"]
        valid = [a for a in found if self.lens(a)]
        if len(valid) != 1:
            raise probe.ProbeError(f"Expected one usable camera, found {len(valid)} (of {len(found)} objects). "
                                   "Be in game, not on the login screen. Nothing was written.")
        self.addr = valid[0]

    def lens(self, addr=None):
        blob = self.mem.read(addr or self.addr, PROJ + 64)
        return read_lens(blob) if struct.unpack_from("<Q", blob)[0] in self.vtables else None

    def current(self):
        """Vertical FOV being drawn now, in degrees."""
        y = struct.unpack("<f", self.mem.read(self.addr + SCALE_Y, 4))[0]
        return math.degrees(2 * math.atan2(1, y))

    def rig(self):
        for _ in range(20):             # a read can land in the middle of a game update
            rig = read_rig(self.mem.read(self.addr, RIG_BYTES))
            if rig:
                return rig
            time.sleep(0.005)
        return None

    def looking_down(self):
        """Degrees below the horizon the camera points right now, or None."""
        eye, at = (struct.unpack("<3f", self.mem.read(self.addr + o, 12)) for o in (EYE, LOOK_AT))
        length = math.dist(eye, at)
        return math.degrees(math.asin((eye[1] - at[1]) / length)) if length > 0 else None

    def tilt(self, write, pitch):
        """Hold the follow camera at pitch degrees above the ship. False if the camera is gone."""
        if self.lens() is None:
            return False
        p = math.radians(pitch)
        write(self.addr + DISTANCE, struct.pack("<2f", RIG_RADIUS * math.cos(p), RIG_RADIUS * math.sin(p)))
        write(self.addr + LOOK_AHEAD, struct.pack("<f", 0))
        return True

    def untilt(self, write):
        if self.lens() is None:
            return False
        own = self.mem.read(self.addr + OWN_DISTANCE, 8)
        write(self.addr + DISTANCE, own)
        write(self.addr + LOOK_AHEAD, struct.pack("<f", 1))
        return True

    def pull_back(self, write, distance=NEAR_DISTANCE):
        """Show the view as if the camera were this far from the ship. False if the camera is gone."""
        if self.lens() is None:
            return False
        near, far = struct.unpack("<2f", self.mem.read(self.addr + FOV + 8, 8))
        depth, shift, back = slide(near, far, distance - NEAR_DISTANCE)
        write(self.addr + DEPTH, struct.pack("<f", depth))
        write(self.addr + PULL, struct.pack("<2f", shift, back))
        return True

    def apply(self, write, degrees=None):
        """Set the drawn FOV, or the game's own FOV when degrees is None. False if the camera is gone."""
        lens = self.lens()
        if lens is None:
            return False
        fov, aspect = lens
        x, y = scales(math.radians(degrees) if degrees else fov, aspect)
        write(self.addr + SCALE_X, struct.pack("<f", x))
        write(self.addr + SCALE_Y, struct.pack("<f", y))
        return True


def open_writer(pid):
    import ctypes
    from ctypes import wintypes as w
    k = ctypes.WinDLL("kernel32", use_last_error=True)
    k.OpenProcess.restype = w.HANDLE
    k.OpenProcess.argtypes = [w.DWORD, w.BOOL, w.DWORD]
    k.WriteProcessMemory.argtypes = [w.HANDLE, ctypes.c_void_p, ctypes.c_char_p, ctypes.c_size_t,
                                     ctypes.POINTER(ctypes.c_size_t)]
    handle = k.OpenProcess(0x0020 | 0x0008, False, pid)       # VM_WRITE | VM_OPERATION
    if not handle:
        raise probe.ProbeError(f"Windows denied write access (error {ctypes.get_last_error()}).")

    def write(addr, data):
        done = ctypes.c_size_t(0)
        if not k.WriteProcessMemory(handle, addr, data, len(data), ctypes.byref(done)):
            raise probe.ProbeError(f"Write failed (error {ctypes.get_last_error()}).")
    return write


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--fov", type=float, help=f"{MIN_FOV} to {MAX_FOV} degrees")
    ap.add_argument("--distance", type=float, help=f"{NEAR_DISTANCE} to {MAX_DISTANCE}, how far back to view from")
    ap.add_argument("--pitch", type=float, help=f"camera angle above the ship, -{MAX_PITCH} to {MAX_PITCH}")
    ap.add_argument("--reset", action="store_true")
    ap.add_argument("--process", default="SkyClient.exe")
    args = ap.parse_args()
    if args.fov is not None and not MIN_FOV <= args.fov <= MAX_FOV:
        ap.error(f"--fov must be between {MIN_FOV} and {MAX_FOV}")
    if args.fov is not None and args.fov % 360 == 0:
        ap.error("--fov cannot be a multiple of 360, there is no picture at that angle")
    if args.distance is not None and not NEAR_DISTANCE <= args.distance <= MAX_DISTANCE:
        ap.error(f"--distance must be between {NEAR_DISTANCE} and {MAX_DISTANCE}")
    if args.pitch is not None and not -MAX_PITCH <= args.pitch <= MAX_PITCH:
        ap.error(f"--pitch must be between -{MAX_PITCH} and {MAX_PITCH}")
    if sys.platform != "win32":
        raise probe.ProbeError("Run this on the Windows PC where the game is running.")

    mem = probe.open_windows(args.process)
    cam = Camera(mem)
    print(f"Camera found. Game FOV {math.degrees(cam.lens()[0]):.1f}, drawn now {cam.current():.1f}.")
    for label, off in (("horizontal (+224)", SCALE_X), ("vertical   (+244)", SCALE_Y)):
        value = struct.unpack("<f", mem.read(cam.addr + off, 4))[0]
        print(f"  {label}  address {cam.addr + off:X}  float {value:.4f}")
    rig = cam.rig()
    if rig:
        print("  angle: looking down {:.0f} deg, distance {:.1f}, height {:.1f} (game's own {:.1f}, {:.1f}){}".format(
            cam.looking_down() or 0, rig["distance"], rig["height"], rig["own_distance"], rig["own_height"],
            ", FIRST PERSON" if rig["first_person"] else ""))
    else:
        raw = struct.unpack("<56f", mem.read(cam.addr + PROJ + 64, 224))
        print("  angle: this client's layout is different, --pitch is off. Please send these values:")
        for n in range(0, 56, 8):
            print(f"    +{PROJ + 64 + n * 4}: " + " ".join(f"{v:.4g}" for v in raw[n:n + 8]))

    if args.reset:
        write = open_writer(mem.pid)
        cam.apply(write)
        cam.pull_back(write)
        if rig:
            cam.untilt(write)
        print("Normal view restored.")
        return
    if args.pitch is not None:
        if not rig:
            raise probe.ProbeError("Camera angle not changed. Nothing was written.")
        if rig["first_person"]:
            raise probe.ProbeError("Switch the game to third-person view first. Nothing was written.")
    if args.fov is None and args.pitch is None and args.distance is None:
        return

    write = open_writer(mem.pid)
    held = [f"{k} {v:g}" for k, v in (("FOV", args.fov), ("pitch", args.pitch), ("distance", args.distance))
            if v is not None]
    print(f"Holding {', '.join(held)}. Press Ctrl+C to restore normal.")
    try:
        while True:
            alive = args.fov is None or cam.apply(write, args.fov)
            if alive and args.distance is not None:
                alive = cam.pull_back(write, args.distance)
            if alive and args.pitch is not None:
                alive = cam.tilt(write, args.pitch)
            if not alive:
                cam.find()              # camera was recreated
            time.sleep(0.1 if args.pitch is None else 0.004)    # pitch must beat every game frame
    finally:
        if args.fov is not None:
            cam.apply(write)
        if args.distance is not None:
            cam.pull_back(write)
        if args.pitch is not None:
            cam.untilt(write)
        print("Normal view restored.")


if __name__ == "__main__":
    try:
        main()
    except probe.ProbeError as e:
        sys.exit(f"STOPPED: {e}")
    except KeyboardInterrupt:
        pass
