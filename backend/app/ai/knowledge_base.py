"""Curated, source-cited Automotive Ownership Knowledge Base for RAG.

All regulatory and insurance guidance explicitly notes jurisdictional variability
and directs owners to verify final terms on official insurer or transport portals.
"""

from dataclasses import dataclass


@dataclass(frozen=True)
class KnowledgeArticle:
    source_id: str
    title: str
    category: str
    last_verified: str
    regulatory_sensitive: bool
    keywords: tuple[str, ...]
    summary: str
    content: str
    reference_url_label: str


KNOWLEDGE_BASE: list[KnowledgeArticle] = [
    KnowledgeArticle(
        source_id="KB-INS-001",
        title="Motor Insurance Types: Third-Party vs Comprehensive vs Own-Damage",
        category="Insurance & Claims",
        last_verified="2026-11-15",
        regulatory_sensitive=True,
        keywords=("insurance", "third party", "comprehensive", "own damage", "policy", "idv", "renewal", "mandatory"),
        summary="Explains legally required third-party cover vs comprehensive protection and key renewal levers.",
        content=(
            "Motor insurance typically consists of two core components: Third-Party Liability (legally mandatory "
            "in most jurisdictions including under India's Motor Vehicles Act to drive on public roads) and "
            "Own-Damage (OD) cover which protects your own vehicle against accidents, theft, fire, and natural calamities. "
            "A Comprehensive policy combines both. Key renewal factors to check 15-30 days before expiry: "
            "(1) Insured Declared Value (IDV) — reflects current market value and caps total-loss payout; "
            "(2) No Claim Bonus (NCB) — cumulative 20% to 50% discount on OD premium for claim-free years; "
            "(3) Grace period risk — letting a policy lapse beyond expiry voids coverage immediately and typically requires "
            "a physical/video vehicle inspection before reinstatement, while lapses over 90 days forfeit accumulated NCB. "
            "Always confirm exact terms, exclusions, and mandatory coverage rules directly with your insurer's policy wording."
        ),
        reference_url_label="AutoAssist Curated Insurance Handbook (IRDAI General Principles)",
    ),
    KnowledgeArticle(
        source_id="KB-INS-002",
        title="High-Value Insurance Add-Ons: Zero Depreciation, Engine Protect, RTI & RSA",
        category="Insurance & Claims",
        last_verified="2026-11-15",
        regulatory_sensitive=True,
        keywords=("zero dep", "zero depreciation", "bumper to bumper", "engine protect", "return to invoice", "rti", "rsa", "add-on", "addon", "consumables"),
        summary="Compares popular motor insurance add-ons and age eligibility cutoffs.",
        content=(
            "Standard comprehensive policies deduct depreciation on replaced parts (up to 50% on plastic/rubber/nylon, "
            "30% on fiberglass, and age-tiered depreciation on metal parts). Key add-ons worth evaluating: "
            "1) Zero Depreciation (Bumper-to-Bumper): waives part depreciation during approved claims (commonly available for vehicles up to 5-7 years old, with insurer-defined annual claim limits). "
            "2) Engine & Gearbox Protect: covers hydrostatic lock (waterlogging damage) and oil-leakage consequential engine failure, which standard policies exclude. Essential in monsoon-prone cities. "
            "3) Return to Invoice (RTI): bridges the gap between IDV and original on-road invoice price in total loss or theft (usually up to 3 years of vehicle age). "
            "4) Consumables Cover: covers engine oil, coolant, nuts, bolts, washers, and AC gas during repairs. "
            "5) Roadside Assistance (RSA): towing, flat tire support, jump-start, and emergency fuel delivery. "
            "Verify exact age limits, deductible amounts, and claim count caps on your specific insurer schedule."
        ),
        reference_url_label="AutoAssist Insurance Add-On Reference Guide",
    ),
    KnowledgeArticle(
        source_id="KB-INS-003",
        title="Filing a Motor Insurance Claim: Cashless vs Reimbursement Checklist",
        category="Insurance & Claims",
        last_verified="2026-11-18",
        regulatory_sensitive=True,
        keywords=("claim", "accident", "cashless", "reimbursement", "surveyor", "fir", "dent", "scratch", "ncb", "deductible"),
        summary="Step-by-step workflow for motor accident claims and deciding whether to claim or pay out-of-pocket.",
        content=(
            "Step-by-step motor claim checklist: "
            "1) Safety first: ensure passenger safety and move vehicle out of active traffic if safe. "
            "2) Document evidence immediately: take clear wide-angle and close-up photos of damage, license plate, and surroundings before moving/repairing. "
            "3) Notify insurer promptly (typically within 24-48 hours) via their official app or toll-free claims desk; never start repairs before surveyor inspection. "
            "4) Keep documents ready: Registration Certificate (RC), active Insurance Policy, valid Driving License of the person driving at the time, and Police FIR if third-party injury, major collision, or theft occurred. "
            "5) Cashless vs Reimbursement: at a network garage, the insurer settles approved repair costs directly and you pay only compulsory deductible + uncovered consumables/depreciation; at a non-network garage, you pay upfront and submit original GST invoices for reimbursement. "
            "6) Small-claim rule of thumb: compare repair estimate against your compulsory deductible plus next year's No Claim Bonus (NCB) loss before filing a minor scratch/dent claim."
        ),
        reference_url_label="AutoAssist Claims Preparedness SOP",
    ),
    KnowledgeArticle(
        source_id="KB-PUC-001",
        title="PUC (Pollution Under Control) Certificate Validity, Testing & Renewal",
        category="PUC & Compliance",
        last_verified="2026-11-20",
        regulatory_sensitive=True,
        keywords=("puc", "pollution", "emission", "exhaust", "bs6", "bs4", "validity", "expired", "fine", "challan", "compliance"),
        summary="Covers emission testing cadence, BS-IV/BS-VI validity windows, and renewal best practices.",
        content=(
            "A Pollution Under Control (PUC) certificate verifies that your vehicle's tailpipe emissions (CO, HC, and "
            "smoke density for diesel) remain within statutory limits. Typical validity guidelines (India CMVR): "
            "- Brand-new vehicles usually carry an initial 1-year emission compliance validity from registration. "
            "- BS-IV and BS-VI passenger cars typically receive 12-month PUC validity per test, whereas older BS-III or earlier vehicles generally require renewal every 6 months (confirm state-specific validity printed on your certificate). "
            "- Testing process: visit any government-authorized emission testing center (often at fuel stations); takes ~5-10 minutes with engine warmed up. "
            "- Carry a valid digital or physical copy (DigiLocker / mParivahan or printed slip). Driving without a valid PUC can attract statutory traffic penalties and may complicate insurance claims or renewal checks. "
            "Always check the exact expiry date printed on your certificate and verify current local fines on your state transport portal."
        ),
        reference_url_label="AutoAssist Emissions & Compliance Guide (CMVR General Reference)",
    ),
    KnowledgeArticle(
        source_id="KB-RTO-001",
        title="Registration Certificate (RC), Ownership Transfer & Hypothecation Removal",
        category="RC & RTO Paperwork",
        last_verified="2026-11-10",
        regulatory_sensitive=True,
        keywords=("rc", "registration", "transfer", "rto", "form 29", "form 30", "form 35", "hypothecation", "noc", "loan", "fitness", "address"),
        summary="Documents and forms required for RC ownership transfer, hypothecation termination, and renewal.",
        content=(
            "Key RC lifecycle procedures (general Indian RTO/Parivahan framework — confirm exact state checklists on the official Parivahan portal): "
            "1) Ownership Transfer (buying/selling a used car): typically requires original RC, signed Form 29 & Form 30, valid Insurance & PUC, PAN/ID & address proofs of buyer and seller, chassis pencil print (where requested), and applicable transfer fee within the prescribed window. "
            "2) Hypothecation Termination (after paying off a car loan): obtain original Bank NOC + two signed copies of Form 35 from the lender, then apply online/at RTO with original RC, valid insurance, and PUC to remove the bank's lien from the RC. "
            "3) Private Car RC Validity: standard registration for private non-transport four-wheelers is typically 15 years from initial registration, after which fitness inspection and renewal (subject to local scrappage/NCR age norms) apply. "
            "AutoAssist AI cannot directly query or submit forms on government Vahan/Parivahan servers; use official government portals to submit and verify status."
        ),
        reference_url_label="AutoAssist RTO Paperwork Playbook (Non-Official Reference)",
    ),
    KnowledgeArticle(
        source_id="KB-MNT-001",
        title="Periodic Car Maintenance Schedule (10,000 km / Annual Intervals)",
        category="Maintenance & Care",
        last_verified="2026-11-22",
        regulatory_sensitive=False,
        keywords=("service", "maintenance", "oil change", "filter", "10000", "20000", "30000", "40000", "schedule", "brake", "coolant", "spark plug"),
        summary="Standard preventive maintenance milestones for petrol, diesel, hybrid, and EV passenger cars.",
        content=(
            "Following manufacturer-specified periodic service intervals preserves warranty coverage and prevents expensive breakdowns. "
            "General ICE/Hybrid passenger car milestones (always cross-check your vehicle's Owner's Manual): "
            "- Every 10,000 km or 12 months (whichever comes first): engine oil & oil filter replacement, air filter & cabin AC filter inspection/cleaning, brake pad thickness check, tire rotation & wheel balancing/alignment, battery health load test, wiper blades, fluid top-ups. "
            "- Every 20,000–30,000 km: fuel filter replacement (especially critical for diesel), AC filter replacement, brake fluid inspection, throttle body cleaning if sluggish. "
            "- Every 40,000–60,000 km (Major Service): spark plugs (petrol), brake fluid flush, coolant flush, transmission fluid inspection/change (especially for DCT/CVT/AT gearboxes), drive belt inspection, suspension bushings check. "
            "- For EVs: no engine oil/spark plugs, but still require brake fluid every 2 years, cabin filter, tire rotation every 10,000 km (higher instant torque wears tires faster), 12V auxiliary battery check, and battery thermal coolant per OEM interval."
        ),
        reference_url_label="AutoAssist Preventive Maintenance Standards",
    ),
    KnowledgeArticle(
        source_id="KB-MNT-002",
        title="Dashboard Warning Lights Triage: Red vs Amber vs Green Indicators",
        category="Diagnostics & Safety",
        last_verified="2026-11-25",
        regulatory_sensitive=False,
        keywords=("warning light", "check engine", "oil pressure", "temperature", "battery light", "abs", "tpms", "airbag", "brake light", "dashboard", "blinking"),
        summary="Immediate safety decision matrix when a warning indicator illuminates on the instrument cluster.",
        content=(
            "Dashboard warning lights follow a universal traffic-light urgency code: "
            "RED LIGHTS — STOP SAFELY IMMEDIATELY: "
            "- Engine Oil Pressure (oil can icon): low oil pressure can destroy the engine within minutes. Pull over safely, switch off ignition, check dipstick after cooling, and arrange towing. "
            "- Engine Coolant Temperature (thermometer in waves): overheating risk. Pull over, turn off AC, let engine cool completely (never open radiator cap while hot!), and inspect coolant level/leaks. "
            "- Brake System Warning (when handbrake is fully released): potential hydraulic pressure or fluid loss. Do not drive at speed; arrange inspection/tow. "
            "- Battery/Alternator Charging Light: charging system fault; car is running purely on battery reserve and may stall once drained. "
            "AMBER/YELLOW LIGHTS — CAUTION & SCHEDULE DIAGNOSTICS: "
            "- Solid Check Engine Light (MIL): sensor/emissions/fuel-air fault. Safe for careful short drive to workshop; schedule OBD-II scan. If FLASHING, reduce speed immediately (risk of catalytic converter damage from misfire). "
            "- ABS / Traction Control / Airbag (SRS): primary brakes still work if red brake light is off, but safety assist system may be disabled — inspect promptly. "
            "- TPMS (Tire Pressure): check cold tire PSI at nearest station and inspect for puncture."
        ),
        reference_url_label="AutoAssist Safety & Instrument Cluster Guide",
    ),
    KnowledgeArticle(
        source_id="KB-MNT-003",
        title="Tire Health, Wheel Alignment, Balancing & Rotation Best Practices",
        category="Maintenance & Care",
        last_verified="2026-11-12",
        regulatory_sensitive=False,
        keywords=("tire", "tyre", "pressure", "psi", "alignment", "balancing", "rotation", "tread", "puncture", "wear"),
        summary="Optimal tire pressure checks, rotation intervals, and tread replacement thresholds.",
        content=(
            "Proper tire care improves braking safety, fuel efficiency (by 3-5%), and tire lifespan: "
            "1) Check cold tire pressure every 2 weeks and before highway trips using the PSI sticker inside the driver door jamb (typically 32-35 PSI for passenger cars). Don't forget the spare wheel. "
            "2) Rotate tires and perform wheel alignment + balancing every 8,000-10,000 km (or immediately after hitting a deep pothole or noticing steering pull/vibration at 80+ km/h). "
            "3) Replace tires when tread depth nears the 1.6 mm Tread Wear Indicator (TWI) bars, if sidewalls show cracks/bulges, or if tires are over 5-6 years old from DOT manufacture week regardless of tread."
        ),
        reference_url_label="AutoAssist Tire & Chassis Care Guide",
    ),
    KnowledgeArticle(
        source_id="KB-MNT-004",
        title="Car Battery Care, Lifespan & Jump-Start Safety",
        category="Diagnostics & Safety",
        last_verified="2026-11-14",
        regulatory_sensitive=False,
        keywords=("battery", "dead battery", "jump start", "wont start", "clicking", "alternator", "cranking", "voltage"),
        summary="Recognizing weak 12V battery symptoms and safe jump-starting procedure.",
        content=(
            "Standard 12V automotive batteries last 3 to 5 years depending on climate heat, short-trip usage, and electrical accessories. "
            "Early warning signs: slow/sluggish morning cranking, dimming cabin/headlights at idle, rapid clicking when turning the key/pressing start, or battery age > 3.5 years. "
            "Safe jump-start sequence: (1) Both cars off, handbrakes engaged; (2) Connect RED (+) clamp to dead battery positive, then RED (+) to donor positive; "
            "(3) Connect BLACK (-) to donor negative, and final BLACK (-) to an unpainted metal ground bracket on the dead car's engine block (away from battery); "
            "(4) Start donor car for 2-3 minutes, then start dead car; (5) Remove clamps in exact reverse order. Drive 20-30 minutes or have alternator/battery load-tested."
        ),
        reference_url_label="AutoAssist Electrical & Battery SOP",
    ),
    KnowledgeArticle(
        source_id="KB-SEA-001",
        title="Seasonal Car Prep: Monsoon Driving, Waterlogging & Summer Cooling",
        category="Maintenance & Care",
        last_verified="2026-11-19",
        regulatory_sensitive=False,
        keywords=("monsoon", "rain", "waterlogging", "flood", "wiper", "summer", "ac", "coolant", "overheating", "seasonal"),
        summary="Proactive seasonal checklists to avoid hydro-lock, brake fade, and AC failure.",
        content=(
            "Monsoon Checklist: replace streaky wiper blades, verify washer fluid, check tire tread > 2.5 mm for wet grip, inspect headlamp seals and brake responsiveness. "
            "CRITICAL WATERLOGGING RULE: avoid driving through standing water deeper than the center of your wheel hub. If your car stalls in deep water, DO NOT attempt to crank/restart the engine — restarting can draw water into cylinders causing catastrophic hydrostatic lock (often excluded unless you carry Engine Protect add-on). Call roadside towing instead. "
            "Summer Checklist: inspect coolant level & hoses, clean cabin AC filter for stronger airflow, check battery electrolyte/health (extreme heat accelerates battery degradation), and maintain accurate cold tire PSI."
        ),
        reference_url_label="AutoAssist Seasonal Care Playbook",
    ),
    KnowledgeArticle(
        source_id="KB-EV-001",
        title="Electric Vehicle (EV) Ownership Essentials: Battery Health & Charging",
        category="EV & Hybrid Care",
        last_verified="2026-11-24",
        regulatory_sensitive=False,
        keywords=("ev", "electric", "charging", "battery health", "soh", "range", "lfp", "nmc", "dc fast", "regen"),
        summary="Charging habits to maximize traction battery longevity for NMC and LFP EVs.",
        content=(
            "EV battery longevity best practices: "
            "1) Daily charging ceiling: for NMC/NCA lithium-ion packs, keep daily AC charging between 20% and 80%, reserving 100% for highway trips. For LFP packs (common in modern Indian EVs like Tata Nexon.ev / MG ZS EV), charging to 100% once every 1-2 weeks helps the BMS calibrate state-of-charge accurately. "
            "2) Fast charging: DC fast charging is convenient for highways, but predominantly using slow AC home charging minimizes thermal stress. "
            "3) Storage: if parking for 2+ weeks, leave State of Charge around 50-60% in a shaded spot. "
            "4) Documents: EVs are typically exempt from tailpipe PUC testing in India, though maintaining active insurance, RC, and periodic OEM software/brake-fluid checkups remains mandatory."
        ),
        reference_url_label="AutoAssist EV Ownership Handbook",
    ),
    KnowledgeArticle(
        source_id="KB-EMG-001",
        title="Roadside Breakdown & Emergency Response Protocol",
        category="Breakdown & Roadside",
        last_verified="2026-11-26",
        regulatory_sensitive=False,
        keywords=("breakdown", "stuck", "stranded", "tow", "towing", "flat tire", "puncture", "highway", "emergency", "rsa", "hazard"),
        summary="Step-by-step safety actions during an unexpected breakdown or highway incident.",
        content=(
            "If your car breaks down on a road or highway: "
            "1) Switch on hazard lights immediately and steer safely onto the left shoulder/emergency lane. "
            "2) Engage parking brake; if on a highway, passengers should exit via the non-traffic side and wait behind the guardrail. "
            "3) Place the reflective warning triangle 30-50 meters behind your vehicle. "
            "4) Check your active insurance policy or OEM warranty for included 24x7 Roadside Assistance (RSA) before paying third-party tow operators. "
            "5) For automatic (AT/CVT/DCT), AWD, or EV vehicles, specifically request a FLATBED tow truck (never tow with driven wheels rolling on the road as it can damage the transmission or traction motor). "
            "If you need human help coordinating support, you can escalate to AutoAssist's Support Queue."
        ),
        reference_url_label="AutoAssist Emergency Roadside SOP",
    ),
    KnowledgeArticle(
        source_id="KB-OWN-001",
        title="First-Time Car Owner 30-Day Essential Setup Checklist",
        category="Onboarding & Ownership",
        last_verified="2026-11-26",
        regulatory_sensitive=False,
        keywords=("first time", "new car", "checklist", "documents", "glovebox", "fastag", "kit", "beginner", "new owner"),
        summary="Everything a first-time car buyer should verify and store in the first month of ownership.",
        content=(
            "First-Time Owner Essentials: "
            "1) Digital + Glovebox Document Pack: store verified copies of RC, active Motor Insurance Policy, PUC Certificate (once due), Driving License, and OEM RSA hotline. "
            "2) FASTag / Toll Account: activate and link low-balance alerts so highway toll lanes stay seamless. "
            "3) First Free Inspection: complete the 1,000 km / 1-month OEM checkup to keep factory warranty intact. "
            "4) Emergency Trunk Kit: verify spare tire PSI, jack & lug wrench, reflective triangle, portable tire inflator, jumper cables, microfiber cloth, and basic first-aid kit. "
            "5) Set Renewal Reminders: schedule alerts 30 days ahead of insurance expiry (to compare quotes & keep NCB) and 14 days ahead of PUC expiry."
        ),
        reference_url_label="AutoAssist First-Time Owner Guide",
    ),
    KnowledgeArticle(
        source_id="KB-OWN-002",
        title="Multi-Vehicle Household Fleet Compliance & Cost Management",
        category="Onboarding & Ownership",
        last_verified="2026-11-26",
        regulatory_sensitive=False,
        keywords=("multi vehicle", "family", "household", "multiple cars", "fleet", "two cars", "driver", "shared", "calendar"),
        summary="Strategies for coordinating renewals, servicing, and shared driver responsibilities across 2+ vehicles.",
        content=(
            "Managing 2 to 4 family vehicles introduces renewal overlap and missed-date risk. Recommended workflow: "
            "1) Consolidate every vehicle's Insurance, PUC, RC, and service history into a single compliance dashboard with distinct primary driver tags. "
            "2) Stagger preventive service appointments so the household always retains at least one operational vehicle. "
            "3) Track annual ownership cost per vehicle (insurance + service + consumables) to identify aging vehicles needing extended warranty or replacement planning. "
            "4) Enable automated 30-day / 14-day / 7-day escalating reminders per vehicle so no secondary car silently lapses on PUC or insurance."
        ),
        reference_url_label="AutoAssist Household Fleet Best Practices",
    ),
    KnowledgeArticle(
        source_id="KB-DOC-001",
        title="Understanding Vehicle Document Fields (Policy No, IDV, VIN, PUC Readings)",
        category="Documents & OCR",
        last_verified="2026-11-26",
        regulatory_sensitive=False,
        keywords=("ocr", "document", "policy number", "chassis", "vin", "engine number", "extract", "verify", "upload", "pdf"),
        summary="How to verify OCR-extracted vehicle fields and avoid common renewal mismatches.",
        content=(
            "When uploading vehicle documents (Insurance Policy, PUC Certificate, RC, or Service Invoice), always verify four critical fields: "
            "1) Registration Number (exact alphanumeric match without typos). "
            "2) Policy / Certificate Number (needed for claims and renewal portability). "
            "3) Expiry Date (drives your 30-day and 7-day compliance reminders). "
            "4) Provider / Insurer Name and IDV/Coverage amount. "
            "Always click 'Verify & Save' after reviewing OCR-extracted values; user-verified records improve AI copilot precision and keep reminders accurate."
        ),
        reference_url_label="AutoAssist Document Verification Guide",
    ),
    KnowledgeArticle(
        source_id="KB-WAR-001",
        title="Factory Warranty, Extended Warranty & Service Record Retention",
        category="Maintenance & Care",
        last_verified="2026-11-26",
        regulatory_sensitive=False,
        keywords=("warranty", "extended warranty", "oem", "authorized", "service center", "resale", "invoice"),
        summary="How to protect manufacturer warranty and maximize resale value.",
        content=(
            "To keep manufacturer and extended warranties valid: "
            "1) Never exceed OEM periodic service time/km tolerance windows, and retain stamped/digital itemized service invoices. "
            "2) Avoid splicing factory wiring harnesses for aftermarket electronics (use coupler-to-coupler harnesses where permitted). "
            "3) Extended warranty is typically cheapest when purchased within the first 6-12 months of car ownership and offers strong ROI for turbo-petrol, diesel, DCT/DSG automatics, and feature-rich SUVs. "
            "4) Maintaining complete timestamped service logs can boost used-car resale valuation by 6-12%."
        ),
        reference_url_label="AutoAssist Warranty & Resale Advisory",
    ),
]
