"""
Synthetic Ayala Land contract generator.

Produces, for each contract:
  - data/contracts/<id>.pdf        a realistic multi-section legal PDF (fuel for Document AI)
  - data/extracted/<id>.json       ground-truth structured fields (seeds the demo + validates extraction)
  - data/extracted/_index.json     a manifest of all contracts

All parties, figures, and titles are FICTIONAL and for demo use only.
Dates are anchored to DEMO_TODAY so that renewal/SLA alerts are meaningful.
"""

import json
import os
from datetime import date, timedelta

from reportlab.lib import colors
from reportlab.lib.pagesizes import LETTER
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, HRFlowable, PageBreak,
)

HERE = os.path.dirname(os.path.abspath(__file__))
PDF_DIR = os.path.join(HERE, "contracts")
JSON_DIR = os.path.join(HERE, "extracted")

# Anchor everything to a fixed "today" so alerts are reproducible in the demo.
DEMO_TODAY = date(2026, 7, 22)


def d(days_from_today: int) -> str:
    return (DEMO_TODAY + timedelta(days=days_from_today)).isoformat()


# ---------------------------------------------------------------------------
#  Contract definitions — the single source of truth for both PDF + JSON.
# ---------------------------------------------------------------------------
CONTRACTS = [
    # ---------------- BUYER: Contracts to Sell (buyer portal / CSD / title) ----------------
    {
        "id": "CTS-2023-0417",
        "type": "Contract to Sell",
        "title": "Contract to Sell — Avida Towers Verte, Unit 21-C",
        "ayala_entity": "Avida Land Corporation",
        "counterparty": "Maria Isabel R. Santos",
        "counterparty_role": "Buyer",
        "project": "Avida Towers Verte",
        "unit": "Tower 2, Unit 21-C, 58.2 sqm",
        "effective_date": d(-940),
        "expiry_date": None,
        "total_contract_price": "PHP 7,850,000.00",
        "payment_terms": "20% down payment over 24 months, 80% via bank financing upon turnover.",
        "amortization_monthly": "PHP 41,300.00",
        "amortization_status": "Current — 39 of 60 installments paid",
        "next_payment_due": d(12),
        "turnover_status": "Turned over 2025-11-15",
        "title_status": "TCT transfer in process with Registry of Deeds — Taguig",
        "tct_number": "TCT No. 148-2025019284",
        "title_transfer_stage": "Documentary Stamp Tax paid; awaiting BIR eCAR",
        "governing_law": "Republic of the Philippines; Maceda Law (RA 6552) applies",
        "key_clauses": [
            ("Cancellation & Refund", "Buyer with at least two (2) years of installments is entitled to a grace period and 50% cash surrender value per RA 6552."),
            ("Turnover Obligations", "Seller shall deliver the unit within the committed turnover quarter, subject to a 6-month grace period."),
            ("Title Transfer", "Seller, through Amicassa Process Solutions, shall process the transfer of title within 12 months of full payment."),
        ],
        "risk_flags": ["Title transfer exceeding standard 12-month SLA window"],
    },
    {
        "id": "CTS-2024-1188",
        "type": "Contract to Sell",
        "title": "Contract to Sell — Amaia Scapes Cavite, Lot 14 Blk 7",
        "ayala_entity": "Amaia Land Corporation",
        "counterparty": "Roberto and Cristina L. Aquino",
        "counterparty_role": "Buyer",
        "project": "Amaia Scapes Cavite",
        "unit": "Lot 14, Block 7, 88 sqm house-and-lot",
        "effective_date": d(-410),
        "expiry_date": None,
        "total_contract_price": "PHP 3,120,000.00",
        "payment_terms": "10% down payment over 12 months, 90% via Pag-IBIG housing loan.",
        "amortization_monthly": "PHP 18,750.00",
        "amortization_status": "In arrears — 2 installments overdue",
        "next_payment_due": d(-38),
        "turnover_status": "Not yet turned over — target Q4 2026",
        "title_status": "Mother title; individual TCT not yet issued",
        "tct_number": "Pending subdivision (mother title TCT No. 057-2019007731)",
        "title_transfer_stage": "Awaiting full payment before title processing",
        "governing_law": "Republic of the Philippines; Maceda Law (RA 6552) applies",
        "key_clauses": [
            ("Default & Grace Period", "Failure to pay two (2) successive monthly installments places the account in default subject to a 60-day grace period notice."),
            ("Pag-IBIG Take-out", "Buyer shall complete Pag-IBIG loan documentation no later than 90 days prior to turnover."),
        ],
        "risk_flags": ["Buyer in arrears (2 installments)", "Loan take-out documents outstanding"],
    },
    {
        "id": "CTS-2022-0902",
        "type": "Contract to Sell",
        "title": "Contract to Sell — Alveo Park Triangle Residences, Unit 34-A",
        "ayala_entity": "Alveo Land Corporation",
        "counterparty": "Chan Wei Ming",
        "counterparty_role": "Buyer",
        "project": "Park Triangle Residences (BGC)",
        "unit": "Tower 1, Unit 34-A, 121 sqm",
        "effective_date": d(-1300),
        "expiry_date": None,
        "total_contract_price": "PHP 28,400,000.00",
        "payment_terms": "30% down payment over 30 months, 70% balance upon turnover.",
        "amortization_monthly": "PHP 284,000.00",
        "amortization_status": "Fully paid",
        "next_payment_due": None,
        "turnover_status": "Turned over 2025-08-01",
        "title_status": "TCT issued and released to buyer",
        "tct_number": "TCT No. 148-2025011002",
        "title_transfer_stage": "Complete",
        "governing_law": "Republic of the Philippines",
        "key_clauses": [
            ("Foreign Ownership", "Buyer acknowledges compliance with the 40% foreign-ownership cap on the condominium project per RA 4726."),
            ("Title Release", "Original Owner's Duplicate Certificate of Title to be released upon full payment and clearance of dues."),
        ],
        "risk_flags": [],
    },
    {
        "id": "CTS-2021-0555",
        "type": "Contract to Sell",
        "title": "Contract to Sell — Ayala Land Premier, Arbor Lanes Unit 8-B",
        "ayala_entity": "Ayala Land Premier",
        "counterparty": "Fernando J. Delgado",
        "counterparty_role": "Buyer",
        "project": "Arbor Lanes (Arca South)",
        "unit": "Building 3, Unit 8-B, 156 sqm",
        "effective_date": d(-1600),
        "expiry_date": None,
        "total_contract_price": "PHP 22,900,000.00",
        "payment_terms": "50% spread over 48 months, 50% via in-house financing.",
        "amortization_monthly": "PHP 238,500.00",
        "amortization_status": "Current — 44 of 48 installments paid",
        "next_payment_due": d(9),
        "turnover_status": "Turned over 2024-12-20",
        "title_status": "TCT transfer in process",
        "tct_number": "TCT No. 148-2024022190",
        "title_transfer_stage": "eCAR released; awaiting Registry of Deeds annotation",
        "governing_law": "Republic of the Philippines",
        "key_clauses": [
            ("In-House Financing", "Interest at 9.5% per annum on the financed balance; repriced every 12 months."),
            ("Title Transfer", "Transfer of title to be completed within 12 months of full payment through Amicassa Process Solutions."),
        ],
        "risk_flags": ["Payment nearly complete — trigger title-transfer workflow soon"],
    },

    # ---------------- VENDOR: Service Agreements (legal / renewal watcher) ----------------
    {
        "id": "VSA-2024-0071",
        "type": "Vendor Service Agreement",
        "title": "Facilities Management Services Agreement — Ayala Malls Manila Bay",
        "ayala_entity": "Ayala Malls (a division of Ayala Land, Inc.)",
        "counterparty": "MetroClean Integrated Facilities Services Inc.",
        "counterparty_role": "Service Provider",
        "project": "Ayala Malls Manila Bay",
        "unit": None,
        "effective_date": d(-330),
        "expiry_date": d(35),
        "total_contract_price": "PHP 42,000,000.00 per annum",
        "payment_terms": "Monthly billing, net 30 days.",
        "renewal_terms": "Auto-renews for 1 year unless either party gives 60 days' written notice.",
        "notice_deadline": d(-25),
        "sla": "99.5% cleaning-schedule adherence; response to critical incidents within 2 hours.",
        "sla_status": "Breached — Q2 2026 adherence at 96.8%; two critical incidents exceeded response window.",
        "governing_law": "Republic of the Philippines; arbitration under PDRCI rules.",
        "key_clauses": [
            ("Service Levels", "Provider guarantees 99.5% adherence; penalties of 2% of monthly fee per percentage point below threshold."),
            ("Auto-Renewal", "Agreement renews automatically for successive one-year terms absent 60 days' prior written notice."),
            ("Indemnity", "Provider indemnifies Ayala Malls against third-party claims arising from provider negligence."),
        ],
        "risk_flags": [
            "Auto-renewal notice deadline ALREADY PASSED — contract will auto-renew",
            "SLA breached in Q2 2026 — penalty clause triggered",
            "Expires in 35 days",
        ],
    },
    {
        "id": "VSA-2023-0210",
        "type": "Vendor Service Agreement",
        "title": "Security Services Agreement — Ayala Land Estates (Nuvali)",
        "ayala_entity": "Ayala Land, Inc.",
        "counterparty": "Sentinel Guard Force Corporation",
        "counterparty_role": "Service Provider",
        "project": "Nuvali Estate",
        "unit": None,
        "effective_date": d(-560),
        "expiry_date": d(170),
        "total_contract_price": "PHP 31,500,000.00 per annum",
        "payment_terms": "Monthly billing, net 15 days.",
        "renewal_terms": "Renewable by mutual written agreement; no auto-renewal.",
        "notice_deadline": d(80),
        "sla": "24/7 coverage across 42 posts; guard-to-post fill rate 98%.",
        "sla_status": "Compliant — fill rate 98.7% for Q2 2026.",
        "governing_law": "Republic of the Philippines.",
        "key_clauses": [
            ("Manpower Guarantee", "Provider maintains a relief pool of at least 10% of deployed strength."),
            ("Renewal", "Renewal requires a fresh signed agreement at least 90 days before expiry."),
            ("Data Privacy", "Provider complies with RA 10173 (Data Privacy Act) for CCTV and visitor data."),
        ],
        "risk_flags": ["Renewal negotiation window opens in ~80 days"],
    },
    {
        "id": "VSA-2025-0033",
        "type": "Vendor Service Agreement",
        "title": "IT Managed Services & Cloud Support Agreement",
        "ayala_entity": "Ayala Land, Inc. — Corporate Technology",
        "counterparty": "Northgate Digital Solutions Inc.",
        "counterparty_role": "Service Provider",
        "project": "Enterprise-wide",
        "unit": None,
        "effective_date": d(-150),
        "expiry_date": d(580),
        "total_contract_price": "PHP 18,900,000.00 per annum",
        "payment_terms": "Quarterly in advance.",
        "renewal_terms": "Auto-renews for 1 year unless 90 days' written notice.",
        "notice_deadline": d(490),
        "sla": "99.9% uptime for tier-1 systems; P1 incident response within 30 minutes.",
        "sla_status": "Compliant.",
        "governing_law": "Republic of the Philippines.",
        "key_clauses": [
            ("Uptime SLA", "Service credits of 5% of quarterly fee per 0.1% below 99.9% uptime."),
            ("Data Residency", "All production data hosted within Philippine or approved regional data centers."),
            ("Termination for Convenience", "Ayala Land may terminate with 60 days' notice and pro-rated fees."),
        ],
        "risk_flags": [],
    },
    {
        "id": "VSA-2022-0498",
        "type": "Vendor Service Agreement",
        "title": "Landscaping & Grounds Maintenance — Ayala Alabang Commercial",
        "ayala_entity": "Ayala Land, Inc.",
        "counterparty": "GreenScape Land Services Co.",
        "counterparty_role": "Service Provider",
        "project": "Ayala Alabang Commercial District",
        "unit": None,
        "effective_date": d(-1050),
        "expiry_date": d(-40),
        "total_contract_price": "PHP 9,600,000.00 per annum",
        "payment_terms": "Monthly billing, net 30 days.",
        "renewal_terms": "Expired; operating on month-to-month holdover.",
        "notice_deadline": d(-100),
        "sla": "Weekly maintenance cycles; 48-hour response to ad-hoc requests.",
        "sla_status": "At risk — operating without a current signed agreement.",
        "governing_law": "Republic of the Philippines.",
        "key_clauses": [
            ("Holdover", "Continued service after expiry constitutes a month-to-month arrangement at the last agreed rate."),
            ("Renewal", "A renewal must be executed to restore full service-level commitments."),
        ],
        "risk_flags": [
            "CONTRACT EXPIRED 40 days ago — currently on holdover, no active SLA",
            "Legal exposure: services rendered without signed agreement",
        ],
    },

    # ---------------- CONSTRUCTION: Contractor Agreements (legal / clause extraction) ----------------
    {
        "id": "CON-2024-0012",
        "type": "Construction Agreement",
        "title": "General Construction Agreement — Alveo Vantage Tower, Package 3",
        "ayala_entity": "Makati Development Corporation (MDC)",
        "counterparty": "Pinnacle Builders & Engineering Corp.",
        "counterparty_role": "General Contractor",
        "project": "Alveo Vantage Tower",
        "unit": "Structural works, Package 3 (Levels 20-38)",
        "effective_date": d(-220),
        "expiry_date": d(410),
        "total_contract_price": "PHP 1,240,000,000.00",
        "payment_terms": "Monthly progress billing, less 10% retention.",
        "renewal_terms": "Not applicable — fixed completion milestone.",
        "notice_deadline": None,
        "sla": "Substantial completion by committed milestone; liquidated damages for delay.",
        "sla_status": "On schedule — 46% complete as of last billing.",
        "governing_law": "Republic of the Philippines; CIAC arbitration.",
        "key_clauses": [
            ("Liquidated Damages", "Delay damages of 1/10 of 1% of contract price per day of delay, capped at 10%."),
            ("Retention", "10% retention released 50% at substantial completion, 50% after the 12-month defects-liability period."),
            ("Variation Orders", "Change orders exceeding 5% of contract price require Ayala Land executive approval."),
            ("Performance Bond", "Contractor posts a performance bond equal to 15% of the contract price."),
        ],
        "risk_flags": ["High-value contract — variation-order threshold to monitor"],
    },
    {
        "id": "CON-2023-0088",
        "type": "Construction Agreement",
        "title": "Design-Build Agreement — Amaia Scapes Cavite Phase 4 Site Development",
        "ayala_entity": "Makati Development Corporation (MDC)",
        "counterparty": "TerraForm Civil Works Inc.",
        "counterparty_role": "Design-Build Contractor",
        "project": "Amaia Scapes Cavite Phase 4",
        "unit": "Site development & horizontal works",
        "effective_date": d(-500),
        "expiry_date": d(60),
        "total_contract_price": "PHP 318,000,000.00",
        "payment_terms": "Milestone-based billing, less 10% retention.",
        "renewal_terms": "Not applicable — fixed completion.",
        "notice_deadline": None,
        "sla": "Completion by committed date; defects-liability period of 12 months.",
        "sla_status": "Delayed — 3 weeks behind on drainage works; LD clause at risk.",
        "governing_law": "Republic of the Philippines; CIAC arbitration.",
        "key_clauses": [
            ("Liquidated Damages", "1/10 of 1% of contract price per day of delay, capped at 10%."),
            ("Defects Liability", "Contractor rectifies defects within the 12-month period at no cost."),
            ("Force Majeure", "Typhoon-related stoppages excused with documented notice within 7 days."),
        ],
        "risk_flags": [
            "Project delayed 3 weeks — liquidated-damages exposure",
            "Nears completion milestone in 60 days",
        ],
    },
    {
        "id": "CON-2022-0301",
        "type": "Construction Agreement",
        "title": "MEPF Works Subcontract — Ayala Triangle Gardens Tower 2",
        "ayala_entity": "Makati Development Corporation (MDC)",
        "counterparty": "PowerLine MEP Contractors Inc.",
        "counterparty_role": "Specialty Subcontractor",
        "project": "Ayala Triangle Gardens Tower 2",
        "unit": "Mechanical, electrical, plumbing & fire-protection works",
        "effective_date": d(-820),
        "expiry_date": d(-30),
        "total_contract_price": "PHP 210,000,000.00",
        "payment_terms": "Progress billing, less 10% retention.",
        "renewal_terms": "Not applicable.",
        "notice_deadline": None,
        "sla": "Completion achieved; now within defects-liability period.",
        "sla_status": "In defects-liability period until next year.",
        "governing_law": "Republic of the Philippines; CIAC arbitration.",
        "key_clauses": [
            ("Retention Release", "Final 5% retention released after the 12-month defects-liability period ending 2027-01."),
            ("Warranty", "Equipment warranties assigned to Ayala Land upon turnover."),
        ],
        "risk_flags": ["Retention release pending defects-liability expiry"],
    },

    # ---------------- TENANT: Lease Agreements (legal / renewal watcher) ----------------
    {
        "id": "LSE-2024-0455",
        "type": "Lease Agreement",
        "title": "Retail Lease Agreement — Greenbelt 5, Unit L2-118",
        "ayala_entity": "Ayala Malls (Ayala Land, Inc.)",
        "counterparty": "Lumiere Coffee Concepts Inc.",
        "counterparty_role": "Tenant",
        "project": "Greenbelt 5",
        "unit": "Level 2, Unit 118, 92 sqm retail",
        "effective_date": d(-300),
        "expiry_date": d(65),
        "total_contract_price": "PHP 2,760,000.00 per annum base rent",
        "payment_terms": "Higher of base rent or 12% of gross sales, billed monthly.",
        "renewal_terms": "Tenant has an option to renew if exercised 90 days before expiry.",
        "notice_deadline": d(-25),
        "sla": None,
        "sla_status": None,
        "governing_law": "Republic of the Philippines.",
        "key_clauses": [
            ("Percentage Rent", "Rent is the higher of base rent or 12% of monthly gross sales."),
            ("Renewal Option", "Tenant must exercise the renewal option in writing at least 90 days before expiry."),
            ("Escalation", "Base rent escalates 8% per annum upon renewal."),
        ],
        "risk_flags": [
            "Renewal option window PASSED — tenant has not exercised; unit may need re-leasing",
            "Lease expires in 65 days",
        ],
    },
    {
        "id": "LSE-2023-0122",
        "type": "Lease Agreement",
        "title": "Office Lease Agreement — Ayala North Exchange Tower 1, 12th Floor",
        "ayala_entity": "Ayala Land Offices (Ayala Land, Inc.)",
        "counterparty": "Meridian BPO Services Philippines Inc.",
        "counterparty_role": "Tenant",
        "project": "Ayala North Exchange",
        "unit": "Tower 1, 12th Floor, 1,450 sqm",
        "effective_date": d(-620),
        "expiry_date": d(280),
        "total_contract_price": "PHP 15,660,000.00 per annum",
        "payment_terms": "Monthly, plus CUSA (common-use service area) dues.",
        "renewal_terms": "Renewable by mutual agreement; right of first refusal to tenant.",
        "notice_deadline": d(190),
        "sla": None,
        "sla_status": None,
        "governing_law": "Republic of the Philippines.",
        "key_clauses": [
            ("Security Deposit", "Three (3) months' rent as security deposit, refundable less damages."),
            ("Right of First Refusal", "Tenant has first refusal on renewal at prevailing market rates."),
            ("PEZA Compliance", "Premises are PEZA-registered; tenant maintains PEZA locator status."),
        ],
        "risk_flags": ["Renewal discussions to begin ~190 days out"],
    },
    {
        "id": "LSE-2022-0777",
        "type": "Lease Agreement",
        "title": "Anchor Tenant Lease — Ayala Malls Feliz, Cinema Complex",
        "ayala_entity": "Ayala Malls (Ayala Land, Inc.)",
        "counterparty": "StarView Cinemas Corporation",
        "counterparty_role": "Anchor Tenant",
        "project": "Ayala Malls Feliz",
        "unit": "Level 4, Cinema Complex, 3,200 sqm",
        "effective_date": d(-1400),
        "expiry_date": d(20),
        "total_contract_price": "PHP 19,200,000.00 per annum base rent",
        "payment_terms": "Base rent plus 10% of ticket revenue.",
        "renewal_terms": "Auto-renews for 5 years unless 180 days' written notice.",
        "notice_deadline": d(-160),
        "sla": None,
        "sla_status": None,
        "governing_law": "Republic of the Philippines.",
        "key_clauses": [
            ("Long-Term Auto-Renewal", "Lease auto-renews for a further five (5) years absent 180 days' notice."),
            ("Revenue Share", "Landlord receives 10% of gross ticket revenue in addition to base rent."),
            ("Fit-Out", "Tenant funds fit-out; improvements accrue to landlord at lease end."),
        ],
        "risk_flags": [
            "180-day non-renewal window PASSED — 5-year auto-renewal about to trigger",
            "Expires in 20 days — decision effectively locked in",
        ],
    },
]


# ---------------------------------------------------------------------------
#  PDF rendering
# ---------------------------------------------------------------------------
def build_styles():
    styles = getSampleStyleSheet()
    styles.add(ParagraphStyle(
        name="DocTitle", parent=styles["Title"], fontSize=16, spaceAfter=6,
        textColor=colors.HexColor("#1a2b4a"),
    ))
    styles.add(ParagraphStyle(
        name="SectionHead", parent=styles["Heading2"], fontSize=11,
        textColor=colors.HexColor("#2451b7"), spaceBefore=12, spaceAfter=4,
    ))
    styles.add(ParagraphStyle(
        name="Clause", parent=styles["BodyText"], fontSize=9.5, leading=13,
        spaceAfter=6,
    ))
    styles.add(ParagraphStyle(
        name="Small", parent=styles["BodyText"], fontSize=8,
        textColor=colors.grey,
    ))
    return styles


# ---------------------------------------------------------------------------
#  Standard boilerplate articles — generic, PH-law-flavored, reused across
#  every contract type so each document reads like a real multi-page legal
#  agreement rather than a single-page summary sheet.
# ---------------------------------------------------------------------------
def _background_paragraph(c: dict, head: str) -> str:
    """Contextual lead-in before a material clause — the kind of scene-setting
    prose a real drafter adds before stating the operative term."""
    return (
        f"The Parties acknowledge that the terms below concerning {head.lower()} are material to the "
        f"performance of this Agreement in respect of {c.get('project') or 'the Project'}, and that "
        f"reliance on the accuracy and timeliness of the undertakings herein was a condition to each "
        f"Party's willingness to proceed on the commercial terms set out in Article 2. Capitalized terms "
        f"used but not defined in this Article shall have the meanings given to them in Article 1."
    )


def _procedure_paragraph(c: dict, i: int) -> str:
    """Operational follow-through after the headline clause — notice periods,
    responsible officers, and record-keeping, mirroring how real contracts
    pad a one-line commitment into an enforceable procedure."""
    return (
        f"Any notice, request, or communication given under this Article 3.{i+1} shall be addressed to "
        f"the Parties' respective authorized representatives designated in the signature page, copied to "
        f"the {c.get('ayala_entity')} contracts administration office, and shall be deemed received on "
        f"actual delivery or, if sent by registered mail, five (5) Business Days after mailing. Each Party "
        f"shall maintain, for not less than five (5) years from the date of this Agreement, complete and "
        f"accurate records sufficient to demonstrate compliance with this Article, and shall make such "
        f"records available to the other Party upon reasonable request and not more than once per calendar "
        f"quarter."
    )


def _elaboration(article_ref: str) -> str:
    """Generic sub-points appended under every material clause so its page
    has real substance, not just the one-line summary."""
    return (
        f"(a) This clause shall be read together with Article 2 (Key Commercial Terms) above, and, in the "
        f"event of any inconsistency between this Article and Article 2, the terms of Article 2 shall "
        f"prevail to the extent of the inconsistency. "
        f"(b) Any dispute regarding the application of this clause shall first be referred for "
        f"good-faith discussion between the Parties' authorized representatives, who shall meet within "
        f"ten (10) Business Days of a written request to do so, before either Party invokes {article_ref}. "
        f"(c) Non-compliance with this clause by either Party shall not, by itself, constitute a "
        f"waiver of any other right or remedy available under this Agreement, whether at law, in equity, "
        f"or under this Agreement's other provisions. "
        f"(d) Where performance of this clause requires the cooperation of a third party not privy to this "
        f"Agreement, the affected Party shall use commercially reasonable efforts to secure that "
        f"cooperation and shall keep the other Party informed of material developments. "
        f"(e) No amendment, modification, or relaxation of this clause shall be effective unless made in "
        f"writing and signed by authorized representatives of both Parties in accordance with the "
        f"Miscellaneous article below."
    )


def _definitions_article(c: dict, styles) -> list:
    terms = [
        ("“Agreement”", "means this document, including all annexes, schedules, and "
         "amendments executed by both Parties in writing."),
        ("“Effective Date”", f"means {c.get('effective_date') or 'the date first written above'}, "
         "the date on which this Agreement takes effect."),
        ("“Business Day”", "means any day other than a Saturday, Sunday, or Philippine "
         "public holiday, on which banks in Metro Manila are open for business."),
        ("“Confidential Information”", "means all non-public information disclosed by either "
         "Party in connection with this Agreement, whether commercial, technical, or financial in nature."),
        ("“Force Majeure Event”", "means any event beyond the reasonable control of the "
         "affected Party, including typhoons, earthquakes, government action, or labor disputes, that "
         "prevents or delays performance of this Agreement."),
        ("“Governing Law”", f"means {c.get('governing_law') or 'the laws of the Republic of the Philippines'}, "
         "as set out in Article 10 below."),
    ]
    out = []
    for i, (term, definition) in enumerate(terms, start=1):
        out.append(Paragraph(f"1.{i} {term} {definition}", styles["Clause"]))
    return out


_STANDARD_ARTICLES = [
    ("Representations & Warranties",
     "Each Party represents and warrants that (a) it has full corporate power and authority to enter "
     "into this Agreement, (b) its execution of this Agreement has been duly authorized by all "
     "necessary corporate action, and (c) this Agreement constitutes a legal, valid, and binding "
     "obligation enforceable against it in accordance with its terms, subject to applicable bankruptcy, "
     "insolvency, and other laws of general application affecting creditors' rights generally."
     "<br/><br/>"
     "Each Party further represents that its entry into and performance of this Agreement does not and "
     "will not (i) violate any judgment, order, or decree applicable to it, (ii) conflict with or result "
     "in a breach of any other agreement to which it is a party, or (iii) require any consent, approval, "
     "or filing with any governmental authority that has not already been obtained or made, except such "
     "as may be customarily obtained in the ordinary course after execution."
     "<br/><br/>"
     "The representations and warranties in this Article are made as of the Effective Date and shall be "
     "deemed repeated on each date on which a payment falls due or an obligation under Article 2 is "
     "performed, and shall survive execution, delivery, and, to the extent relevant to a claim, "
     "termination of this Agreement."),
    ("Insurance & Indemnification",
     "Each Party shall maintain insurance coverage appropriate to the nature and value of this "
     "Agreement, including comprehensive general liability coverage in an amount not less than the "
     "Contract Price or, where no fixed price applies, an amount reasonably commensurate with the "
     "Party's exposure under this Agreement, and shall furnish certificates of insurance upon the other "
     "Party's reasonable request, renewing such certificates no later than fifteen (15) days before "
     "expiry of the underlying policy."
     "<br/><br/>"
     "Each Party shall indemnify, defend, and hold harmless the other Party, its officers, directors, "
     "employees, and duly authorized representatives from and against any and all third-party claims, "
     "losses, liabilities, damages, fines, penalties, costs, and expenses (including reasonable "
     "attorneys' fees) arising from or in connection with (i) its negligence or willful misconduct, "
     "(ii) its breach of any representation, warranty, or covenant under this Agreement, or (iii) any "
     "violation of applicable law attributable to its acts or omissions in the performance of this "
     "Agreement."
     "<br/><br/>"
     "The indemnifying Party's obligations under this Article are conditioned on the indemnified Party "
     "giving prompt written notice of the claim, granting reasonable control of the defense (subject to "
     "the indemnified Party's right to participate at its own expense), and providing reasonable "
     "cooperation, and shall not extend to losses arising from the indemnified Party's own negligence or "
     "willful misconduct."),
    ("Confidentiality",
     "Each Party shall keep confidential all Confidential Information received from the other Party "
     "and shall not disclose the same to any third party without prior written consent, except to "
     "professional advisors, financing parties, or affiliates bound by equivalent confidentiality "
     "obligations, or as required by law, regulation, exchange rule, or valid legal process, in which "
     "case the disclosing Party shall, where legally permitted, give the other Party prompt notice so it "
     "may seek a protective order."
     "<br/><br/>"
     "Confidential Information shall not include information that (i) is or becomes publicly available "
     "through no fault of the receiving Party, (ii) was already lawfully in the receiving Party's "
     "possession prior to disclosure, or (iii) is independently developed by the receiving Party without "
     "reference to the disclosing Party's Confidential Information. This obligation shall survive "
     "termination of this Agreement for a period of two (2) years, or, in the case of trade secrets, for "
     "as long as the information retains its trade-secret character under applicable law."),
    ("Assignment & Subcontracting",
     "Neither Party may assign or transfer its rights or obligations under this Agreement without the "
     "prior written consent of the other Party, such consent not to be unreasonably withheld or delayed, "
     "except that Ayala Land or its subsidiary named as a party above may assign this Agreement to an "
     "affiliate, a special-purpose entity formed for the Project, or a successor-in-interest by merger, "
     "consolidation, or sale of substantially all its relevant assets, without such consent, provided "
     "written notice is given within thirty (30) days of the assignment."
     "<br/><br/>"
     "Any purported assignment or subcontracting in violation of this Article shall be void. A Party that "
     "subcontracts any portion of its obligations remains fully responsible for the subcontractor's "
     "performance as if such performance were its own, and shall ensure that any subcontract imposes "
     "confidentiality, insurance, and compliance obligations no less protective than those in this "
     "Agreement."),
    ("Notices",
     "All notices under this Agreement shall be in writing and delivered by personal delivery, "
     "registered mail, reputable courier, or electronic mail with confirmation of receipt, to the "
     "addresses or electronic mail addresses set out in the signature page below, or such other address "
     "as either Party may designate by written notice given at least five (5) Business Days in advance."
     "<br/><br/>"
     "Notice shall be deemed given (i) on the date of delivery if delivered personally or by courier "
     "against a signed receipt, (ii) five (5) Business Days after mailing if sent by registered mail, or "
     "(iii) on the Business Day following transmission if sent by electronic mail and no bounce-back or "
     "delivery-failure notice is received, provided that notices of default, termination, or legal "
     "process shall additionally be sent by registered mail or personal delivery to be effective."),
    ("Term, Termination & Survival",
     "This Agreement shall remain in effect from the Effective Date until the Expiry/Completion Date "
     "specified in Article 2, unless earlier terminated in accordance with this Article, or unless no "
     "fixed expiry applies, in which case it shall continue until fully performed or terminated as "
     "provided herein."
     "<br/><br/>"
     "Either Party may terminate this Agreement by written notice if the other Party commits a material "
     "breach of this Agreement and fails to cure such breach within thirty (30) days of receiving written "
     "notice describing the breach in reasonable detail, or immediately upon the other Party's "
     "insolvency, dissolution, or the appointment of a receiver over a material part of its assets."
     "<br/><br/>"
     "Termination of this Agreement shall not affect any rights or obligations that have accrued prior to "
     "the effective date of termination, and Articles concerning Confidentiality, Insurance & "
     "Indemnification, Dispute Resolution & Governing Law, and this survival provision shall survive "
     "termination or expiry of this Agreement."),
    ("Compliance with Laws & Anti-Corruption",
     "Each Party shall comply with all applicable laws, rules, and regulations of the Republic of the "
     "Philippines in the performance of this Agreement, including those relating to labor, environmental "
     "protection, zoning, taxation, and data privacy, and shall obtain and maintain all permits, licenses, "
     "and government approvals required for its performance."
     "<br/><br/>"
     "Neither Party, nor any of its directors, officers, employees, or agents, shall offer, give, "
     "solicit, or accept any bribe, kickback, or other improper payment or benefit, whether directly or "
     "through a third party, in connection with this Agreement or the Project, in violation of the "
     "Anti-Graft and Corrupt Practices Act (RA 3019) or any equivalent anti-corruption law. A breach of "
     "this Article shall entitle the non-breaching Party to terminate this Agreement immediately, without "
     "prejudice to any other remedy available to it."),
    ("Data Privacy",
     "Each Party shall process personal data obtained in connection with this Agreement in accordance "
     "with the Data Privacy Act of 2012 (RA 10173), its implementing rules, and any applicable issuances "
     "of the National Privacy Commission, and shall implement reasonable organizational, physical, and "
     "technical safeguards appropriate to the sensitivity of the data processed."
     "<br/><br/>"
     "Where a Party engages a subcontractor or service provider to process personal data on its behalf in "
     "connection with this Agreement, it shall ensure that such subcontractor is bound by data-processing "
     "obligations no less protective than those in this Article, and shall notify the other Party without "
     "undue delay upon becoming aware of a personal data breach affecting information processed under "
     "this Agreement."),
    ("Limitation of Liability",
     "Except in respect of a Party's indemnification obligations under Insurance & Indemnification, "
     "fraud, willful misconduct, or gross negligence, neither Party shall be liable to the other for any "
     "indirect, incidental, consequential, or special damages, including loss of profits or business "
     "opportunity, arising out of or in connection with this Agreement, whether in contract, tort, or "
     "otherwise, even if advised of the possibility of such damages."
     "<br/><br/>"
     "Nothing in this Article shall be construed to limit either Party's liability for amounts expressly "
     "payable under Article 2 (Key Commercial Terms), or to limit any right or remedy available to a "
     "buyer under the Maceda Law (RA 6552) or other consumer-protection legislation that cannot lawfully "
     "be waived or limited by agreement."),
    ("Force Majeure",
     "Neither Party shall be liable for any failure or delay in performance under this Agreement to "
     "the extent such failure or delay is caused by a Force Majeure Event, provided that the affected "
     "Party gives prompt written notice (in any event within ten (10) Business Days of the event's onset) "
     "describing the nature and expected duration of the event, and uses commercially reasonable efforts "
     "to mitigate its impact and to resume performance as soon as reasonably practicable."
     "<br/><br/>"
     "If a Force Majeure Event continues for more than ninety (90) consecutive days, either Party may "
     "terminate this Agreement by written notice to the other, without liability for such termination "
     "other than settlement of obligations accrued and payments due up to the date the Force Majeure "
     "Event commenced."),
]


def _dispute_resolution_article(c: dict) -> str:
    return (
        f"This Agreement shall be governed by and construed in accordance with {c.get('governing_law') or 'the laws of the Republic of the Philippines'}. "
        "Any dispute, controversy, or claim arising out of or relating to this Agreement, including its "
        "breach, termination, or validity, shall first be referred to good-faith negotiation between the "
        "Parties' senior representatives. If not resolved within thirty (30) days, the dispute shall be "
        "finally resolved through the dispute resolution mechanism specified above, or, absent such "
        "specification, through arbitration in Makati City, Philippines, with the arbitral award being "
        "final and binding on both Parties."
    )


_MISC_ARTICLE = (
    "Entire Agreement. This Agreement, together with its annexes and schedules, constitutes the entire "
    "agreement between the Parties and supersedes all prior negotiations, representations, or agreements, "
    "whether written or oral, relating to its subject matter. "
    "Amendment. This Agreement may only be amended by a written instrument signed by both Parties. "
    "Waiver. No failure or delay by either Party in exercising any right under this Agreement shall "
    "operate as a waiver of such right. "
    "Severability. If any provision of this Agreement is held invalid or unenforceable, the remaining "
    "provisions shall continue in full force and effect. "
    "Counterparts. This Agreement may be executed in counterparts, each of which shall be deemed an "
    "original, and all of which together shall constitute one and the same instrument."
)


def render_pdf(c: dict, styles) -> tuple[str, dict]:
    """Render a realistic multi-page contract PDF.

    Returns (path, page_map) where page_map is {clause_index (0-based): page_number}
    so the frontend can jump a PDF viewer straight to the page containing a
    given material clause.
    """
    path = os.path.join(PDF_DIR, f"{c['id']}.pdf")
    doc = SimpleDocTemplate(
        path, pagesize=LETTER,
        topMargin=0.8 * inch, bottomMargin=0.8 * inch,
        leftMargin=0.9 * inch, rightMargin=0.9 * inch,
        title=c["title"], author=c["ayala_entity"],
    )
    S = []
    page = 1  # tracks the page each section starts on, incremented on PageBreak

    # ---- Page 1: Cover, parties, recitals ----
    S.append(Paragraph("AYALA LAND, INC.", styles["Small"]))
    S.append(Paragraph(c["title"], styles["DocTitle"]))
    S.append(Paragraph(
        f"Contract Reference: <b>{c['id']}</b> &nbsp;|&nbsp; Type: {c['type']} &nbsp;|&nbsp; "
        f"Effective: {c.get('effective_date') or '—'}",
        styles["Small"]))
    S.append(HRFlowable(width="100%", color=colors.HexColor("#2451b7"), thickness=1.2))
    S.append(Spacer(1, 10))
    S.append(Paragraph("Recitals", styles["SectionHead"]))
    S.append(Paragraph(
        f"This Agreement is made and entered into as of the Effective Date, by and between "
        f"<b>{c['ayala_entity']}</b>, a corporation duly organized and existing under the laws of "
        f'the Republic of the Philippines ("First Party"/Seller/Lessor/Owner as applicable), and '
        f'<b>{c["counterparty"]}</b> (the "{c["counterparty_role"]}"), '
        f'collectively referred to as the "Parties".',
        styles["Clause"]))
    S.append(Paragraph(
        f"WHEREAS, the Parties wish to set out their respective rights and obligations with respect "
        f"to {c.get('project') or 'the subject matter of this Agreement'}; and",
        styles["Clause"]))
    S.append(Paragraph(
        "WHEREAS, the Parties have agreed to the commercial and legal terms set out in this Agreement;",
        styles["Clause"]))
    S.append(Paragraph(
        "NOW, THEREFORE, in consideration of the mutual covenants contained herein, the Parties agree "
        "as follows:", styles["Clause"]))

    # ---- Page 2: Article 1 — Definitions ----
    S.append(PageBreak()); page += 1
    S.append(Paragraph("Article 1 — Definitions", styles["SectionHead"]))
    S.extend(_definitions_article(c, styles))

    # ---- Page 3: Article 2 — Key Commercial Terms ----
    S.append(PageBreak()); page += 1
    S.append(Paragraph("Article 2 — Key Commercial Terms", styles["SectionHead"]))
    rows = [
        ["Project", c.get("project") or "—"],
        ["Subject / Unit", c.get("unit") or "—"],
        ["Effective Date", c.get("effective_date") or "—"],
        ["Expiry / Completion Date", c.get("expiry_date") or "Not applicable"],
        ["Contract Price / Rent", c.get("total_contract_price") or "—"],
        ["Payment Terms", c.get("payment_terms") or "—"],
    ]
    if c.get("renewal_terms"):
        rows.append(["Renewal Terms", c["renewal_terms"]])
    if c.get("notice_deadline"):
        rows.append(["Notice Deadline", c["notice_deadline"]])
    if c.get("amortization_monthly"):
        rows.append(["Monthly Amortization", c["amortization_monthly"]])
    if c.get("amortization_status"):
        rows.append(["Amortization Status", c["amortization_status"]])
    if c.get("next_payment_due"):
        rows.append(["Next Payment Due", c["next_payment_due"]])
    if c.get("sla"):
        rows.append(["Service Levels (SLA)", c["sla"]])
    if c.get("sla_status"):
        rows.append(["SLA Status", c["sla_status"]])
    if c.get("turnover_status"):
        rows.append(["Turnover Status", c["turnover_status"]])
    if c.get("title_status"):
        rows.append(["Title Status", c["title_status"]])
    if c.get("tct_number"):
        rows.append(["Title / TCT No.", c["tct_number"]])
    if c.get("title_transfer_stage"):
        rows.append(["Title Transfer Stage", c["title_transfer_stage"]])
    rows.append(["Governing Law", c.get("governing_law") or "—"])

    table_data = [[Paragraph(f"<b>{k}</b>", styles["Clause"]),
                   Paragraph(str(v), styles["Clause"])] for k, v in rows]
    t = Table(table_data, colWidths=[2.0 * inch, 4.3 * inch])
    t.setStyle(TableStyle([
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LINEBELOW", (0, 0), (-1, -1), 0.4, colors.HexColor("#dddddd")),
        ("BACKGROUND", (0, 0), (0, -1), colors.HexColor("#f4f6fb")),
        ("TOPPADDING", (0, 0), (-1, -1), 5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
        ("LEFTPADDING", (0, 0), (-1, -1), 6),
    ]))
    S.append(t)

    # ---- One page per material clause (Article 3.k) ----
    page_map = {}
    n_clauses = len(c["key_clauses"])
    for i, (head, body) in enumerate(c["key_clauses"]):
        S.append(PageBreak()); page += 1
        page_map[i] = page
        S.append(Paragraph(f"Article 3.{i+1} — {head}", styles["SectionHead"]))
        S.append(Paragraph(_background_paragraph(c, head), styles["Clause"]))
        S.append(Spacer(1, 4))
        S.append(Paragraph(f"3.{i+1}.1 {body}", styles["Clause"]))
        S.append(Spacer(1, 6))
        S.append(Paragraph(_elaboration("Article 10 (Dispute Resolution)"), styles["Clause"]))
        S.append(Spacer(1, 6))
        S.append(Paragraph(_procedure_paragraph(c, i), styles["Clause"]))

    # ---- Standard boilerplate articles ----
    article_no = 3 + n_clauses
    for heading, body in _STANDARD_ARTICLES:
        S.append(PageBreak()); page += 1
        article_no += 1
        S.append(Paragraph(f"Article {article_no} — {heading}", styles["SectionHead"]))
        S.append(Paragraph(body, styles["Clause"]))

    # ---- Dispute Resolution & Governing Law ----
    S.append(PageBreak()); page += 1
    article_no += 1
    S.append(Paragraph(f"Article {article_no} — Dispute Resolution &amp; Governing Law", styles["SectionHead"]))
    S.append(Paragraph(_dispute_resolution_article(c), styles["Clause"]))

    # ---- Miscellaneous ----
    S.append(PageBreak()); page += 1
    article_no += 1
    S.append(Paragraph(f"Article {article_no} — Miscellaneous", styles["SectionHead"]))
    S.append(Paragraph(_MISC_ARTICLE, styles["Clause"]))

    # ---- Signature page ----
    S.append(PageBreak()); page += 1
    article_no += 1
    S.append(Paragraph(f"Article {article_no} — Execution", styles["SectionHead"]))
    S.append(Paragraph(
        "IN WITNESS WHEREOF, the Parties have caused this Agreement to be executed by their duly "
        "authorized representatives as of the Effective Date.", styles["Clause"]))
    S.append(Spacer(1, 18))
    sig = Table([
        [Paragraph(f"<b>{c['ayala_entity']}</b><br/><br/>____________________<br/>Authorized Signatory", styles["Clause"]),
         Paragraph(f"<b>{c['counterparty']}</b><br/><br/>____________________<br/>{c['counterparty_role']}", styles["Clause"])]],
        colWidths=[3.15 * inch, 3.15 * inch])
    sig.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "TOP")]))
    S.append(sig)

    S.append(Spacer(1, 16))
    S.append(HRFlowable(width="100%", color=colors.HexColor("#cccccc")))
    S.append(Paragraph(
        "SYNTHETIC DEMO DOCUMENT — fictional parties and figures. "
        "Generated for the Ayala Land × devx labs Gemini Enterprise demo.",
        styles["Small"]))
    doc.build(S)
    return path, page_map


def main():
    os.makedirs(PDF_DIR, exist_ok=True)
    os.makedirs(JSON_DIR, exist_ok=True)
    styles = build_styles()

    index = []
    for c in CONTRACTS:
        pdf_path, page_map = render_pdf(c, styles)
        json_path = os.path.join(JSON_DIR, f"{c['id']}.json")
        record = dict(c)
        record["_generated_from"] = "data/generate_contracts.py"
        record["_demo_today"] = DEMO_TODAY.isoformat()
        # Parallel array: key_clause_pages[i] = the PDF page number where
        # key_clauses[i] appears, so the UI can jump a document viewer there.
        record["key_clause_pages"] = [page_map[i] for i in range(len(c["key_clauses"]))]
        with open(json_path, "w") as f:
            json.dump(record, f, indent=2)
        index.append({
            "id": c["id"], "type": c["type"], "title": c["title"],
            "ayala_entity": c["ayala_entity"], "counterparty": c["counterparty"],
            "project": c.get("project"), "expiry_date": c.get("expiry_date"),
            "risk_flags": c.get("risk_flags", []),
        })
        print(f"  ✓ {c['id']:<16} {c['type']:<26} -> {os.path.basename(pdf_path)}")

    with open(os.path.join(JSON_DIR, "_index.json"), "w") as f:
        json.dump({"demo_today": DEMO_TODAY.isoformat(), "count": len(index),
                   "contracts": index}, f, indent=2)
    print(f"\nGenerated {len(CONTRACTS)} contracts (PDF + JSON) + _index.json")
    print(f"  PDFs : {PDF_DIR}")
    print(f"  JSON : {JSON_DIR}")


if __name__ == "__main__":
    main()
