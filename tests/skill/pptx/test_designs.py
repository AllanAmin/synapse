"""Tests for skill/pptx/scripts/designs.

The designs are copied out of the repository before running so that react resolves to the same
copy react-icons uses, as it does in the sandbox.

Run with python-pptx installed and pptxgenjs, react-icons, react, react-dom and sharp on NODE_PATH:
    python -m pytest tests/skill/pptx/test_designs.py
"""
import json
import re
import shutil
import subprocess
import zipfile
from pathlib import Path

import pytest
from pptx import Presentation
from pptx.enum.shapes import PP_PLACEHOLDER

SOURCE = Path(__file__).resolve().parents[3] / 'skill' / 'pptx' / 'scripts' / 'designs'
PACKAGES = ['pptxgenjs', 'react-icons/lu', 'react', 'react-dom/server', 'sharp']

BUILD = """
const { create } = require(%s);
const d = create({ title: 'Sample deck', family: 'sidepanel', palette: 'forest' });
d.cover({ heading: 'A cover', subtitle: 'A subtitle', presenter: 'A presenter', icon: 'LuShield' });
d.points({ heading: 'First', items: [{ text: 'One point', icon: 'LuMail' }, 'Two points'] });
d.compare({ heading: 'Second',
  left: { label: 'Left', items: ['Alpha', 'Beta'] },
  right: { label: 'Right', items: ['Gamma', 'Delta'] } });
d.section({ heading: 'A section', number: 1, icon: 'NotARealIcon' });
d.steps({ heading: 'Third', items: [{ title: 'Go', detail: 'Do it' }, { title: 'Stop', detail: 'Rest' }] });
d.stats({ heading: 'Fourth', items: [{ value: '10%%', label: 'A label' }] });
d.table({ heading: 'Fifth', header: ['A', 'B'], rows: [['1', '2']] });
d.closing({ heading: 'Last', items: ['Done', 'Thanks'] });
d.save(%s).then(() => process.exit(0));
"""

OVER_BUDGET = """
const { create } = require(%s);
const d = create({ title: 'Sample deck', family: 'sidepanel' });
%s
"""


def node(script):
    if shutil.which('node') is None:
        pytest.skip('node is not installed')
    requires = ';'.join(f"require('{name}')" for name in PACKAGES)
    probe = subprocess.run(['node', '-e', requires], capture_output=True)
    if probe.returncode != 0:
        pytest.skip('design packages are not on NODE_PATH')
    return subprocess.run(['node', '-e', script], capture_output=True, text=True)


@pytest.fixture(scope='module')
def design(tmp_path_factory):
    target = tmp_path_factory.mktemp('run') / 'designs'
    shutil.copytree(SOURCE, target)
    return json.dumps((target / 'index.js.txt').as_posix())


@pytest.fixture(scope='module')
def deck(design, tmp_path_factory):
    path = tmp_path_factory.mktemp('deck') / 'deck.pptx'
    result = node(BUILD % (design, json.dumps(path.as_posix())))
    assert result.returncode == 0, result.stderr
    return Presentation(str(path))


def title_of(slide):
    return next(
        shape
        for shape in slide.placeholders
        if shape.placeholder_format.type == PP_PLACEHOLDER.TITLE
    )


def test_slide_is_wide(deck):
    assert deck.slide_width > 12000000
    assert deck.slide_width / deck.slide_height == pytest.approx(16 / 9, abs=0.01)


def test_every_slide_has_a_real_title(deck):
    assert all(title_of(slide).text for slide in deck.slides)


def test_shapes_stay_on_the_canvas(deck):
    for number, slide in enumerate(deck.slides, 1):
        for shape in slide.shapes:
            assert shape.left >= 0 and shape.top >= 0, f'slide {number}: {shape.name}'
            assert shape.left + shape.width <= deck.slide_width + 9525, f'slide {number}: {shape.name}'
            assert shape.top + shape.height <= deck.slide_height + 9525, f'slide {number}: {shape.name}'


def test_panel_changes_side(deck):
    slides = list(deck.slides)
    assert title_of(slides[1]).left < deck.slide_width / 2
    assert title_of(slides[4]).left > deck.slide_width / 2


def test_content_slides_carry_icons(deck):
    pictures = [sum(shape.shape_type == 13 for shape in slide.shapes) for slide in deck.slides]
    assert all(count >= 1 for count in pictures)


@pytest.mark.parametrize(
    'call, expected',
    [
        ("d.points({ heading: 'H', items: ['a','b','c','d','e'] });", 'needs 2-4 items'),
        ("d.points({ heading: 'H', items: ['a', 'word '.repeat(13)] });", 'limit is 12'),
        ("d.points({ heading: 'H', items: ['a', 'x'.repeat(71)] });", 'limit is 70'),
        ("d.points({ heading: 'x'.repeat(43), items: ['a','b'] });", 'limit is 42'),
        ("d.stats({ heading: 'H', items: [{ value: '1234567', label: 'a' }] });", 'limit is 6'),
        ("d.picture({ heading: 'H', path: 'x.png' });", 'alt text is required'),
    ],
)
def test_over_budget_content_is_rejected(design, call, expected):
    result = node(OVER_BUDGET % (design, call))
    assert result.returncode != 0
    assert expected in result.stderr


def test_unknown_palette_is_rejected(design):
    result = node("require(%s).create({ title: 'T', family: 'storybook', palette: 'nope' });" % design)
    assert result.returncode != 0
    assert 'Unknown palette' in result.stderr


def slide_signature(slide):
    return tuple(sorted((shape.left // 91440, shape.top // 91440, shape.width // 91440) for shape in slide.shapes))


@pytest.mark.parametrize('family', ['sidepanel', 'storybook', 'pattern', 'numbered', 'grid', 'report'])
def test_consecutive_slides_never_share_a_layout(design, family, tmp_path):
    path = tmp_path / 'deck.pptx'
    script = """
const { create } = require(%s);
const d = create({ title: 'T', family: %s });
const four = [1, 2, 3, 4].map((n) => ({ title: 'Point ' + n, text: 'A short line of text.' }));
const steps = [1, 2, 3].map((n) => ({ title: 'Step ' + n, detail: 'Do the next thing.' }));
d.points({ heading: 'One', items: four });
d.points({ heading: 'Two', items: four });
d.points({ heading: 'Three', items: four });
d.steps({ heading: 'Four', items: steps });
d.steps({ heading: 'Five', items: steps });
d.stats({ heading: 'Six', items: [{ value: '10', label: 'a' }, { value: '20', label: 'b' }] });
d.save(%s).then(() => process.exit(0));
""" % (design, json.dumps(family), json.dumps(path.as_posix()))
    result = node(script)
    assert result.returncode == 0, result.stderr
    signatures = [slide_signature(slide) for slide in Presentation(str(path)).slides]
    assert all(a != b for a, b in zip(signatures, signatures[1:]))
    if family != 'sidepanel':
        assert len(set(signatures[:3])) == 3


def test_layout_that_does_not_fit_leaves_no_half_built_slide(design, tmp_path):
    path = tmp_path / 'deck.pptx'
    script = """
const { create } = require(%s);
const d = create({ title: 'T', family: 'sidepanel' });
const four = [1, 2, 3, 4].map((n) => ({ title: 'Point ' + n, text: 'A short line.' }));
try { d.points({ heading: 'Hub', layout: 'hub', items: four }); } catch (error) { console.log('rejected'); }
d.points({ heading: 'Grid', items: four });
d.save(%s).then(() => process.exit(0));
""" % (design, json.dumps(path.as_posix()))
    result = node(script)
    assert result.returncode == 0, result.stderr
    assert 'rejected' in result.stdout
    assert len(Presentation(str(path)).slides) == 1


def test_forced_layout_must_fit(design):
    result = node(OVER_BUDGET.replace("family: 'sidepanel'", "family: 'grid'") % (design, "d.points({ heading: 'H', layout: 'hub', items: ['a', 'b'] });"))
    assert result.returncode != 0
    assert 'does not fit 2 items' in result.stderr


def test_deck_records_its_design_and_redesign_avoids_it(design, tmp_path):
    first = tmp_path / 'deck.pptx'
    script = """
const { create } = require(%s);
const d = create({ title: 'T', family: 'grid', palette: 'olive' });
d.points({ heading: 'One', items: ['a', 'b'] });
d.save(%s).then(() => {
  const all = ['sidepanel', 'storybook', 'pattern', 'numbered', 'report'].map((name) => 'synapse-design:' + name + '/x');
  const picks = new Set(Array.from({ length: 30 }, () => create({ title: 'T', avoid: ['synapse-design:grid/olive', ...all.slice(0, 4)] }).family));
  console.log([...picks].join(','));
  process.exit(0);
});
""" % (design, json.dumps(first.as_posix()))
    result = node(script)
    assert result.returncode == 0, result.stderr
    assert Presentation(str(first)).core_properties.subject == 'synapse-design:grid/olive'
    assert result.stdout.strip() == 'report'


@pytest.mark.parametrize('family', ['sidepanel', 'storybook', 'grid'])
def test_agenda_flow_quote_and_team_slides(design, family, tmp_path):
    path = tmp_path / 'deck.pptx'
    script = """
const { create } = require(%s);
const d = create({ title: 'T', family: %s });
d.agenda({ heading: 'Agenda', items: ['One', 'Two', 'Three', 'Four', 'Five'] });
d.flow({ heading: 'Flow', items: [{ title: 'A', text: 'First' }, { title: 'B', text: 'Second' }, { title: 'C', text: 'Third' }], result: 'Done' });
d.quote({ heading: 'Quote', quote: 'A short line worth repeating.', author: 'Someone', role: 'Somewhere', source: 'https://example.org/talk' });
d.team({ heading: 'Team', members: [{ name: 'Md. Al Amin', role: 'Lead' }, { name: 'Second Person' }] });
d.save(%s).then(() => process.exit(0));
""" % (design, json.dumps(family), json.dumps(path.as_posix()))
    result = node(script)
    assert result.returncode == 0, result.stderr
    slides = list(Presentation(str(path)).slides)
    assert len(slides) == 4
    texts = [' '.join(shape.text_frame.text for shape in slide.shapes if shape.has_text_frame) for slide in slides]
    assert 'Five' in texts[0] and 'Done' in texts[1] and 'Someone' in texts[2]
    assert 'Source: https://example.org/talk' in texts[2]
    assert 'AA' in texts[3] and 'SP' in texts[3]


@pytest.mark.parametrize(
    'call, expected',
    [
        ("d.agenda({ heading: 'H', items: ['a', 'b'] });", 'needs 3-8 items'),
        ("d.flow({ heading: 'H', items: [{ title: 'x'.repeat(25), text: 'a' }, 'b'] });", 'limit is 24'),
        ("d.quote({ heading: 'H', quote: 'x'.repeat(161) });", 'limit is 160'),
        ("d.team({ heading: 'H', members: Array(7).fill({ name: 'A' }) });", 'needs 2-6 items'),
        ("d.quote({ heading: 'H', quote: 'Words nobody said.', author: 'A Famous Person' });", 'needs a source'),
        ("d.team({ heading: 'H', members: [{ name: 'Md. Al Amin' }, { name: 'Team Member Two' }] });", 'looks like a placeholder'),
        ("d.team({ heading: 'H', members: [{ name: 'Person 1' }, { name: 'Person 2' }] });", 'looks like a placeholder'),
        ("d.team({ heading: 'H', members: [{ name: '[Name]' }, { name: 'John Doe' }] });", 'looks like a placeholder'),
    ],
)
def test_new_slide_limits_are_enforced(design, call, expected):
    result = node(OVER_BUDGET % (design, call))
    assert result.returncode != 0
    assert expected in result.stderr


def test_unknown_family_is_rejected(design):
    result = node("require(%s).create({ title: 'T', family: 'nope' });" % design)
    assert result.returncode != 0
    assert 'Unknown family' in result.stderr


def test_random_choice_reaches_every_family_and_palette(design):
    script = """
const { create, FAMILIES } = require(%s);
const total = Object.values(FAMILIES).flat().length;
const seen = new Set();
for (let i = 0; i < total; i += 1) {
  const chosen = create({ title: 'T', random: () => (i + 0.5) / total });
  seen.add(chosen.family + '/' + chosen.palette);
}
console.log(seen.size === total ? 'all' : 'missing ' + seen.size + '/' + total);
""" % design
    result = node(script)
    assert result.returncode == 0, result.stderr
    assert result.stdout.strip() == 'all'


TOPIC_PICKS = """
const { create } = require(%s);
const picks = new Set(Array.from({ length: 60 }, () => {
  const d = create(%s);
  return d.family + '/' + d.palette;
}));
console.log([...picks].sort().join(' '));
"""


def picks(design, options):
    result = node(TOPIC_PICKS % (design, options))
    assert result.returncode == 0, result.stderr
    return set(result.stdout.split())


def test_tech_topic_never_gets_a_culture_or_food_design(design):
    chosen = picks(design, "{ title: 'Importance of AI in the tech industry' }")
    assert chosen
    assert not any(pick.startswith('pattern/') for pick in chosen)
    assert not chosen & {'storybook/sunrise', 'storybook/blossom', 'sidepanel/maroon', 'grid/olive'}


def test_bold_style_stays_on_topic(design):
    chosen = picks(design, "{ title: 'Importance of AI in the tech industry', mood: 'bold colorful' }")
    assert {pick.split('/')[0] for pick in chosen} <= {'sidepanel', 'numbered'}


def test_bangla_topic_is_understood(design):
    chosen = picks(design, "{ title: 'জলবায়ু পরিবর্তন ও পরিবেশ' }")
    assert chosen <= {'sidepanel/lagoon', 'sidepanel/forest', 'storybook/meadow', 'pattern/jade', 'numbered/pine', 'grid/olive', 'report/emerald'}


def test_redesign_stays_on_topic_when_families_run_out(design):
    chosen = picks(design, "{ title: 'AI in the tech industry', avoid: ['sidepanel/indigo', 'numbered/midnight', 'grid/slate', 'report/sky', 'storybook/harbor'] }")
    assert not any(pick.startswith('pattern/') for pick in chosen)
    assert not chosen & {'sidepanel/indigo', 'numbered/midnight', 'grid/slate', 'report/sky', 'storybook/harbor'}


def test_families_share_one_content_plan(design, tmp_path):
    path = json.dumps((tmp_path / 'story.pptx').as_posix())
    script = """
const { create, FAMILIES } = require(%s);
const methods = Object.keys(FAMILIES).map((family) =>
  Object.keys(create({ title: 'T', family })).filter((key) => !['family', 'palette'].includes(key)).sort().join());
if (new Set(methods).size !== 1) throw new Error('method sets differ: ' + methods.join(' | '));
const d = create({ title: 'T', family: 'storybook' });
d.cover({ heading: 'A cover', icon: 'LuShield' });
d.points({ heading: 'First', items: ['One', 'Two'] });
d.steps({ heading: 'Second', items: [{ title: 'Go', detail: 'Do' }, { title: 'Stop', detail: 'Rest' }] });
d.save(%s).then(() => process.exit(0));
""" % (design, path)
    result = node(script)
    assert result.returncode == 0, result.stderr
    assert len(Presentation(str(tmp_path / 'story.pptx')).slides) == 3


def test_real_names_and_unattributed_quotes_are_accepted(design, tmp_path):
    path = tmp_path / 'deck.pptx'
    script = """
const { create } = require(%s);
const d = create({ title: 'T', family: 'grid' });
d.quote({ heading: 'Idea', quote: 'Build small, measure, then grow.' });
d.quote({ heading: 'User words', quote: 'Our students deserve better tools.', author: 'Head of IT', source: 'user' });
d.team({ heading: 'Team', members: [{ name: 'Md. Al Amin' }, { name: 'মোঃ রহিম উদ্দিন' }, { name: 'Membership Lead' }] });
d.save(%s).then(() => process.exit(0));
""" % (design, json.dumps(path.as_posix()))
    result = node(script)
    assert result.returncode == 0, result.stderr
    texts = [' '.join(shape.text_frame.text for shape in slide.shapes if shape.has_text_frame) for slide in Presentation(str(path)).slides]
    assert 'Source:' not in texts[1]
    assert 'Head of IT' in texts[1]


FINISH = """
const { create } = require(%s);
const d = create({ title: 'T', family: 'grid', palette: 'slate', animate: %s });
d.cover({ heading: %s, icon: 'LuCpu' });
d.points({ heading: %s, items: [%s, 'Second point'] });
d.save(%s).then(() => process.exit(0));
"""


def build_finished(design, tmp_path, animate, heading, item):
    path = tmp_path / 'deck.pptx'
    script = FINISH % (design, json.dumps(animate), json.dumps(heading), json.dumps(heading), json.dumps(item), json.dumps(path.as_posix()))
    result = node(script)
    assert result.returncode == 0, result.stderr
    with zipfile.ZipFile(path) as archive:
        return [archive.read(f'ppt/slides/slide{n}.xml').decode('utf8') for n in (1, 2)]


def test_bangla_text_gets_a_bangla_font_and_latin_keeps_its_own(design, tmp_path):
    cover, content = build_finished(design, tmp_path, False, 'প্রযুক্তি শিল্পে এআই', 'প্রথম পয়েন্ট')
    assert set(re.findall(r'<a:cs typeface="([^"]+)"', content)) == {'Nirmala UI'}
    assert 'Nirmala UI' not in re.findall(r'<a:latin typeface="([^"]+)"', content)
    assert '<p:timing' not in content


def test_english_deck_is_left_untouched(design, tmp_path):
    cover, content = build_finished(design, tmp_path, False, 'AI in tech', 'First point')
    assert 'Nirmala UI' not in content
    assert '<p:timing' not in content and '<p:transition' not in content


def test_animate_fades_in_exactly_the_content_shapes(design, tmp_path):
    cover, content = build_finished(design, tmp_path, True, 'AI in tech', 'First point')
    assert '<p:transition' in cover and '<p:timing' not in cover
    named = set(re.findall(r'<p:cNvPr id="(\d+)" name="syn-content"', content))
    targets = set(re.findall(r'<p:spTgt spid="(\d+)"/>', content))
    assert named and targets == named
    assert content.count('nodeType="clickEffect"') == 1
