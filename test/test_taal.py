# SPDX-License-Identifier: GPL-3.0-or-later
"""Toetst de vertaling: alles vertaald, en de Engelse teksten passen op de schermpjes."""
import ast, glob, os, re, subprocess, sys, unittest
sys.dont_write_bytecode = True
SRC = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'src')
sys.path.insert(0, SRC)
import taal

PROEF = """
import sys; sys.dont_write_bytecode = True
import intuos4 as k
from PIL import ImageFont
f = ImageFont.truetype(k.FONT, k.LETTER)
for t in [b[0] for b in k.KNOPPEN] + [a[2] for a in k.ACTIES]:
    if t.startswith(':'): continue
    b = max(f.getlength(r) for r in k.breek(t, f.getlength).split(chr(10)))
    print('%s|%d' % (t, b))
"""


class Taal(unittest.TestCase):
    def test_elke_tekst_is_vertaald(self):
        gebruikt = set()
        for p in glob.glob(SRC + '/*.py') + glob.glob(SRC + '/../pakket/*.py'):
            for n in ast.walk(ast.parse(open(p).read())):
                if isinstance(n, ast.Call) and getattr(n.func, 'id', '') == 'T' and isinstance(n.args[0], ast.Constant):
                    gebruikt.add(n.args[0].value)
        self.assertEqual(gebruikt, set(taal.EN))

    def test_invulplekken_gelijk(self):
        for nl, en in taal.EN.items():
            self.assertEqual(re.findall('%[sd]', nl), re.findall('%[sd]', en), nl)

    def test_taalkeuze(self):
        for omg, nl in (({'LANG': 'nl_NL.UTF-8'}, True), ({'LANG': 'nl_BE.UTF-8'}, True), ({'LANG': 'de_DE.UTF-8'}, False),
                        ({}, False), ({'LANG': 'C'}, False), ({'LANG': 'nl_NL.UTF-8', 'LC_ALL': 'C'}, False),
                        ({'LANG': 'nl_NL.UTF-8', 'LANGUAGE': 'en'}, False), ({'LANG': 'en_US.UTF-8', 'LANGUAGE': 'nl:en'}, True),
                        ({'LANG': 'nl_NL.UTF-8', 'LC_MESSAGES': 'en_GB.UTF-8'}, False)):
            self.assertEqual(taal.is_nederlands(omg), nl, omg)

    def test_teksten_passen_op_de_schermpjes(self):
        for t in ('nl', 'en'):
            r = subprocess.run([sys.executable, '-c', PROEF], cwd=SRC, env={**os.environ, 'LANGUAGE': t, 'LC_ALL': '',
                               'LANG': 'en_US.UTF-8'}, capture_output=True, text=True, check=True).stdout
            self.assertIn('Radial menu' if t == 'en' else 'Radiaal-menu', r)
            for regel in r.splitlines():
                tekst, breedte = regel.rsplit('|', 1)
                self.assertLessEqual(int(breedte), 64, tekst)


if __name__ == '__main__':
    unittest.main()
