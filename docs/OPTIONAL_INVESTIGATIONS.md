# Optional investigations

A collection of ideas about the conditions under which a learner develops policies.
These are not research questions in the narrow sense, not a task list and not a
schedule; none of them is commissioned or a prerequisite for further development.
Whoever takes up an idea defines the comparison and its analysis only then. All
results so far are exploratory. Some historical reports describe limited controlled
policy interventions (`docs/EXPLORATORY_LESSONS.md`), but none establishes a replicated
controlled effect of learner conditions, so they do not justify a controlled comparison
of the conditions here.

The ideas use the axes of the framework (see [recipes](framework/02-rezepte.md));
the field names are given in parentheses. The collection is coordinator knowledge,
not input for independent learners.

## Which goal does the learner get?

Return up to the natural end of the game, or return within a fixed frame horizon
(`objective`)? Short horizons could favor early points, while survival and
investment in later phases would be weighted differently. These are possible
effects, not established results.

A comparison would be interesting with the same game, model, tool access, budget
and start distribution. The learning instruction and the actual scoring should be
named explicitly: changing only the wording is a different investigation from also
changing the operational goal. A technical abort never counts as a complete
episode return. Differences could depend strongly on the game.

## Does asynchronous testing change learning?

Learners with free interaction test asynchronously by default; `tests.mode: sync` remains as an
ablation. Policy-test conditions are always synchronous. How do continuing work
during tests, overlapping jobs, partial feedback and abort change the search
strategy? More throughput within the same time budget can itself be an effect;
consider the frame budget and the time budget separately. A general improvement
from async is not established.

## Fixed or freely chosen test horizons?

The test horizon (`tests.frames`) defaults to `"chosen"`: the learner chooses the length
of each test. A fixed native-frame horizon can be configured instead. The external
controlled search is fixed at 100,000 frames (`controllers/search_contracts.py`).

Fixed horizons make candidate comparison and cost planning easier. Free choice
allows short preliminary checks and longer tests of promising policies, but it
changes the experimental possibilities. With the same total budget, the following
would be interesting: depth of revision, reaching later game phases and final
quality. Consider the test horizon, the learning budget and the evaluation horizon
separately.

## Fixed or fresh learning starts?

Only reusable Train starts (`starts.mode: fixed`) compared with a sequence of freshly
drawn episodes (`fresh`), optionally with one-time Validation panels. Questions:
transferability to new starts, frame consumption, changed search strategy, benefit
when native variation is low. Related: a single fixed start compared with several
starts at the same frame budget and the same independent evaluation.

## Robustness to game modifications

Does learning under native randomness and fresh starts improve transfer to modified
games? Evaluation accepts evaluation-only game modifications (`mods`), but not an
arbitrary `upstream_commit`: a policy is evaluated on the simulator commit it learned
with (`assessments.py:63`). Transfer across simulator versions is therefore an open,
unsupported question. Neither fresh seeds nor stochastic training alone establish
robustness. An investigation would have to define the change to the game conditions
itself and freeze it unchanged.

## Amount of feedback

`blind`, `scalar` or `trajectory` (`feedback`) with otherwise identical experimental
possibilities. The exact comparison of the returned fields is an open detail
question.

## How does information presentation affect agent performance?

How do summaries, page division, order, access to details and highlighted events
change investigation behavior and the quality of the policies? The same accessible
body of information can be usable to different degrees. Presentation, additional
information offered and substantive analysis by helpers (for example policy
comparisons) are separate axes.

A comparison would keep the model, tools, information access, starts and budgets
the same and vary only the presentation. Besides policy quality, context and token
use, lookup effort and the situations examined would be of interest. Time and
context costs can be part of the effect; an advantage of compact presentation is
not assumed. Related: the journal (`journal`) and the optional OpenCode snapshot
(`learner.context_view`).

## Policy scaffold based on a cognitive architecture

A named structure of perception, memory, reasoning and action as orientation for the
policy-generating agent: a raw `observation` is processed together with memory into
a `Perception`, on which the action decision then works. This is meant to suggest
decomposition and suitable representations without providing private game
information.

Does such a scaffold help with traceable decomposition and better policies, or does
it restrict helpful solutions? Mere naming and prescribed processing steps are
different conditions. The shared policy contract (`make_policy()` or `Policy()`,
`act(observation)`, optional `reset()`) remains unchanged.
