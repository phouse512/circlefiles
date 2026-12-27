"""Offline smoke tests for the Mac Herdr/Pi dotfiles."""

import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest


REPO = Path(__file__).resolve().parents[1]
LAUNCHER = Path('.config/herdr-core/pi.sh')
SKILL = Path('.pi/agent/skills/herdr/SKILL.md')
ROLES = ('advisor', 'implementer', 'planner', 'researcher', 'reviewer')
FAILURE = 'Herdr: no working Pi installation found on PATH or under nvm.\n'


class LinkSmoke(unittest.TestCase):
    def test_mac_dotfiles_role_links(self):
        with tempfile.TemporaryDirectory(prefix='herdr-links-') as root:
            root = Path(root)
            home = root / 'home'
            home.mkdir()
            default_roles = (REPO / 'roles', Path.home() / '.ansible/roles', Path('/etc/ansible/roles'))
            env = {
                'HOME': str(home),
                'TMPDIR': str(root),
                'PATH': os.environ['PATH'],
                'ANSIBLE_CONFIG': str(REPO / 'ansible.cfg'),
                'ANSIBLE_STDOUT_CALLBACK': 'default',
                'ANSIBLE_ROLES_PATH': os.environ.get('ANSIBLE_ROLES_PATH', os.pathsep.join(map(str, default_roles))),
                'GIT_ALLOW_PROTOCOL': 'file',
                'GIT_CONFIG_NOSYSTEM': '1',
            }
            fixture = {
                'dotfiles_repo': str(REPO),
                'dotfiles_repo_version': 'HEAD',
                'dotfiles_repo_local_destination': str(root / 'checkout'),
                'dotfiles_home': str(home),
            }
            result = subprocess.run(
                ['ansible-playbook', '-i', 'localhost,', str(REPO / 'tests/herdr-links.yml'),
                 '-e', json.dumps(fixture)],
                cwd=REPO, env=env, capture_output=True, text=True,
            )
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

            templates = Path('.config/herdr-core/templates')
            paths = [LAUNCHER, SKILL, *(templates / f'{role}.md' for role in ROLES)]
            for relative in paths:
                with self.subTest(path=str(relative)):
                    link = home / relative
                    target = root / 'checkout' / relative
                    self.assertTrue(link.is_symlink(), link)
                    self.assertEqual(link.readlink(), target)
                    self.assertTrue(link.is_file(), link)


class LauncherSmoke(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory(prefix='herdr-launcher-')
        self.addCleanup(tmp.cleanup)
        self.home = Path(tmp.name)
        self.bin = self.home / 'bin'
        self.bin.mkdir()
        self.env = {'HOME': str(self.home), 'PATH': str(self.bin)}

    def fake_pi(self, directory, label, *, node=True, probe=0, exit_code=0):
        directory.mkdir(parents=True, exist_ok=True)
        if node:
            (directory / 'node').touch(mode=0o700)
        pi = directory / 'pi'
        pi.write_text(f'''#!/bin/bash
if [[ $1 == --version ]]; then
  echo probe-output
  echo probe-error >&2
  exit {probe}
fi
printf '%s\\n' '{label}' "$(command -v node)" "$@"
exit {exit_code}
''')
        pi.chmod(0o700)

    def nvm_bin(self, version, base='.nvm'):
        return self.home / base / 'versions/node' / version / 'bin'

    def run_launcher(self, *args):
        return subprocess.run(['/bin/bash', str(REPO / LAUNCHER), *args],
                              cwd=self.home, env=self.env, capture_output=True, text=True)

    def test_working_path_pi_wins_and_preserves_arguments_and_status(self):
        self.fake_pi(self.bin, 'PATH', exit_code=37)
        self.fake_pi(self.nvm_bin('v22.19.0'), 'nvm')
        result = self.run_launcher('--', 'two words', '', '*')
        self.assertEqual(result.returncode, 37)
        self.assertEqual(result.stdout.splitlines(), ['PATH', str(self.bin / 'node'), '--', 'two words', '', '*'])
        self.assertEqual(result.stderr, '')

    def test_missing_path_pi_uses_default_nvm_location(self):
        nvm_bin = self.nvm_bin('v22.19.0')
        self.fake_pi(nvm_bin, 'default nvm')
        result = self.run_launcher('prompt')
        self.assertEqual(result.returncode, 0)
        self.assertEqual(result.stdout.splitlines(), ['default nvm', str(nvm_bin / 'node'), 'prompt'])
        self.assertEqual(result.stderr, '')

    def test_broken_path_pi_uses_nvm_override_and_skips_bad_candidates(self):
        self.fake_pi(self.bin, 'broken PATH', probe=1)
        self.fake_pi(self.nvm_bin('v22.19.0'), 'default nvm')
        self.env['NVM_DIR'] = str(self.home / 'another nvm')
        self.fake_pi(self.nvm_bin('v20.0.0', 'another nvm'), 'no node', node=False)
        self.fake_pi(self.nvm_bin('v21.0.0', 'another nvm'), 'bad probe', probe=1)
        nvm_bin = self.nvm_bin('v22.19.0', 'another nvm')
        self.fake_pi(nvm_bin, 'custom nvm')
        result = self.run_launcher('prompt')
        self.assertEqual(result.returncode, 0)
        self.assertEqual(result.stdout.splitlines(), ['custom nvm', str(nvm_bin / 'node'), 'prompt'])
        self.assertEqual(result.stderr, '')

    def assert_not_found(self):
        result = self.run_launcher('prompt')
        self.assertEqual(result.returncode, 1)
        self.assertEqual(result.stdout, '')
        self.assertEqual(result.stderr, FAILURE)

    def test_no_pi(self):
        self.assert_not_found()

    def test_only_broken_pi(self):
        self.fake_pi(self.bin, 'broken PATH', probe=1)
        self.fake_pi(self.nvm_bin('v22.19.0'), 'broken nvm', probe=1)
        self.assert_not_found()


if __name__ == '__main__':
    unittest.main()
