> Provenance and applicability: Retained concise manual paraphrase, not a full original booklet. Original-console claims are unverified hypotheses for this JAXAtari implementation. No prior policies, measured mechanics or run findings are included. Public action IDs are listed in CONDITIONS.md.

# Seaquest

The player commands a rescue submarine. The objective is to recover as many
treasure divers as possible while avoiding or destroying enemy submarines and
killer sharks before the submarine runs out of oxygen.

This is a concise paraphrase of the original Activision instructions:
<https://www.atariage.com/2600/manuals_old/seaquest.html>.

## Game play

The submarine moves vertically and horizontally. Moving left or right sets its
facing direction. The fire button launches torpedoes and may be held for
continuous fire. Divers are rescued by touching them. After retrieving a sixth
diver, surface to deliver the complete group.

Oxygen drains at a constant rate while underwater and is shown by a gauge at
the bottom of the screen. If it becomes critically low, only a short interval
remains to surface. Running out destroys the submarine and loses a carried
diver. Surfacing with fewer than six divers also loses one carried diver;
surfacing with no divers destroys the submarine. Colliding with anything other
than a diver is fatal.

The game becomes harder after completed rounds: sharks and enemy submarines
move faster. After the second completed group of six divers, an enemy patrol
submarine appears at the surface. The player's submarine cannot move while its
oxygen tank refills, so the surfacing location matters.

The player begins with one active and three reserve submarines. An extra
submarine is awarded for every 10,000 additional points, with at most six
reserves visible at once.

## Scoring

At the beginning, each destroyed shark or enemy submarine is worth 20 points.
Their value rises by 10 after every successful six-diver delivery, up to 90
points each. Rescued divers begin at 50 points each; their value rises by 50
after every successful delivery, up to 1,000 points each. Surfacing with six
divers also awards a bonus based on the oxygen remaining.

## Controls

The joystick moves in four directions and the fire button launches torpedoes.
The interface exposes all eighteen standard ALE joystick/fire combinations.
The original difficulty switch changes the continuous-fire rate; the target
environment uses its configured default difficulty.

These are game instructions, not a controller. Determine their operational
meaning through interaction.
