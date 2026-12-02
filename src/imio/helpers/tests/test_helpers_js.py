# -*- coding: utf-8 -*-
"""helpers.js runs without the Plone 4 JS libraries (Plone 6)."""

import json
import os
import subprocess
import unittest


try:
    from shutil import which
except ImportError:  # Python 2
    from distutils.spawn import find_executable as which


HELPERS_JS = os.path.join(os.path.dirname(__file__), "..", "browser", "static", "helpers.js")

# minimal jQuery and pat-plone-modal stubs: no prepOverlay, no qq (collective.quickupload)
RUNNER = """
var fs = require('fs'), vm = require('vm');
var modals = 0, classes = [];
function jq() {
  var o = {length: 1};
  o.addClass = function(c) { classes.push(c); return o; };
  ['bind', 'on', 'filter', 'end', 'removeClass', 'find', 'not', 'attr'].forEach(function(m) {
    o[m] = function() { return o; };
  });
  o.each = function(fn) { fn.call({}); return o; };
  o.ready = function(fn) { fn(); return o; };
  return o;
}
jq.fn = {};
jq.ajaxTransport = function() {};
globalThis.$ = jq;
globalThis.window = globalThis;
globalThis.location = {search: ''};
globalThis.document = {};
// at page load, Patternslib isn't loaded yet: its scan initializes the pat-plone-modal links
if (process.argv[2] === 'registered') {
  globalThis.__patternslib_registry = {'plone-modal': {init: function() { modals += 1; }}};
}
vm.runInThisContext(fs.readFileSync(process.argv[1], 'utf8'));
console.log(JSON.stringify({filterByName: typeof filterByName, modals: modals, classes: classes}));
"""


@unittest.skipIf(which("node") is None, "node is required")
class TestHelpersJS(unittest.TestCase):
    def run_helpers_js(self, *args):
        output = subprocess.check_output(["node", "-e", RUNNER, HELPERS_JS] + list(args))
        return json.loads(output.decode("utf-8"))

    def test_helpers_js_plone6(self):
        # the whole file is loaded (qq isn't defined) and the info overlays use pat-plone-modal
        self.assertEqual(
            self.run_helpers_js(), {"filterByName": "function", "modals": 0, "classes": ["pat-plone-modal"]}
        )
        self.assertEqual(
            self.run_helpers_js("registered"),
            {"filterByName": "function", "modals": 1, "classes": ["pat-plone-modal"]},
        )
