import frappe
from frappe import _
import requests

@frappe.whitelist()
def create_work_order_from_breakdown(breakdown_name: str):
    # Load Breakdown
    bd = frappe.get_doc("Machine Breakdown", breakdown_name)
    # Ensure from_time exists
    if not bd.get("from_time"):
        bd.from_time = frappe.utils.now_datetime()
        bd.save()
        frappe.msgprint("From Time was empty. Current time has been set.", alert=True)
    # Read machine_type from Breakdown (you added this field)
    machine_type = bd.get("machine_type")
    # Create Work Order and SET breakdown_reference
    wo = frappe.get_doc({
        "doctype": "Maintenance Work Order",
        "breakdown_reference": bd.name,            # <-- Link back to Breakdown
        "machine_type": machine_type,
        "maintenance_type": bd.get("maintenance_type"),
        "actual_from_time": bd.get("from_time"),
        "status": "Open",
    }).insert()
    # Link WO back to Breakdown via your child table field
    row = bd.append("related_work_orders", {})     # <-- your table fieldname
    row.work_order = wo.name
    row.machine_type = machine_type
    row.maintenance_type = bd.get("maintenance_type")
    row.status = wo.status
    bd.save()
    return {"work_order": wo.name}


@frappe.whitelist()
def send_telegram(bot_token, chat_id, message):
    """Send message to Telegram"""
    url = f"https://api.telegram.org/bot{bot_token}/sendMessage"
    
    try:
        response = requests.post(url, data={
            "chat_id": chat_id,
            "text": message,
            "parse_mode": "HTML"
        })
        return response.json()
    except Exception as e:
        frappe.log_error(str(e), "Telegram Error")
        return {"error": str(e)}
@frappe.whitelist()
def create_imi_for_pr(pr_name, rows):
    """
    Create Incoming Material Inspection documents for Purchase Receipt items
    
    Args:
        pr_name: Purchase Receipt name
        rows: List of row data (from client)
    
    Returns:
        dict with success status and created_count
    """
    import json
    
    if isinstance(rows, str):
        rows = json.loads(rows)
    
    if not rows:
        return {"success": False, "error": "No rows provided"}
    
    # Get PR document
    pr = frappe.get_doc("Purchase Receipt", pr_name)
    
    if pr.docstatus != 0:
        return {"success": False, "error": "Purchase Receipt must be in Draft status"}
    
    created_count = 0
    created_imis = []
    
    for row_data in rows:
        try:
            row_name = row_data.get("row_name")
            
            # Find the PR Item row
            pr_item = None
            for item in pr.items:
                if item.name == row_name:
                    pr_item = item
                    break
            
            if not pr_item:
                continue
            
            # Check if IMI already exists
            if pr_item.custom_imi_link:
                continue
            
            # Get item details
            item_code = pr_item.item_code
            item_name = pr_item.item_name
            qty = pr_item.received_qty or pr_item.qty
            batch_no = pr_item.batch_no or ""
            color = pr_item.custom_color or ""
            
            # Find quality specification
            spec_name = find_quality_spec(item_code, pr.supplier)
            
            # Create IMI document
            imi = frappe.new_doc("Incoming Material Inspection")
            imi.material = item_code
            imi.supplier = pr.supplier
            imi.date_of_material_receipt = pr.posting_date
            imi.inspection_date = frappe.utils.nowdate()
            imi.grn_number_and_date = f"{pr.name} / {pr.posting_date}"
            imi.inspected_quantity = qty
            
            # Link fields
            imi.purchase_receipt = pr.name
            imi.purchase_receipt_item = row_name
            imi.pr_item_line_no = pr_item.idx
            
            # Batch
            if batch_no:
                imi.batch = batch_no
            
            # Invoice reference
            invoice_ref = pr.supplier_delivery_note or ""
            if invoice_ref:
                imi.invoice_ref = invoice_ref
            
            # Report number
            imi.report_number = f"{pr.name}-{pr_item.idx}"
            
            # Copy spec rows if available
            if spec_name:
                spec_doc = frappe.get_doc("Quality Specification", spec_name)
                spec_rows = spec_doc.get("spec_rows") or []
                
                for sr in spec_rows:
                    ch = imi.append("inspection_characteristics", {})
                    ch.spec_row_id = sr.name
                    ch.quality_specification = spec_doc.name
                    ch.characteristic = sr.get("characteristic")
                    ch.requirement_text = sr.get("requirement_text")
                    ch.operator = sr.get("operator")
                    ch.min = sr.get("min")
                    ch.max = sr.get("max")
                    ch.allowed_values = sr.get("allowed_values")
                    ch.aql = sr.get("aql")
                    ch.sample_size = sr.get("sample_size")
                    ch.status = None
                    ch.is_pass = 0
                
                # Set header AQL
                if spec_rows and spec_rows[0].get("aql"):
                    imi.aql_standard = spec_rows[0].get("aql")
            
            # Insert IMI
            imi.insert(ignore_permissions=True)
            
            # Update PR Item with IMI link
            frappe.db.set_value("Purchase Receipt Item", row_name, "custom_imi_link", imi.name)
            frappe.db.set_value("Purchase Receipt Item", row_name, "custom_imi_status", "Draft")
            
            created_count += 1
            created_imis.append(imi.name)
            
        except Exception as e:
            frappe.log_error(
                title="IMI Creation Error",
                message=f"Error creating IMI for PR {pr_name}, row {row_data}: {str(e)}"
            )
    
    frappe.db.commit()
    
    return {
        "success": True,
        "created_count": created_count,
        "imi_names": created_imis
    }


@frappe.whitelist()
def refresh_pr_imi_status(pr_name):
    """
    Refresh IMI status on Purchase Receipt items and update accepted/rejected qty
    
    Args:
        pr_name: Purchase Receipt name
    
    Returns:
        dict with success status
    """
    pr = frappe.get_doc("Purchase Receipt", pr_name)
    
    if pr.docstatus != 0:
        return {"success": False, "error": "Purchase Receipt must be in Draft status"}
    
    updated = False
    
    for item in pr.items:
        if item.custom_imi_link:
            # Get IMI document
            try:
                imi = frappe.get_doc("Incoming Material Inspection", item.custom_imi_link)
                
                # Determine status
                if imi.docstatus == 0:
                    imi_status = "Draft"
                elif imi.docstatus == 1:
                    imi_status = imi.inspection_status or "Accepted"
                else:
                    imi_status = "Cancelled"
                
                # Update PR Item
                if item.custom_imi_status != imi_status:
                    frappe.db.set_value("Purchase Receipt Item", item.name, "custom_imi_status", imi_status)
                    updated = True
                
                # Update accepted/rejected qty based on IMI status
                if imi.docstatus == 1:
                    received_qty = item.received_qty or item.qty
                    
                    if imi_status in ["Accepted", "Conditional Accepted"]:
                        # All qty goes to accepted
                        frappe.db.set_value("Purchase Receipt Item", item.name, "accepted_qty", received_qty)
                        frappe.db.set_value("Purchase Receipt Item", item.name, "rejected_qty", 0)
                    elif imi_status == "Rejected":
                        # All qty goes to rejected
                        frappe.db.set_value("Purchase Receipt Item", item.name, "accepted_qty", 0)
                        frappe.db.set_value("Purchase Receipt Item", item.name, "rejected_qty", received_qty)
                    
                    updated = True
                    
            except frappe.DoesNotExistError:
                # IMI was deleted
                frappe.db.set_value("Purchase Receipt Item", item.name, "custom_imi_link", None)
                frappe.db.set_value("Purchase Receipt Item", item.name, "custom_imi_status", None)
                updated = True
    
    if updated:
        frappe.db.commit()
    
    return {"success": True, "updated": updated}


@frappe.whitelist()
def update_pr_from_imi(imi_name):
    """
    Called when IMI is submitted - updates the linked PR item
    
    Args:
        imi_name: Incoming Material Inspection name
    """
    imi = frappe.get_doc("Incoming Material Inspection", imi_name)
    
    if not imi.purchase_receipt or not imi.purchase_receipt_item:
        return
    
    # Check if PR is still in draft
    pr_docstatus = frappe.db.get_value("Purchase Receipt", imi.purchase_receipt, "docstatus")
    
    if pr_docstatus != 0:
        return
    
    # Get PR Item
    pr_item_name = imi.purchase_receipt_item
    
    # Update status
    imi_status = imi.inspection_status or "Accepted"
    frappe.db.set_value("Purchase Receipt Item", pr_item_name, "custom_imi_status", imi_status)
    
    # Get received qty
    received_qty = frappe.db.get_value("Purchase Receipt Item", pr_item_name, "received_qty")
    if not received_qty:
        received_qty = frappe.db.get_value("Purchase Receipt Item", pr_item_name, "qty")
    
    # Update accepted/rejected qty
    if imi_status in ["Accepted", "Conditional Accepted"]:
        frappe.db.set_value("Purchase Receipt Item", pr_item_name, "accepted_qty", received_qty)
        frappe.db.set_value("Purchase Receipt Item", pr_item_name, "rejected_qty", 0)
    elif imi_status == "Rejected":
        frappe.db.set_value("Purchase Receipt Item", pr_item_name, "accepted_qty", 0)
        frappe.db.set_value("Purchase Receipt Item", pr_item_name, "rejected_qty", received_qty)
    
    frappe.db.commit()


def find_quality_spec(item_code, supplier):
    """
    Find Quality Specification for item and supplier
    """
    # Try exact item + supplier match first
    names = frappe.get_all(
        "Quality Specification",
        filters={"item": item_code, "supplier": supplier, "status": "Active"},
        pluck="name",
        order_by="effective_from desc, revision desc"
    )
    if names:
        return names[0]
    
    # Fallback: item only
    names = frappe.get_all(
        "Quality Specification",
        filters={"item": item_code, "status": "Active"},
        pluck="name",
        order_by="effective_from desc, revision desc"
    )
    return names[0] if names else None


# =============================================================================
# Keep existing send_telegram function if it exists
# =============================================================================
@frappe.whitelist()
def send_telegram(bot_token, chat_id, message):
    """
    Send message via Telegram bot
    """
    import requests
    
    url = f"https://api.telegram.org/bot{bot_token}/sendMessage"
    payload = {
        "chat_id": chat_id,
        "text": message,
        "parse_mode": "HTML"
    }
    
    try:
        response = requests.post(url, json=payload, timeout=10)
        return response.json()
    except Exception as e:
        frappe.log_error(title="Telegram Send Error", message=str(e))
        return {"ok": False, "error": str(e)}


# ============================================================
# BUSINESS INSIGHTS BOT FUNCTIONS (Raven AI)
# ============================================================

import json as _json
from datetime import datetime as _datetime, date as _date, timedelta as _timedelta


@frappe.whitelist()
def get_nok_analysis(args=None, **kwargs):
    """NOK rejection analysis - defect types, machine/shift/part breakdown, cost impact"""
    if isinstance(args, str):
        try: args = _json.loads(args)
        except: args = {}
    if not args: args = kwargs or {}

    month_input = args.get("month") or args.get("month_name")
    year = args.get("year")

    month_map = {"jan":1,"january":1,"1":1,"feb":2,"february":2,"2":2,"mar":3,"march":3,"3":3,
        "apr":4,"april":4,"4":4,"may":5,"5":5,"jun":6,"june":6,"6":6,"jul":7,"july":7,"7":7,
        "aug":8,"august":8,"8":8,"sep":9,"september":9,"9":9,"oct":10,"october":10,"10":10,
        "nov":11,"november":11,"11":11,"dec":12,"december":12,"12":12}

    today = _date.today()
    month_num = month_map.get(str(month_input).lower().strip(), today.month) if month_input else today.month
    year = int(year) if year else today.year

    month_name = _datetime(year, month_num, 1).strftime("%B")
    start_date = f"{year}-{month_num:02d}-01"
    end_date = f"{year + 1}-01-01" if month_num == 12 else f"{year}-{month_num + 1:02d}-01"

    overall = frappe.db.sql("""
        SELECT COUNT(*) as total_entries,
            COALESCE(SUM(total_produced),0) as total_production,
            COALESCE(SUM(total_ok),0) as total_ok,
            COALESCE(SUM(total_nok),0) as total_nok,
            COALESCE(SUM(total_short_fill),0) as total_short_fill,
            COALESCE(SUM(total_flash),0) as total_flash,
            COALESCE(SUM(total_burn_mark),0) as total_burn_mark,
            COALESCE(SUM(total_color_change),0) as total_color_change,
            COALESCE(SUM(total_damage),0) as total_damage,
            COALESCE(SUM(total_fm),0) as total_fm,
            COALESCE(SUM(total_others),0) as total_others
        FROM `tabNOK Rejection Log`
        WHERE production_date >= %s AND production_date < %s
    """, (start_date, end_date), as_dict=True)[0]

    if overall["total_production"] == 0:
        return f"No production data found for {month_name} {year}."

    total_prod = overall["total_production"]
    total_nok = overall["total_nok"]
    overall_nok_pct = round((total_nok / total_prod) * 100, 2) if total_prod > 0 else 0

    defect_types = []
    for dtype, label in [("total_short_fill","Short Fill"),("total_flash","Flash"),("total_damage","Damage"),
        ("total_color_change","Color Change"),("total_burn_mark","Burn Mark"),("total_fm","Foreign Material"),("total_others","Others")]:
        count = overall[dtype]
        if count > 0:
            pct = round((count / total_nok) * 100, 1) if total_nok > 0 else 0
            defect_types.append({"type": label, "count": int(count), "percentage": pct})
    defect_types.sort(key=lambda x: x["count"], reverse=True)

    machine_data = frappe.db.sql("""
        SELECT machine_no, SUM(total_produced) as production, SUM(total_nok) as nok,
            ROUND(SUM(total_nok)*100.0/NULLIF(SUM(total_produced),0),2) as nok_pct
        FROM `tabNOK Rejection Log`
        WHERE production_date >= %s AND production_date < %s
        GROUP BY machine_no ORDER BY nok_pct DESC
    """, (start_date, end_date), as_dict=True)

    shift_data = frappe.db.sql("""
        SELECT shift, SUM(total_produced) as production, SUM(total_nok) as nok,
            ROUND(SUM(total_nok)*100.0/NULLIF(SUM(total_produced),0),2) as nok_pct
        FROM `tabNOK Rejection Log`
        WHERE production_date >= %s AND production_date < %s
        GROUP BY shift ORDER BY nok_pct DESC
    """, (start_date, end_date), as_dict=True)

    part_data = frappe.db.sql("""
        SELECT part_number, part_customer_name as customer, SUM(total_produced) as production,
            SUM(total_nok) as nok, ROUND(SUM(total_nok)*100.0/NULLIF(SUM(total_produced),0),2) as nok_pct
        FROM `tabNOK Rejection Log`
        WHERE production_date >= %s AND production_date < %s
        GROUP BY part_number, part_customer_name ORDER BY nok_pct DESC LIMIT 10
    """, (start_date, end_date), as_dict=True)

    worst_combos = frappe.db.sql("""
        SELECT machine_no, part_number, SUM(total_produced) as production, SUM(total_nok) as nok,
            ROUND(SUM(total_nok)*100.0/NULLIF(SUM(total_produced),0),2) as nok_pct
        FROM `tabNOK Rejection Log`
        WHERE production_date >= %s AND production_date < %s
        GROUP BY machine_no, part_number HAVING SUM(total_nok)>0
        ORDER BY nok_pct DESC LIMIT 5
    """, (start_date, end_date), as_dict=True)

    best_rate = min([float(m["nok_pct"] or 0) for m in machine_data]) if machine_data else 0
    target_nok = int(total_prod * best_rate / 100)
    potential_savings = (total_nok - target_nok) * 15 if target_nok < total_nok else 0

    # Generate action items
    actions = []
    for m in machine_data:
        if float(m.get("nok_pct") or 0) > 0.5:
            actions.append(f"🔴 URGENT: {m['machine_no']} has {m['nok_pct']}% rejection. Inspect immediately.")
    if defect_types and defect_types[0]["percentage"] > 70:
        actions.append(f"🔴 {defect_types[0]['type']} = {defect_types[0]['percentage']}% of rejections. Focus here.")
    if len(shift_data) >= 2:
        rates = [float(s.get("nok_pct") or 0) for s in shift_data]
        if max(rates) > min(rates) * 1.3:
            actions.append("⚠️ Significant shift imbalance. Investigate operator training & warmup.")
    for p in part_data[:3]:
        if float(p.get("nok_pct") or 0) > 2.0:
            actions.append(f"⚠️ {p['part_number']} has {p['nok_pct']}% rejection. Review mold & process.")
    if not actions:
        actions.append("✅ Quality looks good. Maintain current standards.")

    result = {
        "report_period": f"{month_name} {year}",
        "executive_summary": {"total_production": int(total_prod), "total_ok": int(overall["total_ok"]),
            "total_rejections": int(total_nok), "overall_nok_percentage": overall_nok_pct},
        "defect_type_breakdown": defect_types,
        "machine_wise_analysis": [{"machine": m["machine_no"], "production": int(m["production"]),
            "nok": int(m["nok"]), "nok_percentage": float(m["nok_pct"] or 0),
            "status": "🔴 Problem" if float(m["nok_pct"] or 0)>0.5 else "⚠️ Average" if float(m["nok_pct"] or 0)>0.3 else "✅ Good"
            } for m in machine_data],
        "shift_wise_analysis": [{"shift": f"Shift {s['shift']}", "production": int(s["production"]),
            "nok": int(s["nok"]), "nok_percentage": float(s["nok_pct"] or 0)} for s in shift_data],
        "top_problem_parts": [{"part": p["part_number"], "customer": p["customer"],
            "nok_percentage": float(p["nok_pct"] or 0), "nok_count": int(p["nok"])} for p in part_data[:5]],
        "worst_machine_part_combinations": [{"machine": c["machine_no"], "part": c["part_number"],
            "nok_percentage": float(c["nok_pct"] or 0), "nok_count": int(c["nok"])} for c in worst_combos],
        "cost_impact": {"total_rejected_units": int(total_nok), "estimated_material_loss": f"₹{total_nok*5:,}",
            "estimated_total_loss": f"₹{total_nok*15:,}", "potential_monthly_savings": f"₹{potential_savings:,}",
            "benchmark": f"Match best machine ({best_rate}%)"},
        "action_items": actions,
    }
    return _json.dumps(result, indent=2, default=str)


@frappe.whitelist()
def get_machine_breakdown_analysis(args=None, **kwargs):
    """Machine breakdown/downtime analysis"""
    if isinstance(args, str):
        try: args = _json.loads(args)
        except: args = {}
    if not args: args = kwargs or {}

    month_input = args.get("month")
    year = args.get("year")
    machine_filter = args.get("machine")

    today = _date.today()
    month_map = {"jan":1,"feb":2,"mar":3,"apr":4,"may":5,"jun":6,"jul":7,"aug":8,"sep":9,"oct":10,"nov":11,"dec":12,
        "january":1,"february":2,"march":3,"april":4,"june":6,"july":7,"august":8,"september":9,"october":10,"november":11,"december":12}

    if month_input:
        month_num = month_map.get(str(month_input).lower().strip()) or (int(month_input) if str(month_input).isdigit() else today.month)
    else:
        month_num = today.month
    year = int(year) if year else today.year

    month_name = _datetime(year, month_num, 1).strftime("%B")
    start_date = f"{year}-{month_num:02d}-01"
    end_date = f"{year + 1}-01-01" if month_num == 12 else f"{year}-{month_num + 1:02d}-01"

    conditions = "WHERE date >= %s AND date < %s"
    params = [start_date, end_date]
    if machine_filter:
        conditions += " AND machine = %s"
        params.append(machine_filter)

    summary = frappe.db.sql(f"""
        SELECT COUNT(*) as total_breakdowns, COALESCE(SUM(duration_minutes),0) as total_downtime_mins,
            COALESCE(AVG(duration_minutes),0) as avg_downtime_mins, COALESCE(MAX(duration_minutes),0) as max_downtime_mins
        FROM `tabMachine Breakdown` {conditions}
    """, params, as_dict=True)[0]

    if summary["total_breakdowns"] == 0:
        return f"No breakdown data found for {month_name} {year}."

    machine_bd = frappe.db.sql(f"""
        SELECT machine, COUNT(*) as breakdown_count, SUM(duration_minutes) as total_downtime,
            AVG(duration_minutes) as avg_downtime, MAX(duration_minutes) as max_downtime
        FROM `tabMachine Breakdown` {conditions}
        GROUP BY machine ORDER BY total_downtime DESC
    """, params, as_dict=True)

    by_type = frappe.db.sql(f"""
        SELECT maintenance_type, COUNT(*) as count, SUM(duration_minutes) as total_mins
        FROM `tabMachine Breakdown` {conditions}
        GROUP BY maintenance_type
    """, params, as_dict=True)

    by_shift = frappe.db.sql(f"""
        SELECT shift, COUNT(*) as count, SUM(duration_minutes) as total_mins
        FROM `tabMachine Breakdown` {conditions}
        GROUP BY shift
    """, params, as_dict=True)

    by_reason = frappe.db.sql(f"""
        SELECT reason_for_breakdown, COUNT(*) as count, SUM(duration_minutes) as total_mins
        FROM `tabMachine Breakdown` {conditions} AND reason_for_breakdown IS NOT NULL
        GROUP BY reason_for_breakdown ORDER BY count DESC LIMIT 5
    """, params, as_dict=True)

    total_hours = round(float(summary["total_downtime_mins"]) / 60, 1)
    total_available = 6 * 16 * 26
    availability = round((1 - (total_hours / total_available)) * 100, 1) if total_available > 0 else 0

    result = {
        "report_period": f"{month_name} {year}",
        "summary": {"total_breakdowns": int(summary["total_breakdowns"]), "total_downtime_hours": total_hours,
            "avg_downtime_minutes": round(float(summary["avg_downtime_mins"])), "max_single_downtime_minutes": int(summary["max_downtime_mins"]),
            "machine_availability_percentage": availability},
        "machine_wise": [{"machine": m["machine"], "breakdown_count": int(m["breakdown_count"]),
            "total_downtime_hours": round(float(m["total_downtime"])/60, 1),
            "avg_downtime_minutes": round(float(m["avg_downtime"])),
            "status": "🔴 High" if m["breakdown_count"]>5 else "⚠️ Medium" if m["breakdown_count"]>2 else "✅ Low"
            } for m in machine_bd],
        "by_maintenance_type": [{"type": t["maintenance_type"], "count": int(t["count"]),
            "total_hours": round(float(t["total_mins"])/60, 1)} for t in by_type],
        "by_shift": [{"shift": f"Shift {s['shift']}", "count": int(s["count"]),
            "total_hours": round(float(s["total_mins"])/60, 1)} for s in by_shift],
        "top_reasons": [{"reason": r["reason_for_breakdown"], "count": int(r["count"]),
            "total_hours": round(float(r["total_mins"])/60, 1)} for r in by_reason],
    }
    return _json.dumps(result, indent=2, default=str)


@frappe.whitelist()
def get_production_insights(args=None, **kwargs):
    """Production performance insights - output, yield, trends"""
    if isinstance(args, str):
        try: args = _json.loads(args)
        except: args = {}
    if not args: args = kwargs or {}

    month_input = args.get("month")
    year = args.get("year")

    today = _date.today()
    month_map = {"jan":1,"feb":2,"mar":3,"apr":4,"may":5,"jun":6,"jul":7,"aug":8,"sep":9,"oct":10,"nov":11,"dec":12,
        "january":1,"february":2,"march":3,"april":4,"june":6,"july":7,"august":8,"september":9,"october":10,"november":11,"december":12}

    month_num = month_map.get(str(month_input).lower().strip(), today.month) if month_input else today.month
    year = int(year) if year else today.year

    month_name = _datetime(year, month_num, 1).strftime("%B")
    start_date = f"{year}-{month_num:02d}-01"
    end_date = f"{year + 1}-01-01" if month_num == 12 else f"{year}-{month_num + 1:02d}-01"

    overall = frappe.db.sql("""
        SELECT COUNT(DISTINCT production_date) as working_days,
            COALESCE(SUM(total_produced),0) as total_production,
            COALESCE(SUM(total_ok),0) as total_ok,
            COALESCE(SUM(total_nok),0) as total_nok
        FROM `tabNOK Rejection Log`
        WHERE production_date >= %s AND production_date < %s
    """, (start_date, end_date), as_dict=True)[0]

    if overall["total_production"] == 0:
        return f"No production data found for {month_name} {year}."

    machine_prod = frappe.db.sql("""
        SELECT machine_no, SUM(total_produced) as production, SUM(total_ok) as ok_qty,
            ROUND(SUM(total_ok)*100.0/NULLIF(SUM(total_produced),0),2) as yield_pct
        FROM `tabNOK Rejection Log`
        WHERE production_date >= %s AND production_date < %s
        GROUP BY machine_no ORDER BY production DESC
    """, (start_date, end_date), as_dict=True)

    customer_prod = frappe.db.sql("""
        SELECT part_customer_name as customer, SUM(total_produced) as production,
            SUM(total_ok) as ok_qty, COUNT(DISTINCT part_number) as parts_count
        FROM `tabNOK Rejection Log`
        WHERE production_date >= %s AND production_date < %s
        GROUP BY part_customer_name ORDER BY production DESC
    """, (start_date, end_date), as_dict=True)

    shift_prod = frappe.db.sql("""
        SELECT shift, SUM(total_produced) as production, SUM(total_ok) as ok_qty
        FROM `tabNOK Rejection Log`
        WHERE production_date >= %s AND production_date < %s
        GROUP BY shift
    """, (start_date, end_date), as_dict=True)

    daily_trend = frappe.db.sql("""
        SELECT production_date, SUM(total_produced) as daily_production, SUM(total_nok) as daily_nok
        FROM `tabNOK Rejection Log`
        WHERE production_date >= %s AND production_date < %s
        GROUP BY production_date ORDER BY production_date DESC LIMIT 7
    """, (start_date, end_date), as_dict=True)

    top_parts = frappe.db.sql("""
        SELECT part_number, part_customer_name as customer, SUM(total_produced) as production
        FROM `tabNOK Rejection Log`
        WHERE production_date >= %s AND production_date < %s
        GROUP BY part_number, part_customer_name ORDER BY production DESC LIMIT 10
    """, (start_date, end_date), as_dict=True)

    tp = overall["total_production"]
    tok = overall["total_ok"]
    yield_pct = round((tok / tp) * 100, 2) if tp > 0 else 0
    avg_daily = round(tp / overall["working_days"]) if overall["working_days"] > 0 else 0

    result = {
        "report_period": f"{month_name} {year}",
        "executive_summary": {"total_production": int(tp), "total_good_output": int(tok),
            "total_rejections": int(overall["total_nok"]), "first_pass_yield": f"{yield_pct}%",
            "working_days": int(overall["working_days"]), "avg_daily_production": avg_daily},
        "machine_wise_production": [{"machine": m["machine_no"], "production": int(m["production"]),
            "ok_qty": int(m["ok_qty"]), "yield_pct": float(m["yield_pct"] or 0)} for m in machine_prod],
        "customer_wise_production": [{"customer": c["customer"], "production": int(c["production"]),
            "ok_qty": int(c["ok_qty"]), "parts_running": int(c["parts_count"])} for c in customer_prod],
        "shift_wise_production": [{"shift": f"Shift {s['shift']}", "production": int(s["production"]),
            "ok_qty": int(s["ok_qty"]),
            "share_pct": round(float(s["production"])/tp*100, 1) if tp>0 else 0} for s in shift_prod],
        "top_parts_by_volume": [{"part": p["part_number"], "customer": p["customer"],
            "production": int(p["production"])} for p in top_parts[:5]],
        "daily_trend_last_7_days": [{"date": str(d["production_date"]),
            "production": int(d["daily_production"]), "nok": int(d["daily_nok"])} for d in daily_trend],
    }
    return _json.dumps(result, indent=2, default=str)


@frappe.whitelist()
def get_material_consumption_insights(args=None, **kwargs):
    """Material consumption analysis - usage, waste, efficiency"""
    if isinstance(args, str):
        try: args = _json.loads(args)
        except: args = {}
    if not args: args = kwargs or {}

    month_input = args.get("month")
    year = args.get("year")

    today = _date.today()
    month_map = {"jan":1,"feb":2,"mar":3,"apr":4,"may":5,"jun":6,"jul":7,"aug":8,"sep":9,"oct":10,"nov":11,"dec":12,
        "january":1,"february":2,"march":3,"april":4,"june":6,"july":7,"august":8,"september":9,"october":10,"november":11,"december":12}

    month_num = month_map.get(str(month_input).lower().strip(), today.month) if month_input else today.month
    year = int(year) if year else today.year

    month_name = _datetime(year, month_num, 1).strftime("%B")
    start_date = f"{year}-{month_num:02d}-01"
    end_date = f"{year + 1}-01-01" if month_num == 12 else f"{year}-{month_num + 1:02d}-01"

    overall = frappe.db.sql("""
        SELECT COUNT(*) as total_entries,
            COALESCE(SUM(raw_material_weight),0) as total_raw_material_kg,
            COALESCE(SUM(master_batch_weight),0) as total_master_batch_kg,
            COALESCE(SUM(runner_weight),0) as total_runner_kg,
            COALESCE(SUM(total_material_used),0) as total_material_kg
        FROM `tabMaterial Consumption Log`
        WHERE date >= %s AND date < %s
    """, (start_date, end_date), as_dict=True)[0]

    if overall["total_entries"] == 0:
        return f"No material consumption data found for {month_name} {year}."

    by_material = frappe.db.sql("""
        SELECT raw_material_item, SUM(raw_material_weight) as total_weight, COUNT(*) as usage_count
        FROM `tabMaterial Consumption Log`
        WHERE date >= %s AND date < %s
        GROUP BY raw_material_item ORDER BY total_weight DESC
    """, (start_date, end_date), as_dict=True)

    by_machine = frappe.db.sql("""
        SELECT machine, SUM(total_material_used) as total_material, SUM(runner_weight) as total_runner
        FROM `tabMaterial Consumption Log`
        WHERE date >= %s AND date < %s
        GROUP BY machine ORDER BY total_material DESC
    """, (start_date, end_date), as_dict=True)

    by_product = frappe.db.sql("""
        SELECT production_item, SUM(total_material_used) as total_material,
            SUM(runner_weight) as total_runner, COUNT(*) as batches
        FROM `tabMaterial Consumption Log`
        WHERE date >= %s AND date < %s
        GROUP BY production_item ORDER BY total_material DESC
    """, (start_date, end_date), as_dict=True)

    tm = float(overall["total_material_kg"])
    runner_pct = round(float(overall["total_runner_kg"]) / tm * 100, 1) if tm > 0 else 0

    result = {
        "report_period": f"{month_name} {year}",
        "summary": {"total_material_consumed_kg": round(tm, 1),
            "raw_material_kg": round(float(overall["total_raw_material_kg"]), 1),
            "master_batch_kg": round(float(overall["total_master_batch_kg"]), 1),
            "runner_waste_kg": round(float(overall["total_runner_kg"]), 1),
            "runner_waste_percentage": runner_pct},
        "by_raw_material": [{"material": m["raw_material_item"],
            "weight_kg": round(float(m["total_weight"]), 1), "usage_count": int(m["usage_count"])} for m in by_material],
        "by_machine": [{"machine": m["machine"],
            "total_material_kg": round(float(m["total_material"]), 1),
            "runner_waste_kg": round(float(m["total_runner"]), 1),
            "runner_pct": round(float(m["total_runner"])/float(m["total_material"])*100, 1) if float(m["total_material"])>0 else 0
            } for m in by_machine],
        "by_product": [{"product": p["production_item"],
            "total_material_kg": round(float(p["total_material"]), 1),
            "runner_waste_kg": round(float(p["total_runner"]), 1),
            "batches": int(p["batches"])} for p in by_product],
    }
    return _json.dumps(result, indent=2, default=str)


@frappe.whitelist()
def get_business_summary(args=None, **kwargs):
    """High-level business summary - production, quality, machines, materials"""
    if isinstance(args, str):
        try: args = _json.loads(args)
        except: args = {}
    if not args: args = kwargs or {}

    month_input = args.get("month")
    year = args.get("year")

    today = _date.today()
    month_map = {"jan":1,"feb":2,"mar":3,"apr":4,"may":5,"jun":6,"jul":7,"aug":8,"sep":9,"oct":10,"nov":11,"dec":12,
        "january":1,"february":2,"march":3,"april":4,"june":6,"july":7,"august":8,"september":9,"october":10,"november":11,"december":12}

    month_num = month_map.get(str(month_input).lower().strip(), today.month) if month_input else today.month
    year = int(year) if year else today.year

    month_name = _datetime(year, month_num, 1).strftime("%B")
    start_date = f"{year}-{month_num:02d}-01"
    end_date = f"{year + 1}-01-01" if month_num == 12 else f"{year}-{month_num + 1:02d}-01"

    prod = frappe.db.sql("""
        SELECT COUNT(DISTINCT production_date) as working_days,
            COALESCE(SUM(total_produced),0) as total_production,
            COALESCE(SUM(total_ok),0) as total_ok,
            COALESCE(SUM(total_nok),0) as total_nok
        FROM `tabNOK Rejection Log`
        WHERE production_date >= %s AND production_date < %s
    """, (start_date, end_date), as_dict=True)[0]

    breakdowns = frappe.db.sql("""
        SELECT COUNT(*) as total_breakdowns, COALESCE(SUM(duration_minutes),0) as total_downtime
        FROM `tabMachine Breakdown`
        WHERE date >= %s AND date < %s
    """, (start_date, end_date), as_dict=True)[0]

    material = frappe.db.sql("""
        SELECT COALESCE(SUM(total_material_used),0) as total_material,
            COALESCE(SUM(runner_weight),0) as total_runner
        FROM `tabMaterial Consumption Log`
        WHERE date >= %s AND date < %s
    """, (start_date, end_date), as_dict=True)[0]

    worst_machine = frappe.db.sql("""
        SELECT machine_no, ROUND(SUM(total_nok)*100.0/NULLIF(SUM(total_produced),0),2) as nok_pct
        FROM `tabNOK Rejection Log`
        WHERE production_date >= %s AND production_date < %s
        GROUP BY machine_no ORDER BY nok_pct DESC LIMIT 1
    """, (start_date, end_date), as_dict=True)

    best_machine = frappe.db.sql("""
        SELECT machine_no, ROUND(SUM(total_nok)*100.0/NULLIF(SUM(total_produced),0),2) as nok_pct
        FROM `tabNOK Rejection Log`
        WHERE production_date >= %s AND production_date < %s
        GROUP BY machine_no ORDER BY nok_pct ASC LIMIT 1
    """, (start_date, end_date), as_dict=True)

    tp = prod["total_production"]
    nok_pct = round((prod["total_nok"] / tp) * 100, 2) if tp > 0 else 0
    mat_total = float(material["total_material"])

    result = {
        "report_period": f"{month_name} {year}",
        "production": {"total_output": int(tp), "good_output": int(prod["total_ok"]),
            "rejections": int(prod["total_nok"]), "rejection_rate": f"{nok_pct}%",
            "working_days": int(prod["working_days"]),
            "avg_daily_output": round(tp / prod["working_days"]) if prod["working_days"] > 0 else 0},
        "quality_health": {"overall_nok_rate": f"{nok_pct}%",
            "status": "🟢 Good" if nok_pct<0.25 else "🟡 Average" if nok_pct<0.5 else "🔴 Needs Attention",
            "best_machine": f"{best_machine[0]['machine_no']} ({best_machine[0]['nok_pct']}%)" if best_machine else "N/A",
            "worst_machine": f"{worst_machine[0]['machine_no']} ({worst_machine[0]['nok_pct']}%)" if worst_machine else "N/A"},
        "machine_health": {"total_breakdowns": int(breakdowns["total_breakdowns"]),
            "total_downtime_hours": round(float(breakdowns["total_downtime"])/60, 1),
            "status": "🟢 Good" if breakdowns["total_breakdowns"]<10 else "🟡 Monitor" if breakdowns["total_breakdowns"]<20 else "🔴 High"},
        "material_efficiency": {"total_material_used_kg": round(mat_total, 1),
            "runner_waste_kg": round(float(material["total_runner"]), 1),
            "waste_pct": round(float(material["total_runner"])/mat_total*100, 1) if mat_total>0 else 0},
        "estimated_rejection_cost": f"₹{int(prod['total_nok'])*15:,}",
    }
    return _json.dumps(result, indent=2, default=str)
