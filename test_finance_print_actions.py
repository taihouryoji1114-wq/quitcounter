"""Print dialogs must open in the browser click, without a server round trip."""
import unittest
from unittest.mock import patch
from nicegui import ui

class PrintActionTests(unittest.TestCase):
    def assert_local_print(self, render, label):
        with ui.column() as container:
            render()
        buttons=[e for e in container.descendants() if isinstance(e,ui.button) and e.text==label]
        self.assertEqual(len(buttons),1)
        listeners=[e for e in buttons[0]._event_listeners.values() if e.type=='click']
        self.assertTrue(any(e.js_handler=='() => window.print()' and e.handler is None for e in listeners))
        self.assertFalse(any(e.handler is not None for e in listeners))

    def test_monthly_report(self):
        from pages.financial_reports import financial_reports_page
        with patch('pages.financial_reports.require_app_access',return_value=True),patch('pages.financial_reports.require_permission',return_value=True):
            self.assert_local_print(financial_reports_page,'紙に印刷')

    def test_other_management_reports(self):
        from pages.financial_reports import report_shell
        with patch('pages.financial_reports.require_app_access',return_value=True),patch('pages.financial_reports.require_permission',return_value=True):
            self.assert_local_print(lambda:report_shell('確認','確認'),'紙・PDFで出力')
