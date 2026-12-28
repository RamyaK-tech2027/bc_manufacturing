"""
Seed Script: Generate Realistic Manufacturing Test Data for bc_manufacturing
=============================================================================
Run this on erpdev.bharatclouds.com after installing bc_manufacturing:

    bench --site erpdev.bharatclouds.com execute bc_manufacturing.seed_manufacturing_data.seed_all

Or copy this file to:
    apps/bc_manufacturing/bc_manufacturing/seed_manufacturing_data.py

Then run:
    bench --site erpdev.bharatclouds.com execute bc_manufacturing.seed_manufacturing_data.seed_all
"""

import frappe
import random
from datetime import datetime, timedelta, date


# ============================================================
# CONFIGURATION - Adjust as needed
# ============================================================

COMPANY_NAME = None  # Will be auto-detected
MONTHS_OF_DATA = 3  # Generate 3 months of data (Oct, Nov, Dec 2025)
START_DATE = date(2025, 10, 1)
END_DATE = date(2025, 12, 31)

# Machine definitions
MACHINES = [
    {"name": "Machine No.1", "type": "Injection Molding", "tonnage": 150, "max_shot": 250, "cycle_time": 25, "cost_per_hour": 450},
    {"name": "Machine No.2", "type": "Injection Molding", "tonnage": 200, "max_shot": 350, "cycle_time": 30, "cost_per_hour": 550},
    {"name": "Machine No.3", "type": "Injection Molding", "tonnage": 250, "max_shot": 500, "cycle_time": 35, "cost_per_hour": 650},
    {"name": "Machine No.4", "type": "Injection Molding", "tonnage": 180, "max_shot": 300, "cycle_time": 28, "cost_per_hour": 500},
    {"name": "Machine No.5", "type": "Injection Molding", "tonnage": 300, "max_shot": 600, "cycle_time": 32, "cost_per_hour": 700},
    {"name": "Machine No.6", "type": "Injection Molding", "tonnage": 120, "max_shot": 200, "cycle_time": 22, "cost_per_hour": 400},
]

# Machine NOK tendencies (Machine No.4 is the problem machine)
MACHINE_NOK_RATES = {
    "Machine No.1": 0.0025,
    "Machine No.2": 0.0031,
    "Machine No.3": 0.0033,
    "Machine No.4": 0.0074,  # Problem machine - 2.3x average
    "Machine No.5": 0.0014,  # Best performer
    "Machine No.6": 0.0028,
}

# Customer and Part definitions
CUSTOMERS_AND_PARTS = [
    {
        "customer": "TVS Motor Company",
        "parts": [
            {"code": "TVS-BOX-2081", "name": "TVS Box 2081", "color": "Black", "cavities": 4, "nok_bias": 2.0},
            {"code": "TVS-CAP-0896", "name": "TVS Cap 0896", "color": "Black", "cavities": 8, "nok_bias": 1.3},
            {"code": "TVS-CLIP-1205", "name": "TVS Clip 1205", "color": "Natural", "cavities": 12, "nok_bias": 0.7},
        ]
    },
    {
        "customer": "Dunlop India Ltd",
        "parts": [
            {"code": "DUN-SP-55MM", "name": "Dunlop 55 mm Spacer", "color": "White", "cavities": 6, "nok_bias": 1.5},
            {"code": "DUN-SP-45MM", "name": "Dunlop 45 mm Spacer", "color": "White", "cavities": 8, "nok_bias": 1.4},
            {"code": "DUN-BUSH-30", "name": "Dunlop Bush 30mm", "color": "Black", "cavities": 10, "nok_bias": 0.8},
        ]
    },
    {
        "customer": "Bata India Ltd",
        "parts": [
            {"code": "BATA-SBOX-01", "name": "Sandal Box", "color": "Brown", "cavities": 2, "nok_bias": 5.0},  # Problematic part
            {"code": "BATA-SCAP-01", "name": "Sandal Cap", "color": "Brown", "cavities": 4, "nok_bias": 1.6},
            {"code": "BATA-ICAP-01", "name": "Inner Cap", "color": "Natural", "cavities": 6, "nok_bias": 1.5},
        ]
    },
    {
        "customer": "Ashok Leyland Ltd",
        "parts": [
            {"code": "AL-GROM-01", "name": "Grommet Large", "color": "Black", "cavities": 8, "nok_bias": 0.6},
            {"code": "AL-BUSH-01", "name": "Bush Assembly", "color": "Black", "cavities": 4, "nok_bias": 0.9},
            {"code": "AL-SEAL-01", "name": "Oil Seal Cover", "color": "Black", "cavities": 6, "nok_bias": 0.5},
        ]
    },
]

# Raw materials
RAW_MATERIALS = [
    {"code": "RM-PP-BLK", "name": "Polypropylene Black", "color": "Black"},
    {"code": "RM-PP-NAT", "name": "Polypropylene Natural", "color": "Natural"},
    {"code": "RM-PP-WHT", "name": "Polypropylene White", "color": "White"},
    {"code": "RM-HDPE-BLK", "name": "HDPE Black", "color": "Black"},
    {"code": "RM-ABS-BRN", "name": "ABS Brown", "color": "Brown"},
    {"code": "MB-BLK-01", "name": "Master Batch Black", "color": "Black"},
    {"code": "MB-WHT-01", "name": "Master Batch White", "color": "White"},
    {"code": "MB-BRN-01", "name": "Master Batch Brown", "color": "Brown"},
]

# Tool definitions
MOLDS = [
    {"number": "TL-001", "name": "TVS Box Tool", "size": "65 MM", "part": "TVS-BOX-2081", "customer": "TVS Motor Company", "cavities": 4},
    {"number": "TL-002", "name": "TVS Cap Tool", "size": "55 MM", "part": "TVS-CAP-0896", "customer": "TVS Motor Company", "cavities": 8},
    {"number": "TL-003", "name": "Dunlop Spacer 55 Tool", "size": "55 MM", "part": "DUN-SP-55MM", "customer": "Dunlop India Ltd", "cavities": 6},
    {"number": "TL-004", "name": "Dunlop Spacer 45 Tool", "size": "55 MM", "part": "DUN-SP-45MM", "customer": "Dunlop India Ltd", "cavities": 8},
    {"number": "TL-005", "name": "Sandal Box Tool", "size": "65 MM", "part": "BATA-SBOX-01", "customer": "Bata India Ltd", "cavities": 2},
    {"number": "TL-006", "name": "Sandal Cap Tool", "size": "55 MM", "part": "BATA-SCAP-01", "customer": "Bata India Ltd", "cavities": 4},
    {"number": "TL-007", "name": "Inner Cap Tool", "size": "55 MM", "part": "BATA-ICAP-01", "customer": "Bata India Ltd", "cavities": 6},
    {"number": "TL-008", "name": "Grommet Tool", "size": "55 MM", "part": "AL-GROM-01", "customer": "Ashok Leyland Ltd", "cavities": 8},
    {"number": "TL-009", "name": "TVS Clip Tool", "size": "55 MM", "part": "TVS-CLIP-1205", "customer": "TVS Motor Company", "cavities": 12},
    {"number": "TL-010", "name": "Oil Seal Cover Tool", "size": "55 MM", "part": "AL-SEAL-01", "customer": "Ashok Leyland Ltd", "cavities": 6},
]

# Breakdown reasons
BREAKDOWN_REASONS_LIST = [
    "Hydraulic Oil Leak",
    "Heater Band Failure",
    "Nozzle Blockage",
    "Screw Wear",
    "Tool Clamping Issue",
    "Electrical Fault",
    "Cooling System Failure",
    "Ejector Pin Stuck",
    "PLC Error",
    "Motor Overheating",
]

# NOK type distribution (Short Fill dominates ~80%)
NOK_DISTRIBUTION = {
    "short_fill": 0.812,
    "flash": 0.114,
    "damage": 0.055,
    "color_change": 0.019,
    "burn_mark": 0.000,
    "fm": 0.000,
    "others": 0.000,
}


# ============================================================
# HELPER FUNCTIONS
# ============================================================

def get_company():
    """Auto-detect company name"""
    global COMPANY_NAME
    if not COMPANY_NAME:
        companies = frappe.get_all("Company", fields=["name"], limit=1)
        if companies:
            COMPANY_NAME = companies[0].name
        else:
            frappe.throw("No Company found. Please set up a Company first.")
    return COMPANY_NAME


def safe_create(doctype, data, key_field="name"):
    """Create a document if it doesn't already exist"""
    key_value = data.get(key_field) or data.get("name")
    if key_value and frappe.db.exists(doctype, key_value):
        print(f"  ⏭  {doctype} '{key_value}' already exists, skipping")
        return frappe.get_doc(doctype, key_value)

    doc = frappe.get_doc({"doctype": doctype, **data})
    doc.insert(ignore_permissions=True)
    print(f"  ✅ Created {doctype}: {doc.name}")
    return doc


def distribute_nok(total_nok):
    """Distribute NOK count across defect types based on realistic distribution"""
    if total_nok == 0:
        return {k: 0 for k in NOK_DISTRIBUTION}

    result = {}
    remaining = total_nok
    keys = list(NOK_DISTRIBUTION.keys())

    for i, key in enumerate(keys):
        if i == len(keys) - 1:
            result[key] = remaining
        else:
            count = round(total_nok * NOK_DISTRIBUTION[key])
            count = min(count, remaining)
            result[key] = count
            remaining -= count

    # Ensure at least short_fill gets the lion's share
    if result.get("short_fill", 0) == 0 and total_nok > 0:
        result["short_fill"] = total_nok
        for k in result:
            if k != "short_fill":
                result[k] = 0

    return result


def get_random_time_entries(shift, production_qty, nok_qty):
    """Generate realistic time-slot production entries for a shift"""
    entries = []

    if shift == "I":
        slots = [
            ("06:00:00", "08:00:00"),
            ("08:00:00", "10:00:00"),
            ("10:00:00", "12:00:00"),
            ("12:00:00", "14:00:00"),
        ]
    else:
        slots = [
            ("14:00:00", "16:00:00"),
            ("16:00:00", "18:00:00"),
            ("18:00:00", "20:00:00"),
            ("20:00:00", "22:00:00"),
        ]

    # Distribute production across time slots
    qty_per_slot = production_qty // len(slots)
    nok_per_slot = nok_qty // len(slots)
    remainder_qty = production_qty % len(slots)
    remainder_nok = nok_qty % len(slots)

    for i, (start, end) in enumerate(slots):
        slot_qty = qty_per_slot + (1 if i < remainder_qty else 0)
        slot_nok = nok_per_slot + (1 if i < remainder_nok else 0)
        slot_ok = slot_qty - slot_nok
        nok_dist = distribute_nok(slot_nok)

        entries.append({
            "start_time": start,
            "end_time": end,
            "starting_no": sum(e.get("total_pieces", 0) for e in entries) + 1,
            "end_no": sum(e.get("total_pieces", 0) for e in entries) + slot_qty,
            "total_pieces": slot_qty,
            "no_of_cavity": random.choice([2, 4, 6, 8]),
            "production_qty": slot_qty,
            "ok_qty": slot_ok,
            "nok_qty": slot_nok,
            "short_fill": nok_dist["short_fill"],
            "flash": nok_dist["flash"],
            "burn_mark": nok_dist["burn_mark"],
            "color_change": nok_dist["color_change"],
            "damage": nok_dist["damage"],
            "fm": nok_dist["fm"],
            "others": nok_dist["others"],
        })

    return entries


# ============================================================
# SEED FUNCTIONS
# ============================================================

def seed_workstations():
    """Create Workstation records (linked by NOK Rejection Log and Shift Production Entry)"""
    print("\n📦 Creating Workstations...")
    for m in MACHINES:
        if not frappe.db.exists("Workstation", m["name"]):
            doc = frappe.get_doc({
                "doctype": "Workstation",
                "workstation_name": m["name"],
                #"workstation_type": m["type"],
                "production_capacity": 1,
            })
            doc.insert(ignore_permissions=True)
            print(f"  ✅ Created Workstation: {m['name']}")
        else:
            print(f"  ⏭  Workstation '{m['name']}' already exists")


def seed_machine_masters():
    """Create Machine Master records"""
    print("\n🏭 Creating Machine Masters...")
    for m in MACHINES:
        existing = frappe.db.exists("Machine Master", {"machine_name": m["name"]})
        if not existing:
            doc = frappe.get_doc({
                "doctype": "Machine Master",
                "machine_id": m["name"].replace(" ", "-").upper(),
                "machine_name": m["name"],
                "machine_type": m["type"],
                "status": "Active",
                "manufacturer": "Toshiba" if m["tonnage"] > 200 else "Windsor",
                "tonnage": m["tonnage"],
                "max_shot_weight": m["max_shot"],
                "cycle_time_seconds": m["cycle_time"],
                "operating_cost_per_hour": m["cost_per_hour"],
                "location": "Shop Floor A",
                "purchase_date": "2020-01-15",
            })
            doc.insert(ignore_permissions=True)
            print(f"  ✅ Created Machine Master: {m['name']}")
        else:
            print(f"  ⏭  Machine Master '{m['name']}' already exists")


def seed_customers():
    """Create Customer records"""
    print("\n👥 Creating Customers...")
    for cp in CUSTOMERS_AND_PARTS:
        cust_name = cp["customer"]
        if not frappe.db.exists("Customer", cust_name):
            doc = frappe.get_doc({
                "doctype": "Customer",
                "customer_name": cust_name,
                "customer_type": "Company",
                "customer_group": "Commercial",
                "territory": "India",
            })
            doc.insert(ignore_permissions=True)
            print(f"  ✅ Created Customer: {cust_name}")
        else:
            print(f"  ⏭  Customer '{cust_name}' already exists")


def seed_items():
    """Create Item records for parts and raw materials"""
    print("\n📋 Creating Items (Parts)...")

    # Create item group if not exists
    if not frappe.db.exists("Item Group", "Finished Goods"):
        # It usually exists by default, but just in case
        pass

    for cp in CUSTOMERS_AND_PARTS:
        for part in cp["parts"]:
            if not frappe.db.exists("Item", part["code"]):
                doc = frappe.get_doc({
                    "doctype": "Item",
                    "item_code": part["code"],
                    "item_name": part["name"],
                    "item_group": "Products" if frappe.db.exists("Item Group", "Products") else "All Item Groups",
                    "stock_uom": "Nos",
                    "is_stock_item": 1,
                    "description": f"{part['name']} - {part['color']} color",
                })
                doc.insert(ignore_permissions=True)
                print(f"  ✅ Created Item: {part['code']} ({part['name']})")
            else:
                print(f"  ⏭  Item '{part['code']}' already exists")

    print("\n📋 Creating Items (Raw Materials)...")
    for rm in RAW_MATERIALS:
        if not frappe.db.exists("Item", rm["code"]):
            doc = frappe.get_doc({
                "doctype": "Item",
                "item_code": rm["code"],
                "item_name": rm["name"],
                "item_group": "Raw Material" if frappe.db.exists("Item Group", "Raw Material") else "All Item Groups",
                "stock_uom": "Kg",
                "is_stock_item": 1,
                "description": f"{rm['name']} - {rm['color']}",
            })
            doc.insert(ignore_permissions=True)
            print(f"  ✅ Created Item: {rm['code']} ({rm['name']})")
        else:
            print(f"  ⏭  Item '{rm['code']}' already exists")


def seed_mold_masters():
    """Create Tool Master records"""
    print("\n🔧 Creating Tool Masters...")
    for mold in MOLDS:
        existing = frappe.db.exists("Tool Master", {"mould_number": mold["number"]})
        if not existing:
            doc = frappe.get_doc({
                "doctype": "Tool Master",
                "mould_number": mold["number"],
                "mould_name": mold["name"],
                "mould_size": mold["size"],
                "part_description": mold["part"],
                "total_cavities": mold["cavities"],
                "running_cavities": mold["cavities"],
                "customer": mold["customer"],
                "item": mold["part"],
                "mould_made_year": "2021",
                "status": "Active",
            })
            doc.insert(ignore_permissions=True)
            print(f"  ✅ Created Tool Master: {mold['number']} ({mold['name']})")
        else:
            print(f"  ⏭  Tool Master '{mold['number']}' already exists")


def seed_shift_masters():
    """Create Shift Master records"""
    print("\n⏰ Creating Shift Masters...")
    shifts = [
        {"shift_name": "Shift I", "shift_code": "I", "start_time": "06:00:00", "end_time": "14:00:00",
         "is_active": 1, "is_night_shift": 0, "break_duration_mins": 30, "effective_hours": 7.5},
        {"shift_name": "Shift II", "shift_code": "II", "start_time": "14:00:00", "end_time": "22:00:00",
         "is_active": 1, "is_night_shift": 0, "break_duration_mins": 30, "effective_hours": 7.5},
    ]
    for s in shifts:
        existing = frappe.db.exists("Shift Master", {"shift_name": s["shift_name"]})
        if not existing:
            doc = frappe.get_doc({"doctype": "Shift Master", **s})
            doc.insert(ignore_permissions=True)
            print(f"  ✅ Created Shift Master: {s['shift_name']}")
        else:
            print(f"  ⏭  Shift Master '{s['shift_name']}' already exists")


def seed_breakdown_reasons():
    """Create Breakdown Reason records"""
    print("\n⚠️ Creating Breakdown Reasons...")
    for reason in BREAKDOWN_REASONS_LIST:
        if not frappe.db.exists("Breakdown Reasons", {"name": reason}):
            try:
                doc = frappe.get_doc({
                    "doctype": "Breakdown Reasons",
                    "reason": reason if frappe.get_meta("Breakdown Reasons").has_field("reason") else None,
                    "breakdown_reason": reason if frappe.get_meta("Breakdown Reasons").has_field("breakdown_reason") else None,
                })
                # Set the name field based on what's available
                doc.insert(ignore_permissions=True)
                print(f"  ✅ Created Breakdown Reason: {reason}")
            except Exception as e:
                print(f"  ⚠️  Could not create Breakdown Reason '{reason}': {e}")
        else:
            print(f"  ⏭  Breakdown Reason '{reason}' already exists")


def seed_defect_categories():
    """Create Defect Category records"""
    print("\n🔍 Creating Defect Categories...")
    defects = [
        {"defect_code": "SF", "defect_name": "Short Fill", "defect_group": "Process", "is_active": 1},
        {"defect_code": "FL", "defect_name": "Flash", "defect_group": "Process", "is_active": 1},
        {"defect_code": "BM", "defect_name": "Burn Mark", "defect_group": "Process", "is_active": 1},
        {"defect_code": "CC", "defect_name": "Color Change", "defect_group": "Material", "is_active": 1},
        {"defect_code": "DM", "defect_name": "Damage", "defect_group": "Visual", "is_active": 1},
        {"defect_code": "FM", "defect_name": "Foreign Material", "defect_group": "Material", "is_active": 1},
    ]
    for d in defects:
        existing = frappe.db.exists("Defect Category", {"defect_code": d["defect_code"]})
        if not existing:
            doc = frappe.get_doc({"doctype": "Defect Category", **d})
            doc.insert(ignore_permissions=True)
            print(f"  ✅ Created Defect Category: {d['defect_name']}")
        else:
            print(f"  ⏭  Defect Category '{d['defect_name']}' already exists")


def seed_nok_rejection_logs():
    """Generate NOK Rejection Log entries - the main production + quality data"""
    print("\n📊 Creating NOK Rejection Logs...")

    # Build a lookup for parts
    all_parts = []
    for cp in CUSTOMERS_AND_PARTS:
        for part in cp["parts"]:
            all_parts.append({**part, "customer": cp["customer"]})

    # Get mold lookup
    mold_lookup = {}
    for m in MOLDS:
        mold_lookup[m["part"]] = m["number"]

    # Generate data for each day in the date range
    current_date = START_DATE
    entry_count = 0
    total_days = (END_DATE - START_DATE).days + 1

    while current_date <= END_DATE:
        # Skip Sundays (no production)
        if current_date.weekday() == 6:
            current_date += timedelta(days=1)
            continue

        for shift in ["I", "II"]:
            # Each machine runs 1-2 parts per shift
            for machine in MACHINES:
                machine_name = machine["name"]
                nok_rate = MACHINE_NOK_RATES[machine_name]

                # Pick 1-2 random parts for this machine-shift combo
                num_parts = random.choice([1, 1, 1, 2])  # Mostly 1 part
                selected_parts = random.sample(all_parts, min(num_parts, len(all_parts)))

                for part in selected_parts:
                    # Base production per part per shift: 800-2500 units
                    base_production = random.randint(800, 2500)

                    # Shift I has slightly higher NOK (0.40% vs 0.25%)
                    shift_multiplier = 1.6 if shift == "I" else 1.0

                    # Calculate NOK based on machine rate * part bias * shift
                    effective_rate = nok_rate * part["nok_bias"] * shift_multiplier
                    effective_rate = min(effective_rate, 0.08)  # Cap at 8%

                    total_nok = max(0, int(base_production * effective_rate))
                    total_ok = base_production - total_nok

                    # Distribute NOK across types
                    nok_dist = distribute_nok(total_nok)

                    # Get time entries
                    time_entries = get_random_time_entries(shift, base_production, total_nok)

                    # Get mold
                    mold_no = mold_lookup.get(part["code"])

                    # Process parameters (slight variation per machine)
                    base_temp = 180 + random.uniform(-10, 20)

                    try:
                        nok_log = frappe.get_doc({
                            "doctype": "NOK Rejection Log",
                            "production_date": current_date.isoformat(),
                            "shift": shift,
                            "machine_no": machine_name,
                            "part_customer_name": part["customer"],
                            "part_number": part["code"],
                            "part_color": part.get("color", "Black"),
                            "mould_no": mold_no,
                            "available_cavity": part["cavities"],
                            "used_cavity": part["cavities"],
                            "production_entries": time_entries,
                            "total_produced": base_production,
                            "total_ok": total_ok,
                            "total_nok": total_nok,
                            "nok_percentage": round((total_nok / base_production) * 100, 2) if base_production > 0 else 0,
                            "total_short_fill": nok_dist["short_fill"],
                            "total_flash": nok_dist["flash"],
                            "total_burn_mark": nok_dist["burn_mark"],
                            "total_color_change": nok_dist["color_change"],
                            "total_damage": nok_dist["damage"],
                            "total_fm": nok_dist["fm"],
                            "total_others": nok_dist["others"],
                            "zone_1_temp": round(base_temp, 1),
                            "zone_2_temp": round(base_temp + random.uniform(5, 15), 1),
                            "zone_3_temp": round(base_temp + random.uniform(10, 25), 1),
                            "zone_4_temp": round(base_temp + random.uniform(15, 35), 1),
                            "injection_pressure": round(random.uniform(60, 120), 1),
                            "injection_flow": round(random.uniform(40, 90), 1),
                            "cooling_time": round(random.uniform(8, 18), 1),
                            "cycle_time": round(machine["cycle_time"] + random.uniform(-3, 5), 1),
                            "status": "Submitted",
                            "root_cause": random.choice(["Material", "Tool", "Process", "Machine", "Operator"]) if total_nok > 5 else None,
                        })
                        nok_log.insert(ignore_permissions=True)
                        entry_count += 1
                    except Exception as e:
                        print(f"  ⚠️  Error creating NOK log for {current_date} {shift} {machine_name}: {e}")

        # Progress indicator
        days_done = (current_date - START_DATE).days + 1
        if days_done % 10 == 0:
            print(f"  📊 Progress: {days_done}/{total_days} days, {entry_count} entries created...")

        current_date += timedelta(days=1)

    frappe.db.commit()
    print(f"  ✅ Created {entry_count} NOK Rejection Log entries")


def seed_shift_production_entries():
    """Generate Shift Production Entries (aggregated shift-level data)"""
    print("\n📈 Creating Shift Production Entries...")

    all_parts = []
    for cp in CUSTOMERS_AND_PARTS:
        for part in cp["parts"]:
            all_parts.append(part)

    current_date = START_DATE
    entry_count = 0

    while current_date <= END_DATE:
        if current_date.weekday() == 6:
            current_date += timedelta(days=1)
            continue

        for shift in ["I", "II"]:
            for machine in MACHINES:
                # Random subset of parts for this shift
                num_items = random.randint(2, 4)
                selected = random.sample(all_parts, min(num_items, len(all_parts)))

                items = []
                total_prod = 0
                total_rej = 0

                for part in selected:
                    prod_qty = random.randint(500, 2000)
                    rej_sf = random.randint(0, int(prod_qty * 0.01))
                    rej_fl = random.randint(0, int(prod_qty * 0.003))
                    rej_cc = random.randint(0, int(prod_qty * 0.001))
                    rej_da = random.randint(0, int(prod_qty * 0.001))
                    total_rej_item = rej_sf + rej_fl + rej_cc + rej_da

                    items.append({
                        "product_name": part["name"],
                        "production_qty": prod_qty,
                        "rejection_sf": rej_sf,
                        "rejection_fl": rej_fl,
                        "rejection_cc": rej_cc,
                        "rejection_da": rej_da,
                        "total_rejection": total_rej_item,
                        "net_qty": prod_qty - total_rej_item,
                    })
                    total_prod += prod_qty
                    total_rej += total_rej_item

                try:
                    doc = frappe.get_doc({
                        "doctype": "Shift Production Entry",
                        "entry_date": current_date.isoformat(),
                        "shift": shift,
                        "machine": machine["name"],
                        "total_production": total_prod,
                        "total_rejection": total_rej,
                        "net_production": total_prod - total_rej,
                        "items": items,
                    })
                    doc.insert(ignore_permissions=True)
                    entry_count += 1
                except Exception as e:
                    print(f"  ⚠️  Error: {e}")

        if (current_date - START_DATE).days % 15 == 0:
            print(f"  📈 Shift Production: {entry_count} entries...")

        current_date += timedelta(days=1)

    frappe.db.commit()
    print(f"  ✅ Created {entry_count} Shift Production Entries")


def seed_material_consumption_logs():
    """Generate Material Consumption Log entries"""
    print("\n🧪 Creating Material Consumption Logs...")

    all_parts = []
    for cp in CUSTOMERS_AND_PARTS:
        for part in cp["parts"]:
            all_parts.append({**part, "customer": cp["customer"]})

    # Map part colors to raw materials
    color_to_rm = {
        "Black": "RM-PP-BLK",
        "Natural": "RM-PP-NAT",
        "White": "RM-PP-WHT",
        "Brown": "RM-ABS-BRN",
    }
    color_to_mb = {
        "Black": "MB-BLK-01",
        "White": "MB-WHT-01",
        "Brown": "MB-BRN-01",
    }

    current_date = START_DATE
    entry_count = 0

    while current_date <= END_DATE:
        if current_date.weekday() == 6:
            current_date += timedelta(days=1)
            continue

        for shift in ["I", "II"]:
            # 3-5 consumption entries per shift
            num_entries = random.randint(3, 5)
            selected = random.sample(all_parts, min(num_entries, len(all_parts)))

            for part in selected:
                machine = random.choice(MACHINES)
                rm_code = color_to_rm.get(part.get("color", "Black"), "RM-PP-BLK")
                mb_code = color_to_mb.get(part.get("color", "Black"), "MB-BLK-01")

                raw_weight = round(random.uniform(15, 80), 1)
                mb_weight = round(raw_weight * 0.02, 1)  # ~2% master batch
                runner_weight = round(raw_weight * random.uniform(0.05, 0.15), 1)

                try:
                    doc = frappe.get_doc({
                        "doctype": "Material Consumption Log",
                        "machine": machine["name"],
                        "production_item": part["code"],
                        "date": current_date.isoformat(),
                        "shift": shift,
                        "source": "Manufacture",
                        "raw_material_item": rm_code,
                        "raw_material_weight": raw_weight,
                        "batch_lot_no": f"LOT-{current_date.strftime('%Y%m')}-{random.randint(100, 999)}",
                        "material_color": part.get("color", "Black"),
                        "master_batch_color": mb_code,
                        "master_batch_weight": mb_weight,
                        "master_batch_lot_no": f"MB-{current_date.strftime('%Y%m')}-{random.randint(100, 999)}",
                        "runner_weight": runner_weight,
                        "total_material_used": round(raw_weight + mb_weight + runner_weight, 1),
                    })
                    doc.insert(ignore_permissions=True)
                    entry_count += 1
                except Exception as e:
                    print(f"  ⚠️  Error: {e}")

        current_date += timedelta(days=1)

    frappe.db.commit()
    print(f"  ✅ Created {entry_count} Material Consumption Logs")


def seed_machine_breakdowns():
    """Generate Machine Breakdown records"""
    print("\n🔧 Creating Machine Breakdowns...")

    entry_count = 0
    current_date = START_DATE

    while current_date <= END_DATE:
        if current_date.weekday() == 6:
            current_date += timedelta(days=1)
            continue

        # 0-2 breakdowns per day (Machine No.4 more likely)
        num_breakdowns = random.choices([0, 0, 0, 1, 1, 2], weights=[30, 25, 15, 15, 10, 5])[0]

        for _ in range(num_breakdowns):
            # Machine No.4 has 3x higher breakdown chance
            weights = [1, 1, 1, 3, 1, 1]
            machine = random.choices(MACHINES, weights=weights)[0]
            shift = random.choice(["I", "II"])

            if shift == "I":
                hour = random.randint(6, 13)
            else:
                hour = random.randint(14, 21)

            from_time = datetime.combine(current_date, datetime.min.time().replace(hour=hour))
            duration = random.randint(15, 180)
            to_time = from_time + timedelta(minutes=duration)

            try:
                doc = frappe.get_doc({
                    "doctype": "Machine Breakdown",
                    "machine": machine["name"],
                    "machine_type": "Injection Moulding",
                    "date": current_date.isoformat(),
                    "shift": shift,
                    "maintenance_type": random.choice(["Breakdown", "Breakdown", "Preventive"]),
                    "from_time": from_time.strftime("%Y-%m-%d %H:%M:%S"),
                    "to_time": to_time.strftime("%Y-%m-%d %H:%M:%S"),
                    "duration_minutes": duration,
                    "status": random.choice(["Resolved", "Closed"]),
                })
                doc.insert(ignore_permissions=True)
                entry_count += 1
            except Exception as e:
                print(f"  ⚠️  Error: {e}")

        current_date += timedelta(days=1)

    frappe.db.commit()
    print(f"  ✅ Created {entry_count} Machine Breakdown entries")


def seed_production_summaries():
    """Generate monthly Production Summary records"""
    print("\n📊 Creating Production Summaries...")

    all_parts = []
    for cp in CUSTOMERS_AND_PARTS:
        for part in cp["parts"]:
            all_parts.append(part)

    months = [("Oct", 2025), ("Nov", 2025), ("Dec", 2025)]
    entry_count = 0

    for month_name, year in months:
        for part in all_parts:
            shift_1 = random.randint(30000, 80000)
            shift_2 = random.randint(35000, 90000)
            total = shift_1 + shift_2

            try:
                doc = frappe.get_doc({
                    "doctype": "Production Summary",
                    "product_name": part["code"],
                    "month": month_name,
                    "year": year,
                    "shift_1_qty": shift_1,
                    "shift_2_qty": shift_2,
                    "total_production": total,
                    "shift_1_percentage": round((shift_1 / total) * 100, 1),
                    "shift_2_percentage": round((shift_2 / total) * 100, 1),
                })
                doc.insert(ignore_permissions=True)
                entry_count += 1
            except Exception as e:
                print(f"  ⚠️  Error: {e}")

    frappe.db.commit()
    print(f"  ✅ Created {entry_count} Production Summary entries")


def seed_settings():
    """Configure BC Manufacturing Settings"""
    print("\n⚙️ Configuring BC Manufacturing Settings...")
    company = get_company()
    try:
        settings = frappe.get_doc("BC Manufacturing Settings")
        settings.company = company
        settings.high_rejection_threshold = 1.0
        settings.low_stock_alert_qty = 100
        settings.production_shortfall_threshold = 10
        settings.save(ignore_permissions=True)
        print(f"  ✅ Updated BC Manufacturing Settings for {company}")
    except Exception as e:
        print(f"  ⚠️  Could not update settings: {e}")


# ============================================================
# MAIN SEED FUNCTION
# ============================================================

def seed_all():
    """Run all seed functions in order"""
    print("=" * 60)
    print("🌱 SEED SCRIPT: Manufacturing Test Data Generator")
    print("=" * 60)
    print(f"  Company: {get_company()}")
    print(f"  Date Range: {START_DATE} to {END_DATE}")
    print(f"  Machines: {len(MACHINES)}")
    print(f"  Customers: {len(CUSTOMERS_AND_PARTS)}")
    print(f"  Parts: {sum(len(cp['parts']) for cp in CUSTOMERS_AND_PARTS)}")
    print("=" * 60)

    # Master data first
    seed_workstations()
    seed_machine_masters()
    seed_customers()
    seed_items()
    seed_mold_masters()
    seed_shift_masters()
    seed_defect_categories()
    seed_settings()

    # Try breakdown reasons (structure may vary)
    try:
        seed_breakdown_reasons()
    except Exception as e:
        print(f"  ⚠️  Skipping Breakdown Reasons: {e}")

    # Transactional data
    seed_nok_rejection_logs()
    seed_shift_production_entries()
    seed_material_consumption_logs()
    seed_machine_breakdowns()
    seed_production_summaries()

    frappe.db.commit()

    print("\n" + "=" * 60)
    print("🎉 SEED COMPLETE!")
    print("=" * 60)
    print("\nData Summary:")
    print(f"  NOK Rejection Logs: {frappe.db.count('NOK Rejection Log')}")
    print(f"  Shift Production Entries: {frappe.db.count('Shift Production Entry')}")
    print(f"  Material Consumption Logs: {frappe.db.count('Material Consumption Log')}")
    print(f"  Machine Breakdowns: {frappe.db.count('Machine Breakdown')}")
    print(f"  Production Summaries: {frappe.db.count('Production Summary')}")
    print(f"\nYou can now test the Business Insights Bot!")
