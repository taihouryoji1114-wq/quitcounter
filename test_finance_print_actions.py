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

    def test_weekly_sheet_has_download_without_print_api(self):
        from types import SimpleNamespace
        from datetime import date
        from pages.sales_targets import print_targets
        from core.sales_targets import build_target_plan
        plan=build_target_plan([], '2026-12',3100000,date(2026,11,30))
        plan.update(id='saved',created_at='2026-11-30T12:00:00')
        with patch('pages.sales_targets.data',SimpleNamespace(data={'sales_target_plans':{'saved':plan}})),patch('pages.sales_targets.require_app_access',return_value=True),patch('pages.sales_targets.require_permission',return_value=True),patch('pages.sales_targets.financials.sales_records',return_value=[]),patch('pages.sales_targets.today_jst',return_value=date(2026,12,9)):
            with ui.column() as container:print_targets('saved',start='2026-12-07')
            buttons=[e for e in container.descendants() if isinstance(e,ui.button)]
            download=next(e for e in buttons if e.text=='PDFを保存')
            listener=next(e for e in download._event_listeners.values() if e.handler)
            with patch('pages.sales_targets.ui.download.content') as save:
                listener.handler(None)
            self.assertTrue(save.call_args.args[0].startswith(b'%PDF'))
            self.assertEqual(save.call_args.kwargs['media_type'],'application/pdf')
            from pathlib import Path
            Path('/private/tmp/weekly-print-fallback.pdf').write_bytes(save.call_args.args[0])
