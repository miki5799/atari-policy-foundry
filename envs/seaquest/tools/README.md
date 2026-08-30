Environment-specific scratch tooling lives here.

The previous run's tools were dropped in the monorepo migration: all five
imported the retired `seaquest_experiment` framework, their conclusions are
already in `../MECHANICS.md`, and `arcade.compare --grid`, `Probe.escapability`
and `arcade.forensics` cover what they did. Git history has them if needed.

A tool that proves useful in a second environment belongs in `arcade/`, not here.
