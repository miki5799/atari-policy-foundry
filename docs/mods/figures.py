"""Render the figures in docs/mods: python docs/mods/figures.py [NAME ...]

Every panel of a figure is one episode of the same game, seed and scripted actions
through the harness Runtime (no startup NOOPs, no sticky actions), so panels differ
only by their mods. Where a panel's frame differs from the first panel's, a solid box
marks what the panel shows there and a dashed box what only the first panel shows
there (something moved away or removed). A trail panel overlays a window of frames, older ones fainter. Episodes are cached in
$TMPDIR/apf-mod-figures, one process each."""
import hashlib, json, os, subprocess, sys, tempfile
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
CACHE = Path(tempfile.gettempdir()) / 'apf-mod-figures'
SCALE = 3
SEED = 0
SEAQUEST = 'DOWN*12,NOOP*400'
HOP = ','.join(['DOWN*1,NOOP*10'] * 4 + ['UP*1,NOOP*10'] * 4)

# name: game, script, decisions, panels (None is the unmodified game), and either
# frame (one decision, or 'max:a-b' for where panels 0 and 1 differ most) or
# trail (first, last, step, y0, y1): frames overlaid in rows [y0, y1), the score and
# other displays from the last frame. box: mark differences inside rows [y0, y1).
FIGURES = {
    'seaquest/lanes': dict(game='seaquest', script=SEAQUEST, decisions=100, frame=90, box=(46, 160),
                           panels=[None, 'shift_lanes', 'inverted_lanes', 'random_spawns']),
    'seaquest/speed': dict(game='seaquest', script=SEAQUEST, decisions=115, trail=(70, 115, 3, 40, 165),
                           panels=['slower_enemies', None, 'faster_enemies']),
    'seaquest/torpedoes': dict(game='seaquest', script=SEAQUEST, decisions=300, frame='max:255-300',
                               box=(46, 160), panels=[None, 'no_enemy_torpedoes']),
    'seaquest/tiny_divers': dict(game='seaquest', script=SEAQUEST, decisions=120, frame='max:60-120',
                                 box=(46, 160), panels=[None, 'tiny_divers']),
    'frostbite/igloo': dict(game='frostbite', script=HOP, decisions=300, frame=300, box=(40, 80),
                            panels=[None, 'left_igloo']),
    'frostbite/ice': dict(game='frostbite', script='NOOP*1', decisions=80, trail=(0, 80, 4, 40, 195),
                          panels=[None, 'static_aligned_ice', 'static_misaligned_ice']),
    'frostbite/enemies': dict(game='frostbite', script='NOOP*1', decisions=80, frame=40, box=(40, 185),
                              panels=[None, 'no_enemies', 'early_bear']),
    'kangaroo/ladders': dict(game='kangaroo', script='NOOP*1', decisions=1, frame=0, box=(20, 180),
                             panels=[None, 'invert_ladders', 'center_ladders', 'four_ladders']),
    'kangaroo/start': dict(game='kangaroo', script='NOOP*1', decisions=1, frame=0, box=(20, 180),
                           panels=[None, 'spawn_on_second_floor']),
    'kangaroo/no_monkey': dict(game='kangaroo', script='NOOP*1', decisions=150, frame='max:60-150',
                               box=(20, 180), panels=[None, 'no_monkey']),
    'kangaroo/lethal_flame': dict(game='kangaroo', script='NOOP*1', decisions=1, frame=0, box=(20, 180),
                                  panels=[None, 'lethal_flame']),
    'donkeykong/ladders': dict(game='donkeykong', script='NOOP*1', decisions=1, frame=0, box=(30, 200),
                               panels=[None, 'shifted_ladders', 'center_ladders']),
    'donkeykong/start': dict(game='donkeykong', script='NOOP*1', decisions=1, frame=0, box=(30, 200),
                             panels=[None, 'start_top_platform']),
    'donkeykong/barrels': dict(game='donkeykong', script='NOOP*1', decisions=150, trail=(30, 150, 2, 30, 210),
                               panels=[None, 'aggressive_barrels', 'no_barrels']),
    'mspacman/mazes': dict(game='mspacman', script='NOOP*1', decisions=1, frame=0,
                           panels=[None, 'set_maze_2', 'set_maze_3', 'set_maze_4']),
    'mspacman/ghosts': dict(game='mspacman', script='NOOP*1', decisions=200, trail=(100, 200, 2, 0, 182),
                            panels=[None, 'no_start_delay', 'only_2_ghost', 'random_ghost_navigation']),
    'montezumarevenge/start': dict(game='montezumarevenge', script='NOOP*1', decisions=1, frame=0,
                                   panels=[None, 'start']),
    'montezumarevenge/skull': dict(game='montezumarevenge', script='NOOP*1', decisions=60, trail=(2, 60, 2, 40, 210),
                                   panels=[None, 'center_bouncing_skull', 'no_enemies']),
    'montezumarevenge/fast_player': dict(game='montezumarevenge', script='DOWN*1', decisions=8, frame=4, box=(40, 190),
                                         panels=[None, 'fast_player']),
}


def capture(game, script, decisions, mod):
    """One episode in this process: frames (decisions + 1, 210, 160, 3)."""
    from jaxatari_harness.configuration import startup_protocol
    from jaxatari_harness.environments.runtime import Runtime
    rt = Runtime(game, mods=[mod] if mod else None, startup=startup_protocol(game, 'none'),
                 sticky_probability=0.0, max_decisions=None)
    render = rt._env.render
    rt.reset(SEED)
    frames = [np.asarray(render(rt._state.atari.env_state))]
    actions = [name for part in script.split(',') for name, k in [part.split('*')] for _ in range(int(k))]
    for i in range(decisions):
        if rt.step(actions[i % len(actions)])['terminated']:
            break
        frames.append(np.asarray(render(rt._state.atari.env_state)))
    return np.stack(frames)


def episode(game, script, decisions, mod):
    key = json.dumps([game, SEED, script, decisions, mod])
    path = CACHE / (hashlib.sha1(key.encode()).hexdigest()[:16] + '.npy')
    if not path.exists():
        CACHE.mkdir(exist_ok=True)
        env = dict(os.environ, PYTHONPATH=str(ROOT / 'src'))
        subprocess.run([sys.executable, __file__, '--capture', key, str(path)], check=True, env=env)
    return np.load(path)


def at(frames, i):
    return frames[min(i, len(frames) - 1)]


def trail(frames, first, last, step, y0, y1):
    window = frames[first:last + 1:step, y0:y1].astype(np.float32)
    background = np.median(window, axis=0)
    out = background.copy()
    for k, frame in enumerate(window):
        moving = (frame != background).any(-1)
        alpha = 0.2 + 0.8 * (k + 1) / len(window)
        out[moving] = alpha * frame[moving] + (1 - alpha) * out[moving]
    image = at(frames, last).copy()
    image[y0:y1] = out.astype(np.uint8)
    return image


def background(frame, rows):
    colors, counts = np.unique(frame[rows[0]:rows[1]].reshape(-1, 3), axis=0, return_counts=True)
    return colors[counts.argmax()]


def boxes(a, b, rows):
    """Boxes (x0, y0, x1, y1, shown) around differences of b from a; shown: b has an
    object there, a colour its surroundings in b lack or more non-background pixels
    than a."""
    from scipy import ndimage
    mask = (a != b).any(-1)
    mask[:rows[0]] = mask[rows[1]:] = False
    labels, _ = ndimage.label(ndimage.binary_dilation(mask, iterations=3))
    in_a, in_b = (mask & (f != background(f, rows)).any(-1) for f in (a, b))
    found = []
    for n, s in enumerate(ndimage.find_objects(labels), 1):
        region = labels[s] == n
        changed, ring = region & mask[s], region & ~mask[s]
        scenery = {tuple(c) for c in b[s][ring]}
        shown = (any(tuple(c) not in scenery for c in b[s][changed])
                 or in_b[s][region].sum() > in_a[s][region].sum())
        found.append((s[1].start + 1, s[0].start + 1, s[1].stop - 1, s[0].stop - 1, shown))
    return found


def rectangle(draw, box, solid):
    if solid:
        draw.rectangle(box, outline='black', width=6)
        draw.rectangle(box, outline='white', width=2)
        return
    x0, y0, x1, y1 = box
    for (a, b) in [((x0, y0), (x1, y0)), ((x1, y0), (x1, y1)), ((x1, y1), (x0, y1)), ((x0, y1), (x0, y0))]:
        length = max(abs(b[0] - a[0]), abs(b[1] - a[1]))
        for s in range(0, length, 12):
            e = min(s + 6, length)
            p = (a[0] + (b[0] - a[0]) * s / length, a[1] + (b[1] - a[1]) * s / length)
            q = (a[0] + (b[0] - a[0]) * e / length, a[1] + (b[1] - a[1]) * e / length)
            draw.line([p, q], fill='black', width=6)
            draw.line([p, q], fill='white', width=2)


def font(size):
    from PIL import ImageFont
    for path in ('/System/Library/Fonts/Menlo.ttc', '/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf'):
        if os.path.exists(path):
            return ImageFont.truetype(path, size)
    return ImageFont.load_default(size)


def figure(name, spec):
    from PIL import Image, ImageDraw
    runs = [episode(spec['game'], spec['script'], spec['decisions'], mod) for mod in spec['panels']]
    if 'trail' in spec:
        images = [trail(frames, *spec['trail']) for frames in runs]
    else:
        frame = spec['frame']
        if isinstance(frame, str):
            a, b = map(int, frame[4:].split('-'))
            rows = spec.get('box', (0, 210))
            frame = max(range(a, b + 1), key=lambda i: (at(runs[0], i) != at(runs[1], i))[rows[0]:rows[1]].any(-1).sum())
        images = [at(frames, frame) for frames in runs]
    label_h, gap = 34, 12
    w, h = 160 * SCALE, 210 * SCALE
    sheet = Image.new('RGB', (len(images) * w + (len(images) - 1) * gap, label_h + h), 'white')
    draw = ImageDraw.Draw(sheet)
    text = font(20)
    for i, (mod, image) in enumerate(zip(spec['panels'], images)):
        x = i * (w + gap)
        sheet.paste(Image.fromarray(image).resize((w, h), Image.NEAREST), (x, label_h))
        draw.text((x + w // 2, label_h // 2), mod or 'unmodified', fill='black', font=text, anchor='mm')
        if 'box' in spec and i > 0:
            for x0, y0, x1, y1, shown in boxes(images[0], image, spec['box']):
                r = (x + x0 * SCALE - 4, label_h + y0 * SCALE - 4, x + x1 * SCALE + 4, label_h + y1 * SCALE + 4)
                rectangle(draw, r, shown)
    out = HERE / (name + '.png')
    out.parent.mkdir(exist_ok=True)
    sheet.quantize(colors=128, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE).save(out, optimize=True)
    print(out.relative_to(ROOT), 'frame' if 'frame' in spec else 'trail', spec.get('frame', spec.get('trail')))


if __name__ == '__main__':
    if sys.argv[1:2] == ['--capture']:
        game, _, script, decisions, mod = json.loads(sys.argv[2])
        np.save(sys.argv[3], capture(game, script, decisions, mod))
    else:
        for name in sys.argv[1:] or FIGURES:
            figure(name, FIGURES[name])
