class Agent:
    def __init__(self, start_xy, goal_xy):
        self.start_xy = start_xy
        self.goal_xy = goal_xy
        self.curr_xy = start_xy

    def move_xy(self, xy):
        self.curr_xy = xy
