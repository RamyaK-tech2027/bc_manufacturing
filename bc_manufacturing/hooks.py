app_name = "bc_manufacturing"
app_title = "BC Manufacturing"
app_publisher = "Bharat Clouds Pvt Ltd"
app_description = "Pre-configured manufacturing pack for ERPNext — Quality, Maintenance, Production Tracking, Supplier Performance"
app_email = "rajalakshmi.r@bharatclouds.com"
app_license = "proprietary"
app_logo_url = "/assets/bc_manufacturing/logo.png"

required_apps = ["erpnext"]

# =============================================================================
# FIXTURES - Export customizations for deployment
# =============================================================================

fixtures = [
    # 1. CUSTOM FIELDS on standard ERPNext doctypes
    {
        "dt": "Custom Field",
        "filters": [
            ["dt", "in", [
                "Job Card",
                "Quality Inspection",
                "Quality Inspection Reading",
                "Work Order",
                "Purchase Receipt Item",
                "Purchase Order Item",
                "Batch",
                "Machine Breakdown"
            ]]
        ]
    },

    # 2. PROPERTY SETTERS
    {
        "dt": "Property Setter",
        "filters": [
            ["doc_type", "in", [
                "Job Card",
                "Quality Inspection",
                "Quality Inspection Reading",
                "Work Order",
                "Purchase Receipt Item",
                "Purchase Receipt",
                "Purchase Order Item",
                "Purchase Order",
                "Batch",
                "Machine Breakdown",
                "Breakdown Reasons",
                "Material Consumption Log",
                "Stock Entry",
                "Stock Entry Detail",
                "Bin",
                "Supplier Quotation",
                "Tool Master",
                "Material Request",
                "Item",
                "Delivery Note",
                "Delivery Note Item",
                "Sales Order",
                "Sales Invoice",
                "Sales Invoice Item",
                "Purchase Invoice",
                "Purchase Invoice Item",
                "Quotation",
                "Stock Reconciliation",
                "Stock Reconciliation Item",
                "Pick List"
            ]]
        ]
    },

    # 3. SERVER SCRIPTS (all enabled)
    {
        "dt": "Server Script",
        "filters": [["disabled", "=", 0]]
    },

    # 4. CLIENT SCRIPTS (all enabled)
    {
        "dt": "Client Script",
        "filters": [["enabled", "=", 1]]
    },

    # 5. CUSTOM REPORTS
    {
        "dt": "Report",
        "filters": [["is_standard", "=", "No"]]
    },

    # 6. DASHBOARD CHARTS
    {
        "dt": "Dashboard Chart",
        "filters": [["is_standard", "=", 0]]
    },

    # 7. NUMBER CARDS
    {
        "dt": "Number Card",
        "filters": [["is_standard", "=", 0]]
    },

    # 8. CUSTOM DASHBOARDS
    {
        "dt": "Dashboard",
        "filters": [
            ["name", "in", [
                "NOK Analysis Dashboard",
                "Production Summary Dashboard",
                "Supplier Performance Monitoring Dashboard",
                "Machine BD",
                "Material Consumption Dashboard"
            ]]
        ]
    },

    # 9. NOTIFICATIONS
    {
        "dt": "Notification",
        "filters": [
            ["name", "in", [
                "Low Stock Alert",
                "Material Request Receipt Notification",
                "Notification for new fiscal year"
            ]]
        ]
    },

    # 10. CUSTOM PRINT FORMATS
    {
        "dt": "Print Format",
        "filters": [["standard", "=", "No"]]
    },

    # 11. CUSTOM DOCPERM
    {"dt": "Custom DocPerm"},
]

# =============================================================================
# ALLOWED MODULES FOR SERVER SCRIPTS
# =============================================================================

server_script_allowed_modules = [
    "frappe",
    "frappe.utils",
    "frappe.utils.data",
    "datetime",
]
