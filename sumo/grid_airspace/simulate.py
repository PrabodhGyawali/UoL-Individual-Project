import math
import os
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))

if "SUMO_HOME" not in os.environ:
    sys.exit("Set SUMO_HOME first (see README.md)")

sys.path.insert(0, os.path.join(os.environ["SUMO_HOME"], "tools"))
import traci

from scenario import (
    AIRSPACE_X_MAX,
    AIRSPACE_Y_MAX,
    CELL_SIZE,
    GRID_HEIGHT,
    GRID_WIDTH,
    STEP_LENGTH,
    cell_to_xy,
    default_agents,
)

CONFIG = ROOT / "config" / "free_space.sumocfg"


def manhattan_path(start, goal):
    i, j = start
    gi, gj = goal
    path = [(i, j)]
    while (i, j) != (gi, gj):
        if i < gi:
            i += 1
        elif i > gi:
            i -= 1
        elif j < gj:
            j += 1
        elif j > gj:
            j -= 1
        path.append((i, j))
    return path


def angle_deg(x0, y0, x1, y1):
    dx, dy = x1 - x0, y1 - y0
    if abs(dx) < 1e-9 and abs(dy) < 1e-9:
        return -1073741824.0
    return (math.degrees(math.atan2(dx, dy)) + 360.0) % 360.0


def write_shapes(agents, trajectories):
    add_path = ROOT / "config" / "airspace_shapes.add.xml"
    root = ET.Element("additional")
    ET.SubElement(
        root, "poly", id="boundary", color="0,200,255,40", fill="1", layer="-1",
        shape="0,0 %s,0 %s,%s 0,%s 0,0" % (
            AIRSPACE_X_MAX, AIRSPACE_X_MAX, AIRSPACE_Y_MAX, AIRSPACE_Y_MAX,
        ),
    )
    for i in range(0, GRID_WIDTH + 1, 5):
        x = i * CELL_SIZE
        ET.SubElement(
            root, "poly", id="gv_%d" % i, color="80,120,160,90", fill="0", layer="-1",
            shape="%s,0 %s,%s" % (x, x, AIRSPACE_Y_MAX),
        )
    for j in range(0, GRID_HEIGHT + 1, 5):
        y = j * CELL_SIZE
        ET.SubElement(
            root, "poly", id="gh_%d" % j, color="80,120,160,90", fill="0", layer="-1",
            shape="0,%s %s,%s" % (y, AIRSPACE_X_MAX, y),
        )
    for a in agents:
        r, g, b, al = a["color"]
        sx, sy = a["start_xy"]
        gx, gy = a["goal_xy"]
        ET.SubElement(
            root, "poi", id=a["id"] + "_s", x=str(sx), y=str(sy),
            color="%d,%d,%d,%d" % (r, g, b, al), layer="10", width="16", height="16",
        )
        ET.SubElement(
            root, "poi", id=a["id"] + "_g", x=str(gx), y=str(gy),
            color="%d,%d,%d,220" % (r, g, b), layer="10", width="18", height="18",
        )
        traj = trajectories[a["id"]]
        if len(traj) >= 2:
            shape = " ".join("%s,%s" % p for p in traj)
            ET.SubElement(
                root, "poly", id="path_" + a["id"],
                color="%d,%d,%d,120" % (r, g, b), fill="0", layer="5", shape=shape,
            )
    ET.ElementTree(root).write(add_path, encoding="UTF-8", xml_declaration=True)
    return add_path


def main():
    use_gui = "--gui" in sys.argv

    agents = default_agents()
    trajectories = {}
    for a in agents:
        cells = manhattan_path(a["start"], a["goal"])
        trajectories[a["id"]] = [cell_to_xy(i, j) for i, j in cells]
        print(a["id"], a["start"], "->", a["goal"], "steps", len(cells) - 1)

    add_file = write_shapes(agents, trajectories)
    binary = "sumo-gui" if use_gui else "sumo"
    cmd = [
        binary, "-c", str(CONFIG),
        "--additional-files", str(add_file),
        "--step-length", str(STEP_LENGTH),
        "--collision.action", "warn",
        "--no-step-log", "true",
        "--no-warnings", "true",
        "--start", "true",
    ]
    if use_gui:
        cmd += [
            "--gui-settings-file", str(ROOT / "config" / "viewsettings.xml"),
            "--quit-on-end", "false",
        ]

    traci.start(cmd)

    if use_gui:
        try:
            view = traci.gui.DEFAULT_VIEW
            traci.gui.setOffset(view, AIRSPACE_X_MAX / 2, AIRSPACE_Y_MAX / 2)
            traci.gui.setZoom(view, 280)
            traci.gui.setBoundary(view, -20, -20, AIRSPACE_X_MAX + 20, AIRSPACE_Y_MAX + 20)
        except traci.TraCIException:
            pass

    for i, a in enumerate(agents):
        traci.vehicle.add(
            a["id"], "spawn_route", typeID="uav", depart="now",
            departLane=str(i % 5), departPos=str(5.0 + i * 5.0), departSpeed="0",
        )
        traci.vehicle.setColor(a["id"], a["color"])
        traci.vehicle.setSpeedMode(a["id"], 0)
        traci.vehicle.setLaneChangeMode(a["id"], 0)
        traci.vehicle.setSpeed(a["id"], 0)
        traci.vehicle.setMaxSpeed(a["id"], 1e6)
        traci.vehicle.setLength(a["id"], 14.0)
        traci.vehicle.setWidth(a["id"], 10.0)

    traci.simulationStep()

    for a in agents:
        x, y = trajectories[a["id"]][0]
        traci.vehicle.moveToXY(a["id"], "", -1, x, y, angle=0, keepRoute=2)
        traci.vehicle.setSpeed(a["id"], 0)

    traci.simulationStep()

    max_len = max(len(t) for t in trajectories.values())
    hold = 5
    for t in range(max_len + hold):
        for a in agents:
            aid = a["id"]
            if aid not in traci.vehicle.getIDList():
                continue
            traj = trajectories[aid]
            if t < len(traj):
                x, y = traj[t]
                if t + 1 < len(traj):
                    ang = angle_deg(x, y, traj[t + 1][0], traj[t + 1][1])
                else:
                    ang = -1073741824.0
            else:
                x, y = traj[-1]
                ang = -1073741824.0
            traci.vehicle.moveToXY(aid, "", -1, x, y, angle=ang, keepRoute=2)
            traci.vehicle.setSpeed(aid, 0)
        traci.simulationStep()

    for aid in list(traci.vehicle.getIDList()):
        traci.vehicle.remove(aid)
    traci.close()
    print("done")


if __name__ == "__main__":
    main()
