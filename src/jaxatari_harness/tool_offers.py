"""The public learning operations. Neither a backend nor a prompt grants access."""

# `none` has no learning operation but submission (L0); `interactive` adds sessions, checkpoints and
# broker-side rollouts of a policy source to synchronous policy tests (C/D).
OFFERS = ('policy-tests', 'free', 'classic', 'instruments', 'hypotheses', 'interactive', 'none')
SESSIONS = ('open', 'limits', 'reset', 'observe', 'steps', 'history', 'close')
CHECKPOINTS = ('clone', 'restore', 'release')
JOURNAL = ('declare', 'result', 'context')


def operations(contract):
    if contract['controller'] == 'controlled-search':
        # The controller, not a learner, submits candidates; the generator has no tools.
        return {'status': (None,), 'evaluation': ('submit', 'result', 'cancel')}
    offer = contract['tools']
    rpc = {'status': (None,), 'finish': (None,)}
    if offer == 'none':
        return rpc
    if contract['test_mode'] == 'sync':
        rpc['evaluate'] = (None,)
    if offer == 'policy-tests':
        if contract['feedback'] == 'trajectory':
            rpc['experiment'] = ('history',)
        return rpc
    rpc['experiment'] = SESSIONS
    if contract['test_mode'] == 'async':
        rpc['evaluation'] = ('submit', 'result', 'cancel')
    if offer in ('classic', 'instruments', 'hypotheses', 'interactive'):
        rpc['experiment'] += CHECKPOINTS
        if offer == 'interactive':
            rpc['experiment'] += ('rollout',)
        if contract['panels'].get('fresh'):
            rpc['experiment'] += ('repeat',)
    if contract['journal'] == 'structured':
        rpc['research'] = JOURNAL
    return rpc
