class Agent:
    def __init__(self, agent_id, start_xy, goal_xy):
        self.agent_id = agent_id
        self.start_xy = start_xy
        self.goal_xy = goal_xy
        self.curr_xy = start_xy

    def move_xy(self, xy):
        self.curr_xy = xy
