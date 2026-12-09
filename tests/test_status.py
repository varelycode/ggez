import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import unittest
from scripts import ggez

ROOT = Path(__file__).resolve().parents[1]


class StatusTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix='ggez-status-')
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name).resolve()
        before, desired = ggez.plan_init(self.root)
        ggez.apply_init(self.root, before, desired)
        self.feature = ggez.create_feature(self.root, 'Login')
        self.brief = ('# Login\n\n**Goal:** Let people sign in\n\n'
                      '**Approval:** Reviewer, 2026-10-06\n\n'
                      '## Context — **Required**\n\n'
                      '- [Login design](docs/login.md) — Defines the approved flow.\n\n'
                      '## Acceptance checks\n\n- [ ] Login works\n- [ ] Reviewer accepts the outcome\n')
        self.tasks = ('# Tasks\n\n**Approval:** Reviewer, 2026-10-06\n\n## Queue\n\n'
                      '- [ ] TASK-1 — Setup\n\n  - **Result:** Pending\n\n'
                      '- [ ] TASK-2 — Login\n\n  - **Result:** Pending\n'
                      '  - Done when: A valid account can sign in.\n')
        self.write('brief.md', self.brief)
        self.write('tasks.md', self.tasks)
        ggez.revise_document(self.root, self.feature, 'brief')
        ggez.revise_document(self.root, self.feature, 'tasks')
        self.brief = (self.feature / 'brief.md').read_text()
        self.tasks = (self.feature / 'tasks.md').read_text()

    def write(self, name, content):
        (self.feature / name).write_text(content)

    def status(self):
        return ggez.feature_status(self.root, self.feature)

    def cli_status(self):
        result = subprocess.run([sys.executable, '-B', str(ROOT / 'scripts/ggez.py'),
                                 'status', '--project', str(self.root), self.feature.name],
                                capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        return result.stdout

    def set_result(self, task_id, result):
        path = self.feature / 'tasks.md'
        text = path.read_text()
        pattern = (r'(^- \[[ xX]\] ' + re.escape(task_id) + r' (?:—|-) [^\n]+\n)'
                   r'(.*?)(?=^- \[[ xX]\] TASK-|\Z)')
        match = re.search(pattern, text, re.M | re.S)
        self.assertIsNotNone(match)
        body = re.sub(r'(\*\*Result:\*\*\s*)[^\n]+', r'\g<1>' + result,
                      match.group(2), count=1)
        checked = 'x' if result == 'Pass' else ' '
        header = re.sub(r'^- \[[ xX]\]', '- [' + checked + ']', match.group(1))
        path.write_text(text[:match.start()] + header + body + text[match.end():])

    def accept(self):
        path = self.feature / 'brief.md'
        path.write_text(path.read_text().replace('- [ ]', '- [x]'))

    def pass_tasks(self):
        self.set_result('TASK-1', 'Pass')
        self.set_result('TASK-2', 'Pass')

    def complete(self):
        self.pass_tasks()
        self.accept()

    def usage(self, rows):
        path = self.root / '.ggez/features/login/usage.jsonl'
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text('\n'.join(json.dumps(row) for row in rows))
        return path

    def test_approved_pending_work_is_ready(self):
        result = self.status()
        self.assertEqual((result['state'], result['stage']), ('Ready', 'Implementation'))
        self.assertEqual(result['completed'], 0)
        self.assertIn('TASK-1', result['current'])
        self.assertIn('Unavailable', result['time'])

    def test_draft_brief_needs_approval(self):
        self.write('brief.md', '# Brief\n\n**Goal:** [Goal]\n\n**Approval:** [Reviewer]\n')
        result = self.status()
        self.assertEqual((result['stage'], result['reason']), ('Brief', 'Approval required'))

    def test_context_accepts_references_or_exact_none_statement(self):
        self.assertTrue(ggez.valid_context(self.brief))
        notes = self.brief.replace(
            '## Context — **Required**\n\n',
            '## Context — **Required**\n\nRead these sources before tasks.\n\n').replace(
            '## Acceptance checks',
            '**Architecture**\n\n- One CLI reads the workflow files.\n\n## Acceptance checks')
        self.assertTrue(ggez.valid_context(notes))
        context = ('## Context — **Required**\n\n'
                   'None beyond AGENTS.md and this Brief\n\n')
        exact_none = re.sub(r'## Context — \*\*Required\*\*\n.*?(?=## Acceptance)',
                            context, self.brief, flags=re.S)
        self.assertTrue(ggez.valid_context(exact_none))

    def test_invalid_context_requires_brief_approval(self):
        invalid = [
            '',
            '- [Path or URL] — [Why the agent needs it]',
            '- docs/login.md',
            '- Login design — Defines the flow.',
            '\n'.join('- docs/source' + str(index) + '.md — Needed.'
                      for index in range(1, 7)),
        ]
        pattern = r'## Context — \*\*Required\*\*\n.*?(?=## Acceptance)'
        for body in invalid:
            with self.subTest(body=body):
                replacement = '## Context — **Required**\n\n' + body + '\n\n'
                self.write('brief.md', re.sub(pattern, replacement, self.brief, flags=re.S))
                result = self.status()
                self.assertEqual((result['stage'], result['reason']),
                                 ('Brief', 'Approval required'))

    def test_blank_goal_does_not_read_next_field(self):
        self.write('brief.md', '# Brief\n\n**Goal:**\n\n**Approval:** Reviewer\n')
        self.assertEqual(self.status()['stage'], 'Brief')

    def test_missing_tasks_and_empty_queue_have_no_percentage(self):
        for content in ('', '# Tasks\n\n## Queue\n'):
            self.write('tasks.md', content)
            result = self.status()
            self.assertEqual(result['total'], 0)
            self.assertEqual(result['reason'], 'Missing prerequisite')

    def test_draft_tasks_need_approval(self):
        self.write('tasks.md', self.tasks.replace('Reviewer, 2026-10-06', '[Reviewer]'))
        self.assertEqual(self.status()['stage'], 'Tasks')
        self.assertEqual(self.status()['reason'], 'Approval required')

    def test_passed_task_is_counted_and_advances_current_task(self):
        self.set_result('TASK-1', 'Pass')
        result = self.status()
        self.assertEqual(result['completed'], 1)
        self.assertIn('TASK-2', result['current'])
        self.assertEqual(result['state'], 'Ready')

    def test_failure_results_map_to_fixed_reasons(self):
        for task_result, reason in [('Fail', 'Check failed'),
                                    ('Blocked', 'Missing prerequisite'),
                                    ('Interrupted', 'Run interrupted')]:
            self.write('tasks.md', self.tasks)
            self.set_result('TASK-1', task_result)
            info = self.status()
            self.assertEqual(info['reason'], reason)
            self.assertEqual(info['state'], 'Needs attention')

    def test_checked_and_result_state_must_agree(self):
        self.write('tasks.md', self.tasks.replace('- [ ] TASK-1', '- [x] TASK-1'))
        with self.assertRaisesRegex(ggez.ProjectError, 'checked exactly'):
            self.status()
        self.write('tasks.md', self.tasks.replace('**Result:** Pending', '**Result:** Pass', 1))
        with self.assertRaisesRegex(ggez.ProjectError, 'checked exactly'):
            self.status()

    def test_each_task_requires_one_valid_result(self):
        self.write('tasks.md', self.tasks.replace('  - **Result:** Pending\n\n', '', 1))
        with self.assertRaisesRegex(ggez.ProjectError, 'exactly one Result'):
            self.status()
        duplicate = self.tasks.replace('  - **Result:** Pending',
                                       '  - **Result:** Pending\n  - **Result:** Pending', 1)
        self.write('tasks.md', duplicate)
        with self.assertRaisesRegex(ggez.ProjectError, 'exactly one Result'):
            self.status()
        self.write('tasks.md', self.tasks.replace('**Result:** Pending', '**Result:** Maybe', 1))
        with self.assertRaisesRegex(ggez.ProjectError, 'Invalid task Result'):
            self.status()

    def test_duplicate_tasks_are_rejected(self):
        duplicate = self.tasks + '\n- [ ] TASK-1 — Duplicate\n\n  - **Result:** Pending\n'
        self.write('tasks.md', duplicate)
        with self.assertRaisesRegex(ggez.ProjectError, 'Duplicate task'):
            self.status()

    def test_all_passing_tasks_need_brief_acceptance(self):
        self.pass_tasks()
        info = self.status()
        self.assertEqual((info['stage'], info['state'], info['reason']),
                         ('Review', 'Needs attention', 'Approval required'))

    def test_complete_requires_every_brief_acceptance_check(self):
        self.complete()
        self.assertEqual(self.status()['state'], 'Complete')
        brief = (self.feature / 'brief.md').read_text()
        self.write('brief.md', brief.replace('- [x] Login', '- [ ] Login'))
        self.assertNotEqual(self.status()['state'], 'Complete')

    def test_malformed_brief_acceptance_check_is_rejected(self):
        self.complete()
        brief = (self.feature / 'brief.md').read_text()
        self.write('brief.md', brief.replace('- [x] Login', '- [!] Login'))
        with self.assertRaisesRegex(ggez.ProjectError, 'Malformed Brief acceptance'):
            self.status()

    def test_usage_counts_retries_dedupes_and_excludes_wait(self):
        row = {'attempt_id': 'a', 'execution_seconds': 3,
               'approval_wait_seconds': 100, 'outcome': 'failed'}
        self.usage([row, row, {'attempt_id': 'b', 'execution_seconds': 4, 'outcome': 'passed'}])
        self.assertEqual(self.status()['time'], '7.0s recorded')

    def test_missing_and_partial_timing_are_labeled(self):
        self.usage([{'attempt_id': 'a'}])
        self.assertIn('Unavailable', self.status()['time'])
        self.usage([{'attempt_id': 'a', 'execution_seconds': 3}, {'attempt_id': 'b'}])
        self.assertEqual(self.status()['time'], '3.0s recorded (partial coverage)')
        self.usage([{'attempt_id': 'a', 'execution_seconds': 3, 'timing_complete': False}])
        self.assertIn('partial coverage', self.status()['time'])

    def test_invalid_timing_and_conflicting_duplicates_are_rejected(self):
        cases = [
            [{'attempt_id': 'a', 'execution_seconds': -1}],
            [{'attempt_id': 'a', 'execution_seconds': True}],
            [{'attempt_id': 'a', 'execution_seconds': float('nan')}],
            [{'attempt_id': 'a', 'execution_seconds': 1e308},
             {'attempt_id': 'b', 'execution_seconds': 1e308}],
            [{'attempt_id': 'a', 'execution_seconds': 2},
             {'attempt_id': 'a', 'execution_seconds': 3}],
        ]
        for rows in cases:
            self.usage(rows)
            with self.assertRaises(ggez.ProjectError):
                self.status()

    def test_cli_status_has_fixed_sections_and_is_repeatable_and_read_only(self):
        self.set_result('TASK-1', 'Pass')
        self.usage([{'attempt_id': 'a', 'execution_seconds': 3},
                    {'attempt_id': 'b', 'task_id': 'TASK-2', 'execution_seconds': 4}])
        before = {p: p.read_bytes() for p in self.root.rglob('*') if p.is_file()}
        first = self.cli_status()
        divider = '\n' + '─' * 40 + '\n'
        revisions = ''.join(label + ': ' + value + '\n'
                            for label, value in self.status()['revision_fields'])
        self.assertEqual(first, divider.join([
            'Feature: login\nStage: Implementation\nCompleted: 1/2 (50%)\n',
            'CURRENT TASK\n\nTask: TASK-2 — Login\nResult: Pending\n'
            'Finish line: A valid account can sign in.\n'
            'Task checks: Unavailable (no per-check results)\n',
            'TO CONTINUE\n\n'
            'Previous task passed: TASK-1 — Setup\n'
            'If review is pending, review it before starting this task.\n'
            'Work on this approved task with your agent.\nMode: Verified\n'
            'Stop after: One tested task with a recorded Result. Review it before continuing.\n'
            'Stop early on a failed check, blocker, interruption, or scope change.\n',
            'RECORDED TIME\n\nExecution time: 7.0s recorded\nTASK-2: 4.0s recorded\n',
            'REVISIONS\n\n' + revisions,
            f'FILES\n\nbrief.md: {self.feature / "brief.md"}\ntasks.md: {self.feature / "tasks.md"}\n',
        ]))
        self.assertEqual(first, self.cli_status())
        self.assertEqual(before, {p: p.read_bytes() for p in self.root.rglob('*') if p.is_file()})

    def test_cli_names_the_task_that_stopped_even_if_an_earlier_task_is_pending(self):
        for task_result, reason in [('Fail', 'Check failed'),
                                    ('Blocked', 'Missing prerequisite'),
                                    ('Interrupted', 'Run interrupted')]:
            with self.subTest(task_result=task_result):
                self.set_result('TASK-2', task_result)
                output = self.cli_status()
                self.assertIn('Task: TASK-2 — Login\nResult: ' + task_result, output)
                self.assertIn('TASK STOPPED\n\nReason: ' + reason, output)
                self.assertNotIn('TO CONTINUE\n\n', output)

    def test_cli_shows_review_until_the_last_acceptance_check_is_checked(self):
        self.pass_tasks()
        output = self.cli_status()
        self.assertIn('Stage: Review\nCompleted: 2/2 (100%)', output)
        self.assertIn('ACCEPTANCE REVIEW\n\nAcceptance checks: 0/2 checked', output)
        self.assertNotIn('FEATURE COMPLETE', output)
        self.accept()
        self.assertIn('FEATURE COMPLETE\n\nAcceptance checks: 2/2 checked\nOutcome: Accepted.',
                      self.cli_status())

    def test_cli_points_to_stale_task_recovery(self):
        self.write('brief.md', self.brief.replace('Let people sign in', 'Let members sign in'))
        ggez.revise_document(self.root, self.feature, 'brief')
        brief = (self.feature / 'brief.md').read_text()
        self.write('brief.md', brief.replace('[Reviewer and date; leave blank until approved]',
                                             'Fixture reviewer'))
        output = self.cli_status()
        self.assertIn('Stage: Tasks', output)
        self.assertIn('BEFORE CONTINUING\n\nReason: Missing prerequisite', output)
        self.assertIn('Regenerate the tasks, then run ggez revise tasks.', output)
        self.assertIn('Lineage: Stale', output)

    def test_cli_unverified_mode_has_a_different_stop_condition(self):
        self.write('tasks.md', self.tasks.replace('## Queue', '**Mode:** Unverified\n\n## Queue'))
        ggez.revise_document(self.root, self.feature, 'tasks')
        tasks = (self.feature / 'tasks.md').read_text()
        self.write('tasks.md', tasks.replace('[Reviewer and date; leave blank until approved]',
                                             'Fixture reviewer'))
        self.set_result('TASK-1', 'Pass')
        output = self.cli_status()
        self.assertIn('Mode: Unverified\nStop after: All approved tasks pass.', output)
        self.assertNotIn('Previous task passed', output)

    def test_multiple_feature_selection_and_cancel(self):
        ggez.create_feature(self.root, 'Other')
        command = [sys.executable, '-B', str(ROOT / 'scripts/ggez.py'),
                   'status', '--project', str(self.root)]
        selected = subprocess.run(command, input='2\n', capture_output=True, text=True)
        self.assertEqual(selected.returncode, 0, selected.stderr)
        self.assertIn('Feature: other', selected.stdout)
        cancelled = subprocess.run(command, input='', capture_output=True, text=True)
        self.assertEqual(cancelled.returncode, 0)
        self.assertIn('Cancelled', cancelled.stdout)

    def test_bare_command_shows_status_in_initialized_project(self):
        result = subprocess.run([sys.executable, '-B', str(ROOT / 'scripts/ggez.py')],
                                cwd=self.root, capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn('Feature: login', result.stdout)


if __name__ == '__main__':
    unittest.main()
