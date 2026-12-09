from types import SimpleNamespace
from unittest.mock import patch
import unittest
from nicegui import ui
from pages.app_navigation import bottom_navigation

class NavigationTest(unittest.TestCase):
    def test_navigation_renders_for_both_apps_and_restricted_input(self):
        for app_name,path,allowed in [('mirai-kessan','/mirai-kessan/forecast',True),('mirai-kessan','/mirai-kessan/input',False),('store-ops','/store-ops/inventory',True)]:
            with ui.column():
                client=ui.context.client
                with patch.object(type(client),'request',new_callable=lambda:property(lambda _:SimpleNamespace(url=SimpleNamespace(path=path)))),patch('pages.app_navigation.has_permission',return_value=allowed):
                    bottom_navigation(app_name)
    def test_compact_finance_home_renders_without_data(self):
        from pages.finance_home import compact_finance_home
        with patch('pages.finance_home.build_financial_report',return_value={'sales_total':0,'cost_total':0,'personnel':0,'gross_profit':0,'operating_profit':0,'settlement':{'post_repayment_profit':0,'surplus_label':'返済後の残額','provisional':False}}),patch('pages.finance_home.data',SimpleNamespace(data={})),patch('pages.finance_home.financials',SimpleNamespace(sales_records=lambda:[], monthly_sales_total=lambda month:0, get_monthly_operations=lambda month:{'personnel':0}, get_monthly_advertising=lambda month:{'total':0}, monthly_payment_summary=lambda month:{'total_fees':0})),patch('pages.finance_home.purchases',SimpleNamespace(monthly_total=lambda *args,**kwargs:0, monthly_tax_summary=lambda month:{'input_tax':0})),patch('pages.finance_home.staffing',SimpleNamespace(month_cost_summary=lambda *args:{'company_cost':0})):
            with ui.column():compact_finance_home('2026-10')

    def test_graphs_have_own_active_navigation(self):
        with ui.column() as panel:
            client=ui.context.client
            with patch.object(type(client),'request',new_callable=lambda:property(lambda _:SimpleNamespace(url=SimpleNamespace(path='/mirai-kessan/graphs')))),patch('pages.app_navigation.has_permission',return_value=True):
                bottom_navigation('mirai-kessan')
        links=[e for e in panel.descendants() if isinstance(e,ui.link)]
        self.assertEqual(len(links),5)
        active=[e for e in links if 'active' in e.classes]
        self.assertEqual(len(active),1)
        self.assertEqual(active[0].props['href'],'/mirai-kessan/graphs')

    def test_graph_page_renders_profit_block(self):
        from pages.finance_graphs import finance_graphs
        with patch('pages.finance_graphs.require_app_access',return_value=True),patch('pages.finance_graphs.require_permission',return_value=True):
            with ui.column() as panel:finance_graphs('2026-11')
        self.assertTrue(any('profit-flow' in e.classes for e in panel.descendants()))
