
# bc_manufacturing/incoming_material_inspection.py
import frappe

@frappe.whitelist()
def get_spec_rows_for_item(item: str, supplier: str = ""):
    """
    Return rows of the most relevant Active Quality Specification for the given Item (+ optional Supplier).
    Preference:
      1) Active spec with Item + Supplier
      2) Active spec with Item only
    Optionally consider effective_from date if you want date-based selection.
    """
    if not item:
        return {"rows": []}

    spec_name = None

    # Try exact match with supplier first (if provided)
    if supplier:
        spec_name = frappe.db.get_value(
            "Quality Specification",
            {"item": item, "supplier": supplier, "status": "Active"},
            "name",
        )

    # Fallback: Item-only
    if not spec_name:
        spec_name = frappe.db.get_value(
            "Quality Specification",
            {"item": item, "status": "Active"},
            "name",
        )

    if not spec_name:
        return {"rows": []}

    spec_doc = frappe.get_doc("Quality Specification", spec_name)

    rows = []
    for sr in spec_doc.get("spec_rows") or []:
        rows.append({
            "characteristic": sr.characteristic,
            "requirement_text": sr.requirement_text,
            "operator": sr.operator,
            "min": sr.min,
            "max": sr.max,
            "allowed_values": sr.allowed_values,
            # if you later add data_type to Spec Rows table:
            "data_type": getattr(sr, "data_type", None),
            "requirement_display": sr.requirement_text,  # alias for convenience
        })

    return {"rows": rows}
