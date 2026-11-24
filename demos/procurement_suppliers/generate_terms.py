"""Build synthetic Markdown supplier terms from the included catalogue, then render PDFs."""
from pathlib import Path
import csv
from xml.sax.saxutils import escape
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, KeepTogether
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT
from reportlab.lib.pagesizes import A4
ROOT=Path(__file__).resolve().parent
PARAMS={
'SUP-01':dict(name='Bluewater Marine Components',net=30,discount=2,early=10,minimum=250,incoterm='FCA supplier dispatch depot',freight=35,warranty=12,notice=10,return_days=30,fee=15,rush=20,rush_min=50,cutoff='12:00',claim=7,pack=12,quote=30,credit=15, cancellation=24, region='regional consolidation hub'),
'SUP-03':dict(name='Harbor Technical Parts',net=45,discount=1.5,early=15,minimum=400,incoterm='CPT nominated consolidation terminal',freight=55,warranty=18,notice=14,return_days=45,fee=10,rush=25,rush_min=75,cutoff='14:00',claim=5,pack=18,quote=21,credit=20,cancellation=12,region='nominated consolidation terminal'),
'SUP-05':dict(name='Seaway Service Spares',net=15,discount=3,early=5,minimum=150,incoterm='DAP named receiving warehouse',freight=25,warranty=6,notice=5,return_days=21,fee=20,rush=30,rush_min=40,cutoff='10:00',claim=3,pack=8,quote=14,credit=10,cancellation=8,region='named receiving warehouse')}

def markdown(sid,p,rows):
    items='; '.join(f"{r['sku']} ({r['description']}, USD {r['unit_price_usd']} per unit)" for r in rows)
    conflict=' For standard orders, HT-201 has a normal dispatch lead time of 6 working days from written order acknowledgement.' if sid=='SUP-03' else ''
    return f'''# {sid} | {p['name']}

Synthetic procurement demonstration. Revision 1. Fictional terms for testing only; not a real supplier agreement. All amounts are in USD unless expressly stated otherwise.

## 1. Scope and order acceptance

These terms govern purchases of the catalogue items assigned to {sid}. Covered items include {items}. The catalogue description, material and unit price identify the standard item offered under these terms. A buyer must include the SKU, quantity, delivery address, requested dispatch date and purchase order reference on every order. The supplier will issue written acknowledgement identifying the accepted lines, any agreed delivery arrangements and the applicable commercial charges. An enquiry or quotation does not create a binding order. A quotation remains valid for {p['quote']} calendar days from its issue date unless withdrawn before acceptance. Prices are per unit, not per carton or shipment, unless a quotation explicitly states otherwise.

## 2. Invoicing and payment

Standard payment terms are net {p['net']} calendar days from the invoice date. The supplier offers a {p['discount']}% early-payment discount on the merchandise subtotal if cleared funds are received within {p['early']} calendar days of the invoice date. The discount does not apply to freight, packaging, rush surcharges or other service charges. The purchaser should identify the invoice number and purchase order number in its remittance advice. Partial payment does not qualify for the early-payment discount unless separately agreed in writing. Invoice discrepancies should be submitted with the affected line number and a brief explanation; undisputed balances remain payable on the original due date. Credits arising from accepted returns are issued separately rather than deducted automatically from an unrelated invoice.

## 3. Minimum order and packaging

The minimum merchandise order value is USD {p['minimum']} per purchase order, calculated before early-payment discounts and excluding freight, packaging and rush charges. An order below that amount requires a written exception before acceptance. Multiple eligible SKUs on one purchase order may be combined to meet the minimum; separate purchase orders cannot be aggregated automatically. Standard protective packaging is included in the catalogue price. A requested reinforced shipping package costs USD {p['pack']} per package. This additional charge must appear on the written acknowledgement. The buyer should identify special labelling or handling requirements before submitting the purchase order. The supplier may decline requests requiring packaging it cannot provide.

## 4. Shipping, delivery and Incoterms

The standard shipping term is {p['incoterm']} (Incoterms 2020), with the specific named place confirmed in the order acknowledgement. Standard freight coordination costs USD {p['freight']} per shipment when requested under these terms. Where the applicable delivery term includes carriage, the quoted transport arrangement takes precedence over a separately requested coordination service; the same service must not be charged twice. The normal consolidation location is the {p['region']}. Catalogue lead times describe standard dispatch estimates following written order acceptance; transit time is additional unless an acknowledgement states otherwise.{conflict} Neither a requested delivery date nor a catalogue estimate constitutes a guaranteed arrival date. The buyer must provide accurate receiving instructions and a contact able to accept delivery during normal operating hours. Report visible transit damage with photographs within {p['notice']} calendar days of receipt.

## 5. Warranty and defect handling

The standard warranty period is {p['warranty']} months from delivery. It covers defects in materials or workmanship under the documented intended operating conditions. Ordinary wear, incorrect installation, unsuitable storage, unauthorized modification and damage caused by improper handling are excluded. A purchaser seeking warranty review must provide the SKU, purchase order reference, delivery date, description of the defect and available photographs. Submit the initial defect notification within {p['claim']} calendar days of discovering the problem and within the warranty period. The supplier will assess the evidence before issuing return authorization or arranging replacement. An accepted warranty defect may be resolved by repair, replacement or credit as agreed in writing. Warranty claims do not incur the standard discretionary-return restocking fee when the defect is confirmed. No replacement is authorized solely because a buyer reports a suspected fault.

## 6. Returns and restocking

A discretionary return request must be submitted within {p['return_days']} calendar days of delivery. Unused items must be in their original protective packaging, identifiable by SKU and free of damage. The standard restocking fee is {p['fee']}% of the original returned merchandise value. Original transport charges are not refundable on discretionary returns, and the purchaser arranges return transport unless a written exception applies. Do not send any item without a return authorization reference. Incorrectly supplied items and confirmed warranty defects are reviewed under the applicable corrective process rather than the discretionary-return fee. A credit is normally issued within {p['credit']} business days after receipt and acceptance of the returned item. Items that have been installed, altered or contaminated require individual review and may be rejected. Return approval does not automatically authorize an exchange or replacement order.

## 7. Emergency and rush orders

An accepted emergency order incurs a rush surcharge of {p['rush']}% of the merchandise subtotal, subject to a minimum rush charge of USD {p['rush_min']} per order. The higher of the percentage surcharge and the minimum rush charge applies. The rush fee is additional to applicable freight and special packaging charges. Requests received before {p['cutoff']} supplier local time on a working day may be considered for prioritized handling; requests received later are reviewed on the next working day. Written acceptance is required before priority handling begins. The charge covers accelerated administrative and handling arrangements, not a guaranteed arrival date. If an emergency order is cancelled after priority processing begins, the agreed rush charge may remain payable. Standard minimum order requirements remain applicable unless the written acceptance explicitly grants an exception.

## 8. Amendments and records

Request ordinary order cancellation within {p['cancellation']} hours of written acceptance. Later cancellation requests require supplier review, particularly once packing or transport arrangements have begun. Changes to quantity, dispatch instructions or delivery location must be acknowledged in writing. The buyer should retain the catalogue revision, order acknowledgement, invoice and any return authorization for future reference. These documents are intended to support consistent commercial administration. Where wording is unclear or two documents record different values, obtain written clarification before relying on either value for a purchasing commitment. Individual negotiated terms apply only to the order explicitly identified in the written agreement and do not automatically change these general conditions.
'''

def convert(src,dest):
    styles=getSampleStyleSheet()
    styles.add(ParagraphStyle(name='BodyTerms',fontName='Helvetica',fontSize=10.5,leading=15,spaceAfter=10,textColor=colors.HexColor('#202c39')))
    styles.add(ParagraphStyle(name='TermsHeading',fontName='Helvetica-Bold',fontSize=13,leading=17,spaceBefore=10,spaceAfter=7,textColor=colors.HexColor('#173953'),keepWithNext=True))
    styles.add(ParagraphStyle(name='TermsTitle',fontName='Helvetica-Bold',fontSize=20,leading=25,spaceAfter=14,textColor=colors.HexColor('#173953'),keepWithNext=True))
    flow=[]
    for block in src.read_text(encoding='utf-8').strip().split('\n\n'):
        if block.startswith('## '): flow.append(Paragraph(escape(block[3:]),styles['TermsHeading']))
        elif block.startswith('# '):flow.append(Paragraph(escape(block[2:]),styles['TermsTitle']))
        else:flow.append(Paragraph(escape(block).replace('\n',' '),styles['BodyTerms']))
    def footer(c,d):
        c.setStrokeColor(colors.HexColor('#cbd5df'));c.line(48,42,A4[0]-48,42)
        c.setFont('Helvetica',8);c.setFillColor(colors.HexColor('#526575'));c.drawString(48,29,'FORGEAI | Synthetic procurement data');c.drawRightString(A4[0]-48,29,f'Page {d.page}')
    SimpleDocTemplate(str(dest),pagesize=A4,rightMargin=48,leftMargin=48,topMargin=48,bottomMargin=60,title=src.stem).build(flow,onFirstPage=footer,onLaterPages=footer)

def main():
    rows=list(csv.DictReader((ROOT/'documents/catalogue.csv').open(encoding='utf-8')))
    out=ROOT/'markdown';out.mkdir(exist_ok=True)
    for sid,p in PARAMS.items():
        src=out/f'{sid.lower()}_terms.md';src.write_text(markdown(sid,p,[r for r in rows if r['supplier']==sid]),encoding='utf-8')
        wc=len(src.read_text().split());assert 800<=wc<=1200,(sid,wc)
        convert(src,ROOT/'documents'/f'{sid.lower()}_terms.pdf');print(sid,wc,'words')
if __name__=='__main__':main()
