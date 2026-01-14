# Grid airspace (SUMO free-space)

Five UAVs on a 20×20 grid. No planner — each agent walks a Manhattan path
cell-by-cell with TraCI `moveToXY`.

## Source SUMO (required every shell)

Point these at your SUMO install (bin + share tree):

```bash
export PATH=/path/to/sumo/bin:$PATH
export SUMO_HOME=/path/to/sumo/share/sumo
export PYTHONPATH=$SUMO_HOME/tools
```

Check:

```bash
sumo --version
sumo-gui --version
python3 -c "import traci; print('traci ok')"
```

## Run

```bash
cd sumo/grid_airspace
python3 simulate.py
python3 simulate.py --gui
```

## Rebuild network (optional)

```bash
netconvert --node-files=config/nodes.nod.xml \
           --edge-files=config/edges.edg.xml \
           --output-file=config/airspace.net.xml \
           --no-turnarounds true --no-internal-links true
```
