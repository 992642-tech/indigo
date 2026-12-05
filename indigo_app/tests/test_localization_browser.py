import os
from pathlib import Path
import subprocess
import tempfile
from unittest import skipUnless

from django.contrib.staticfiles.testing import StaticLiveServerTestCase
from django.core.management import call_command
from django.test import override_settings

from indigo_app.tests.utils import TEST_STORAGES


@skipUnless(os.environ.get('CHROME_BIN'), 'Set CHROME_BIN to run the real-browser localization check')
@override_settings(STORAGES=TEST_STORAGES)
class RussianBrowserTest(StaticLiveServerTestCase):
    fixtures = ['languages_data', 'countries']

    @classmethod
    def setUpClass(cls):
        # Keep unhashed debug assets separate from previous manifest builds.
        directory = tempfile.TemporaryDirectory(prefix='indigo-locale-static-')
        cls.addClassCleanup(directory.cleanup)
        static_root = override_settings(STATIC_ROOT=directory.name)
        static_root.enable()
        cls.addClassCleanup(static_root.disable)
        super().setUpClass()
        call_command('collectstatic', interactive=False, verbosity=0, ignore=['docs', '*.scss'])

    def test_cold_start_and_language_switch(self):
        root = Path(__file__).resolve().parents[2]
        env = dict(os.environ, INDIGO_TEST_URL=self.live_server_url)
        result = subprocess.run(
            ['node', 'tests/browser/localization.cjs'], cwd=root, env=env,
            capture_output=True, text=True, timeout=90,
        )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
