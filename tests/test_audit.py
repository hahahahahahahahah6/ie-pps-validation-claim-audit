import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src'))
from ie_pps_validation_claim_audit.audit import audit, claims, evidence, prose
from ie_pps_validation_claim_audit.phrases import PPSVALIDATION, NOPPSVALIDATION, GENERIC_NAMES

class AuditTests(unittest.TestCase):
    def test_phrases(self):
        for values, count in ((PPSVALIDATION, 50), (NOPPSVALIDATION, 24), (GENERIC_NAMES, 24)):
            self.assertEqual(len(values), count)
            self.assertEqual(len(set(values)), count)
        for phrase in PPSVALIDATION:
            self.assertEqual(claims(phrase), (True, False), phrase)
        for phrase in NOPPSVALIDATION:
            self.assertTrue(any(p in phrase for p in PPSVALIDATION), phrase)
            self.assertEqual(claims(phrase), (False, True), phrase)
        self.assertEqual(claims('validate pps and no pps validation'), (True, True))
        self.assertEqual(claims('science fiction'), (False, False))
        self.assertEqual(claims(prose('```\nvalidate pps\n```')), (False, False))

    def test_routes_and_shadows(self):
        for source in ('from stdnum.ie.pps import validate\nvalidate(x)', 'from stdnum.ie.pps import is_valid as v\nv(x)', 'import stdnum.ie.pps as c\nc.validate(x)', 'from stdnum.ie import pps\npps.is_valid(x)', 'import stdnum\nstdnum.ie.pps.validate(x)', 'from stdnum import ie\nie.pps.validate(x)'):
            self.assertTrue(evidence(source), source)
        for name in GENERIC_NAMES:
            self.assertTrue(evidence('obj.' + name + '(x)'), name)
        for source in ('validate(x)', 'x.validate(x)', 'from stdnum.ie.pps import validate', 'from stdnum.ie.pps import compact\ncompact(x)', 'from stdnum.ie.pps import validate\ndef validate(x): pass\nvalidate(x)', 'import stdnum.ie.pps as c\nc = object()\nc.validate(x)', 'from stdnum.ie import vat\nvat.validate(x)'):
            self.assertFalse(evidence(source), source)

    def test_audit_and_cli(self):
        env = dict(os.environ, PYTHONPATH=str(ROOT / 'src'))
        def run(*args):
            return subprocess.run([sys.executable, '-m', 'ie_pps_validation_claim_audit', *args], env=env, capture_output=True, text=True)
        self.assertEqual(run('--version').stdout.strip(), '0.1.0')
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / 'README.md').write_text('validate pps')
            result = run('audit', tmp, '--json')
            self.assertEqual(result.returncode, 2)
            finding = json.loads(result.stdout)['findings'][0]
            self.assertEqual(finding['id'], 'documented-ie-pps-validation-claim-false')
            self.assertEqual(run('audit', tmp, '--fail-on', finding['id']).returncode, 1)
            self.assertEqual(run('audit', tmp, '--ignore', finding['id']).returncode, 0)
            (root / 'tests').mkdir()
            (root / 'tests/test_x.py').write_text('from stdnum.ie.pps import validate\nvalidate(x)')
            self.assertEqual(audit(root)['findings'][0]['severity'], 'MEDIUM')
            (root / 'main.py').write_text('from stdnum.ie.pps import validate\nvalidate(x)')
            self.assertEqual(run('audit', tmp).returncode, 0)
            (root / 'README.md').write_text('no pps validation')
            self.assertEqual(json.loads(run('audit', tmp, '--json').stdout)['findings'][0]['id'], 'documented-no-ie-pps-validation-claim-false')
            self.assertIn('Claim:', run('audit', tmp, '--verbose').stderr)
        self.assertEqual(run('audit', '/nonexistent/ie-pps-test').returncode, 1)

    def test_self_audit(self):
        self.assertEqual(claims(prose((ROOT / 'README.md').read_text())), (False, False))
        self.assertEqual(audit(ROOT)['findings'], [])

    def test_upstream_facts(self):
        try:
            from stdnum.ie import pps
            from stdnum.exceptions import InvalidChecksum, InvalidFormat
        except ImportError:
            self.skipTest('python-stdnum is not installed')
        for value in ('6433435F', '6433435FT', '6433435FW', '6433435OA', '6433435IH', ' 6433-435 f '):
            self.assertTrue(pps.is_valid(value), value)
        for value, exc in (('6433435E', InvalidChecksum), ('6433435FA', InvalidChecksum), ('6433435', InvalidFormat), ('9999999Z', InvalidFormat), ('6433435Y', InvalidFormat)):
            with self.subTest(value=value):
                with self.assertRaises(exc):
                    pps.validate(value)
        for name in ('validate', 'is_valid', 'compact', 'clean'):
            self.assertTrue(hasattr(pps, name))
        for name in ('format', 'calc_check_digit'):
            self.assertFalse(hasattr(pps, name))
        self.assertEqual(pps.compact(' 6433-435 f '), '6433435F')

if __name__ == '__main__':
    unittest.main()
