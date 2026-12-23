# -*- coding: utf-8 -*-

from imio.helpers import HAS_PLONE_6_AND_MORE
from imio.helpers.testing import IntegrationTestCase
from unittest import TestLoader
from unittest import TestSuite
from zExceptions import BadRequest
from ZPublisher.tests.testHTTPRequest import HTTPRequestTests

import html
import imio.helpers.converters  # noqa


class TestConverters(IntegrationTestCase, HTTPRequestTests):
    def test_imiohelpers_json_converter(self):
        inputs = (
            ("data:json", '{"key1": "value1", "key2": "value2"}'),
            ("data2:json", '{"key3": "value3", "key4": "value4"}'),
        )
        req = self._processInputs(inputs)
        self.assertEqual(
            req.form,
            {"data": {u"key2": u"value2", u"key1": u"value1"}, "data2": {u"key3": u"value3", u"key4": u"value4"}},
        )

    def test_imiohelpers_json_converter_wrong_format(self):
        # missing " after value1
        inputs = (("data:json", '{"key1": "value1, "key2": "value2"}'),)
        # Zope 6.4+ (Plone 6.2.4+) turns converter errors into a BadRequest
        with self.assertRaises((ValueError, BadRequest)) as cm:
            self._processInputs(inputs)
        error_message = 'Invalid json \'{"key1": "value1, "key2": "value2"}\''
        if HAS_PLONE_6_AND_MORE:
            self.assertEqual(html.unescape(cm.exception.args[0]), error_message)
        else:
            self.assertEqual(cm.exception.message, error_message)


def test_suite():
    suite = TestSuite()
    for name in TestLoader().getTestCaseNames(TestConverters):
        # change prefix to avoid executing every tests of HTTPRequestTests
        if name.startswith("test_imiohelpers_"):
            suite.addTest(TestConverters(name))
    return suite
