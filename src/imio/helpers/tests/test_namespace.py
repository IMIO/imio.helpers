# -*- coding: utf-8 -*-
from imio import helpers

import os
import pkgutil
import shutil
import subprocess
import sys
import tempfile
import unittest


class TestNamespace(unittest.TestCase):

    def test_pep420_sibling_not_hidden(self):
        """A PEP 420 portion of the namespace imports when this package comes first on sys.path."""
        src = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(helpers.__file__))))
        tmp = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, tmp)
        os.mkdir(os.path.join(tmp, "imio"))
        open(os.path.join(tmp, "imio", "pep420_sibling.py"), "w").close()
        if sys.version_info[0] < 3:  # Python 2 has no PEP 420: its portions need an __init__
            open(os.path.join(tmp, "imio", "__init__.py"), "w").close()
        # -S skips the site-packages .pth files; a Python 2 virtualenv then lacks the stdlib of pkgutil
        stdlib = os.path.dirname(pkgutil.__file__)
        code = "import sys; sys.path[:0] = [%r, %r]; sys.path.append(%r); import imio.pep420_sibling" % (src, tmp, stdlib)
        subprocess.check_call([sys.executable, "-S", "-c", code])
