# bankheist: manual

The game's own text (Atari 2600 *Bank Heist*, 20th Century Fox, 1983),
condensed from the instruction booklet. Approximate about geometry and timing;
the numbers below are the booklet's own.

## The goal

> Your goal is to rob as many Banks as possible before running out of Getaway
> Cars.

You drive the Getaway Car through a town laid out as a maze, robbing banks and
staying away from the cops.

## Controls

Push the joystick forward, back, left or right to drive. The button releases a
stick of dynamite from the car's tailpipe.

## Getaway Cars

You start with four spare cars. You lose one by running out of gas, by
crashing into a cop car, or by blowing yourself up with your own dynamite. The
game ends when the spares are gone.

You are awarded a bonus car for robbing nine or more banks in a town.

## Gas

The gas tank is drawn in the upper left; the red level falls as you drive, and
dropping dynamite costs gas too. Running out costs a car. The car flashes when
the tank is low.

The bar to the right of the tank is how much a refill would give you. A white
pointer means you refill to that level on leaving town; a red pointer means no
refill. Rob nine or more banks and you get a full tank when you leave.

## Banks and cops

- Drive over a bank to rob it.
- **Every robbery puts one more cop car in the town** — up to three — and every
  cop you disable puts one more bank in the town.
- Cop cars cannot make U-turns.
- Dynamite is dropped behind you; the timing is the whole trick.

## Scoring

| Bank, in the order robbed | 1st | 2nd | 3rd | 4th | 5th | 6th | 7th | 8th | 9th |
|---|---|---|---|---|---|---|---|---|---|
| Value | $10 | $20 | $30 | $40 | $50 | $60 | $70 | $80 | $90 |

| Cop car destroyed, by how many are chasing | 1 | 2 | 3 |
|---|---|---|---|
| Value | $10 | $30 | $50 |

Leaving a town after robbing nine or more banks pays a bonus. On level 1 the
four towns pay $93, $186, $279 and $372; each later level adds $372.

## The town

Four towns to a level, eight levels. Three edges of a town are wrap-around
passageways. The upper-right passageway takes you to the next town, and you
cannot come back.

## The booklet's own tips

> Use the wrap-around passageways to evade the cops.
>
> Cop cars cannot make U-turns — get behind one and follow it.

## Difficulty switches

The left switch picks smart cops (always find you) or dumb cops (a set
pattern); the right switch picks a random or a set bank order. ALE exposes
these as the ROM's difficulty setting and this environment does not touch it —
it runs the default.
