# Presentation design templates

New decks from the Presentation Assistant were hand-drawn by the model with `pptxgenjs`, so every
deck came out with a similar look and repeated layouts. This change adds a set of design templates
to the pptx skill. The model writes the slide content through one API, and the template places
every shape, picks a design that suits the topic, and varies the layout from slide to slide.

## How it is wired

- **Skill files.** Everything under `skill/` is read once when the backend starts
  (`initializeDeploymentSkills` in `api/server/index.js`) and copied into the code sandbox at
  `/mnt/data/skills/pptx/`. A change to the skill needs a backend restart.
- **Agent instructions.** `config/phase-one-office-agents.yaml` is not read at runtime; it is written
  to the database by `node config/sync-office-agents.js --apply`. A change to the YAML needs that
  sync.
- The template files end in `.js.txt` because the sandbox deletes `.js` files between calls;
  `node` runs them as normal scripts.

## Files

| File | Purpose |
|---|---|
| `skill/pptx/scripts/designs/index.js.txt` | Entry point: `create()` picks the design and palette, and returns the slide API |
| `skill/pptx/scripts/designs/fit.js.txt` | Matches a design to the deck topic and an optional mood |
| `skill/pptx/scripts/designs/kit.js.txt` | Shared slide content (points, steps, stats, chart, table, ...) and layout rotation |
| `skill/pptx/scripts/designs/base.js.txt` | Shared helpers: text limits, icons, image cropping, deck setup |
| `skill/pptx/scripts/designs/sidepanel.js.txt` | Side Panel design |
| `skill/pptx/scripts/designs/storybook.js.txt` | Storybook design (picture-led, pastel) |
| `skill/pptx/scripts/designs/pattern.js.txt` | Pattern design |
| `skill/pptx/scripts/designs/numbered.js.txt` | Numbered design |
| `skill/pptx/scripts/designs/grid.js.txt` | Grid design |
| `skill/pptx/scripts/designs/report.js.txt` | Report design |
| `skill/pptx/SKILL.md` | New "Design templates" section; new decks start from the templates |
| `config/phase-one-office-agents.yaml` | Presentation Assistant only: use the templates; save redesigns as new versions |
| `tests/skill/pptx/test_designs.py` | Tests (outside `skill/`, so they are not copied to the sandbox) |

No application code (`api/`, `packages/`, `client/`), database schema, Docker image or other agent
is changed.

## Behaviour

- **Six designs, 28 colour sets:** Side Panel, Storybook, Pattern, Numbered, Grid and Report. All
  take the same content calls, so the same content can be rendered in any design.
- **Eleven slide types:** cover, section, points, definition, compare, steps, stats, chart, table,
  picture and closing.
- **Design chosen by topic.** Each design and palette is tagged with subjects (technology, business,
  science, health, environment, education, culture, research, society, food). The topic is read
  from English and Bangla keywords, and a design is picked at random among those that fit. A
  requested mood (bold, calm, formal, playful) narrows the choice but never pulls in a design that
  clashes with the topic.
- **Layouts vary per slide.** Points, steps, stats and compare each have several arrangements
  (cards, 2x2 grid, one large plus two small cards, hub, icon strip, rows, timeline, ladder, open
  numbers, "VS"). Each call takes the arrangement the deck has used least, never repeats the
  previous slide's, and skips arrangements that do not fit the available width.
- **Text limits.** Every slot has word and character limits. Content over a limit throws an error
  that names the field, so the model shortens it or splits the slide instead of overflowing.
- **Versions.** Each deck records its design in its document subject (`synapse-design:grid/olive`).
  A redesign reads the earlier decks' subjects and passes them to `avoid`, so it gets a different
  design, and is saved as `deck_v2.pptx`, `deck_v3.pptx` instead of overwriting the earlier file.
- **Fallback.** If the templates cannot load, the model writes a `pptxgenjs` deck by hand as before.

## Testing

The tests need `pptxgenjs`, `react-icons`, `react`, `react-dom` and `sharp` on `NODE_PATH`, and
`python-pptx` and `pytest` for Python:

```bash
python -m pytest tests/skill/pptx/test_designs.py
```

They cover text limits, layout rotation, topic matching, versioning and the design metadata.

## Deploying

1. Restart the backend so the skill files are reloaded.
2. Run `node config/sync-office-agents.js --apply` with the usual `--group` or `--public` options,
   so the Presentation Assistant gets the new instructions.

## Rolling back

Restore the two changed files, then restart and sync again:

```bash
git checkout <commit before this change> -- skill/pptx/SKILL.md config/phase-one-office-agents.yaml
```

The `designs/` folder can stay; nothing uses it once `SKILL.md` no longer mentions it. To remove the
change completely, revert its commits instead.

## Known limits

- The sandbox must provide `pptxgenjs`, `react-icons`, `react`, `react-dom` and `sharp`. An unknown
  icon name falls back to a generic icon.
- `check_layout.py` measures text with the deck's fonts; on a machine without those fonts its
  overflow check is approximate. The templates were also checked by rendering in PowerPoint.
