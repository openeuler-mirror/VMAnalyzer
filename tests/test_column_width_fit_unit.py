#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Unit tests for utils/column_width_fit.py (structure-only, no import)."""
import ast
import os
import unittest

MODULE = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                      '..', 'utils', 'column_width_fit.py')


def _tree():
    """Parse the module under test and return its AST."""
    with open(MODULE, encoding='utf-8') as handle:
        return ast.parse(handle.read(), filename=MODULE)


class TestColumnWidthFitUnit(unittest.TestCase):
    """Structural checks that never import utils.column_width_fit."""

    def test_source_exists(self):
        """The module file is present in the checkout."""
        self.assertTrue(os.path.isfile(MODULE))

    def test_source_parses(self):
        """The module is valid Python."""
        self.assertIsInstance(_tree(), ast.Module)

    def test_defines_public_api(self):
        """The module exposes a docstring or at least one public symbol."""
        tree = _tree()
        names = [n.name for n in ast.walk(tree)
                 if isinstance(n, (ast.FunctionDef, ast.ClassDef))
                 and not n.name.startswith('_')]
        self.assertTrue(ast.get_docstring(tree) or names,
                        'module should define a public function or class')


if __name__ == '__main__':
    unittest.main()
