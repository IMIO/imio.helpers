# -*- coding: utf-8 -*-


from imio.helpers import has_distribution
from imio.helpers.content import add_file
from imio.helpers.testing import IntegrationTestCase
from imio.helpers.utils import get_nbf_md5
from imio.helpers.utils import is_pdf
from imio.helpers.utils import is_valid_json
from plone import api
from plone.namedfile.file import NamedBlobFile
from plone.namedfile.file import NamedFile
from Products.CMFPlone.utils import safe_unicode
from zope.interface import Invalid

import hashlib
import os


class TestUtils(IntegrationTestCase):

    def test_valid_json(self):
        malicious_input = safe_unicode(""" ""};<script>alert('I'm malicious')</script> """)
        good_input = '[".my-class"]'
        with self.assertRaises(Invalid):
            is_valid_json(malicious_input)
        self.assertTrue(is_valid_json(good_input))

    def test_is_pdf(self):
        current_dir = os.path.dirname(os.path.abspath(__file__))
        obj = api.content.create(container=self.portal.folder, id="tt", type="testingtype")
        add_file(obj, filepath=os.path.join(current_dir, "dot.gif"))
        self.assertFalse(is_pdf(obj))
        add_file(obj, filepath=os.path.join(current_dir, "file.pdf"))
        self.assertTrue(is_pdf(obj))

    def test_get_nbf_md5(self):
        self.assertIsNone(get_nbf_md5(None))
        self.assertIsNone(get_nbf_md5(NamedBlobFile(data=b"", filename=u"empty.txt")))
        # more than one chunk of 1 MB
        data = b"0123456789" * 200000
        expected = hashlib.md5(data).hexdigest()
        self.assertEqual(get_nbf_md5(NamedBlobFile(data=data, filename=u"file.txt")), expected)
        self.assertEqual(get_nbf_md5(NamedFile(data=data, filename=u"file.txt")), expected)

    def test_has_distribution(self):
        self.assertTrue(has_distribution("plone.api"))
        self.assertFalse(has_distribution("imio.unknown.package"))
