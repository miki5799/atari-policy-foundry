class Policy:
    actions = (3, 3, 4)
    def __init__(self): self.reset()
    def reset(self): self.index = 0
    def act(self, observation):
        action = self.actions[self.index] if self.index < len(self.actions) else 0
        self.index += 1
        return action
