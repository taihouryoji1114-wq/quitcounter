"""Readable, category-separated A4 landscape financial reports."""
from pathlib import Path
from html import escape
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_RIGHT
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle, PageBreak, KeepTogether
from core.financial_report_data import PAYMENT_COLUMNS


def create_financial_report_pdf(path, report):
    path=Path(path);path.parent.mkdir(parents=True,exist_ok=True)
    if 'ReportJapaneseRegular' not in pdfmetrics.getRegisteredFontNames():
        pdfmetrics.registerFont(TTFont('ReportJapaneseRegular',str(Path(__file__).resolve().parent.parent/'static/NotoSansJP-Report-Regular.ttf')))
    if 'ReportJapaneseBold' not in pdfmetrics.getRegisteredFontNames():
        pdfmetrics.registerFont(TTFont('ReportJapaneseBold',str(Path(__file__).resolve().parent.parent/'static/NotoSansJP-Report-Bold.ttf')))
    page_size=landscape(A4)
    doc=SimpleDocTemplate(str(path),pagesize=page_size,leftMargin=12*mm,rightMargin=12*mm,topMargin=10*mm,bottomMargin=13*mm,title='未来決算 期間集計レポート')
    width=doc.width
    normal=ParagraphStyle('report-body',fontName='ReportJapaneseRegular',fontSize=9,leading=12,textColor=colors.HexColor('#172c23'),wordWrap='CJK')
    small=ParagraphStyle('report-small',parent=normal,fontSize=8,leading=10)
    right=ParagraphStyle('report-right',parent=normal,alignment=TA_RIGHT)
    center=ParagraphStyle('report-center',parent=normal,alignment=TA_CENTER)
    title=ParagraphStyle('report-title',parent=normal,fontName='ReportJapaneseBold',fontSize=18,leading=24,spaceAfter=4)
    heading=ParagraphStyle('report-heading',parent=normal,fontSize=12,leading=16,spaceBefore=7,spaceAfter=5)
    number=ParagraphStyle('report-number',parent=normal,fontName='ReportJapaneseBold',fontSize=14,leading=19)
    def p(text,style=normal):return Paragraph(escape(str(text)),style)
    def money(value):return '未設定' if value is None else f'¥{value:,}'
    def ratio(key):
        value=report['ratios'].get(key)
        return '—' if value is None else f'{value*100:.1f}%'
    def table(rows,fractions,header=True):
        t=Table(rows,colWidths=[width*f/sum(fractions) for f in fractions],repeatRows=1 if header else 0,hAlign='LEFT')
        t.setStyle(TableStyle([('GRID',(0,0),(-1,-1),.3,colors.HexColor('#c9d4ce')),('VALIGN',(0,0),(-1,-1),'MIDDLE'),('LEFTPADDING',(0,0),(-1,-1),7),('RIGHTPADDING',(0,0),(-1,-1),7),('TOPPADDING',(0,0),(-1,-1),5),('BOTTOMPADDING',(0,0),(-1,-1),5),('ROWBACKGROUNDS',(0,1 if header else 0),(-1,-1),[colors.white,colors.HexColor('#f5f8f6')])]+([('BACKGROUND',(0,0),(-1,0),colors.HexColor('#dfeae3'))] if header else [])))
        return t
    period=f"集計期間  {report['start']} 〜 {report['end']}  ／ 金額は税込"
    story=[]
    def section(label,first=False):
        if not first:story.append(PageBreak())
        story.extend([p(label,title),p(period,small),Spacer(1,4*mm)])
    def cards(items,columns):
        rows=[]
        for i in range(0,len(items),columns):
            rows.append([[p(label,small),p(money(value),number)] for label,value in items[i:i+columns]])
        return table(rows,[1]*columns,False)
    section('未来決算　期間集計レポート',True)
    story.append(cards([('売上',report['sales_total']),('原価',report['cost_total']),('粗利益',report['gross_profit'])],3))
    story.append(p('重要な経営比率',heading))
    story.append(table([[[p(label,small),p(ratio(key),number)] for label,key in [('原価率','cost_rate'),('粗利率','gross_margin'),('人件費率','personnel_rate'),('労働分配率','labor_distribution'),('営業利益率','operating_margin')]]],[1]*5,False))
    story.append(p('利益ブロック',heading))
    profit=report['operating_profit']
    stages=[('売上',report['sales_total']),('− 原価',report['cost_total']),('＝ 粗利',report['gross_profit']),('− 営業経費',report['operating_expenses']),('＝ 営業利益' if profit>=0 else '＝ 営業損失',profit)]
    flow=table([[[p(label,small),p(money(value),number)] for label,value in stages]],[1]*5,False)
    flow.setStyle(TableStyle([('BACKGROUND',(0,0),(0,0),colors.HexColor('#e8eff7')),('BACKGROUND',(1,0),(1,0),colors.HexColor('#fff1e5')),('BACKGROUND',(2,0),(2,0),colors.HexColor('#e6f3eb')),('BACKGROUND',(3,0),(3,0),colors.HexColor('#fff1e5')),('BACKGROUND',(4,0),(4,0),colors.HexColor('#cfeadd' if profit>=0 else '#ffdfe3')),('BOX',(4,0),(4,0),1.2,colors.HexColor('#157044' if profit>=0 else '#a52937'))]))
    story.append(flow)
    story.append(p(f"営業経費の内訳：人件費 {money(report['personnel'])} ＋ その他 {money(report['operating_expenses']-report['personnel'])}",small))
    if 'settlement' in report:
        s=report['settlement']
        items=[('消費税見込（負数は還付見込）',s['tax']['net_tax']),('法人税等',s['corporate_tax']),(s['net_label'],s['net_profit']),('借入元金返済',s['loan_payment']),(s['surplus_label'],s['post_repayment_profit'])]
        tax=[p('税金・返済の調整（同じ集計期間）',heading),table([[p(label,small),p(money(value),right)] for label,value in items],[3,1],False),p('税金と返済後の額は管理用の概算です。返済後残額は銀行残高ではありません。',small)]
        if s['provisional']:tax.append(p('税区分に未設定項目があります。残額は暫定です。',small))
        story.append(KeepTogether(tax))
    section('営業経費の内訳')
    rows=[[p('項目',center),p('期間配賦額',center)]]
    rows += [[p(label),p(money(value),right)] for label,value in report['expense_breakdown']]
    rows.append([p('営業経費合計'),p(money(report['operating_expenses']),right)])
    story.append(table(rows,[3,1]))
    section('決済方法別集計')
    rows=[[p('決済方法',center),p('期間合計',center)]]
    rows += [[p(label),p(money(report['payment_totals'][field]),right)] for label,field in (*PAYMENT_COLUMNS,('ポイント','points_sales'),('未分類','unclassified_sales'))]
    rows.append([p('決済内訳合計'),p(money(sum(report['payment_totals'].values())),right)])
    story.append(table(rows,[3,1]))
    section('仕入れ先別集計')
    rows=[[p(v,center) for v in ('仕入れ先','件数','原価','営業用品','一般経費','合計')]]
    for supplier,v in report['suppliers']:
        rows.append([p(supplier),p(f"{v['count']}件",right)]+[p(money(v[k]),right) for k in ('cost','supply','expense','total')])
    rows.append([p('合計'),p(f"{len(report['purchases'])}件",right)]+[p(money(v),right) for v in (report['cost_total'],report['supply_total'],report['expense_total'],report['cost_total']+report['supply_total']+report['expense_total'])])
    story.append(table(rows,[3,1,2,2,2,2]))
    section('日別売上明細')
    labels=['日付','ランチ','ディナー',*[label for label,_ in PAYMENT_COLUMNS],'ポイント','売上合計']
    rows=[[p(v,small) for v in labels]];totals=[0]*(len(labels)-1)
    daily_right=ParagraphStyle('daily-right',parent=small,alignment=TA_RIGHT)
    for row in sorted(report['sales'],key=lambda r:str(r.get('date',''))):
        values=[int(row.get(k,0) or 0) for k in ['lunch_sales','dinner_sales',*[k for _,k in PAYMENT_COLUMNS]]]+[int(row.get('tabelog_points_sales',0) or 0)+int(row.get('hotpepper_points_sales',0) or 0),int(row.get('amount',0) or 0)]
        totals=[a+b for a,b in zip(totals,values)]
        rows.append([p(row.get('date',''),small)]+[p(money(v),daily_right) for v in values])
    rows.append([p('合計',small)]+[p(money(v),daily_right) for v in totals])
    daily=table(rows,[1.3]+[1]*(len(labels)-2)+[1.3])
    daily.setStyle(TableStyle([('TOPPADDING',(0,0),(-1,-1),2),('BOTTOMPADDING',(0,0),(-1,-1),2),('LEFTPADDING',(0,0),(-1,-1),3),('RIGHTPADDING',(0,0),(-1,-1),3)]))
    story.append(daily)
    def footer(canvas,document):
        canvas.saveState();canvas.setFont('ReportJapaneseRegular',8);canvas.setFillColor(colors.HexColor('#46594d'))
        canvas.drawString(12*mm,6*mm,f"未来決算  {report['start']} 〜 {report['end']}")
        canvas.drawRightString(page_size[0]-12*mm,6*mm,f'{document.page}ページ');canvas.restoreState()
    doc.build(story,onFirstPage=footer,onLaterPages=footer)
    return path
