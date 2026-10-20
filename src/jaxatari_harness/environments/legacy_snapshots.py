"""Learning-only opaque snapshots from the exact v1/v1-dense/v2 runtimes.

Mixin contract: the runtime supplies training, _state, _done, _pack(native)
and _decode(array, episode_step). Native values are immutable. Restore changes
only native/wrapper state and done; run counters and current max_decisions stay.
The lazy registry allows Runtime inheritance without a constructor rewrite.
A shallow runtime fork must call _reset_legacy_snapshots() to get independent
handle ownership. This helper is internal, not an additional public tool.
"""
from collections import OrderedDict
import secrets


SOURCE_PROVENANCE = ({'family': 'v1', 'commit': '8f3d70f325ee7faf2a3f914b39aea0651b71edd2', 'path': 'research/jaxatari/scaffolds/common/runtime.py', 'sha256': 'defecc4f93cee5f41ce52e62f935cba86f057f7781f014cde8a7576c495e95e9', 'methods': ['clone', 'restore', 'release']}, {'family': 'v1-dense', 'commit': 'ddcadd376efe4cef80e6623c32183763a6ee36bf', 'path': 'research/jaxatari/scaffolds/common/runtime.py', 'sha256': 'defecc4f93cee5f41ce52e62f935cba86f057f7781f014cde8a7576c495e95e9', 'methods': ['clone', 'restore', 'release']}, {'family': 'v2', 'commit': 'fd157da1fd88b0b2d412b1f1da1df73304790334', 'path': 'research/jaxatari/scaffolds/common/runtime.py', 'sha256': 'defecc4f93cee5f41ce52e62f935cba86f057f7781f014cde8a7576c495e95e9', 'methods': ['clone', 'restore', 'release']})
SOURCE_ADAPTATIONS = (
    "Use shared Runtime._pack instead of historical Runtime._project for the "
    "same public sensor projection; RuntimeState.episode_step and _decode stay.",
    "Create the OrderedDict lazily; expose an internal reset helper so shallow "
    "Runtime forks can obtain independent handle ownership.",
)


class LegacySnapshots:
    max_snapshots = 256

    def _reset_legacy_snapshots(self):
        """Clear only this instance's registry, including after a shallow fork."""
        self._snapshots = OrderedDict()

    def _legacy_snapshot_registry(self):
        if not hasattr(self, "_snapshots"):
            self._reset_legacy_snapshots()
        return self._snapshots

    def clone(self):
        if not self.training:
            raise PermissionError("clone is unavailable during evaluation")
        if self._state is None:
            raise RuntimeError("reset before clone")
        snapshots = self._legacy_snapshot_registry()
        handle = secrets.token_hex(16)
        snapshots[handle] = (self._state, self._done)
        while len(snapshots) > self.max_snapshots:
            snapshots.popitem(last=False)
        return handle

    def restore(self, handle):
        if not self.training:
            raise PermissionError("restore is unavailable during evaluation")
        snapshots = self._legacy_snapshot_registry()
        if handle not in snapshots:
            raise KeyError("unknown or evicted snapshot")
        self._state, self._done = snapshots[handle]
        snapshots.move_to_end(handle)
        # Keep the source's single host-array transfer and public sensor decode.
        # Import lazily: importing this mixin does not initialize NumPy or JAX.
        import numpy as np
        packed = np.asarray(self._pack(self._state.native))
        return self._decode(packed, int(self._state.episode_step))

    def release(self, handle):
        if not self.training:
            raise PermissionError("snapshots are unavailable during evaluation")
        self._legacy_snapshot_registry().pop(handle, None)
