"""Development start selection and ownership."""
from dataclasses import dataclass


class PanelError(ValueError):
    pass


def _starts(values):
    if (not isinstance(values, list) or not values
            or any(type(seed) is not int or not 0 <= seed < 2**32 for seed in values)
            or len(set(values)) != len(values)):
        raise PanelError('expected distinct start IDs')
    return tuple(values)


@dataclass(frozen=True)
class PanelSelection:
    kind: str
    name: str
    seeds: tuple[int, ...]
    pending_count: int = 0

    @property
    def count(self):
        return self.pending_count or len(self.seeds)


class DevelopmentPanels:
    def __init__(self, config):
        self.fresh = config == {'fresh': True}
        if not self.fresh and (not isinstance(config, dict) or 'train' not in config
                               or set(config) - {'train', 'validation'}):
            raise PanelError('development starts require fresh draws or fixed Train and optional Validation')
        self.reusable = () if self.fresh else _starts(config['train'])
        self.protected = {'validation': tuple(_starts(panel) for panel in config['validation'])} if config.get('validation') else {}
        if len(self.all_seeds()) != len(self.reusable) + sum(map(len, self.protected.get('validation', ()))):
            raise PanelError('development starts must be disjoint')
        self.used = {kind: 0 for kind in self.protected}

    def preview(self, kind=None, seeds=None):
        if self.fresh:
            if kind != 'fresh' or type(seeds) is not int or not 1 <= seeds <= 100_000:
                raise PanelError('specify a fresh episode count from 1 to 100000')
            return PanelSelection('fresh', 'fresh', (), pending_count=seeds)
        if kind in (None, 'train'):
            if seeds is None:
                raise PanelError('select explicit Train start IDs or all')
            selected = self.reusable if seeds == 'all' else _starts(seeds)
            if not set(selected).issubset(self.reusable):
                raise PanelError('select starts from the declared Train pool')
            return PanelSelection('train', 'train', selected)
        if kind != 'validation' or kind not in self.protected:
            raise PanelError('unavailable development role')
        if seeds is not None:
            raise PanelError('Validation uses the next private panel; omit Train start IDs')
        index = self.used[kind]
        if index >= len(self.protected[kind]):
            raise PanelError('no unused Validation panel remains')
        return PanelSelection(kind, f'validation-{index + 1}', self.protected[kind][index])

    def claim(self, kind=None, seeds=None):
        selection = self.preview(kind, seeds)
        if selection.kind == 'validation':
            self.used['validation'] += 1
        return selection

    def snapshot(self):
        if self.fresh:
            return {'fresh': {'reusable': False}}
        return {'train': {'seeds': list(self.reusable), 'reusable': True},
                **{kind: {'folds_total': len(groups), 'folds_consumed': self.used[kind],
                          'folds_remaining': len(groups) - self.used[kind]}
                   for kind, groups in self.protected.items()}}

    def all_seeds(self):
        return frozenset(self.reusable).union(
            seed for groups in self.protected.values() for group in groups for seed in group)
