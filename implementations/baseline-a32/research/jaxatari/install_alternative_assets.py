"""Install upstream's supported replacement sprites; make no ROM ownership claim."""
import builtins
import os
import runpy
from local_runtime import LOCAL, configure

configure()
# Upstream otherwise skips its prompt when this variable equals "1".
os.environ.pop("JAXATARI_CONFIRM_OWNERSHIP", None)
# The inspected installer prompts once for ownership. Decline deliberately.
builtins.input = lambda prompt: (print(prompt + "n (replacement sprites)"), "n")[1]
runpy.run_path(str(LOCAL / "upstream/src/jaxatari/install_sprites.py"), run_name="__main__")
