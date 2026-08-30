# Reference-only source

`legacy_rgb_maze_policy.py` is the exact public-RGB Bank Heist controller
behind the historical 152-mean validation result. It is retained because the
road-mask BFS and pursuit/mine logic are valuable. It is not a policy for the
monorepo's object-only artifact API and must not be passed to `arcade.compare`.

The missing porting fact is road topology: current OCAtari objects expose the
car, banks and police but do not directly replace the RGB wall mask.
