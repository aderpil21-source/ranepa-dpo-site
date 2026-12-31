import subprocess
import unittest
from pathlib import Path
from unittest.mock import patch
from scripts import check_material_origins as probes


class OriginChecks(unittest.TestCase):
    def simulate(self, index, status, data):
        def run(args, **kw):
            Path(args[args.index('--output') + 1]).write_text(data)
            return subprocess.CompletedProcess(args, 0, str(status).encode())
        with patch.object(probes.subprocess, 'run', run):
            return probes.check(probes.CHECKS[index])

    def test_validation(self):
        self.assertTrue(self.simulate(0, 400, '{"error":"bad_code"}')[1])
        self.assertFalse(self.simulate(0, 400, '{}')[1])
        self.assertTrue(self.simulate(2, 400, '')[1])
        self.assertFalse(self.simulate(4, 200, '{}')[1])

    def test_unavailable_or_malformed(self):
        for status, body in [(503,'secret'), (200,'secret'), (200,'{"ok":1}'), (200,'[]')]:
            result = self.simulate(5, status, body)
            self.assertFalse(result[1])
            self.assertNotIn('secret', str(result))
        self.assertTrue(self.simulate(5, 200, '{"ok":true}')[1])

    def test_all_origins_checked_even_on_failure(self):
        def result(spec):
            return spec[0], spec != probes.CHECKS[0], 'check'
        with patch.object(probes,'check',side_effect=result) as mock, patch('builtins.print'):
            self.assertEqual(probes.main(), 1)
            self.assertEqual(mock.call_count, len(probes.CHECKS))
