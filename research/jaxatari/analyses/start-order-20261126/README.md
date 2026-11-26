# Start order: FIRE before or after the NOOPs (26 November 2026)

## Question

The usual Atari start (Baselines' `NoopResetEnv` then `FireResetEnv`, and
JAXtari's `AtariWrapper` with `first_fire`) runs the random NOOPs first and
presses FIRE afterwards. In a game that waits for a press before it starts, the
NOOPs then fall on a paused screen. Does that make the NOOP start useless, and
which of our games wait for FIRE?

## Method

`start_order.py`: for each game, three reset keys and k = 0..30, the start is
k NOOPs (`noops`), k NOOPs then FIRE (`noops_fire`, the usual order) or FIRE then
k NOOPs (`fire_noops`, ours). A fixed pseudo-random action sequence (600 native
frames, four frames per action) follows. The count of distinct outcomes (final
observation and return) over the 31 values of k measures how much the NOOP
count changes the episode: 1 means not at all. No sticky actions.

The fixed action sequence stands in for a policy; a real policy reacts to what it
sees and could spread more or less.

## Result

Distinct outcomes over k = 0..30 (`noops` / `noops_fire` / `fire_noops`), the same
for all three keys unless a range is given:

| Game | jaxtari-v1 | jaxatari |
|---|---|---|
| Asterix | 31 / 31 / 31 | 31 / 31 / 31 |
| Donkey Kong | **1 / 1 / 16** | **1 / 1 / 16** |
| Frostbite | 3 / 3 / 3 | 3 / 3 / 3 |
| Kangaroo | 12 / 12 / 12 | 12 / 12 / 12 |
| King Kong | 17–18 each | 17–18 each |
| Montezuma's Revenge | 26 / 30 / 28 | not supported there |
| Ms. Pac-Man | 22–31 each | 30–31 each |
| Pong | 25 / 26 / 26 | 25 / 26 / 26 |
| Seaquest | 20–25 each | 8–9 each |

- Donkey Kong is the only one of our games that waits for FIRE. Its state
  barely changes under NOOPs (two distinct states over 31 frames), and with the
  NOOPs before FIRE every k gives the same episode: the usual order turns the
  random start into a fixed one. With FIRE first, the NOOP count gives 16
  distinct episodes (the game appears to update every other frame).
- In every other game the order makes no or almost no difference, so the start
  press stays limited to Donkey Kong. Pong and King Kong show the same screen
  throughout the NOOPs but keep a running hidden state, so their starts still
  differ.
- Independent of FIRE, the NOOP start gives little variety in Frostbite (3
  outcomes) and on the old simulator's Seaquest (8–9).
- Start reward: none in the first 31 frames, except Ms. Pac-Man on the old
  simulator, which scores 40 during the NOOPs. The wrapper does not report start
  reward; the policy return never included it.
