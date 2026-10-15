class Policy:
    def reset(self): pass
    def act(self, observation):
        player = next(o for o in observation["objects"] if o["category"] == "Player")
        return 3 if player["x"] < 5 else 4
