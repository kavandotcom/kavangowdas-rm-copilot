from datetime import date
from decimal import Decimal

from sqlalchemy import Date, Integer, Numeric, String
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base

SCHEMA = "forecast"

ALL_GEO_FORECAST_FINAL_TABLE_COMMENT = (
    "The all_geo_forecast_final table contains l0, l1, Service community & "
    "employee level data for workforce planning and utilization across "
    "geographies. It is a running dataset which includes actuals data till "
    "last month and forecasted data for current and next four months. It "
    "showcases chargeable utilisation [(Chg)/Base] and total utilisation "
    "[(Chg+Prof)/Base]. It shows Full time and Borrowed data in All geo "
    "View and everything (Full time/Borrowed/Contractor) is included in Geo "
    "Wise view. It includes employee details, role, sourcing, and "
    "organizational alignment, along with forecasted and actual hours such "
    "as chargeable, NAP, and proforma work. It also tracks employee "
    "capacity (base, FTE), utilization metrics (YTD %) & (Forecast util %), "
    "and a rolling timeline (current month + next 4 months). The table is "
    "primarily used for resource management, utilization tracking, and "
    "reporting."
)


ALL_GEO_FORECAST_FINAL_AF_TABLE_COMMENT = (
    "The all_geo_forecast_final_a_f table contains employee-wise actual and "
    "forecast utilization data across geographies, including chargeable, "
    "NAP, proforma, available, and total utilization hours along with "
    "employee, cost center, capability, skill, lead, and employment status "
    "details for workforce planning and reporting."
)


CY_PLAN_TABLE_COMMENT = (
    "The CY_PLAN table contains employee level resource management data "
    "capturing allocation of hours across chargeable and non chargeable "
    "work along with employee details, geography, capability mapping and "
    "utilization metrics. It helps track how resources are utilized across "
    "different categories like client billable work, business development "
    "and internal projects, and provides a consolidated view of total "
    "hours, availability and target utilization for reporting and planning "
    "purposes. It contains target level utilisation at level group and Cost "
    "Center, L0, L1, Service community."
)


MAPPING_TABLE_COMMENT = (
    "The MAPPING contains organizational and capability mapping data "
    "capturing employee alignment across geography, cost centers, service "
    "lines and skill groups. It provides a structured view of how resources "
    "are distributed across different groups such as consulting and managed "
    "services, along with classification into core and non-core categories. "
    "The table also includes detailed capability hierarchy, service "
    "community mapping and leadership ownership, which helps in resource "
    "planning, reporting and capability-based analysis."
)


class AllGeoForecastFinal(Base):
    __tablename__ = "all_geo_forecast_final"
    __table_args__ = {"comment": ALL_GEO_FORECAST_FINAL_TABLE_COMMENT, "schema": SCHEMA}

    employee_id: Mapped[str] = mapped_column(
        String(50),
        primary_key=True,
        nullable=False,
        comment="Employee id of each employee",
    )
    month_starts_on: Mapped[date] = mapped_column(
        Date,
        primary_key=True,
        nullable=False,
        comment=(
            "Represents the beginning of the planning or allocation cycle. This "
            "value is calculated as the current month + the next 4 months. Example: "
            "If the current month is May, the cycle includes May, June, July, and "
            "August. Used for forward-looking capacity or demand planning."
        ),
    )
    employee_name: Mapped[str] = mapped_column(
        String(200),
        nullable=False,
        comment="Name of the employee",
    )
    geo: Mapped[str] = mapped_column(
        String(200),
        nullable=False,
        comment="Geography of the employee",
    )
    job_level: Mapped[str | None] = mapped_column(
        String(200),
        nullable=True,
        comment="Employee job level designation",
    )
    employee_type: Mapped[str | None] = mapped_column(
        String(200),
        nullable=True,
        comment=(
            "Categorizes the employment classification based on how the employee is "
            "engaged. Allowed values include: • Full-time → Permanently employed "
            "under KGS • Borrowed → Temporarily assigned from another geography "
            "(e.g., US/UK to KGS). Employee loaned from another "
            "geography/entity/cost center • Contractor → External resource provided "
            "by a third-party vendor. External or contract workforce (e.g., KDNI, "
            "KI, third-party resources)."
        ),
    )
    cost_center: Mapped[str] = mapped_column(
        String(200),
        nullable=False,
        comment=(
            "Identifies the internal organizational unit or business function to "
            "which the employee is assigned. Example values include Consulting "
            "Engineering or Data Modernization. This field determines where the "
            "employee's costs and accountability are mapped."
        ),
    )
    source: Mapped[str | None] = mapped_column(
        String(200),
        nullable=True,
        comment=(
            "Indicates the employment origin or engagement type of the resource. "
            "Possible values: • KGS → Full-time employee from KPMG Global Services "
            "• US / UK (or other regions) → Resource temporarily assigned or "
            "borrowed from another geography • Third-party contractor → External "
            "resource hired through a vendor. This field is important for cost "
            "allocation and staffing classification."
        ),
    )
    proforma: Mapped[Decimal | None] = mapped_column(
        Numeric(12, 2),
        nullable=True,
        comment=(
            "Refers to pre-sales or investment effort hours allocated to projects "
            "that are not yet officially won. These hours are used to deliver "
            "initial work (e.g., prototypes, proposals, deliverables) to improve "
            "the chances of converting the opportunity into a confirmed (won) "
            "project. These hours are non-billable initially but become chargeable "
            "once the project is won."
        ),
    )
    nap: Mapped[Decimal | None] = mapped_column(
        Numeric(12, 2),
        nullable=True,
        comment=(
            "Represents internally approved projects at a national level that are "
            "non-billable. These initiatives are sanctioned by leadership and may "
            "include internal transformation, capability building, or strategic "
            "programs."
        ),
    )
    base: Mapped[Decimal | None] = mapped_column(
        Numeric(12, 2),
        nullable=True,
        comment=(
            "The total number of available working hours for a resource within a "
            "given month. This is derived from net working days multiplied to "
            "standard working hours per day (usually 8 hours). It represents the "
            "maximum capacity before allocation to projects."
        ),
    )
    chargeable: Mapped[Decimal | None] = mapped_column(
        Numeric(12, 2),
        nullable=True,
        comment=(
            "Monthly chargeable hours billable to clients for this employee-month. "
            "USE THIS numeric column for chargeable-hours totals and utilization: "
            "SUM(chargeable) / NULLIF(SUM(base), 0). A value of 0 with base > 0 "
            "means the employee was unutilized (bench) that month and must remain "
            "in the utilization denominator."
        ),
    )
    fte: Mapped[Decimal | None] = mapped_column(
        Numeric(12, 2),
        nullable=True,
        comment=(
            "A standardized measure of workload representing one full-time "
            "Employee. Typically, 1 FTE = full-time capacity (e.g., 40 hours/week "
            "or ~160 hours/month). Used to normalize effort across part-time and "
            "full-time resources."
        ),
    )
    capability_cluster: Mapped[str] = mapped_column(
        String(200),
        nullable=False,
        comment=(
            "A high-level grouping of related capabilities or skill domains. There "
            "are typically a fixed number (e.g., 8 standard clusters). Example: "
            "Data & Analytics, Cloud Engineering, Cyber Security. Used for "
            "strategic workforce planning and classification."
        ),
    )
    capability: Mapped[str] = mapped_column(
        String(200),
        nullable=False,
        comment=(
            "A more granular classification within a capability cluster. Example: "
            "Within Data & Analytics, capabilities could include Data Engineering, "
            "Business Intelligence, etc. Provides detailed skill categorization."
        ),
    )
    employee_status: Mapped[str | None] = mapped_column(
        String(200),
        nullable=True,
        comment=(
            "Indicates the current employment state of a resource. Allowed values "
            "include: • Active → Currently working • Inactive → Temporarily not "
            "active • Offboarded → No longer part of the organization • On Leave → "
            "Temporarily unavailable • Transitioning → Moving roles or departments. "
            "Used in workforce tracking."
        ),
    )
    ind_id: Mapped[str | None] = mapped_column(
        String(200),
        nullable=True,
        comment=(
            "Unique identifier assigned to each employee within KGS (KPMG Global "
            "Services). Used for tracking, reporting, and linking across systems."
        ),
    )
    primary_skill: Mapped[str | None] = mapped_column(
        String(200),
        nullable=True,
        comment=(
            "Legacy/stale skill on the forecast row - do NOT use for skill/skillset "
            "breakdowns. For skill analytics join bench.all_geo_bench.primary_skill "
            "on employee_id instead."
        ),
    )
    ytd_actual_util_per: Mapped[str | None] = mapped_column(
        String(200),
        nullable=True,
        comment=(
            "A decimal value representing the percentage of billable (chargeable) "
            "hours logged by the employee year-to-date (YTD) compared to their "
            "total available working hours. This data is typically imported from "
            "the CY (Current Year) Plan. Example: 0.72 = 72 percent utilization."
        ),
    )
    chbl_hours: Mapped[str | None] = mapped_column(
        String(200),
        nullable=True,
        comment=(
            "Cumulative / YTD chargeable-hours figure stored as text; its values "
            "are far larger than a single month's capacity (base). Do NOT use this "
            "column for monthly chargeable totals or utilization - use the numeric "
            "'chargeable' column instead. Kept only for legacy/reference."
        ),
    )
    ytd_total_util_per: Mapped[str | None] = mapped_column(
        String(200),
        nullable=True,
        comment=(
            "Imported from CY Plan - year to date the total hours which are charged "
            "percent wise"
        ),
    )
    lead: Mapped[str | None] = mapped_column(
        String(200),
        nullable=True,
        comment="Cluster Lead Name",
    )
    service_community: Mapped[str] = mapped_column(
        String(200),
        nullable=False,
        comment="Sub categorisation which is one level below capability",
    )
    merged: Mapped[str | None] = mapped_column(
        String(200),
        nullable=True,
        comment="Merged row indicator from source export.",
    )
    visibilityflag: Mapped[str | None] = mapped_column(
        String(200),
        nullable=True,
        comment="Visibility control flag for forecast reporting rows.",
    )
    primary_skill_only_one_to_be_added: Mapped[str | None] = mapped_column(
        String(200),
        nullable=True,
        comment="Normalized primary skill field with one selected value.",
    )
    l0: Mapped[str] = mapped_column(
        String(200),
        nullable=False,
        comment=(
            "A high-level grouping of related capabilities or skill domains. There "
            "are typically a fixed number (e.g., 8 standard clusters). Example: "
            "Data & Analytics, Cloud Engineering, Cyber Security. Used for "
            "strategic workforce planning and classification."
        ),
    )
    l1: Mapped[str] = mapped_column(
        String(200),
        nullable=False,
        comment=(
            "A more granular classification within a capability cluster. Example: "
            "Within Data & Analytics, capabilities could include Data Engineering, "
            "Business Intelligence, etc. Provides detailed skill categorization."
        ),
    )
    start_date: Mapped[str | None] = mapped_column(
        String(200),
        nullable=True,
        comment="Employee Onboarding date - US/UK/KGS",
    )
    employee_group: Mapped[str | None] = mapped_column(
        String(200),
        nullable=True,
        comment=(
            "Employee group which tell us which employees are included in reporting "
            "and excluded in reporting only applicable to UK, also tell who all are "
            "tagged to client facing offshore / onshore or admin"
        ),
    )
    actual_hours: Mapped[str | None] = mapped_column(
        "actuals",
        String(200),
        nullable=True,
        comment="Whatever people are charging in a given time frame",
    )


class AllGeoForecastFinalAF(Base):
    __tablename__ = "all_geo_forecast_final_a_f"
    __table_args__ = {"comment": ALL_GEO_FORECAST_FINAL_AF_TABLE_COMMENT, "schema": SCHEMA}

    id: Mapped[int] = mapped_column(
        Integer,
        primary_key=True,
        autoincrement=True,
        comment="Surrogate key",
    )
    chargeable: Mapped[Decimal] = mapped_column(
        Numeric(12, 2),
        nullable=False,
        comment="Chargeable are hours billable from client side",
    )
    nap: Mapped[Decimal] = mapped_column(
        Numeric(12, 2),
        nullable=False,
        comment=(
            "These are nationwide approved projects which are non billable but are "
            "nationally approved"
        ),
    )
    proforma: Mapped[Decimal] = mapped_column(
        Numeric(12, 2),
        nullable=False,
        comment=(
            "Refers to pre-sales or investment effort hours allocated to projects "
            "that are not yet officially won. These hours are used to deliver "
            "initial work (e.g., prototypes, proposals, deliverables) to improve "
            "the chances of converting the opportunity into a confirmed (won) "
            "project. These hours are non-billable initially but become chargeable "
            "once the project is won."
        ),
    )
    base: Mapped[Decimal] = mapped_column(
        Numeric(12, 2),
        nullable=False,
        comment=(
            "The total number of available working hours for a resource within a "
            "given month. This is derived from net working days multiplied to "
            "standard working hours per day (usually 8 hours). It represents the "
            "maximum capacity before allocation to projects."
        ),
    )
    month_starts_on: Mapped[date | None] = mapped_column(
        Date,
        nullable=True,
        comment=(
            "Represents the beginning of the planning or allocation cycle. This "
            "value is calculated as the current month + the next 4 months. Example: "
            "If the current month is May, the cycle includes May, June, July, and "
            "August. Used for forward-looking capacity or demand planning."
        ),
    )
    employee_id: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        comment="Employee id of each employee",
    )
    employee_name: Mapped[str] = mapped_column(
        String(200),
        nullable=False,
        comment="Name of the employee",
    )
    ind_id: Mapped[str | None] = mapped_column(
        String(200),
        nullable=True,
        comment=(
            "Unique identifier assigned to each employee within KGS (KPMG Global "
            "Services). Used for tracking, reporting, and linking across systems."
        ),
    )
    cost_center: Mapped[str | None] = mapped_column(
        String(200),
        nullable=True,
        comment=(
            "Identifies the internal organizational unit or business function to "
            "which the employee is assigned. Example values include Consulting "
            "Engineering or Data Modernization. This field determines where the "
            "employee's costs and accountability are mapped."
        ),
    )
    source: Mapped[str | None] = mapped_column(
        String(200),
        nullable=True,
        comment=(
            "Indicates the employment origin or engagement type of the resource. "
            "Possible values: • KGS → Full-time employee from KPMG Global Services "
            "• US / UK (or other regions) → Resource temporarily assigned or "
            "borrowed from another geography • Third-party contractor → External "
            "resource hired through a vendor. This field is important for cost "
            "allocation and staffing classification."
        ),
    )
    employee_status: Mapped[str | None] = mapped_column(
        String(200),
        nullable=True,
        comment=(
            "Indicates the current employment state of a resource. Allowed values "
            "include: • Active → Currently working • Inactive → Temporarily not "
            "active • Offboarded → No longer part of the organization • On Leave → "
            "Temporarily unavailable • Transitioning → Moving roles or departments. "
            "Used in workforce tracking."
        ),
    )
    fte: Mapped[Decimal | None] = mapped_column(
        Numeric(12, 2),
        nullable=True,
        comment=(
            "A standardized measure of workload representing one full-time "
            "Employee. Typically, 1 FTE = full-time capacity (e.g., 40 hours/week "
            "or ~160 hours/month). Used to normalize effort across part-time and "
            "full-time resources."
        ),
    )
    primary_skill: Mapped[str | None] = mapped_column(
        String(200),
        nullable=True,
        comment=(
            "The core competency or main expertise of the employee. This reflects "
            "the skill they are primarily staffed for (e.g., Python, SAP, Data "
            "Modeling)."
        ),
    )
    avbl_hours: Mapped[Decimal | None] = mapped_column(
        Numeric(12, 2),
        nullable=True,
        comment=(
            "Represents the remaining available working hours for the employee in "
            "the Year-To-Date (YTD) period. It is calculated as: Available Hours = "
            "Actual Hours (A) + Forecast Hours (F) - Consumed/Allocated Hours This "
            "value reflects how many hours are still available for allocation to "
            "projects."
        ),
    )
    geo: Mapped[str | None] = mapped_column(
        String(200),
        nullable=True,
        comment="Geography of the employee",
    )
    employee_type: Mapped[str | None] = mapped_column(
        String(200),
        nullable=True,
        comment=(
            "Categorizes the employment classification based on how the employee is "
            "engaged. Allowed values include: • Full-time → Permanently employed "
            "under KGS • Borrowed → Temporarily assigned from another geography "
            "(e.g., US/UK to KGS) • Contractor → External resource provided by a "
            "third-party vendor. This field helps differentiate contractual "
            "obligations and cost structures."
        ),
    )
    job_level: Mapped[str | None] = mapped_column(
        String(200),
        nullable=True,
        comment="Employee job lebel designation",
    )
    capability_cluster: Mapped[str | None] = mapped_column(
        String(200),
        nullable=True,
        comment=(
            "A high-level grouping of related capabilities or skill domains. There "
            "are typically a fixed number (e.g., 8 standard clusters). Example: "
            "Data & Analytics, Cloud Engineering, Cyber Security. Used for "
            "strategic workforce planning and classification."
        ),
    )
    capability: Mapped[str | None] = mapped_column(
        String(200),
        nullable=True,
        comment=(
            "A more granular classification within a capability cluster. Example: "
            "Within Data & Analytics, capabilities could include Data Engineering, "
            "Business Intelligence, etc. Provides detailed skill categorization."
        ),
    )
    service_community: Mapped[str | None] = mapped_column(
        String(200),
        nullable=True,
        comment="Sub categorisation which is one level below capability",
    )
    chbl_hours: Mapped[str] = mapped_column(
        String(200),
        nullable=False,
        comment="Chargeable are hours billable from client side",
    )
    lead: Mapped[str] = mapped_column(
        String(200),
        nullable=False,
        comment="Cluster Lead Name",
    )
    l0: Mapped[str] = mapped_column(
        String(200),
        nullable=False,
        comment=(
            "A high-level grouping of related capabilities or skill domains. There "
            "are typically a fixed number (e.g., 8 standard clusters). Example: "
            "Data & Analytics, Cloud Engineering, Cyber Security. Used for "
            "strategic workforce planning and classification."
        ),
    )
    start_date: Mapped[str | None] = mapped_column(
        String(200),
        nullable=True,
        comment="Employee Onboarding date - US/UK/KGS",
    )
    employee_group: Mapped[str] = mapped_column(
        String(200),
        nullable=False,
        comment=(
            "Employee group which tell us which employees are included in reporting "
            "and excluded in reporting only applicable to UK, also tell who all are "
            "tagged to client facing offshore / onshore or admin"
        ),
    )
    actual_hours: Mapped[str] = mapped_column(
        "actuals",
        String(200),
        nullable=False,
        comment="Whatever people are charging in a given time frame",
    )


class CYPlan(Base):
    __tablename__ = "cy_plan"
    __table_args__ = {"comment": CY_PLAN_TABLE_COMMENT, "schema": SCHEMA}

    employee_id: Mapped[str] = mapped_column(
        String(50),
        primary_key=True,
        nullable=False,
        comment="Employee id of each employee",
    )
    month_starts_on: Mapped[date | None] = mapped_column(
        Date,
        nullable=True,
        comment=(
            "Represents the beginning of the planning or allocation cycle. This "
            "value is calculated as the current month + the next 4 months. Example: "
            "If the current month is May, the cycle includes May, June, July, and "
            "August. Used for forward-looking capacity or demand planning."
        ),
    )
    category: Mapped[str | None] = mapped_column(
        String(200),
        nullable=True,
        comment="Category of work allocation the employee is tagged to",
    )
    month: Mapped[str] = mapped_column(
        String(200),
        primary_key=True,
        nullable=False,
        comment="Month for which the data is captured",
    )
    usid: Mapped[str | None] = mapped_column(
        String(200),
        nullable=True,
        comment="Employee id of each employee for US",
    )
    ukid: Mapped[str | None] = mapped_column(
        String(200),
        nullable=True,
        comment="Employee id of each employee for UK",
    )
    us_level: Mapped[str | None] = mapped_column(
        String(200),
        nullable=True,
        comment=(
            "Job level of employee as per US structure (which is different from UK "
            "and India)"
        ),
    )
    position: Mapped[str] = mapped_column(
        String(200),
        primary_key=True,
        nullable=False,
        comment="Designation of the employee",
    )
    full_name: Mapped[str | None] = mapped_column(
        String(200),
        nullable=True,
        comment="Name of the employee",
    )
    chbl: Mapped[Decimal | None] = mapped_column(
        Numeric(12, 2),
        nullable=True,
        comment="Chargeable are hours billable from client side",
    )
    du_ndu: Mapped[str | None] = mapped_column(
        String(200),
        nullable=True,
        comment="Work tagged as delivery unit or non delivery unit",
    )
    nap: Mapped[Decimal | None] = mapped_column(
        Numeric(12, 2),
        nullable=True,
        comment=(
            "These are nationwide approved projects which are non billable but are "
            "nationally approved"
        ),
    )
    bd: Mapped[Decimal | None] = mapped_column(
        Numeric(12, 2),
        nullable=True,
        comment="These are business development or presales effort hours",
    )
    avbl: Mapped[Decimal | None] = mapped_column(
        Numeric(12, 2),
        nullable=True,
        comment="Available hours where employee is not allocated",
    )
    total_chbl: Mapped[Decimal | None] = mapped_column(
        Numeric(12, 2),
        nullable=True,
        comment="Total chargeable hours worked in a given time frame",
    )
    total_non_chbl: Mapped[Decimal | None] = mapped_column(
        Numeric(12, 2),
        nullable=True,
        comment="Total non chargeable hours worked in a given time frame",
    )
    total_hours: Mapped[Decimal | None] = mapped_column(
        Numeric(12, 2),
        nullable=True,
        comment="Total hours worked which includes chargeable and non chargeable",
    )
    cost_center: Mapped[str] = mapped_column(
        String(200),
        primary_key=True,
        nullable=False,
        comment=(
            "Identifies the internal organizational unit or business function to "
            "which the employee is assigned. Example values include Consulting "
            "Engineering or Data Modernization. This field determines where the "
            "employee's costs and accountability are mapped."
        ),
    )
    geo: Mapped[str] = mapped_column(
        String(200),
        primary_key=True,
        nullable=False,
        comment="Geography of the employee",
    )
    emp_type: Mapped[str] = mapped_column(
        String(200),
        primary_key=True,
        nullable=False,
        comment="Employee type like full time, borrowed, contractor",
    )
    source: Mapped[str | None] = mapped_column(
        String(200),
        nullable=True,
        comment=(
            "Indicates the employment origin or engagement type of the resource. "
            "Possible values: • KGS → Full-time employee from KPMG Global Services "
            "• US / UK (or other regions) → Resource temporarily assigned or "
            "borrowed from another geography • Third-party contractor → External "
            "resource hired through a vendor. This field is important for cost "
            "allocation and staffing classification."
        ),
    )
    location: Mapped[str] = mapped_column(
        String(200),
        primary_key=True,
        nullable=False,
        comment="Location where employee is based",
    )
    chbl_hrs_for_util: Mapped[Decimal | None] = mapped_column(
        Numeric(12, 2),
        nullable=True,
        comment="Chargeable hours considered for utilization calculation",
    )
    non_chbl_hrs_for_util: Mapped[Decimal | None] = mapped_column(
        Numeric(12, 2),
        nullable=True,
        comment="Non chargeable hours considered for utilization calculation",
    )
    total_hrs_for_util: Mapped[Decimal | None] = mapped_column(
        Numeric(12, 2),
        nullable=True,
        comment="Total hours considered for utilization calculation",
    )
    avbl_hrs_for_util: Mapped[Decimal | None] = mapped_column(
        Numeric(12, 2),
        nullable=True,
        comment="Available hours considered as base for utilization",
    )
    group: Mapped[str | None] = mapped_column(
        String(200),
        nullable=True,
        comment=(
            "Categorizes the type of service line or engagement model the employee "
            "belongs to. Allowed values include: • Consulting → Project-based "
            "advisory or delivery work • Managed Services → Ongoing service "
            "delivery and support engagements."
        ),
    )
    capability_cluster: Mapped[str | None] = mapped_column(
        String(200),
        nullable=True,
        comment=(
            "A high-level grouping of related capabilities or skill domains. There "
            "are typically a fixed number (e.g., 8 standard clusters). Example: "
            "Data & Analytics, Cloud Engineering, Cyber Security. Used for "
            "strategic workforce planning and classification."
        ),
    )
    capability: Mapped[str | None] = mapped_column(
        String(200),
        nullable=True,
        comment=(
            "A more granular classification within a capability cluster. Example: "
            "Within Data & Analytics, capabilities could include Data Engineering, "
            "Business Intelligence, etc. Provides detailed skill categorization."
        ),
    )
    service_community_normalized: Mapped[str | None] = mapped_column(
        String(200),
        nullable=True,
        comment="Service community standardised into a common format",
    )
    service_community: Mapped[str | None] = mapped_column(
        String(200),
        nullable=True,
        comment="Sub categorisation which is one level below capability",
    )
    l0: Mapped[str | None] = mapped_column(
        String(200),
        nullable=True,
        comment=(
            "A high-level grouping of related capabilities or skill domains. There "
            "are typically a fixed number (e.g., 8 standard clusters). Example: "
            "Data & Analytics, Cloud Engineering, Cyber Security. Used for "
            "strategic workforce planning and classification."
        ),
    )
    l1: Mapped[str | None] = mapped_column(
        String(200),
        nullable=True,
        comment=(
            "A more granular classification within a capability cluster. Example: "
            "Within Data & Analytics, capabilities could include Data Engineering, "
            "Business Intelligence, etc. Provides detailed skill categorization."
        ),
    )
    job_level_mapped1: Mapped[str | None] = mapped_column(
        String(200),
        nullable=True,
        comment="Job level mapped into a standard structure for reporting",
    )
    networking_days: Mapped[str | None] = mapped_column(
        String(200),
        nullable=True,
        comment="Net working days at any given point of time of the month",
    )
    target_util: Mapped[Decimal | None] = mapped_column(
        Numeric(12, 2),
        nullable=True,
        comment="Target utilization percent expected from employee",
    )
    employee_type_mapped: Mapped[str | None] = mapped_column(
        String(200),
        nullable=True,
        comment="Employee type like full time, borrowed, contractor",
    )


class ForecastMapping(Base):
    __tablename__ = "mapping"
    __table_args__ = {"comment": MAPPING_TABLE_COMMENT, "schema": SCHEMA}

    geo: Mapped[str] = mapped_column(
        String(200),
        primary_key=True,
        nullable=False,
        comment="Geography of the employee",
    )
    cost_center: Mapped[str] = mapped_column(
        String(200),
        primary_key=True,
        nullable=False,
        comment=(
            "Identifies the internal organizational unit or business function to "
            "which the employee is assigned. Example values include Consulting "
            "Engineering or Data Modernization. This field determines where the "
            "employee's costs and accountability are mapped."
        ),
    )
    group: Mapped[str | None] = mapped_column(
        String(200),
        nullable=True,
        comment=(
            "Represents the business unit or service group classification, "
            "indicating the type of consulting or service line (e.g., core "
            "consulting by region, managed services, digital, advisory, or support "
            "functions such as KDN and management)."
        ),
    )
    geography: Mapped[str | None] = mapped_column(
        String(200),
        nullable=True,
        comment=(
            "Geography is different from Geo- as it has to either US/UK/ ROW -Rest "
            "of the World. Eg- ROW - (all those belongs to Corporate or Finland or "
            "Qatar etc)"
        ),
    )
    group_category: Mapped[str | None] = mapped_column(
        String(200),
        nullable=True,
        comment="US Core Consulting, Consulting Other, UK Core Consulting",
    )
    skill: Mapped[str | None] = mapped_column(
        String(200),
        nullable=True,
        comment=(
            "The core competency or main expertise of the employee. This reflects "
            "the skill they are primarily staffed for (e.g., Python, SAP, Data "
            "Modeling)."
        ),
    )
    us_uk_kdn_category: Mapped[str | None] = mapped_column(
        String(200),
        nullable=True,
        comment="Core( Dashboards are built on Core) & Non Core",
    )
    capability_cluster: Mapped[str] = mapped_column(
        String(200),
        nullable=False,
        comment=(
            "Major Capability Group under L0. Top-Level Organization / Service "
            "Line. Capability Cluster is grouping of related capabilities/services. "
            "A high-level grouping of related capabilities or skill domains. There "
            "are typically a fixed number (e.g., 8 standard clusters). Example: "
            "Data & Analytics, Cloud Engineering, Cyber Security. Used for "
            "strategic workforce planning and classification."
        ),
    )
    capability: Mapped[str] = mapped_column(
        String(200),
        nullable=False,
        comment=(
            "A more granular classification within a capability cluster. Example: "
            "Within Data & Analytics, capabilities could include Data Engineering, "
            "Business Intelligence, etc. Provides detailed skill categorization."
        ),
    )
    service_community: Mapped[str] = mapped_column(
        String(200),
        nullable=False,
        comment="Sub categorisation which is one level below capability",
    )
    service_community_normalized: Mapped[str] = mapped_column(
        String(200),
        nullable=False,
        comment=(
            "Service community standardised into a common format. Service Community "
            "is another classification layer used to group related capabilities "
            "into broader business communities"
        ),
    )
    capability_lead: Mapped[str] = mapped_column(
        String(200),
        nullable=False,
        comment=(
            "Capability Lead is the person accountable for a capability or practice "
            "area."
        ),
    )
    l0: Mapped[str] = mapped_column(
        String(200),
        nullable=False,
        comment=(
            "A high-level grouping of related capabilities or skill domains. There "
            "are typically a fixed number (e.g., 8 standard clusters). Example: "
            "Data & Analytics, Cloud Engineering, Cyber Security. Used for "
            "strategic workforce planning and classification."
        ),
    )
    l1: Mapped[str] = mapped_column(
        String(200),
        nullable=False,
        comment=(
            "A more granular classification within a capability cluster. Example: "
            "Within Data & Analytics, capabilities could include Data Engineering, "
            "Business Intelligence, etc. Provides detailed skill categorization."
        ),
    )
