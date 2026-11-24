"""Reproduce the synthetic documents authored for prompts/synth_*.md (no real company data)."""
from pathlib import Path
import csv
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import A4
ROOT=Path(__file__).resolve().parent
HR={
'leave_policy.pdf':('Shore Staff Leave Policy',[
('Annual leave entitlement','24 working days per calendar year.'),('Sick leave entitlement','10 paid working days per calendar year.'),('Annual leave notice','Submit planned leave at least 7 calendar days in advance.'),('Leave approval','The reporting manager approves requests in the HR portal.'),('Carry forward','A maximum of 5 unused annual leave days may carry forward.'),('Carry forward expiry','Carried leave expires on 31 March of the following year.'),('Medical certificate','A certificate is required after 2 consecutive sick days.'),('Emergency leave','Notify the reporting manager as soon as reasonably possible.'),('Parental leave eligibility','Permanent shore staff may apply through HR.'),('Leave cancellation','A manager must approve any cancellation after confirmation.')]),
'workplace_policy.pdf':('Working Hours and Onboarding',[
('Standard working hours','Monday to Friday, 09:00 to 17:30 local time.'),('Lunch break','A 30 minute unpaid lunch break is scheduled each workday.'),('Core collaboration hours','10:00 to 15:00 local time.'),('Attendance correction','Submit corrections within 3 working days.'),('Remote work','Manager approval is required before any remote work day.'),('Onboarding checklist','Complete identity verification, safety induction and account setup.'),('Onboarding deadline','Complete onboarding within 5 working days of joining.'),('Probation review','A review is scheduled after 90 calendar days.'),('Access badge','Report a missing access badge immediately to Facilities.'),('Incident contact','Report workplace safety incidents to the line manager.')]),
'expenses_security.pdf':('Expenses and Information Security',[
('Expense submission deadline','Submit claims within 15 calendar days of the expense.'),('Receipt requirement','An itemized receipt is required for every reimbursable claim.'),('Meal reimbursement limit','USD 25 per approved business meal.'),('Taxi reimbursement','Actual documented fare for approved business travel.'),('Expense approval','The line manager approves claims before Finance review.'),('Reimbursement cycle','Approved claims are processed on the second Friday of each month.'),('Password minimum','Passwords must contain at least 14 characters.'),('Security incident reporting','Notify the IT security desk within 1 hour of discovery.'),('Document sharing','Use the approved company document platform only.'),('Device return','Return company devices on the final working day.')])}
PROC={
'bluewater_supplier.pdf':('Bluewater Marine Supply - Terms',[
('Supplier code','BMS-01.'),('Quote validity','Quotes remain valid for 14 calendar days.'),('Minimum order value','USD 150 before freight.'),('Standard freight','USD 35 per domestic shipment.'),('Free freight threshold','Domestic orders of USD 750 or more qualify for free standard freight.'),('Warranty term','12 months from recorded delivery.'),('Return window','Unused standard parts may be returned within 30 calendar days.'),('Return approval','Obtain written return authorization before shipping.'),('Dispatch cutoff','Orders confirmed before 12:00 local time enter same-day processing.'),('Payment terms','Net 30 calendar days from invoice date.')]),
'harbor_supplier.pdf':('Harbor Technical Parts - Terms',[
('Supplier code','HTP-02.'),('Quote validity','Quotes remain valid for 10 calendar days.'),('Minimum order value','USD 200 before freight.'),('Standard freight','USD 45 per domestic shipment.'),('Free freight threshold','Domestic orders of USD 1000 or more qualify for free standard freight.'),('Warranty term','6 months from recorded delivery.'),('Return window','Unused stock items may be returned within 21 calendar days.'),('Special order rule','Special-order items are nonreturnable unless defective.'),('Payment terms','Net 15 calendar days from invoice date.'),('Purchase approval','Orders above USD 2000 require procurement manager approval.')])}
ROWS=[('BW-101','Mechanical seal','Carbon ceramic',48,18,3,'BMS-01'),('BW-102','Gasket set','Nitrile rubber',22,40,2,'BMS-01'),('BW-103','Strainer basket','Stainless steel',115,8,7,'BMS-01'),('BW-104','Pressure gauge','Brass',65,12,4,'BMS-01'),('BW-105','Flexible coupling','Steel rubber',89,6,8,'BMS-01'),('BW-106','Bearing kit','Chrome steel',130,5,10,'BMS-01'),('HT-201','Solenoid valve','Brass',95,11,5,'HTP-02'),('HT-202','Filter element','Cellulose',32,34,3,'HTP-02'),('HT-203','Impeller','Bronze',180,4,12,'HTP-02'),('HT-204','O-ring kit','Fluorocarbon',27,50,2,'HTP-02'),('HT-205','Thermostat','Stainless steel',72,9,6,'HTP-02'),('HT-206','Check valve','Cast iron',155,7,9,'HTP-02')]
def pdf(path,title,lines):
    c=canvas.Canvas(str(path),pagesize=A4);c.setTitle(title);c.setAuthor('ForgeAI synthetic demonstration');w,h=A4
    c.setFont('Helvetica-Bold',17);c.drawString(42,h-55,title)
    c.setFont('Helvetica',10);c.drawString(42,h-76,'SYNTHETIC DEMO DATA | Not a real company policy or supplier agreement')
    c.line(42,h-88,w-42,h-88);y=h-118
    for key,value in lines:
        c.setFont('Helvetica-Bold',10);c.drawString(42,y,key+':');y-=15
        c.setFont('Helvetica',10);c.drawString(42,y,value);y-=25
    c.setFont('Helvetica-Oblique',9);c.drawString(42,35,'ForgeAI demo corpus | Revision 1 | Fictional data');c.showPage();c.save()
def main():
    for domain,docs in [('hr',HR),('procurement',PROC)]:
        folder=ROOT/domain/'documents';folder.mkdir(parents=True,exist_ok=True)
        for name,(title,lines) in docs.items():pdf(folder/name,title,lines)
    with (ROOT/'procurement/documents/catalogue.csv').open('w',encoding='utf-8',newline='') as f:
        w=csv.writer(f);w.writerow(['sku','description','material','unit_price_usd','stock_units','lead_days','supplier']);w.writerows(ROWS)
if __name__=='__main__':main()
