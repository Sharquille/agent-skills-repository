import ast
import contextlib
import importlib.util
import io
import hashlib
import json
import shutil
import subprocess
import sys
import tempfile
import time
import unittest
import unittest.mock
import zipfile
from pathlib import Path
from unittest.mock import patch

SCRIPTS = Path(__file__).resolve().parents[1] / 'scripts'


def load(name):
    spec = importlib.util.spec_from_file_location(name, SCRIPTS / (name + '.py'))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


validate = load('validate_kit')
pptx = load('extract_pptx')
sync = load('sync_skill')
scaffold = load('new_section')
notebook = load('build_section_pdf')
new_kit = load('new_kit')  # imports validate_kit, which the line above puts on the path
svgfig = load('svg_figure')
scene = load('svg_scene')
checker = load('check_figures')
review = load('review_brief')
audit = load('audit_rewrite')


class KitTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.kit = Path(self.temp.name)
        self.section = self.kit / 'Chapter-01' / '1.1'
        self.section.mkdir(parents=True)
        (self.kit / 'overall-flow.mmd').write_text('flowchart LR\n S --> CH1_1\n')

    def test_extract_core_rejects_empty(self):
        with self.assertRaisesRegex(ValueError, 'no Core'):
            notebook.extract_core('# 1.1 Retrieval\nOnly questions\n')

    def test_kit_contract_requires_week_on_state(self):
        self.fill_live_contract()
        (self.section / 'state.json').write_text(json.dumps({'status': 'ready'}))
        errors = '\n'.join(validate.check_kit(self.kit))
        self.assertIn('positive integer week', errors)

    def test_relative_source_links(self):
        sources = self.kit / 'SOURCES.md'
        (self.kit / 'A B.pptx').write_text('fixture')
        sources.write_text('[slide](A%20B.pptx) [missing](../missing.ppt) [web](https://example.com)')
        self.assertEqual(validate.missing_links(sources), ['../missing.ppt'])

    def test_kit_contract_catches_missing_hub_and_pending(self):
        (self.kit / 'ocr-S001.pending.txt').write_text('')
        errors = '\n'.join(validate.check_kit(self.kit))
        self.assertIn('Missing hub.json', errors)
        self.assertIn('Leftover pending OCR', errors)
        self.assertIn('missing ledger.md', errors)

    def test_kit_contract_rejects_statistics_prefix_on_it_course(self):
        course = Path(self.temp.name)
        kit = course / 'IT-100' / 'Chapter-Kits'
        kit.mkdir(parents=True)
        (kit / 'hub.json').write_text(json.dumps({
            'title': 'Wrong', 'prefix': 'Statistics'}))
        errors = '\n'.join(validate.check_kit(kit))
        self.assertIn('belongs to MA-235', errors)

    def test_practice_bank_requires_source_outcomes_and_explanatory_answers(self):
        practice = self.section / 'Practice.md'
        plan = self.section / 'practice-plan.md'
        practice.write_text(
            '> [!question]- Q01. First decision?\n'
            '> **Answer:** One. **Why:** Source reason. **Review:** Core 1.\n'
            '> [!question]- Q02. Second decision?\n'
            '> **Answer:** Two. **Why:** Source reason. **Review:** Core 2.\n'
            '> [!question]- Q03. Varied second decision?\n'
            '> **Answer:** Two. **Why:** New context. **Review:** Core 2.\n')
        plan.write_text(
            'Q_min = A + H = 2 + 1 = 3\n'
            '| Outcome | Core/source anchor | Learner decision | Extra reason | Primary | Varied extra |\n'
            '| --- | --- | --- | --- | --- | --- |\n'
            '| 1 | Core 1 | Decide one | — | Q01 | — |\n'
            '| 2 | Core 2 | Decide two | Contrast | Q02 | Q03 |\n')
        self.assertEqual(validate.check_practice(practice, plan), [])
        practice.write_text(practice.read_text().replace('Q03. Varied', 'Q04. Varied')
                            .replace('**Why:** New context. ', ''))
        errors = '\n'.join(validate.check_practice(practice, plan))
        self.assertIn('question IDs must be consecutive', errors)
        self.assertIn('Q04 needs **Why:**', errors)
        self.assertIn('map each question ID exactly once', errors)

    def test_practice_items_ask_about_ideas_not_source_locations(self):
        practice = self.section / 'Practice.md'
        plan = self.section / 'practice-plan.md'
        plan.write_text(
            'Q_min = A + H = 2 + 0 = 2\n'
            '| Outcome | Core/source anchor | Learner decision | Extra reason | Primary | Varied extra |\n'
            '| --- | --- | --- | --- | --- | --- |\n'
            '| 1 | Core 1 | Decide one | — | Q01 | — |\n'
            '| 2 | Core 2 | Decide two | — | Q02 | — |\n')
        practice.write_text(
            '> [!question]- Q01. Which cues does PP4 list?\n'
            '> **Answer:** Face. **Why:** Slide 2 lists them. **Review:** Core 1, Figure 2-19.\n'
            '> [!question]- Q02. A clerk rings you up in a lecture hall. Which distance?\n'
            '> **Answer:** Social. **Why:** Impersonal business, not a printed letter. **Review:** Core 2.\n')
        errors = validate.check_practice(practice, plan)
        self.assertEqual(len(errors), 1)
        self.assertIn('Q01 cites the source ("PP4")', errors[0])

    def fill_live_contract(self):
        (self.kit / 'hub.json').write_text(json.dumps({
            'title': 'T', 'prefix': 'T',
            'goodnotes_root': 'Monroe University', 'goodnotes_term': '2026 Fall',
            'goodnotes_course': 'T-100 Test', 'profile': 'quantitative'}))
        (self.kit / 'README.md').write_text('Map then Retrieval then Practice.md')
        (self.kit / 'SOURCES.md').write_text('# sources\n')
        (self.kit / 'overall-flow.prev.mmd').write_text((self.kit / 'overall-flow.mmd').read_text())
        (self.kit / 'Chapter-01' / 'README.md').write_text('# Chapter 01\n')
        (self.section / 'ledger.md').write_text('# ledger\n')
        (self.section / 'state.json').write_text(json.dumps({
            'status': 'ready', 'week': 1, 'coverage': 'partial', 'title': 'Data Basics'}))
        (self.section / 'Practice.md').write_text(
            '> [!question]- Q01. Test idea?\n'
            '> **Answer:** Yes. **Why:** Source. **Review:** Core 1.\n')
        (self.section / 'practice-plan.md').write_text(
            'Q_min = A + H = 1 + 0 = 1\n'
            '| Outcome | Core/source anchor | Learner decision | Extra reason | Primary | Varied extra |\n'
            '| --- | --- | --- | --- | --- | --- |\n'
            '| 1 | Core 1 | Test idea | — | Q01 | — |\n')
        (self.section / 'N-Study-Notes.md').write_text('# Core\nRead me\n')
        (self.section / '1.1-concept-map.mmd').write_text('flowchart LR\nA --> B\n')
        (self.section / '1.1-decision-flow.mmd').write_text('flowchart TD\nA --> B\n')

    def test_filled_contract_passes(self):
        self.fill_live_contract()
        self.assertEqual(validate.check_kit(self.kit), [])

    def test_hub_json_without_goodnotes_route_fails_contract(self):
        self.fill_live_contract()
        data = json.loads((self.kit / 'hub.json').read_text())
        del data['goodnotes_course']
        (self.kit / 'hub.json').write_text(json.dumps(data))
        self.assertIn('goodnotes_course', '\n'.join(validate.check_kit(self.kit)))

    def test_section_folder_name_never_repeats_number(self):
        self.assertEqual(notebook.section_folder_name('1.1', '1.1'), '1.1')
        self.assertEqual(notebook.section_folder_name('1.1', ''), '1.1')
        self.assertEqual(notebook.section_folder_name('3.2', '3.2 Variation'), '3.2 Variation')
        self.assertEqual(notebook.section_folder_name('3.2', 'Variation'), '3.2 Variation')

    def test_state_requires_status_coverage_and_title(self):
        self.fill_live_contract()
        (self.section / 'state.json').write_text(json.dumps({
            'status': 'done', 'week': 1, 'coverage': 'most'}))
        errors = '\n'.join(validate.check_kit(self.kit))
        self.assertIn('status must be one of', errors)
        self.assertIn('coverage must be one of', errors)
        self.assertIn('human title', errors)

    def test_complete_needs_every_check_passed_and_partial_is_not_a_status(self):
        self.fill_live_contract()
        state = {'status': 'complete', 'week': 1, 'coverage': 'partial', 'title': 'T',
                 'verification': {'local': 'passed', 'render': 'passed', 'import': 'pending'}}
        (self.section / 'state.json').write_text(json.dumps(state))
        self.assertIn('complete needs verification', '\n'.join(validate.check_kit(self.kit)))
        state['verification']['import'] = 'passed'
        (self.section / 'state.json').write_text(json.dumps(state))
        self.assertEqual(validate.check_kit(self.kit), [])
        state['status'] = 'partial'
        (self.section / 'state.json').write_text(json.dumps(state))
        self.assertIn('status must be one of', '\n'.join(validate.check_kit(self.kit)))

    def test_free_text_verification_warns_but_passes(self):
        self.fill_live_contract()
        (self.section / 'state.json').write_text(json.dumps({
            'status': 'ready', 'week': 1, 'coverage': 'partial', 'title': 'T',
            'verification': {'local': 'validate_kit passed', 'render': 'passed', 'import': 'pending'}}))
        self.assertEqual(validate.check_kit(self.kit), [])
        warnings = '\n'.join(validate.kit_warnings(self.kit))
        self.assertIn('verification local should be pending, passed, or failed', warnings)
        self.assertNotIn('render', warnings)

    def test_scripts_define_each_function_once(self):
        # A second definition silently replaces the first, so an edit to the first does nothing.
        for script in SCRIPTS.glob('*.py'):
            names = [node.name for node in ast.parse(script.read_text()).body
                     if isinstance(node, (ast.FunctionDef, ast.ClassDef))]
            duplicates = sorted({name for name in names if names.count(name) > 1})
            self.assertEqual(duplicates, [], script.name)

    def test_mermaid_is_pinned_and_integrity_checked(self):
        self.assertRegex(notebook.MERMAID_JS, r'/mermaid@\d+\.\d+\.\d+/')
        self.assertRegex(notebook.MERMAID_SRI, r'^sha384-[A-Za-z0-9+/]{64}$')
        page, _ = notebook.overview_html(self.kit, 'C')
        self.assertIn(f'integrity="{notebook.MERMAID_SRI}" crossorigin="anonymous"', page)

    def test_mermaid_is_inlined_from_the_verified_copy(self):
        page, _ = notebook.overview_html(self.kit, 'C')
        inlined = notebook.inline_mermaid(page, source=lambda: 'window.mermaid = {}; "</script>"')
        self.assertNotIn(notebook.MERMAID_JS, inlined)
        self.assertIn('<script>window.mermaid = {}; "<\\/script>"</script>', inlined)
        self.assertEqual(notebook.inline_mermaid('<p>no maps</p>', source=lambda: 'x'), '<p>no maps</p>')
        clean = '<title>READY</title><svg data-processed="true"></svg><script>"Syntax error in text"</script>'
        self.assertEqual(notebook.rendered_ok(clean, 1), [])

    def test_map_directions_enforced(self):
        self.fill_live_contract()
        (self.section / '1.1-concept-map.mmd').write_text('flowchart TD\nA --> B\n')
        (self.section / '1.1-error-flow.mmd').write_text('flowchart LR\nA --> B\n')
        errors = '\n'.join(validate.check_kit(self.kit))
        self.assertIn('1.1-concept-map.mmd must be flowchart LR', errors)
        self.assertIn('1.1-error-flow.mmd must be flowchart TD', errors)

    def test_map_layout_warnings(self):
        (self.section / '1.1-steps-flow.mmd').write_text(
            'flowchart LR\nA --> B\nB --> C\nC --> D\nD --> E\nX -.-> E\n')
        warnings = '\n'.join(validate.map_layout_warnings(self.section))
        self.assertIn('5-step chain in flowchart LR', warnings)
        self.assertIn('2 starting nodes (A, X)', warnings)
        (self.section / '1.1-steps-flow.mmd').write_text(
            'flowchart TD\nR --> A\nR --> X\nA --> B\nB --> C\nC --> D\nD --> E\nX --> E\n')
        self.assertEqual(validate.map_layout_warnings(self.section), [])

    def test_section_check_ignores_other_sections(self):
        self.fill_live_contract()
        (self.kit / 'Chapter-02' / '2.1').mkdir(parents=True)
        self.assertEqual(validate.check_section(self.section), [])
        self.assertIn('missing ledger.md', validate.check_section(self.kit / 'Chapter-02' / '2.1'))

    def test_outcome_id_format_is_explained(self):
        self.fill_live_contract()
        plan = self.section / 'practice-plan.md'
        plan.write_text(plan.read_text().replace('| 1 | Core 1', '| O1 | Core 1'))
        errors = '\n'.join(validate.check_practice(self.section / 'Practice.md', plan))
        self.assertIn('numeric ID', errors)

    def test_ledger_without_source_rows_warns_but_passes(self):
        self.fill_live_contract()
        self.assertEqual(validate.check_kit(self.kit), [])
        self.assertIn('no source table rows', '\n'.join(validate.kit_warnings(self.kit)))
        (self.section / 'ledger.md').write_text('| S001 | a | b | c | d |\n')
        self.assertFalse([w for w in validate.kit_warnings(self.kit) if 'source table' in w])

    def test_built_section_without_anki_cards_warns(self):
        course = Path(self.temp.name) / 'MA-235'
        kit = course / 'Chapter-Kits'
        section = kit / 'Chapter-01' / '1.1'
        section.mkdir(parents=True)
        (kit / 'hub.json').write_text(json.dumps({'title': 'T', 'prefix': 'Statistics'}))
        (section / 'state.json').write_text(json.dumps({'status': 'ready', 'week': 1}))
        (section / 'N-Study-Notes.md').write_text('# 1.1 Core\n### 1. First\nA\n### 2. Second\nB\n# 1.1 Retrieval\n')
        warn = lambda: '\n'.join(validate.anki_warnings(kit, [section], 'full'))
        self.assertIn('no Anki deck', warn())
        anki = course / '_study' / 'anki'
        anki.mkdir(parents=True)
        (anki / 'ma-235-ch01.json').write_text(json.dumps({'objectives': ['1.1 Core 1 · First']}))
        self.assertIn('Core topics 2 are not', warn())
        (anki / 'ma-235-ch01.json').write_text(json.dumps(
            {'objectives': ['1.1 Core 1 · First'], 'retired_objectives': ['1.1 Core 2 · Second']}))
        self.assertEqual(warn(), '')
        (anki / 'ma-235-ch01.json').write_text(json.dumps({'objectives': ['1.1 Core 1 · First']}))
        self.assertEqual(validate.anki_warnings(kit, [section], 'light'), [])

    def test_scaffold_creates_collecting_section_and_refuses_existing(self):
        folder = scaffold.scaffold(self.kit, '3.2', 3, 'Measures of Variation')
        self.assertEqual(folder, self.kit / 'Chapter-03' / '3.2')
        state = json.loads((folder / 'state.json').read_text())
        self.assertEqual((state['status'], state['week'], state['title']),
                         ('collecting', 3, 'Measures of Variation'))
        self.assertEqual(validate.check_state(folder / 'state.json'), [])
        self.assertIn('| ID | Original location |', (folder / 'ledger.md').read_text())
        self.assertFalse((folder / 'Practice.md').exists())
        with self.assertRaisesRegex(ValueError, 'already exists'):
            scaffold.scaffold(self.kit, '3.2', 3, 'Again')
        with self.assertRaisesRegex(ValueError, 'week'):
            scaffold.scaffold(self.kit, '3.3', 0, 'X')

    OVERALL = (
        'flowchart LR\n'
        '  classDef ch fill:#EEE\n'
        '  S(["STATS"])\n'
        '  CH1_1(["1.1 Basics"])\n'
        '  IND("Individual")\n'
        '  CH2_1(["2.1 Tables"])\n'
        '  S --> CH1_1\n'
        '  CH1_1 --> IND\n'
        '  S --> CH2_1\n'
        '  CH2_1 --> FT["Frequency table"]:::ch\n'
        '  S --> NOTE("Course note")\n'
        '  class CH1_1,CH2_1 ch\n'
        '  linkStyle 1,3 stroke:#999\n')

    def test_overall_split_is_per_chapter_and_lossless(self):
        parts = dict(notebook.split_overall(self.OVERALL))
        self.assertEqual(sorted(parts), [1, 2])
        self.assertIn('CH1_1 --> IND', parts[1])
        self.assertIn('S --> NOTE', parts[1])
        self.assertNotIn('CH2_1', parts[1])
        self.assertIn('CH2_1 --> FT["Frequency table"]:::ch', parts[2])
        self.assertNotIn('IND', parts[2])
        self.assertIn('class CH2_1 ch', parts[2])
        # Edge 1 (CH1_1 --> IND) is the second edge in part 1; edge 3 is second in part 2.
        self.assertIn('linkStyle 1 stroke:#999', parts[1])
        self.assertIn('linkStyle 1 stroke:#999', parts[2])

    def test_overall_split_refuses_unknown_syntax_and_single_chapter(self):
        with self.assertRaisesRegex(ValueError, 'cannot be split'):
            notebook.split_overall(self.OVERALL + '  subgraph X\n')
        with self.assertRaisesRegex(ValueError, 'fewer than two chapters'):
            notebook.split_overall('flowchart LR\n  S(["S"])\n  S --> CH1_1\n')

    def test_sync_updates_known_old_copy_and_preserves_unrelated(self):
        source, dest = self.kit / 'source', self.kit / 'dest'
        source.mkdir(); dest.mkdir()
        (source / 'SKILL.md').write_text('new')
        (dest / 'SKILL.md').write_text('old')
        (dest / 'personal.txt').write_text('keep')
        (source / 'MANIFEST.json').write_text(json.dumps({'files': {'SKILL.md': sync.digest(source / 'SKILL.md')}}))
        (dest / 'MANIFEST.json').write_text(json.dumps({'files': {'SKILL.md': sync.digest(dest / 'SKILL.md')}}))
        sync.synchronize(source, dest, write=True)
        self.assertEqual((dest / 'SKILL.md').read_text(), 'new')
        self.assertEqual((dest / 'personal.txt').read_text(), 'keep')
        self.assertEqual(sync.synchronize(source, dest), [])

    def test_sync_removes_a_dropped_file_unless_it_was_edited(self):
        source, dest = self.kit / 'source', self.kit / 'copy'
        for folder in (source, dest):
            folder.mkdir()
            (folder / 'SKILL.md').write_text('same')
        (dest / 'old.md').write_text('shipped before')
        (dest / 'mine.md').write_text('unrelated')
        skill = {'SKILL.md': sync.digest(source / 'SKILL.md')}
        (source / 'MANIFEST.json').write_text(json.dumps({'files': skill}))
        (dest / 'MANIFEST.json').write_text(json.dumps({'files': {**skill, 'old.md': sync.digest(dest / 'old.md')}}))
        self.assertEqual(sync.synchronize(source, dest), ['old.md (removed)'])
        self.assertTrue((dest / 'old.md').exists())
        (dest / 'old.md').write_text('edited here')
        with self.assertRaisesRegex(ValueError, 'edited in the copy'):
            sync.synchronize(source, dest, write=True)
        (dest / 'old.md').write_text('shipped before')
        sync.synchronize(source, dest, write=True)
        self.assertFalse((dest / 'old.md').exists())
        self.assertTrue((dest / 'mine.md').exists())

    def test_sync_refuses_unreviewed_drift_before_writing(self):
        source, dest = self.kit / 'source', self.kit / 'dest'
        source.mkdir(); dest.mkdir()
        (source / 'SKILL.md').write_text('new')
        (dest / 'SKILL.md').write_text('local edit')
        (source / 'MANIFEST.json').write_text(json.dumps({'files': {'SKILL.md': sync.digest(source / 'SKILL.md')}}))
        with self.assertRaisesRegex(ValueError, 'Unreviewed deployed edit'):
            sync.synchronize(source, dest, write=True)
        self.assertEqual((dest / 'SKILL.md').read_text(), 'local edit')

    def test_sync_refuses_destination_file_symlink(self):
        source, dest = self.kit / 'source', self.kit / 'dest'
        source.mkdir(); dest.mkdir()
        (source / 'SKILL.md').write_text('new')
        (self.kit / 'outside.md').write_text('private edit')
        (dest / 'SKILL.md').symlink_to(self.kit / 'outside.md')
        (source / 'MANIFEST.json').write_text(json.dumps({'files': {'SKILL.md': sync.digest(source / 'SKILL.md')}}))
        with self.assertRaisesRegex(ValueError, 'Symlink'):
            sync.synchronize(source, dest, write=True)
        self.assertEqual((self.kit / 'outside.md').read_text(), 'private edit')

    def deck(self, empty=False):
        path = self.kit / 'example.pptx'
        with zipfile.ZipFile(path, 'w') as z:
            z.writestr('ppt/presentation.xml', f'<p:presentation xmlns:p="{pptx.NS["p"]}" xmlns:r="{pptx.NS["r"]}"><p:sldIdLst><p:sldId r:id="r2"/><p:sldId r:id="r1"/></p:sldIdLst></p:presentation>')
            z.writestr('ppt/_rels/presentation.xml.rels', '<Relationships><Relationship Id="r1" Target="slides/slide1.xml"/><Relationship Id="r2" Target="slides/slide2.xml"/></Relationships>')
            for i in [1, 2]:
                text = '' if empty and i == 1 else f'Text {i}'
                z.writestr(f'ppt/slides/slide{i}.xml', f'<p:sld xmlns:p="{pptx.NS["p"]}" xmlns:a="{pptx.NS["a"]}"><a:p><a:r><a:t>{text}</a:t></a:r></a:p></p:sld>')
        return path

    def test_pptx_uses_presentation_order(self):
        text = pptx.extract(self.deck())
        self.assertLess(text.index('Text 2'), text.index('Text 1'))
        self.assertIn('slides: 2', text)

    def test_pptx_marks_a_slide_with_no_text_and_keeps_the_rest(self):
        text = pptx.extract(self.deck(empty=True))
        self.assertIn('Text 2', text)
        self.assertIn('[LOOK: slide 2 has no text', text)

    def test_pptx_uses_the_old_format_when_the_new_one_has_no_text(self):
        ns = ' '.join(f'xmlns:{k}="{v}"' for k, v in pptx.NS.items())
        slide = (f'<p:sld {ns}><mc:AlternateContent><mc:Choice><p:graphicFrame/></mc:Choice><mc:Fallback>'
                 '<p:grpSp><p:sp><p:txBody><a:p><a:r><a:t>Label</a:t></a:r></a:p></p:txBody></p:sp></p:grpSp>'
                 '</mc:Fallback></mc:AlternateContent></p:sld>')
        self.assertEqual(pptx.lines_of(slide.encode()), ['Label'])

    def test_pptx_keeps_notes_tables_and_picture_descriptions(self):
        path = self.kit / 'rich.pptx'
        ns = ' '.join(f'xmlns:{k}="{v}"' for k, v in pptx.NS.items())
        kind = pptx.NS['r'] + '/notesSlide'
        cell = lambda s: f'<a:tc><a:txBody><a:p><a:r><a:t>{s}</a:t></a:r></a:p></a:txBody></a:tc>'
        old_format = '<mc:Fallback><p:sp><p:txBody><a:p><a:r><a:t>twice</a:t></a:r></a:p></p:txBody></p:sp></mc:Fallback>'
        with zipfile.ZipFile(path, 'w') as z:
            z.writestr('ppt/presentation.xml', f'<p:presentation {ns}><p:sldIdLst><p:sldId r:id="r1"/></p:sldIdLst></p:presentation>')
            z.writestr('ppt/_rels/presentation.xml.rels', '<Relationships><Relationship Id="r1" Target="slides/slide1.xml"/></Relationships>')
            z.writestr('ppt/slides/_rels/slide1.xml.rels', f'<Relationships><Relationship Id="n" Type="{kind}" Target="../notesSlides/notesSlide1.xml"/></Relationships>')
            z.writestr('ppt/slides/slide1.xml', f'<p:sld {ns}><p:cSld><p:spTree>'
                       '<p:sp><p:txBody><a:p><a:r><a:t>Best</a:t></a:r><a:br/><a:r><a:t>for</a:t></a:r></a:p></p:txBody></p:sp>'
                       '<p:pic><p:nvPicPr><p:cNvPr id="2" name="P" descr="A router joins two networks."/></p:nvPicPr></p:pic>'
                       f'<p:graphicFrame><a:graphic><a:graphicData><a:tbl><a:tr>{cell("RAM")}{cell("volatile")}</a:tr></a:tbl></a:graphicData></a:graphic></p:graphicFrame>'
                       f'<mc:AlternateContent><mc:Choice><p:sp><p:txBody><a:p><m:oMath><m:r><m:t>x=2</m:t></m:r></m:oMath></a:p></p:txBody></p:sp></mc:Choice>{old_format}</mc:AlternateContent>'
                       '</p:spTree></p:cSld></p:sld>')
            z.writestr('ppt/notesSlides/notesSlide1.xml', f'<p:notes {ns}><p:cSld><p:spTree>'
                       '<p:sp><p:txBody><a:p><a:r><a:t>Say why it is volatile.</a:t></a:r></a:p></p:txBody></p:sp>'
                       '<p:sp><p:nvSpPr><p:nvPr><p:ph type="sldNum"/></p:nvPr></p:nvSpPr><p:txBody><a:p><a:fld><a:t>41</a:t></a:fld></a:p></p:txBody></p:sp>'
                       '</p:spTree></p:cSld></p:notes>')
        self.assertEqual(pptx.extract(path).splitlines()[2:], [
            '--- slide 1 ---', 'Best for', '[picture: A router joins two networks.]', 'RAM | volatile',
            'x=2 [formula: check it on the slide]', '[speaker notes]', 'Say why it is volatile.'])

    @unittest.skipUnless(shutil.which('swift') and notebook.CHROME.exists(), 'needs swift and Chrome')
    def test_pdf_reader_keeps_real_text_and_flags_a_blank_page(self):
        source, pdf = self.kit / 'p.html', self.kit / 'p.pdf'
        # The canvas is a picture: its label repeats the paragraph's words but is not text in the PDF.
        source.write_text('<p>Asymmetric encryption uses a public key and a private key pair.</p>'
                          '<canvas id="c" width="500" height="120"></canvas><script>const x = c.getContext("2d");'
                          'x.font = "28px Arial"; x.fillText("public key 5", 40, 60)</script>'
                          '<div style="break-before:page">&nbsp;</div>')
        notebook.chrome(f'--print-to-pdf={pdf}', source.as_uri())
        done = subprocess.run(['swift', str(SCRIPTS / 'ocr_pdf.swift'), str(pdf), '2'], capture_output=True, text=True, timeout=120)
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertIn('--- page 1 (text) ---\nAsymmetric encryption uses a public key and a private key pair.', done.stdout)
        self.assertIn('[in pictures on this page]\npublic key 5', done.stdout)
        self.assertIn('[LOOK: page 2 has no readable text', done.stdout)
        self.assertIn('LOOK at page 2', done.stderr)

    @unittest.skipUnless(shutil.which('swift'), 'needs swift')
    def test_pdf_reader_reads_a_cropped_sideways_page_whole(self):
        text = b'BT /F 14 Tf 110 700 Td (Symmetric encryption uses one shared key.) Tj ET'
        parts = [b'<</Type/Catalog/Pages 2 0 R>>', b'<</Type/Pages/Kids[3 0 R]/Count 1>>',
                 b'<</Type/Page/Parent 2 0 R/MediaBox[100 300 612 792]/Rotate 270/Contents 4 0 R'
                 b'/Resources<</Font<</F<</Type/Font/Subtype/Type1/BaseFont/Helvetica>>>>>>>>',
                 b'<</Length %d>>stream\n%s\nendstream' % (len(text), text)]
        body, offsets = b'%PDF-1.4\n', []
        for number, part in enumerate(parts, 1):
            offsets.append(len(body))
            body += b'%d 0 obj%s endobj\n' % (number, part)
        table = b''.join(b'%010d 00000 n \n' % at for at in offsets)
        pdf = self.kit / 'crop.pdf'
        pdf.write_bytes(body + b'xref\n0 5\n0000000000 65535 f \n' + table
                        + b'trailer<</Size 5/Root 1 0 R>>\nstartxref\n%d\n%%%%EOF\n' % len(body))
        done = subprocess.run(['swift', str(SCRIPTS / 'ocr_pdf.swift'), str(pdf), '2'], capture_output=True, text=True, timeout=120)
        self.assertEqual(done.stdout.splitlines()[1:], ['--- page 1 (text) ---', 'Symmetric encryption uses one shared key.'], done.stderr)

    def test_unviewed_page_blocks_the_section_until_it_is_replaced(self):
        self.fill_live_contract()
        text = self.section / 'ocr-S001.txt'
        text.write_text('--- page 3 (no text) ---\n[LOOK: page 3 has no readable text; view it]\n')
        self.assertIn('ocr-S001.txt: page 3 not viewed', '\n'.join(validate.check_section(self.section)))
        text.write_text('--- page 3 (no text) ---\nblank\n')
        self.assertEqual(validate.check_section(self.section), [])

    def concept_code(self, hubs=5, leaves=4):
        lines = ['flowchart LR', '  S(["COURSE"])']
        for h in range(hubs):
            lines.append(f'  H{h}("Hub {h}")')
            lines.append(f'  S --> H{h}')
            for leaf in range(leaves):
                lines.append(f'  L{h}_{leaf}("Leaf {h}.{leaf}")')
                lines.append(f'  H{h} --> L{h}_{leaf}')
        return '\n'.join(lines + ['  classDef root fill:#1F3A5F'])

    def test_large_concept_map_gets_one_lossless_page_per_hub(self):
        pages = notebook.split_concept(self.concept_code())
        self.assertEqual([label for label, _ in pages], [f'Hub {h}' for h in range(5)])
        for h, (_, code) in enumerate(pages):
            self.assertTrue(code.startswith('flowchart LR'))
            self.assertIn(f'S --> H{h}', code)
            self.assertIn('classDef root', code)
            for leaf in range(4):
                self.assertIn(f'H{h} --> L{h}_{leaf}', code)
            self.assertNotIn(f'H{(h + 1) % 5} -->', code)

    def test_concept_split_leaves_small_or_labelled_maps_whole(self):
        self.assertEqual(notebook.split_concept(self.concept_code(hubs=3)), [])
        labelled = self.concept_code().replace('S --> H0', 'S -->|yes| H0')
        self.assertEqual(notebook.split_concept(labelled), [])

    def test_notebook_keeps_core_only_and_redraws_before_check(self):
        (self.section / 'state.json').write_text(json.dumps({'week': 1, 'title': 'Data Basics'}))
        (self.section / 'X-Study-Notes.md').write_text(
            '# 1.1 Core\n## A. Basics\n### 1. Idea\nCore text.\n\n**TEST MOVE:** Decide.\n'
            '# 1.1 Quiz why\nOfficial key text\n')
        (self.section / 'x-1.1-concept-map.mmd').write_text('flowchart LR\n  S --> A\n')
        (self.section / 'x-1.1-decision-flow.mmd').write_text('flowchart TD\n  Q --> A\n')
        (self.section / 'x-1.1-https-flow.mmd').write_text('flowchart LR\n  K --> L\n')
        (self.section / 'x-1.1-sigma-bridge-tool.mmd').write_text('flowchart LR\n  Z --> Y\n')
        page, diagrams = notebook.section_html('1.1', self.section, 'MA-235 Statistics', 1, 'Data Basics')
        self.assertEqual(diagrams, page.count('<pre class="mermaid">'))
        self.assertEqual(diagrams, 3)
        self.assertIn('Core text.', page)
        self.assertIn('class="test"', page)
        self.assertNotIn('Official key text', page)
        self.assertIn('Map · HTTPS', page)
        self.assertNotIn('Sigma', page)
        self.assertLess(page.index('Quiz Sort: redraw from memory'), page.index('Quiz Sort: check'))
        self.assertIn('1.1 Data Basics', page)

    def good_figure(self, name='1.1-fig-sample.svg', label_text='Sample inside population'):
        body = svgfig.circle(60, 60, 50, svgfig.GREEN) + svgfig.text(60, 64, label_text, 11, svgfig.NAVY['ink']) + svgfig.arrow(5, 5, 30, 30)
        return svgfig.write(self.section / name, svgfig.figure(120, 120, body, 'A sample sits inside its population'))

    def test_figure_is_inlined_and_sketch_cue_goes_to_the_margin(self):
        self.fill_live_contract()
        self.good_figure()
        (self.section / 'N-Study-Notes.md').write_text(
            '# Core\n## A. Data\n\n> [!TIP]\n> **SKETCH:** Draw the circle.\n\n### 1. Idea\nText.\n\n'
            '![A sample inside its population](1.1-fig-sample.svg)\n\n**TEST MOVE:** Decide.\n')
        self.assertEqual(validate.check_section(self.section), [])
        page, _ = notebook.section_html('1.1', self.section, 'C', 1, 'T')
        self.assertIn('<div class="fig"><svg', page)
        self.assertIn('id="f1-ah"', page)
        self.assertIn('url(#f1-ah)', page)
        self.assertIn('<div class="cue sketch"><b>SKETCH</b>Draw the circle.</div>', page)
        (self.section / 'N-Study-Notes.md').write_text(
            '# Core\n## A. Data\n\n### 1. Idea\n\n> [!TIP]\n> **TERMS:**\n> - **IdP**: identity provider, vouches for users\n'
            '> - **OTP**: one-time <code>\n\nText.\n\n**TEST MOVE:** Decide.\n')
        terms, _ = notebook.section_html('1.1', self.section, 'C', 1, 'T')
        self.assertIn('<div class="cue terms"><b>TERMS</b><div class="term"><b>IdP</b> identity provider, vouches for users</div>'
                      '<div class="term"><b>OTP</b> one-time &lt;code&gt;</div></div>', terms)
        self.assertNotIn('[!TIP]', terms)
        self.assertNotIn('![', page)
        self.assertNotIn('[!TIP]', page)
        self.assertIn('Scratch 3', page)
        self.assertEqual(notebook.blank_layout({'profile': 'quantitative'}), (False, 3))
        redraw, scratch = notebook.blank_layout({'profile': 'security'})
        bare, _ = notebook.section_html('1.1', self.section, 'C', 1, 'T', scratch, redraw=redraw)
        self.assertNotIn('Scratch', bare)
        self.assertEqual(notebook.blank_layout({'profile': 'security', 'blank_pages': 'all'}), (True, 3))
        self.assertEqual(notebook.blank_layout({'profile': 'technical'}), (False, 0))
        self.assertEqual(notebook.blank_layout({'profile': 'quantitative', 'blank_pages': 'redraw'}), (True, 0))

    def test_blank_pages_none_drops_redraw_pages_and_keeps_the_sort_map(self):
        self.fill_live_contract()
        (self.section / 'T-1.1-decision-flow.mmd').write_text('flowchart TD\n A --> B\n B("End")\n')
        with_redraw, _ = notebook.section_html('1.1', self.section, 'C', 1, 'T', 0)
        self.assertIn('redraw from memory', with_redraw)
        for sort in self.section.glob('*-decision-flow.mmd'):
            sort.write_text('flowchart TD\n A --> B\n B("End")\n')
        bare, diagrams = notebook.section_html('1.1', self.section, 'C', 1, 'T', 0, redraw=False)
        self.assertNotIn('redraw from memory', bare)
        self.assertNotIn('class="blank', bare)
        self.assertLess(bare.index('complete the empty boxes from memory'), bare.index('Quiz Sort: check'))
        self.assertIn('closed-book first', bare)
        self.assertGreaterEqual(diagrams, 1)
        hub = json.loads((self.kit / 'hub.json').read_text())
        hub['blank_pages'] = 'some'
        (self.kit / 'hub.json').write_text(json.dumps(hub))
        self.assertIn('blank_pages must be one of', '\n'.join(validate.check_kit(self.kit)))

    def test_figure_checks_catch_unsafe_offpalette_unlabelled_and_invented_numbers(self):
        self.fill_live_contract()
        notes = self.section / 'N-Study-Notes.md'
        notes.write_text('# Core\n### 1. Idea\nThe poll reported 71%.\n\n![Poll](1.1-fig-poll.svg)\n')
        fig = self.section / '1.1-fig-poll.svg'
        fig.write_text(svgfig.figure(100, 40, svgfig.text(50, 20, 'poll: 71%'), 'Poll result'))
        self.assertEqual(validate.check_figures(self.section, notes), [])
        cases = {
            '<svg role="img" aria-label="x"><script>alert(1)</script></svg>': 'script, external link',
            '<svg role="img" aria-label="x"><a href="https://example.com">x</a></svg>': 'script, external link',
            '<svg role="img" aria-label="x"><rect fill="#FF0000"/></svg>': 'outside the palette',
            '<svg><text>ok</text></svg>': 'role="img"',
            '<svg role="img" aria-label="x"><text>58%</text></svg>': 'shows 58%',
        }
        for svg, expected in cases.items():
            fig.write_text(svg)
            self.assertIn(expected, '\n'.join(validate.check_figures(self.section, notes)), svg)
        fig.write_text(svgfig.figure(100, 40, '', 'Poll result'))
        (self.section / '1.1-fig-stray.svg').write_text(svgfig.figure(10, 10, '', 'Stray'))
        self.assertIn('not referenced', '\n'.join(validate.check_figures(self.section, notes)))
        notes.write_text('# Core\n![](missing.svg)\n')
        errors = '\n'.join(validate.check_figures(self.section, notes))
        self.assertIn('needs alt text', errors)
        self.assertIn('referenced but missing', errors)

    WORKED = (
        '**Worked example: A 5 on each of two dice**\n\n'
        '**Situation:** Roll two fair dice (Example 4). What is the chance both show 5?\n\n'
        '**Given:**\n\n| Quantity | Value | Meaning |\n| --- | --- | --- |\n'
        '| Faces per die | 6 | equally likely |\n\n'
        '**Steps:**\n\n'
        '1. One die: $P(5) = \\frac{1}{6}$.\n'
        '2. Independent, formula (4): $\\frac{1}{6} \\cdot \\frac{1}{6} = \\frac{1}{36}$.\n'
        '3. As a decimal: $1 \\div 36 \\approx 0.028$.\n\n'
        '**Answer:** The chance is 1/36, about 0.028.\n\n'
        '**Check:** 0.028 is between 0 and 1.\n')

    def test_worked_example_traces_every_number(self):
        self.assertEqual(validate.check_worked_examples(self.WORKED), [])
        recheck = self.WORKED.replace('**Check:** 0.028 is between 0 and 1.', '**Check:** $36 \\times 0.028 = 1.008$, about 1.')
        self.assertEqual(validate.check_worked_examples(recheck), [])
        sneaky = self.WORKED.replace('**Check:** 0.028 is between 0 and 1.', '**Check:** $7 \\times 0.028 = 0.196$.')
        self.assertIn('7 appears with no source', '\n'.join(validate.check_worked_examples(sneaky)))
        after = self.WORKED + '\n**TEST MOVE:** Multiply.\n\n![Dice](stats-5.2-fig-dice.svg)\n'
        self.assertEqual(validate.check_worked_examples(after), [])
        invented = self.WORKED.replace('about 0.028.', 'about 0.028, or 3 in 100.')
        self.assertIn('3 appears with no source', '\n'.join(validate.check_worked_examples(invented)))
        unshown = self.WORKED.replace('3. As a decimal: $1 \\div 36 \\approx 0.028$.\n', '')
        self.assertIn('0.028 appears with no source', '\n'.join(validate.check_worked_examples(unshown)))
        self.assertIn('needs Given, Check', '\n'.join(validate.check_worked_examples(
            self.WORKED.replace('**Given:**', 'Given:').replace('**Check:**', 'Check:'))))
        moved = self.WORKED.replace('**Answer:**', '**Tmp:**').replace('**Steps:**', '**Answer:**').replace('**Tmp:**', '**Steps:**')
        self.assertIn('parts must run', '\n'.join(validate.check_worked_examples(moved)))

    def test_math_is_protected_from_markdown_and_prices_stay_text(self):
        found = notebook.protect_math('Use `$C$1`, pay $5 and $10, macOS ($$) | ($$), then $x_1 * y_2$ and\n$$P(A^c) = 1 - P(A)$$')[1]
        self.assertEqual(found, [('x_1 * y_2', False), ('P(A^c) = 1 - P(A)', True)])
        notes = self.section / 'M-Study-Notes.md'
        notes.write_text('# T\n## A\n### 1. X\nSee $a_1 * b_2$.\n\n$$\\frac{1}{6}$$\n')
        body = notebook.core_html(notes)
        self.assertIn('<span class="tex" data-tex="a_1 * b_2"></span>', body)
        self.assertIn('<div class="tex display" data-tex="\\frac{1}{6}"></div>', body)
        self.assertNotIn('<em>', body)
        self.assertIn('katex.min.js', notebook.page('t', body))
        self.assertIn('"\\\\frac": "\\\\dfrac"', notebook.MATH_JS)  # JS must see \\frac, not a form feed
        self.assertNotIn('katex', notebook.page('t', '<p>no math</p>'))
        self.assertIn('0 of 1 equations typeset', notebook.rendered_ok('<title>READY</title>', 0, 1))
        self.assertIn('KaTeX reported an equation error',
                      notebook.rendered_ok('<title>READY</title><span class="tex tex-error"></span>', 0, 0))
        self.assertEqual(notebook.rendered_ok('<title>READY</title><style>.tex-error{}</style><span data-ok="1">', 0, 1), [])

    def test_profile_is_required_and_drives_warnings(self):
        self.fill_live_contract()
        hub = json.loads((self.kit / 'hub.json').read_text())
        del hub['profile']
        (self.kit / 'hub.json').write_text(json.dumps(hub))
        self.assertIn('needs a profile', '\n'.join(validate.check_kit(self.kit)))
        hub['profile'] = 'technical'
        (self.kit / 'hub.json').write_text(json.dumps(hub))
        (self.section / 'N-Study-Notes.md').write_text('# Core\n## A\n### 1. Idea\nText.\n\n**TEST MOVE:** Do.\n'
                                                      '### 2. Next\nText.\n\n**Builds on:** Core 1.\n\n'
                                                      '**Why it matters:** Same again.\n\n**TEST MOVE:** Do.\n')
        self.assertEqual(validate.check_kit(self.kit), [])
        warnings = '\n'.join(validate.kit_warnings(self.kit))
        self.assertNotIn('need a Why it works', warnings)
        self.assertIn('headings 2 have more than one Why / Builds on line', warnings)
        self.assertIn('no margin TERMS boxes', warnings)
        terms = ''.join(f'> - **T{i}**: term {i}\n' for i in range(7))
        (self.section / 'N-Study-Notes.md').write_text(f'# Core\n### 1. Idea\n\n> [!TIP]\n> **TERMS:**\n{terms}\nText.\n')
        warnings = '\n'.join(validate.kit_warnings(self.kit))
        self.assertNotIn('TERMS boxes,', warnings)
        self.assertIn('1 TERMS boxes hold more than 6 terms', warnings)
        hub['profile'] = 'quantitative'
        (self.kit / 'hub.json').write_text(json.dumps(hub))
        (self.section / 'N-Study-Notes.md').write_text('# Core\n### 1. Idea\n$P(A)$\n\n**TEST MOVE:** Do.\n')
        warnings = '\n'.join(validate.kit_warnings(self.kit))
        self.assertIn('no Symbols table', warnings)
        self.assertIn('headings 1 need a Why it works', warnings)
        self.assertNotIn('TERMS', warnings)

    def research_kit(self, root):
        kit = Path(self.temp.name) / root / 'Chapter-Kits'
        section = kit / 'Chapter-04' / '4.2'
        section.mkdir(parents=True)
        (section / 'N-Study-Notes.md').write_text(
            '# Core\n### 1. Tokens\n\n> [!NOTE]\n> **CURRENT EXAM (W002):** New wording.\n')
        (kit / 'relevance.md').write_text(
            '# Relevance\n\nResearch: web (2026-10-08). Exam: SY0-701.\n\n'
            '| ID | Rank | Exam | Title | Publisher | URL | Retrieved |\n| --- | --- | --- | --- | --- | --- | --- |\n'
            '| W001 | A | SY0-701 | Objectives | CompTIA | https://x | 2026-10-08 |\n'
            '| W002 | A | SY0-801 | Objectives | CompTIA | https://y | 2026-10-08 |\n'
            '| W003 | B | any | SP 800-63B | NIST | https://z | 2026-10-08 |\n'
            '| W004 | D | SY0-701 | Exam experience post | Reddit | https://r | 2026-10-08 |\n')
        return kit, [section]

    def test_monroe_kits_are_locked_out_of_web_research(self):
        kit, folders = self.research_kit('Monroe-University/2026-Fall/IT-100')
        errors = '\n'.join(validate.check_relevance_research(kit, folders, {'relevance_research': 'web'}))
        self.assertIn('relevance_research cannot be web', errors)
        self.assertIn('cannot list web sources', errors)
        self.assertIn('CURRENT EXAM callout in a sources-only', errors)

    def test_web_research_is_pinned_to_the_studied_exam(self):
        kit, folders = self.research_kit('IT-Certifications/ComptiaSec+')
        errors = '\n'.join(validate.check_relevance_research(kit, folders, {'relevance_research': 'web'}))
        self.assertIn('needs exam', errors)
        hub = {'relevance_research': 'web', 'exam': 'SY0-701'}
        errors = '\n'.join(validate.check_relevance_research(kit, folders, hub))
        self.assertIn('W002, which covers SY0-801, not the studied SY0-701', errors)
        notes = folders[0] / 'N-Study-Notes.md'
        notes.write_text(notes.read_text().replace('W002', 'W003'))
        self.assertEqual(validate.check_relevance_research(kit, folders, hub), [])
        self.assertIn('W004', dict(validate.WEB_SOURCE_ROW.findall((kit / 'relevance.md').read_text())))
        notes.write_text(notes.read_text().replace('W003', 'W009'))
        self.assertIn('W009, which relevance.md does not list',
                      '\n'.join(validate.check_relevance_research(kit, folders, hub)))
        self.assertIn('need hub.json relevance_research set to web',
                      '\n'.join(validate.check_relevance_research(kit, folders, {'relevance_research': 'off'})))
        self.assertIn('must be one of', '\n'.join(validate.check_relevance_research(kit, [], {'relevance_research': 'yes'})))

    def test_high_yield_prints_as_a_highlight_and_warns_when_overused(self):
        self.fill_live_contract()
        hy = '> [!IMPORTANT]\n> **HIGH YIELD:** Domain 4 <28%>.\n\n'
        (self.section / 'N-Study-Notes.md').write_text(
            f'# Core\n## A\n### 1. One\n\n{hy}Text.\n\n**TEST MOVE:** Do.\n### 2. Two\n\n{hy}Text.\n\n**TEST MOVE:** Do.\n'
            '### 3. Three\nText.\n\n**TEST MOVE:** Do.\n')
        self.assertIn('2 of 3 headings are HIGH YIELD', '\n'.join(validate.profile_warnings(self.section, 'technical')))
        page, _ = notebook.section_html('1.1', self.section, 'C', 1, 'T', 0, 'Studying SY0-701 · notes revised 2026-10-08')
        self.assertIn('<p class="tags"><span class="star">HIGH YIELD</span></p>', page)
        self.assertNotIn('Domain 4', page)  # the reason stays in the notes file
        self.assertIn('<p class="basis">Studying SY0-701 · notes revised 2026-10-08</p>', page)
        state = {'revised': '2026-10-08'}
        (self.kit / 'relevance.md').write_text('Research: web (2026-10-07). Exam: SY0-701.\n')
        self.assertEqual(notebook.study_basis(self.kit, {'exam': 'SY0-701', 'study_basis': 'Security Pro 8.0'}, state),
                         'Studying SY0-701 · Security Pro 8.0 · notes revised 2026-10-08 · relevance checked 2026-10-07 (web)')
        (self.section / 'state.json').write_text(json.dumps({
            'status': 'ready', 'week': 1, 'coverage': 'partial', 'title': 'Data Basics', 'revised': '8 Oct'}))
        self.assertIn('revised must be a YYYY-MM-DD date', '\n'.join(validate.check_state(self.section / 'state.json')))

    def test_revised_sections_need_a_sol_review(self):
        self.fill_live_contract()
        passed = {'local': 'passed', 'render': 'passed', 'import': 'passed'}
        state = {'status': 'complete', 'week': 1, 'coverage': 'partial', 'title': 'Data Basics',
                 'verification': dict(passed)}
        (self.section / 'state.json').write_text(json.dumps(state))
        self.assertEqual(validate.check_state(self.section / 'state.json'), [])
        self.assertNotIn('Sol review', '\n'.join(validate.kit_warnings(self.kit)))
        state['revised'] = '2026-10-08'
        (self.section / 'state.json').write_text(json.dumps(state))
        self.assertIn('needs verification review passed', '\n'.join(validate.check_state(self.section / 'state.json')))
        state['status'] = 'ready'
        (self.section / 'state.json').write_text(json.dumps(state))
        self.assertIn('Sol review pending', '\n'.join(validate.kit_warnings(self.kit)))
        state['verification']['review'] = 'passed'
        (self.section / 'state.json').write_text(json.dumps(state))
        self.assertNotIn('Sol review', '\n'.join(validate.kit_warnings(self.kit)))

    def test_review_brief_is_self_contained_and_keeps_paths_local(self):
        self.fill_live_contract()
        (self.section / 'ledger.md').write_text(
            '# ledger\n\n| S101 | `~/Downloads/private.pdf` | p. 1 |\n\n## Earned\n\n- Soft token: sent by SMS (S101 p. 1)\n')
        (self.section / 'N-Study-Notes.md').write_text('# Core\n### 1. Idea\nText.\n\n# 1.1 Retrieval\nHidden.\n')
        text = review.brief(self.section, None)
        self.assertIn('===== LEDGER =====', text)
        self.assertIn('Soft token - sent by SMS', text)
        self.assertNotIn('Downloads', text)
        self.assertNotIn('Hidden.', text)
        self.assertNotIn('OLD CORE', text)
        old = self.section.parent / 'old.md'
        old.write_text('# Core\n### 1. Idea\nOld text.\n')
        self.assertIn('===== OLD CORE =====\n\n# Core\n### 1. Idea\nOld text.', review.brief(self.section, old))

    def test_rewritten_sections_are_held_to_say_it_once(self):
        self.fill_live_contract()
        (self.kit / 'relevance.md').write_text(
            '## Objective verbs\n\n| Objective | Verb |\n| --- | --- |\n'
            '| 2.5 | Explain the purpose of mitigation techniques |\n| 4.5 | Given a scenario, modify enterprise capabilities |\n')
        long_tag = '*Builds on 4.1 Core 7*: ' + ' '.join(['word'] * 30) + '.'
        notes = ('# Core\n### 1. Rules\n\n> [!IMPORTANT]\n> **HIGH YIELD:** Objective 2.5 Hardening (Domain 2, 22%) is scenario-style; the source teaches the rule the table draws.\n\n'
                 'Firewall rules process packets from the top of the list downward always.\n'
                 'Firewall rules always process packets from the top of the list downward.\n\n'
                 + long_tag + '\n\n**TEST MOVE:** Do.\n'
                 '### 2. Fine\n\n> [!IMPORTANT]\n> **HIGH YIELD:** Objectives 2.5 ACLs and 4.5 Rules (Domains 2 and 4), with 4.5 scenario-style; the source teaches first match.\n\nText.\n\n**TEST MOVE:** Do.\n')
        (self.section / 'N-Study-Notes.md').write_text(notes)
        state = json.loads((self.section / 'state.json').read_text())
        self.assertNotIn('twice', '\n'.join(validate.profile_warnings(self.section, 'security')))
        state['revised'] = '2026-10-09'
        (self.section / 'state.json').write_text(json.dumps(state))
        warnings = '\n'.join(validate.profile_warnings(self.section, 'security'))
        self.assertIn('headings 1 have a Builds on line over 25 words', warnings)
        self.assertIn('headings 1 state a sentence twice', warnings)
        self.assertIn('heading 1: HIGH YIELD points at a table or figure', warnings)
        self.assertIn('heading 1: HIGH YIELD calls 2.5 scenario-style', warnings)
        self.assertNotIn('heading 2:', warnings)

    def test_audit_rewrite_reports_what_a_rewrite_lost(self):
        before = self.kit / 'before'
        after = self.kit / 'after'
        for folder, core, questions in ((before, '# Core\n### 1. A\n' + 'word ' * 100 + '\n![f](a.svg)\n### 2. B\nText.\n', 3),
                                        (after, '# Core\n### 1. A\n' + 'word ' * 98 + '\n### 3. B\nText.\n', 2)):
            folder.mkdir()
            (folder / 'N-Study-Notes.md').write_text(core)
            (folder / 'Practice.md').write_text(''.join(f'> [!question]- Q0{i}. x?\n> **Review:** Core 2\n' for i in range(questions)))
        (after / 'ledger.md').write_text('## Relevance\n')
        problems, facts = audit.audit(before, after)
        text = '\n'.join(problems)
        self.assertIn("heading numbers changed", text)
        self.assertIn('figures dropped from Core: a.svg', text)
        self.assertIn('Practice items fell from 3 to 2', text)
        self.assertIn('Review pointers name missing headings: Core 2', text)
        self.assertNotIn('Core cut only', text)  # a small cut is a note, not a failure
        self.assertIn('no Context section', text)
        self.assertIn('cut)', facts[0])

    def test_review_brief_carries_exam_weights_and_verbs(self):
        self.fill_live_contract()
        (self.kit / 'relevance.md').write_text('## Domain weights\n\n| 2.0 Threats | 22% |\n\n## Objective verbs\n\n| 2.5 | Explain x |\n\n## Sources\n\nW001\n')
        (self.section / 'N-Study-Notes.md').write_text('# Core\n### 1. Idea\nText.\n')
        text = review.brief(self.section, None)
        self.assertIn('| 2.0 Threats | 22% |', text)
        self.assertIn('| 2.5 | Explain x |', text)
        self.assertNotIn('W001', text)
        self.assertIn('6. HIGH YIELD', text)

    def test_wide_figures_and_small_labels_warn(self):
        (self.section / 'wide.svg').write_text(
            '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 730 300" role="img" aria-label="x">'
            '<text x="1" y="1" font-size="10">a</text></svg>')
        warnings = '\n'.join(validate.figure_size_warnings(self.section))
        self.assertIn('prints at 6.4', warnings)
        (self.section / 'wide.svg').write_text(
            '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 470 300" role="img" aria-label="x">'
            '<text x="1" y="1" font-size="10">a</text></svg>')
        self.assertEqual(validate.figure_size_warnings(self.section), [])

    def test_layout_pattern_helpers_pass_the_figure_checks(self):
        self.fill_live_contract()
        body = svgfig.zone(6, 6, 300, 200, svgfig.NAVY, 'Network') + svgfig.zone(20, 32, 130, 160, svgfig.GREEN, 'Public')
        body += svgfig.box(40, 60, 80, 30, svgfig.WHITE) + svgfig.badge(40, 60, 1) + svgfig.badge(40, 120, 6)
        body += svgfig.key(320, 40, ['Gateway', 'Server', 'Data', 'Router', 'Switch', 'Client'])
        body += svgfig.bracket(330, 10, 120, 'Customer') + svgfig.bracket(10, 120, 200, 'Provider', side='left')
        svgfig.write(self.section / '1.1-fig-zones.svg', svgfig.figure(470, 210, body, 'Zones, a key, and owner brackets'))
        notes = self.section / 'N-Study-Notes.md'
        notes.write_text('# Core\n### 1. Idea\nText.\n\n![Zones and owners](1.1-fig-zones.svg)\n')
        self.assertEqual(validate.check_figures(self.section, notes), [])
        self.assertEqual(validate.figure_size_warnings(self.section), [])
        for bad in (lambda: svgfig.badge(0, 0, 7), lambda: svgfig.badge(0, 0, 0), lambda: svgfig.key(0, 0, []),
                    lambda: svgfig.key(0, 0, ['x'] * 7), lambda: svgfig.bracket(0, 50, 10, 'x'),
                    lambda: svgfig.bracket(0, 10, 50, 'x', side='top')):
            with self.assertRaises(ValueError):
                bad()

    def test_bundled_icons_are_vetted_and_pass_the_figure_checks(self):
        import json, re
        data = json.loads(svgfig.ICONS.read_text())
        self.assertEqual(data['version'], 'v3.60.0')
        self.assertTrue((svgfig.ICONS.parent / 'LICENSE-tabler.txt').is_file())
        safe = re.compile(r'^[MmLlHhVvCcSsQqTtAaZz0-9 .,\-]+$')
        for name, icon in data['icons'].items():
            self.assertTrue(icon['paths'], name)
            for path in icon['paths']:
                self.assertLessEqual(set(path), {'d', 'fill'}, name)
                self.assertRegex(path['d'], safe, name)
        self.fill_live_contract()
        rows = (len(svgfig.icon_names()) + 18) // 19
        body = ''.join(svgfig.icon(n, 10 + (i % 19) * 24, 10 + (i // 19) * 24, 20, svgfig.GREEN['ink'])
                       for i, n in enumerate(svgfig.icon_names()))
        body += svgfig.text(235, rows * 24 + 30, 'Server', 12)
        svgfig.write(self.section / '1.1-fig-icons.svg', svgfig.figure(470, rows * 24 + 40, body, 'Every bundled icon'))
        notes = self.section / 'N-Study-Notes.md'
        notes.write_text('# Core\n### 1. Idea\nText.\n\n![Icons](1.1-fig-icons.svg)\n')
        self.assertEqual(validate.check_figures(self.section, notes), [])
        self.assertNotIn('currentColor', (self.section / '1.1-fig-icons.svg').read_text())
        self.assertIn('lock', svgfig.icon_names('lock'))
        fig = self.section / '1.1-fig-icons.svg'
        fig.write_text(fig.read_text().replace(svgfig.GREEN['ink'], 'red', 1))
        self.assertIn('outside the palette: red', '\n'.join(validate.check_figures(self.section, notes)))
        for bad in (lambda: svgfig.icon('no-such-icon', 0, 0), lambda: svgfig.icon('lock', 0, 0, 40),
                    lambda: svgfig.icon('lock', 0, 0, 20, 'red')):
            with self.assertRaises(ValueError):
                bad()

    def test_fluent_icons_and_network_symbols_pass_the_figure_checks(self):
        import json
        fluent = json.loads(svgfig.ICON_SETS['fluent:'].read_text())
        self.assertEqual(fluent['style'], 'fill')
        self.assertTrue((svgfig.ICON_DIR / 'LICENSE-fluent.txt').is_file())
        self.assertFalse([n for n in svgfig.icon_names() if n.startswith('brand-')])
        self.assertIn('fluent:router', svgfig.icon_names('router'))
        self.assertIn('layout-kanban', svgfig.icon_names('kanban'))
        self.fill_live_contract()
        drawn = svgfig.icon('fluent:server', 10, 10, 24, svgfig.NAVY['ink'])
        self.assertIn('stroke="none"', drawn)
        body = drawn + ''.join(svgfig.icon(n, 10 + (i % 18) * 25, 40 + (i // 18) * 25, 20, svgfig.PURPLE['ink'])
                               for i, n in enumerate(svgfig.icon_names('fluent:')))
        body += svgfig.router(60, 150) + svgfig.switch(160, 150) + svgfig.firewall(260, 150) + svgfig.access_point(370, 150)
        body += svgfig.text(235, 190, 'Router', 11)
        svgfig.write(self.section / '1.1-fig-net.svg', svgfig.figure(470, 200, body, 'Network symbols and Fluent icons'))
        notes = self.section / 'N-Study-Notes.md'
        notes.write_text('# Core\n### 1. Idea\nText.\n\n![Network](1.1-fig-net.svg)\n')
        self.assertEqual(validate.check_figures(self.section, notes), [])
        self.assertEqual(validate.figure_size_warnings(self.section), [])

    def test_callout_labels_are_checked_for_numbers_and_size(self):
        self.fill_live_contract()
        notes = self.section / 'N-Study-Notes.md'
        notes.write_text('# Core\n### 1. Idea\nText.\n\n![Port](1.1-fig-port.svg)\n')
        fig = self.section / '1.1-fig-port.svg'
        fig.write_text(svgfig.figure(470, 40, svgfig.callout(5, 20, 'HTTPS', ' = port 443'), 'Port label'))
        self.assertIn('shows 443', '\n'.join(validate.check_figures(self.section, notes)))
        fig.write_text(svgfig.figure(470, 40, svgfig.callout(5, 20, 'HTTPS', ' = lock', size=6), 'Small label'))
        self.assertIn('prints at 6.0', '\n'.join(validate.figure_size_warnings(self.section)))
        split = '<text x="5" y="20" font-size="11"><tspan x="5">1</tspan><tspan x="40">2</tspan></text>'
        fig.write_text(svgfig.figure(470, 40, split, 'Two runs'))
        self.assertEqual(validate.check_figures(self.section, notes), [])
        override = '<text x="5" y="20" font-size="11">a <tspan font-size="6">b</tspan></text>'
        fig.write_text(svgfig.figure(470, 40, override, 'Small run'))
        self.assertIn('prints at 6.0', '\n'.join(validate.figure_size_warnings(self.section)))

    def test_security_profile_needs_a_wellformed_objective_map(self):
        self.fill_live_contract()
        hub = json.loads((self.kit / 'hub.json').read_text())
        hub['profile'] = 'security'
        (self.kit / 'hub.json').write_text(json.dumps(hub))
        self.assertIn('needs objectives.md', '\n'.join(validate.check_kit(self.kit)))
        (self.kit / 'objectives.md').write_text(
            '| Objective | Item | Course sections | Status | Where in the notes |\n| --- | --- | --- | --- | --- |\n'
            '| 1.1 | Technical | 1.1, 1.2 | covered | 1.1 Core 3 |\n'
            '| 1.2 | Bollards | 1.1, 6.1 | later module | Module 6 |\n')
        self.assertEqual(validate.check_kit(self.kit), [])
        (self.kit / 'objectives.md').write_text(
            '| 1.1 | Technical | 1.1 | done | 1.1 |\n| 1.2 | Honeypot | 1.1 | covered | 9.9 Core 1 |\n')
        errors = '\n'.join(validate.check_kit(self.kit))
        self.assertIn('status must be one of', errors)
        self.assertIn('Where must name sections on hand', errors)

    def test_security_acronyms_need_an_abbreviations_row_and_a_current_map(self):
        self.fill_live_contract()
        folders = validate.section_folders(self.kit)
        self.assertIn('add acronyms.md', '\n'.join(validate.acronym_warnings(self.kit, folders)))
        (self.section / 'N-Study-Notes.md').write_text(
            '# Core\n\n**Abbreviations**\n\n| Short form | Stands for | Meaning |\n| --- | --- | --- |\n'
            '| CSO, CISO | Chief Security Officer, Chief Information Security Officer | x |\n\n'
            '### 1. Roles\nThe CISO and the CSO read the ACL. AES-256 protects it.\n')
        (self.kit / 'acronyms.md').write_text(
            '| Acronym | Spelled out | Where |\n| --- | --- | --- |\n'
            '| ACL | Access Control List | 1.1 |\n| CISO | Chief Information Security Officer | 1.1 |\n'
            '| AES | Advanced Encryption Standard | later module |\n| AES-256 | AES 256-bit | 1.1 |\n'
            '| XSS | Cross-site Scripting | later module |\n'
            '| PCI DSS | Payment Card Industry Data Security Standard | later module |\n| TACACS+ | Terminal Access Controller Access Control System Plus | later module |\n')
        self.assertTrue({'PCI DSS', 'TACACS+'} <= {r[0] for r in validate.read_acronyms(self.kit)})
        warnings = '\n'.join(validate.acronym_warnings(self.kit, folders))
        self.assertIn('without a TERMS entry: ACL, AES-256', warnings)
        self.assertNotIn('CISO,', warnings)
        (self.section / 'N-Study-Notes.md').write_text(
            '# Core\n\n### 1. Roles\n\n> [!TIP]\n> **TERMS:**\n> - **ACL**: Access Control List, who may do what\n'
            '> - **CSO, CISO**: security officers\n> - **AES-256**: a 256-bit key cipher\n\n'
            'The CISO and the CSO read the ACL. AES-256 protects it.\n')
        self.assertNotIn('without a TERMS entry', '\n'.join(validate.acronym_warnings(self.kit, folders)))
        self.assertNotIn('stale', warnings)
        (self.kit / 'acronyms.md').write_text(
            '| Acronym | Spelled out | Where |\n| --- | --- | --- |\n| ACL | Access Control List | later module |\n')
        self.assertIn('stale for 1 acronyms', '\n'.join(validate.acronym_warnings(self.kit, folders)))

    def test_orientation_is_fixed_before_printing(self):
        page = notebook.MAP_SECTION + 'a</section>' + notebook.MAP_SECTION + 'b</section>'
        numbered = notebook.number_maps(page)
        self.assertIn('data-map="0"', numbered)
        self.assertIn('data-map="1"', numbered)
        dom = ('<section class="map landscape" data-map="0" data-orient="portrait">'
               '<section class="map landscape" data-map="1" data-orient="landscape">')
        fixed = notebook.apply_orientation(page, dom)
        self.assertEqual(fixed.count('<section class="map portrait">'), 1)
        self.assertEqual(fixed.count('<section class="map landscape">'), 1)
        self.assertLess(fixed.index('map portrait'), fixed.index('map landscape'))
        self.assertNotIn('classList.replace', notebook.PAGE)
        # Overflow on map pages and a last-of-type break rule keep Core full size and drop the blank last page.
        self.assertIn('overflow:hidden', notebook.PAGE)
        self.assertIn('section:last-of-type', notebook.PAGE)

    def test_render_check_reports_undrawn_diagrams(self):
        good = '<title>READY</title>' + '<pre data-processed="true">' * 2
        self.assertEqual(notebook.rendered_ok(good, 2), [])
        problems = notebook.rendered_ok('<title>x</title><pre data-processed="true">', 2)
        self.assertIn('1 of 2 Mermaid diagrams rendered', problems)
        self.assertIn('page did not finish rendering', problems)

    def test_figure_text_past_the_edge_stops_the_build(self):
        dom = '<title>READY</title><body data-cut="crow&#39;s foot"><pre data-processed="true">'
        self.assertEqual(notebook.rendered_ok(dom, 1), ["figure text cut off by the figure edge: crow's foot"])

    @unittest.skipUnless(notebook.shutil.which('swift'), 'needs swift')
    def test_page_check_refuses_a_file_that_is_not_a_pdf(self):
        broken = self.kit / 'broken.pdf'
        broken.write_text('%PDF-1.4 cut short')
        with self.assertRaisesRegex(RuntimeError, 'cannot be read'):
            notebook.check_pages(broken, '')

    def test_page_check_fails_blank_pages_and_warns_on_stranded_lines(self):
        listing = ('1\t90\t5.1 Title\tIt covers Texas:\n2\t40\tTEST MOVE: Pick one.\t7. Where it goes\n'
                   '3\t12\tGiven the data\tSteps:\n4\t0\t\t\n5\t9\tTop\tdecision goes\n')
        errors, warnings = notebook.page_problems(
            listing, {'7. Where it goes', '8. Where the decision goes'}, {'Steps:'})
        self.assertEqual(errors, ['page 4 is blank'])
        self.assertEqual(len(warnings), 4)
        self.assertIn("page 2 ends with '7. Where it goes' and nothing under it", warnings)

    def test_ideas_keep_their_heading_and_test_move_together(self):
        fig = '<div class="fig"><svg><line x1="0"/><path d="M0"/></svg>\n</div>'
        idea = f'<h3>1. A</h3>\n<p class="tags"><span>Exam 3.2</span></p>\n{fig}\n<p>Reason.</p>\n<p class="test">Do.</p>'
        out = notebook.keep_together(idea)
        self.assertIn('<div class="tail"><p>Reason.</p>', out)  # an SVG <line> is not an open <li>
        self.assertTrue(out.startswith('<div class="lead"><h3>1. A</h3>'))
        self.assertLess(out.index('</svg>'), out.index('<div class="tail">'))
        short = notebook.keep_together('<h3>2. B</h3>\n<p>One.</p>\n<p class="test">Do.</p>')
        self.assertTrue(short.startswith('<div class="lead">') and short.endswith('</div>'))
        self.assertEqual(short.count('<div'), short.count('</div>'))

    def test_only_the_abbreviations_table_may_split_across_pages(self):
        table = "| A | B |\n| --- | --- |\n| x | y |\n"
        with tempfile.TemporaryDirectory() as tmp:
            notes = Path(tmp) / "Study-Notes.md"
            notes.write_text(f"# 1.1 Core\n\nIntro.\n\n**Abbreviations**\n\n{table}\n## A. One\n\n### 1. Idea\n\nText.\n\n{table}")
            body = notebook.core_html(notes)
        self.assertEqual(body.count('<table class="splits">'), 1)
        self.assertLess(body.index('class="splits"'), body.index("<h3>"))
        self.assertIn("<table>", body[body.index("<h3>"):])

    def test_figure_checker_reads_figures_and_chrome_output(self):
        svg = '<svg viewBox="0 0 470 100"><text>A &amp; B</text></svg>'
        with tempfile.TemporaryDirectory() as tmp:
            good = Path(tmp) / "x-fig-a.svg"
            good.write_text(svg)
            self.assertEqual(checker.find_figures([Path(tmp)]), [good])
            self.assertIn('data-id="x-fig-a"', checker.page([good]))
            (Path(tmp) / "x-fig-b.svg").write_text("<svg></svg>")
            with self.assertRaisesRegex(ValueError, "viewBox"):
                checker.find_figures([Path(tmp)])
        with tempfile.TemporaryDirectory() as tmp, self.assertRaisesRegex(ValueError, "no .svg"):
            checker.find_figures([Path(tmp)])
        dom = '<pre id="problems">[["x-fig-a","outside the figure","A &amp; B"]]</pre>'
        self.assertEqual(checker.read_problems(dom), [["x-fig-a", "outside the figure", "A & B"]])
        with self.assertRaises(RuntimeError):  # silence from Chrome is never a pass
            checker.read_problems("<html></html>")

    def test_author_notes_stay_on_disk_and_exam_lines_become_tags(self):
        self.assertNotIn('Maps first', notebook.drop_author_intro('\nMaps first. Two pages.\n\n## A\n'))
        kept = notebook.drop_author_intro('\nReading 1 (see the ledger for why). Learn topic 3 first.\n\n## A\n')
        self.assertEqual(kept.splitlines()[0], 'Learn topic 3 first.')
        self.assertEqual(notebook.drop_author_intro('\n## A\nText on a ledger.\n'), '\n## A\nText on a ledger.\n')
        tagged = notebook.tag_lines('### 1. Zones\n*SY0-701 3.2: Apply principles* · *Builds on Core 4.*\n\nText.\n')
        self.assertIn('<p class="tags"><span>Exam 3.2</span><span>builds on Core 4</span></p>', tagged)
        self.assertNotIn('Apply principles', tagged)
        reason = '### 1. A\n*Builds on Core 6*: the tables these commands build.\n'
        self.assertEqual(notebook.tag_lines(reason), reason)
        wrapped = notebook.drop_author_intro('\nMaps first. Two pages\nabout routers.\n\n## A\n')
        self.assertNotIn('routers', wrapped)
        ledger = '\nA distributed ledger records transactions. Replicas agree.\n\n## A\n'
        self.assertIn('A distributed ledger', notebook.drop_author_intro(ledger))
        prose = '### 1. Zones\n**Builds on:** the exposed hosts that the outer firewall protects in every design here.\n'
        self.assertEqual(notebook.tag_lines(prose), prose)

    def test_concept_hubs_open_their_own_sections(self):
        core = ''.join(f'<h2 class="section">{t}</h2>' for t in
                       ('Frequency tables', 'D. Local area networks', 'B. Word meaning, tone, &amp; mood'))
        for label, title in (('Frequency table', 'Frequency tables'), ('D. LAN', 'Local area networks'),
                             ('Word meaning', 'Word meaning')):
            self.assertIn(title, notebook.hub_heading(core, label) or '')
        self.assertIsNone(notebook.hub_heading(core, 'Keyed encryption'))

    def test_fill_in_map_hides_answers_and_their_colours(self):
        code = ('flowchart TD\n  S(["SORT"])\n  Q{"Which?"}\n  A("ALLOW it")\n  B("BLOCK it")\n  S --> Q\n'
                '  Q -->|in| A\n  Q -->|out| B\n  class S root\n  class Q intro\n  class A hubD\n  class B hubI\n'
                '  linkStyle 1 stroke:#6FA98A\n  classDef hubD fill:#E7F4EC,stroke:#6FA98A\n')
        blank = notebook.fill_in_map(code)
        self.assertNotIn('ALLOW', blank)
        self.assertNotIn('BLOCK', blank)
        self.assertNotIn('class A hubD', blank)
        self.assertNotIn('linkStyle', blank)
        self.assertIn('class A,B blank', blank)
        self.assertIn('Which?', blank)
        inline = notebook.fill_in_map('flowchart TD\nQ{"Which?"}:::root\nQ -->|stable needs| A1["Predictive"]:::hubD\n')
        self.assertNotIn('Predictive', inline)
        self.assertNotIn('hubD', inline)
        self.assertIn('stable needs', inline)
        self.assertIsNone(notebook.fill_in_map('flowchart TD\n Q --> A\n A[Bare answer]\n'))
        self.assertIn('classDef hubD fill:#26785A', notebook.strong_map(code))

    def test_scene_parts_stay_on_the_palette_with_readable_white_text(self):
        body = ''.join([scene.title('Claim'), scene.server(40, 60), scene.laptop(100, 60), scene.cloud(160, 60),
                        scene.person(210, 60), scene.attacker(250, 60), scene.packet(300, 60), scene.router_disc(340, 60),
                        scene.switch_box(400, 60), scene.wall(0, 100, 20, 60), scene.tunnel(40, 160, 130, label='pipe'),
                        scene.flow([(180, 130), (260, 130)]), scene.stop(280, 130), scene.ok(310, 130),
                        scene.tile(350, 130, 'lock'), scene.hexagon(410, 130, 20), scene.pill(440, 160, 'ALLOW')])
        path = self.section / '1.1-fig-scene.svg'
        svgfig.write(path, svgfig.figure(470, 180, body, 'Every scene part'))
        self.assertEqual({c.upper() for c in validate.re.findall(r'#[0-9A-Fa-f]{6}', path.read_text())}
                         - validate.FIGURE_COLORS, set())

        def light(value):
            parts = [int(value[i:i + 2], 16) / 255 for i in (1, 3, 5)]
            return sum(k * (v / 12.92 if v <= .04045 else ((v + .055) / 1.055) ** 2.4)
                       for k, v in zip((.2126, .7152, .0722), parts))
        for colour in (scene.GREEN, scene.NAVY, scene.PURPLE, scene.ORANGE, scene.GREY):
            self.assertGreaterEqual(1.05 / (light(colour['solid']) + .05), 4.5, colour['solid'])

    def test_new_kit_passes_the_course_checks_and_refuses_a_taken_name(self):
        for name in ('BU-1', 'BU-2'):
            (self.kit / 'T' / name).mkdir(parents=True)
        kit = new_kit.start(self.kit / 'T' / 'BU-1', 'BU-1 Business', 'Business', '2027 Winter', 'general', anki='light')
        self.assertEqual(validate.check_kit(kit), ['No Chapter-NN/<section>/ folders'])
        self.assertEqual(validate.kit_status(kit), ['status: no sections yet'])
        scaffold.scaffold(kit, '1.1', 1, 'First')
        self.assertIn('status: 1 collecting', validate.kit_status(kit))
        with self.assertRaisesRegex(ValueError, 'already exists'):
            new_kit.start(self.kit / 'T' / 'BU-1', 'BU-1 Business', 'Other', '2027 Winter', 'general')
        with self.assertRaisesRegex(ValueError, 'belongs to BU-1'):
            new_kit.start(self.kit / 'T' / 'BU-2', 'BU-2 B', 'Business', '2027 Winter', 'general')
        self.assertFalse((self.kit / 'T' / 'BU-2' / 'Chapter-Kits').exists())
        (self.kit / 'T' / 'IT-100').mkdir()
        with self.assertRaisesRegex(ValueError, "IT-100 uses the prefix 'IT'"):
            new_kit.start(self.kit / 'T' / 'IT-100', 'IT-100 IT', 'Tech', '2027 Winter', 'technical')

    def test_closed_term_keeps_its_kit_valid_and_files_notebooks_beside_it(self):
        self.fill_live_contract()
        (self.kit / 'SOURCES.md').write_text('[deck](../Week-01/Materials/deck.pptx)')
        self.assertIn('Missing source: ../Week-01/Materials/deck.pptx', validate.check_kit(self.kit))
        hub = json.loads((self.kit / 'hub.json').read_text())
        (self.kit / 'hub.json').write_text(json.dumps({**hub, 'term_closed': 'December'}))
        self.assertIn('term_closed must be a YYYY-MM-DD date', '\n'.join(validate.check_kit(self.kit)))
        (self.kit / 'hub.json').write_text(json.dumps({**hub, 'term_closed': '2026-12-22'}))
        self.assertIn('needs archive', '\n'.join(validate.check_kit(self.kit)))
        (self.kit / 'hub.json').write_text(json.dumps({**hub, 'term_closed': '2026-12-22', 'archive': 'Drive'}))
        self.assertEqual(validate.check_kit(self.kit), [])
        self.assertIn('1 source links point to files now in the archive', '\n'.join(validate.kit_warnings(self.kit)))
        self.assertEqual(notebook.week_work(self.kit / 'gone', 4, closed=True), self.kit / 'gone' / 'Notebooks')

    def test_status_names_the_sections_each_check_waits_on(self):
        for name, state in (('1.2', {'status': 'ready', 'verification': {'local': 'passed', 'render': 'passed'}, 'revised': '2026-12-01'}),
                            ('1.10', {'status': 'complete', 'verification': dict.fromkeys(('local', 'render', 'import'), 'passed')})):
            folder = self.kit / 'Chapter-01' / name
            folder.mkdir()
            (folder / 'state.json').write_text(json.dumps(state))
        self.assertEqual(validate.kit_status(self.kit),
                         ['status: 1 complete, 1 ready', 'waiting on Sol review: 1.2', 'waiting on iPad check: 1.2'])

    def test_one_failed_notebook_does_not_stop_the_others(self):
        kit = self.kit / 'T-100' / 'Chapter-Kits'
        (kit.parent / 'Week-01_x').mkdir(parents=True)
        for name in ('1.1', '1.2', '1.3'):
            folder = kit / 'Chapter-01' / name
            folder.mkdir(parents=True)
            (folder / 'state.json').write_text(json.dumps({'status': 'ready', 'week': 1, 'title': 'T'}))
        (kit / 'hub.json').write_text(json.dumps({'goodnotes_course': 'T-100 Test'}))
        (kit / 'overall-flow.mmd').write_text('flowchart LR\n S --> CH1_1\n')

        def render(page, count, out):
            if '_1.2_' in out.name:
                raise RuntimeError('1.2 has a bad map')
            out.write_text('pdf')
        with patch.object(notebook.validate_kit, 'check_kit', return_value=[]), \
                patch.object(notebook, 'section_html', return_value=('', 0)), \
                patch.object(notebook, 'render', side_effect=render), contextlib.redirect_stdout(io.StringIO()):
            with self.assertRaisesRegex(RuntimeError, '1 of 4 notebooks not built:\n  1.2 has a bad map'):
                notebook.build(kit, None, False)
        self.assertEqual(sorted(p.name for p in kit.parent.rglob('*.pdf')),
                         ['T-100_1.1_T_GoodNotes.pdf', 'T-100_1.3_T_GoodNotes.pdf', 'T-100_Course-Overview_GoodNotes.pdf'])

    def test_chrome_is_stopped_once_its_output_is_complete(self):
        fake = self.kit / 'chrome'
        fake.write_text('#!/bin/sh\nfor a in "$@"; do case "$a" in --print-to-pdf=*) out="${a#*=}";; esac; done\n'
                        'if [ -n "$out" ]; then sleep 1; printf "new %%%%EOF\\n" > "$out"; else echo "<html></html>"; fi\nsleep 60\n')
        fake.chmod(0o755)
        pdf = self.kit / 'n.pdf'
        pdf.write_text('old %%EOF\n')  # an earlier PDF must not pass for this run's
        started = time.monotonic()
        with patch.object(notebook, 'CHROME', fake):
            self.assertEqual(notebook.chrome('--dump-dom', 'x').stdout, '<html></html>\n')
            notebook.chrome(f'--print-to-pdf={pdf}', 'x')
        self.assertEqual(pdf.read_text(), 'new %%EOF\n')
        self.assertLess(time.monotonic() - started, 20)

    def test_overview_is_rebuilt_only_when_the_overall_map_changed(self):
        course = self.kit / 'T-100'
        kit = course / 'Chapter-Kits'
        kit.mkdir(parents=True)
        (kit / 'hub.json').write_text(json.dumps({'goodnotes_course': 'T-100 Test'}))
        (kit / 'overall-flow.mmd').write_text('flowchart LR\n S --> CH1_1\n')
        with patch.object(notebook.validate_kit, 'check_kit', return_value=[]), \
                patch.object(notebook, 'render', side_effect=lambda h, n, out: out.write_text('pdf')) as render, \
                contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(len(notebook.build(kit, None, False)), 1)
            self.assertEqual(notebook.build(kit, None, False), [])
            self.assertEqual(render.call_count, 1)

    def test_notebook_goes_to_matching_week_work_folder(self):
        course = self.kit / 'course'
        for name in ('Week-04_2026-09-28_to_2026-10-04', 'Weeks-14-15_Finals_2026-12-07_to_2026-12-17'):
            (course / name).mkdir(parents=True)
        self.assertEqual(notebook.week_work(course, 4).parent.name, 'Week-04_2026-09-28_to_2026-10-04')
        self.assertEqual(notebook.week_work(course, 15).parent.name, 'Weeks-14-15_Finals_2026-12-07_to_2026-12-17')
        with self.assertRaises(FileNotFoundError):
            notebook.week_work(course, 5)
        self.assertEqual(notebook.pdf_name(Path('IT-100'), '4.1', 'The Web'), 'IT-100_4.1_The-Web_GoodNotes.pdf')

    def test_notebook_refuses_collecting_section_before_rendering(self):
        (self.kit / 'hub.json').write_text(json.dumps({'goodnotes_course': 'T-100 Test'}))
        (self.section / 'state.json').write_text(json.dumps({'status': 'collecting', 'week': 1, 'title': 'T'}))
        with patch.object(notebook.validate_kit, 'check_kit', return_value=[]), \
                patch.object(notebook, 'render') as render:
            with self.assertRaisesRegex(ValueError, 'collecting'):
                notebook.build(self.kit, None, False)
        render.assert_not_called()

    def test_notebook_refuses_kit_that_fails_contract(self):
        with patch.object(notebook, 'render') as render:
            with self.assertRaisesRegex(ValueError, 'kit contract failed'):
                notebook.build(self.kit, None, False)
        render.assert_not_called()
    def test_course_overview_notebook_has_one_page_per_chapter(self):
        (self.kit / 'overall-flow.mmd').write_text(
            'flowchart LR\nS["COURSE"]\nS --> CH1_1\nCH1_1["1.1 A"]\nCH1_1 --> X["x"]\n'
            'S --> CH2_1\nCH2_1["2.1 B"]\nCH2_1 --> Y["y"]\n')
        page, diagrams = notebook.overview_html(self.kit, 'MA-235 Statistics')
        self.assertEqual(diagrams, 3)
        self.assertEqual(page.count('<pre class="mermaid">'), 3)
        self.assertIn('Overall map · Chapter 2', page)
        (self.kit / 'overall-flow.mmd').write_text('flowchart LR\nS --> CH1_1\n')
        self.assertEqual(notebook.overview_html(self.kit, 'MA-235 Statistics')[1], 1)

    def test_core_drops_quiz_why_and_retrieval(self):
        core = notebook.extract_core('# 1.1 Core\nKeep this.\n\n# 1.1 Quiz why\nOfficial stem\n\n# 1.1 Retrieval\nPrompt\n')
        self.assertEqual(core, '# 1.1 Core\nKeep this.\n')

    def test_alert_label_joins_first_paragraph_without_literal_quote_marker(self):
        notes = self.section / '1.1-Study-Notes.md'
        notes.write_text('# 1.1 Core\n\n> [!NOTE]\n> The slides define it.\n>\n> Second paragraph.\n\n'
                         '> [!tip]\n>\n> After a blank line.\n')
        body = notebook.core_html(notes)
        self.assertNotIn('&gt;', body)
        self.assertIn('<p><strong>NOTE:</strong> The slides define it.</p>\n<p>Second paragraph.</p>', body)
        self.assertIn('<p><strong>TIP:</strong> After a blank line.</p>', body)

    def test_map_title_drops_course_tag_and_restores_acronyms(self):
        for name in ('it-3.1-address-flow.mmd', 'stats-3.1-address-flow.mmd', '3.1-address-flow.mmd'):
            self.assertEqual(notebook.map_title('3.1', Path(name)), 'Address')
        self.assertEqual(notebook.map_title('4.1', Path('it-4.1-https-flow.mmd')), 'HTTPS')
        self.assertEqual(notebook.map_title('4.1', Path('it-4.1-error-flow.mmd')), 'Error Sort')
        self.assertEqual(notebook.map_title('4.1', Path('it-4.1-decision-flow.mmd')), 'Quiz Sort')

    def test_notebook_needs_exactly_one_canonical_notes_file(self):
        (self.section / 'A-Study-Notes.md').write_text('# Core\nA\n')
        (self.section / 'B-Study-Notes.md').write_text('# Core\nB\n')
        with self.assertRaisesRegex(ValueError, 'exactly one'):
            notebook.section_html('1.1', self.section, 'C', 1, 'T')

    def test_render_retries_once_then_refuses_without_printing(self):
        good = '<title>READY</title><pre data-processed="true">'
        out = self.kit / 'n.pdf'
        calls = []

        def fake_chrome(*args):
            calls.append(args[0])
            if args[0] == '--dump-dom':
                return unittest.mock.Mock(stdout='' if calls.count('--dump-dom') == 1 else good)
            Path(args[0].split('=', 1)[1]).write_text('pdf')
            return unittest.mock.Mock(stdout='')
        with patch.object(notebook, 'CHROME', Path(sys.executable)), patch.object(notebook, 'chrome', fake_chrome), \
                patch.object(notebook, 'check_pages', return_value=[]):
            notebook.render('<html></html>', 1, out)
        self.assertEqual(out.read_text(), 'pdf')
        self.assertEqual(calls.count('--dump-dom'), 2)
        out.write_text('previous')
        with patch.object(notebook, 'CHROME', Path(sys.executable)), \
                patch.object(notebook, 'chrome', lambda *a: unittest.mock.Mock(stdout='')):
            with self.assertRaisesRegex(RuntimeError, '0 of 1 Mermaid diagrams'):
                notebook.render('<html></html>', 1, out)
        self.assertEqual(out.read_text(), 'previous')

if __name__ == '__main__':
    unittest.main()
