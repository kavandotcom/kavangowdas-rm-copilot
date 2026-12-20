from datetime import date
from decimal import Decimal

from sqlalchemy import Date, Integer, Numeric, String
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base

ALL_GEO_BENCH_TABLE_COMMENT = (
    "Contains employee bench, availability, utilization, workforce allocation, "
    "capability, and staffing information across all geographies. The table is "
    "primarily used for workforce planning, resource utilization tracking, bench "
    "management, and capacity reporting. "
    "This table contains employee-level workforce capacity, utilization, and bench "
    "information across geographies, service communities, capabilities, and "
    "capability clusters. Each record represents an individual employee for a "
    "specific reporting date and shows how their available capacity (FTE) is "
    "allocated across chargeable work, non-billable activities, business "
    "development, opportunities, leave, holidays, and training. The dataset is used "
    "for bench management, resource forecasting, capacity planning, staffing "
    "decisions, and utilization analysis."
)


BENCH_AGEING_TABLE_COMMENT = (
    "Contains employee benching, availability, forecasted utilization, workforce "
    "planning, and capability information used for resource management and future "
    "staffing analysis. "
    "This dataset tracks employee bench duration and availability trends over "
    "historical and future periods. Each record represents an employee's weekly "
    "availability status and is used to identify workforce members who have "
    "remained substantially unallocated (bench) for multiple consecutive weeks. "
    "The dataset supports workforce planning, bench monitoring, staffing "
    "decisions, resource redeployment, and identification of long-term bench "
    "resources across geographies, capabilities, and job levels. "
    "Bench ageing is calculated based on employee availability levels, "
    "particularly periods where availability exceeds 75% of capacity. Historical "
    "and future bench durations are measured in weeks and grouped into ageing "
    "buckets."
)


BENCH_TRENDING_TABLE_COMMENT = (
    "Stores employee bench availability, skill, allocation, and organizational "
    "details for resource management and staffing decisions. "
    "This dataset tracks employee capacity, utilization, availability, and bench "
    "position over time. Each record represents an employee's workforce allocation "
    "for a specific reporting week or date. The dataset enables analysis of "
    "historical and future trends in employee availability, bench movement, "
    "utilization, staffing demand, and workforce capacity planning across "
    "geographies, service communities, capability clusters, and capabilities. "
    "The primary purpose of this dataset is to identify workforce availability "
    "trends, monitor utilization changes over time, forecast bench growth or "
    "reduction, and support staffing and deployment decisions."
)


BENCH_BREAK_UP_MAPPING_TABLE_COMMENT = (
    "Contains employee bench availability, staffing status, skills, "
    "organizational hierarchy, and allocation information used for resource "
    "management and deployment planning."
)


class AllGeoBench(Base):
    __tablename__ = "all_geo_bench"
    __table_args__ = {"comment": ALL_GEO_BENCH_TABLE_COMMENT, "schema": "bench"}

    employee_id: Mapped[str] = mapped_column(
        String(200),
        primary_key=True,
        nullable=False,
        comment="Unique identifier assigned to each employee.",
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
        comment="Geography of the employee.",
    )
    employee_name: Mapped[str] = mapped_column(
        String(200),
        nullable=False,
        comment="Name of the employee.",
    )
    employee_type: Mapped[str | None] = mapped_column(
        String(200),
        nullable=True,
        comment="Employment category (e.g., Full Time, Contractor).",
    )
    employee_status: Mapped[str | None] = mapped_column(
        String(200),
        nullable=True,
        comment="Current employment status of the employee.",
    )
    job_level: Mapped[str | None] = mapped_column(
        String(200),
        nullable=True,
        comment=(
            "Indicates the employee's seniority or designation within the "
            "organizational hierarchy. It reflects the level of responsibility, "
            "experience, and role complexity. Example values include Analyst, "
            "Consultant, Manager, Director, and Executive."
        ),
    )
    location: Mapped[str | None] = mapped_column(
        String(200),
        nullable=True,
        comment="Employee's work location.",
    )
    base: Mapped[Decimal | None] = mapped_column(
        Numeric(12, 2),
        nullable=True,
        comment=(
            "The total number of available working hours for a resource within a "
            "given month. This is derived from net working days multiplied by "
            "standard working hours per day (usually 8 hours). It represents the "
            "maximum capacity before allocation to projects."
        ),
    )
    chargeable: Mapped[Decimal | None] = mapped_column(
        Numeric(12, 2),
        nullable=True,
        comment="Total billable or chargeable hours.",
    )
    nbd: Mapped[Decimal | None] = mapped_column(
        Numeric(12, 2),
        nullable=True,
        comment="Hours allocated to New Business Development activities.",
    )
    hol: Mapped[Decimal | None] = mapped_column(
        Numeric(12, 2),
        nullable=True,
        comment="Holiday hours recorded during the period.",
    )
    pto: Mapped[Decimal | None] = mapped_column(
        Numeric(12, 2),
        nullable=True,
        comment="Paid Time Off hours.",
    )
    au_training: Mapped[Decimal | None] = mapped_column(
        Numeric(12, 2),
        nullable=True,
        comment="Hours spent on training and learning activities.",
    )
    opp: Mapped[Decimal | None] = mapped_column(
        Numeric(12, 2),
        nullable=True,
        comment="Hours allocated to opportunity pursuits or proposals.",
    )
    nap: Mapped[Decimal | None] = mapped_column(
        Numeric(12, 2),
        nullable=True,
        comment="Non-Available Productive hours.",
    )
    avail_ex_nap_bd_training_hol_pto: Mapped[Decimal | None] = mapped_column(
        Numeric(12, 2),
        nullable=True,
        comment=(
            "Available hours excluding NAP, Business Development, Training, "
            "Holiday, and PTO activities."
        ),
    )
    avail_ex_chgbl_hol_pto: Mapped[Decimal | None] = mapped_column(
        Numeric(12, 2),
        nullable=True,
        comment="Available hours excluding chargeable work, holidays, and PTO.",
    )
    avail_per_ex_nap_bd_training_hol_pto: Mapped[Decimal | None] = mapped_column(
        Numeric(12, 4),
        nullable=True,
        comment=(
            "Availability percentage of genuinely deployable capacity, excluding "
            "NAP, business development, training, holidays and PTO. Stored as a "
            "FRACTION on a 0.0-1.0 scale (e.g. 0.75 means 75%), NOT 0-100. Bench "
            "population is defined by avail_slab_ex_nap_bd_training_hol_pto, not "
            "this percentage alone."
        ),
    )
    avail_per_ex_chgbl_hol_pto: Mapped[Decimal | None] = mapped_column(
        Numeric(12, 4),
        nullable=True,
        comment=(
            "Availability percentage excluding chargeable work, holidays, and PTO. "
            "Stored as a FRACTION on a 0.0-1.0 scale (e.g. 0.75 means 75%), NOT "
            "0-100. Do NOT use this to define bench because it counts employees "
            "fully occupied by NAP, business development, training or leave as "
            "available. Use avail_slab_ex_nap_bd_training_hol_pto = 'Equal or "
            "Greater than 75%' for bench."
        ),
    )
    avail_slab_ex_nap_bd_training_hol_pto: Mapped[str | None] = mapped_column(
        String(200),
        nullable=True,
        comment=(
            "Availability classification bucket for genuinely deployable capacity "
            "(excludes NAP, business development, training, holidays and PTO). "
            "Values: 'Equal or Greater than 75%', 'Less than 75%', 'Less than "
            "50%', 'Less than 25%'. AUTHORITATIVE BENCH FLAG: filter "
            "avail_slab_ex_nap_bd_training_hol_pto = 'Equal or Greater than 75%' "
            "for bench count/FTE. Bench count = COUNT(DISTINCT employee_id) with "
            "fte_availability >= 0; bench FTE = SUM(fte_availability)."
        ),
    )
    avail_slab_ex_chgbl_hol_pto: Mapped[str | None] = mapped_column(
        String(200),
        nullable=True,
        comment=(
            "Categorized availability bucket excluding ONLY chargeable work, "
            "holidays and PTO. Values: 'Equal or Greater than 75%', 'Less than "
            "50%', 'Less than 25%'. Do NOT use this column to define bench: because "
            "it excludes only chargeable/holiday/PTO, it also flags employees who "
            "are fully consumed by NAP, business development, training or leave and "
            "therefore have zero deployable capacity (fte_availability = 0). Using "
            "it inflates bench FTE relative to bench headcount. Use "
            "avail_slab_ex_nap_bd_training_hol_pto for the bench definition instead."
        ),
    )
    fte_availability: Mapped[Decimal | None] = mapped_column(
        Numeric(12, 4),
        nullable=True,
        comment=(
            "Available Full-Time Equivalent (FTE) spare capacity for the employee "
            "at this snapshot. Computed as avail_ex_nap_bd_training_hol_pto / base. "
            "Bench FTE = SUM(fte_availability) (plain SUM, no cast). Bench headcount "
            "uses the nap/BD/hol/pto slab >= 75% and counts each employee with "
            "fte_availability >= 0 as one person (fte 0.0-1.0 = one head)."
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
            "within Data & Analytics, capabilities could include Data Engineering, "
            "Business Intelligence, etc. Provides detailed skill categorization."
        ),
    )
    date_1: Mapped[date | None] = mapped_column(
        Date,
        nullable=True,
        comment="Reporting or snapshot date.",
    )
    avail_c_sort: Mapped[int | None] = mapped_column(
        Integer,
        nullable=True,
        comment="Sort order used for chargeable availability categories.",
    )
    avail_n_sort: Mapped[int | None] = mapped_column(
        Integer,
        nullable=True,
        comment="Sort order used for non-chargeable availability categories.",
    )
    merged: Mapped[str | None] = mapped_column(
        String(200),
        nullable=True,
        comment="Concatenated field used for reporting and grouping.",
    )
    us_uk_kdn_category: Mapped[str | None] = mapped_column(
        String(200),
        nullable=True,
        comment="Regional classification category used for reporting.",
    )
    primary_skill: Mapped[str | None] = mapped_column(
        String(200),
        nullable=True,
        comment=(
            "Authoritative employee skill label for text-to-SQL skill/skillset "
            "questions. Use after DISTINCT ON (employee_id) ... ORDER BY date_1 "
            "DESC; normalize with TRIM(REPLACE(primary_skill, NBSP, space)). Do "
            "not use forecast.primary_skill for grouping."
        ),
    )
    email_id: Mapped[str | None] = mapped_column(
        String(200),
        nullable=True,
        comment="Official employee email address.",
    )
    bench_historic_weeks_75_1: Mapped[int | None] = mapped_column(
        Integer,
        nullable=True,
        comment="Historical count of weeks with availability greater than 75%.",
    )
    lead: Mapped[str | None] = mapped_column(
        String(200),
        nullable=True,
        comment=(
            "Manager or capability lead associated with the employee. USE THIS "
            "COLUMN as the 'capability lead' for any bench question - do NOT join "
            "forecast.mapping.capability_lead for bench results. Fully populated "
            "for on-bench rows."
        ),
    )
    service_community: Mapped[str | None] = mapped_column(
        String(200),
        nullable=True,
        comment=(
            "Service line, practice, or community assignment. Read this directly "
            "for bench service-community grouping - do NOT source service_community "
            "from a forecast.mapping join for bench questions (that creates a "
            "spurious NULL/'None' group). Fully populated for on-bench rows."
        ),
    )
    geo_emp_id: Mapped[str | None] = mapped_column(
        String(200),
        nullable=True,
        comment="Composite key combining geography and employee identifier.",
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
        comment="Level-1 organizational or service hierarchy.",
    )
    others: Mapped[str | None] = mapped_column(
        String(200),
        nullable=True,
        comment="Additional classifications or attributes not covered by standard fields.",
    )


class BenchAgeing(Base):
    __tablename__ = "bench_ageing"
    __table_args__ = {"comment": BENCH_AGEING_TABLE_COMMENT, "schema": "bench"}

    employee_id: Mapped[str] = mapped_column(
        String(200),
        primary_key=True,
        nullable=False,
        comment="Unique identifier assigned to each employee.",
    )
    cost_center: Mapped[str] = mapped_column(
        String(200),
        primary_key=True,
        nullable=False,
        comment="Internal organizational unit or business function to which the employee is assigned. Determines where the employee's costs and accountability are mapped.",
    )
    geo: Mapped[str] = mapped_column(
        String(200),
        primary_key=True,
        nullable=False,
        comment="Geography of the employee.",
    )
    week_starts_on: Mapped[date] = mapped_column(
        Date,
        primary_key=True,
        nullable=False,
        comment="Week start date (Monday of the week). Each row is one employee for one week; used to build bench ageing over time.",
    )
    ind_id: Mapped[int | None] = mapped_column(
        Integer,
        nullable=True,
        comment="Internal index. Sequential ID for this record.",
    )
    hours_1: Mapped[Decimal | None] = mapped_column(
        Numeric(12, 2),
        nullable=True,
        comment="Available (spare capacity) hours for the employee in that week.",
    )
    employee_name: Mapped[str | None] = mapped_column(
        String(200),
        nullable=True,
        comment="Name of the employee.",
    )
    source: Mapped[str | None] = mapped_column(
        String(200),
        nullable=True,
        comment="Employee origin: where the employee is sourced from (e.g. KGS, US, Contractor).",
    )
    employee_type: Mapped[str | None] = mapped_column(
        String(200),
        nullable=True,
        comment="Employment category (e.g., Full Time, Contractor, Borrowed).",
    )
    job_level: Mapped[str | None] = mapped_column(
        String(200),
        nullable=True,
        comment="Employee seniority or designation within the organizational hierarchy (e.g. Analyst, Consultant, Manager).",
    )
    location: Mapped[str | None] = mapped_column(
        String(200),
        nullable=True,
        comment="Employee's physical office or work location.",
    )
    primary_skill: Mapped[str | None] = mapped_column(
        String(200),
        nullable=True,
        comment="Employee's main technical skill or primary expertise (e.g. SAP MM, Python, AWS).",
    )
    employee_status: Mapped[str | None] = mapped_column(
        String(200),
        nullable=True,
        comment="Current employment status of the employee (e.g. Active, On Leave, Inactive).",
    )
    slab: Mapped[str | None] = mapped_column(
        String(200),
        nullable=True,
        comment="Bench age bracket describing how long the employee has been on bench. Values: 1-4 weeks, 5-12 weeks, 13-26 weeks, 26+ weeks.",
    )
    email_id: Mapped[str | None] = mapped_column(
        String(200),
        nullable=True,
        comment="Official employee email address.",
    )
    lead: Mapped[str | None] = mapped_column(
        String(200),
        nullable=True,
        comment="Manager or capability lead responsible for the employee.",
    )
    capability_cluster: Mapped[str | None] = mapped_column(
        String(200),
        nullable=True,
        comment="High-level grouping of related capabilities or skill domains (e.g. SAP Services). Used for strategic workforce planning.",
    )
    capability: Mapped[str | None] = mapped_column(
        String(200),
        nullable=True,
        comment="More granular classification within a capability cluster (e.g. SAP ECC). Provides detailed skill categorization.",
    )
    service_community: Mapped[str | None] = mapped_column(
        String(200),
        nullable=True,
        comment="Service line, practice or sub-category assignment (e.g. SAP Implementation).",
    )
    d3: Mapped[date | None] = mapped_column(
        Date,
        nullable=True,
        comment="Tracking date; reference date used for the ageing calculation.",
    )
    bench_future_weeks_75_1: Mapped[int | None] = mapped_column(
        Integer,
        nullable=True,
        comment="FORECAST: projected number of additional weeks the employee is expected to remain on bench (availability >= 75%).",
    )
    hist_wks_count_75_1: Mapped[int | None] = mapped_column(
        Integer,
        nullable=True,
        comment="ACTUAL: total number of weeks the employee has historically been on bench (availability >= 75%).",
    )
    futr_wks_count_75_1: Mapped[int | None] = mapped_column(
        Integer,
        nullable=True,
        comment="FORECAST: expected number of future weeks on bench (availability >= 75%).",
    )
    weeks_slab_future_1: Mapped[str | None] = mapped_column(
        String(200),
        nullable=True,
        comment="Forecasted (future) ageing bracket, e.g. 1-4 weeks, 5-12 weeks, 13-26 weeks, 26+ weeks.",
    )
    weeks_slab_historic_1: Mapped[str | None] = mapped_column(
        String(200),
        nullable=True,
        comment="Historical (past) ageing bracket based on weeks already spent on bench, e.g. 13-26 weeks, 26+ weeks. KEY COLUMN FOR ANALYSIS of bench ageing.",
    )
    history_slab_sort: Mapped[int | None] = mapped_column(
        Integer,
        nullable=True,
        comment="Sort order used for the historical ageing slab in reports.",
    )
    future_slab_sort: Mapped[int | None] = mapped_column(
        Integer,
        nullable=True,
        comment="Sort order used for the future ageing slab in reports.",
    )
    fte_availability: Mapped[Decimal | None] = mapped_column(
        Numeric(12, 4),
        nullable=True,
        comment="Available Full-Time Equivalent (FTE) spare capacity on a 0.0-1.0 scale (e.g. 0.70 = 0.7 FTE).",
    )
    avail_per_ex_nap_bd_training_hol_pto: Mapped[Decimal | None] = mapped_column(
        Numeric(12, 4),
        nullable=True,
        comment="Availability percentage of base capacity excluding NAP, business development, training, holidays and PTO. Stored as a FRACTION on a 0.0-1.0 scale (e.g. 0.70 = 70%), NOT 0-100.",
    )
    employee_id_1: Mapped[str | None] = mapped_column(
        String(200),
        nullable=True,
        comment="Duplicate of employee_id, kept for join purposes.",
    )
    bench_historic_weeks_75_1: Mapped[int | None] = mapped_column(
        Integer,
        nullable=True,
        comment="Weeks on bench (duplicate of hist_wks_count_75_1, field 22): historical count of weeks with availability >= 75%.",
    )
    l0: Mapped[str | None] = mapped_column(
        String(200),
        nullable=True,
        comment="Level-0 (top) organizational grouping, e.g. SAP Services.",
    )
    l1: Mapped[str | None] = mapped_column(
        String(200),
        nullable=True,
        comment="Level-1 (sub) organizational or service hierarchy, e.g. SAP Implementation.",
    )


class BenchTrending(Base):
    __tablename__ = "bench_trending"
    __table_args__ = {"comment": BENCH_TRENDING_TABLE_COMMENT, "schema": "bench"}

    employee_id: Mapped[str] = mapped_column(
        String(200),
        primary_key=True,
        nullable=False,
        comment="Unique identifier assigned to each employee.",
    )
    cost_center: Mapped[str] = mapped_column(
        String(200),
        primary_key=True,
        nullable=False,
        comment="Internal organizational unit or business function to which the employee is assigned.",
    )
    geo: Mapped[str] = mapped_column(
        String(200),
        primary_key=True,
        nullable=False,
        comment="Geography of the employee.",
    )
    file_date: Mapped[date] = mapped_column(
        Date,
        primary_key=True,
        nullable=False,
        comment="Report date of the monthly snapshot (end of month). Each month's bench snapshot is archived with its own file_date, enabling trend analysis over time.",
    )
    employee_name: Mapped[str | None] = mapped_column(
        String(200),
        nullable=True,
        comment="Name of the employee.",
    )
    job_level: Mapped[str | None] = mapped_column(
        String(200),
        nullable=True,
        comment="Employee seniority or designation within the organizational hierarchy (e.g. Analyst, Consultant, Manager).",
    )
    employee_type: Mapped[str | None] = mapped_column(
        String(200),
        nullable=True,
        comment="Employment category / type of engagement (e.g. Full-time, Contractor).",
    )
    fte_availability: Mapped[Decimal | None] = mapped_column(
        Numeric(12, 4),
        nullable=True,
        comment="Available Full-Time Equivalent (FTE) spare capacity on a 0.0-1.0 scale (e.g. 0.75).",
    )
    location: Mapped[str | None] = mapped_column(
        String(200),
        nullable=True,
        comment="Employee's physical office or work location.",
    )
    availability_per: Mapped[Decimal | None] = mapped_column(
        Numeric(12, 2),
        nullable=True,
        comment="Availability percentage of the employee, stored in PERCENTAGE format on a 0-100 scale (e.g. 75.0 = 75%). Note: unlike the fraction-based availability columns elsewhere, this is NOT 0.0-1.0.",
    )
    primary_skill: Mapped[str | None] = mapped_column(
        String(200),
        nullable=True,
        comment="Employee's main technical skill or primary expertise (e.g. AWS, Splunk, Python).",
    )
    bench_ageing_in_wks: Mapped[int | None] = mapped_column(
        Integer,
        nullable=True,
        comment="Bench age in weeks: how many weeks the employee has been on bench.",
    )
    rm_comments: Mapped[str | None] = mapped_column(
        String(200),
        nullable=True,
        comment="Resource manager notes: observations and action items about the employee (e.g. \"Project ended, available for new work\").",
    )
    client_geo: Mapped[str | None] = mapped_column(
        String(200),
        nullable=True,
        comment="Client location needed: geographic need or preference for the employee's next assignment (e.g. US-West, India, US-East).",
    )
    em_name: Mapped[str | None] = mapped_column(
        String(200),
        nullable=True,
        comment="Name of the Engagement Manager.",
    )
    merged: Mapped[str | None] = mapped_column(
        String(200),
        nullable=True,
        comment="Merged ID: identifier for merged records.",
    )
    reasons: Mapped[str | None] = mapped_column(
        String(200),
        nullable=True,
        comment="Root cause of the bench status: why the employee is on bench (e.g. \"Project ended early\").",
    )
    status1: Mapped[str | None] = mapped_column(
        String(200),
        nullable=True,
        comment="Detailed staffing status (e.g. \"On Bench\", \"Partial Bench\", \"Allocated\").",
    )
    status: Mapped[str | None] = mapped_column(
        String(200),
        nullable=True,
        comment="Simplified status flag (e.g. \"Available for Assignment\", \"Bench\").",
    )
    capability_cluster: Mapped[str | None] = mapped_column(
        String(200),
        nullable=True,
        comment="High-level grouping of related capabilities or skill domains (e.g. Cloud Engineering). Used for strategic workforce planning.",
    )
    capability: Mapped[str | None] = mapped_column(
        String(200),
        nullable=True,
        comment="More granular classification within a capability cluster (e.g. AWS Migration).",
    )
    capability_lead: Mapped[str | None] = mapped_column(
        String(200),
        nullable=True,
        comment="Lead / manager who owns the employee's skill domain (capability).",
    )
    l0: Mapped[str | None] = mapped_column(
        String(200),
        nullable=True,
        comment="Level-0 (top) organizational grouping (e.g. Cloud Engineering).",
    )
    l1: Mapped[str | None] = mapped_column(
        String(200),
        nullable=True,
        comment="Level-1 (sub) organizational grouping (e.g. Cloud Architecture).",
    )
    bucket: Mapped[str | None] = mapped_column(
        String(200),
        nullable=True,
        comment="Bench bucket / availability category (e.g. \"Fully Available\", \"Mostly Available\").",
    )
    service_community: Mapped[str | None] = mapped_column(
        String(200),
        nullable=True,
        comment="Service line, practice or sub-category assignment (e.g. Cloud Platform).",
    )
    lead: Mapped[str | None] = mapped_column(
        String(200),
        nullable=True,
        comment="Manager responsible for the employee.",
    )


class BenchBreakUpMapping(Base):
    __tablename__ = "bench_break_up_mapping"
    __table_args__ = {"comment": BENCH_BREAK_UP_MAPPING_TABLE_COMMENT, "schema": "bench"}

    employee_id: Mapped[str] = mapped_column(
        String(200),
        primary_key=True,
        nullable=False,
        comment="Unique identifier assigned to each employee.",
    )
    cost_center: Mapped[str] = mapped_column(
        String(200),
        primary_key=True,
        nullable=False,
        comment="Internal organizational unit or business function to which the employee is assigned (e.g. SAP Services).",
    )
    geo: Mapped[str] = mapped_column(
        String(200),
        primary_key=True,
        nullable=False,
        comment="Geography of the employee (e.g. UK).",
    )
    file_date: Mapped[date | None] = mapped_column(
        Date,
        nullable=True,
        comment="Report date: when this record was created or updated.",
    )
    employee_name: Mapped[str | None] = mapped_column(
        String(200),
        nullable=True,
        comment="Name of the employee, for identification.",
    )
    job_level: Mapped[str | None] = mapped_column(
        String(200),
        nullable=True,
        comment="Employee seniority or designation within the organizational hierarchy (e.g. Analyst, Consultant).",
    )
    employee_type: Mapped[str | None] = mapped_column(
        String(200),
        nullable=True,
        comment="Employment category / type of engagement (e.g. Full-time, Contractor).",
    )
    fte_availability: Mapped[Decimal | None] = mapped_column(
        Numeric(12, 4),
        nullable=True,
        comment="Available Full-Time Equivalent (FTE) spare capacity on a 0.0-1.0 scale (e.g. 0.70).",
    )
    location: Mapped[str | None] = mapped_column(
        String(200),
        nullable=True,
        comment="Employee's current work location (e.g. London).",
    )
    availability_per: Mapped[Decimal | None] = mapped_column(
        Numeric(12, 2),
        nullable=True,
        comment="Availability percentage of the employee, stored in PERCENTAGE format on a 0-100 scale (e.g. 70.0 = 70%). Note: NOT a 0.0-1.0 fraction.",
    )
    primary_skill: Mapped[str | None] = mapped_column(
        String(200),
        nullable=True,
        comment="Employee's main technical skill or primary expertise (e.g. SAP MM, Python, AWS).",
    )
    bench_ageing_in_wks: Mapped[int | None] = mapped_column(
        Integer,
        nullable=True,
        comment="Bench age in weeks: duration of bench, i.e. how many weeks the employee has been on bench.",
    )
    rm_comments: Mapped[str | None] = mapped_column(
        String(200),
        nullable=True,
        comment="CRITICAL: resource manager notes with deployment hints, constraints and skills summary (e.g. \"Skills: SAP MM, available after Q1. Prefers London-based role.\"). Primary free-text source for matching bench employees to opportunities.",
    )
    client_geo: Mapped[str | None] = mapped_column(
        String(200),
        nullable=True,
        comment="Client location needed: geographic preference for the employee's next assignment (e.g. US-East, India, UK).",
    )
    em_name: Mapped[str | None] = mapped_column(
        String(200),
        nullable=True,
        comment="Name of the Engagement Manager.",
    )
    merged: Mapped[str | None] = mapped_column(
        String(200),
        nullable=True,
        comment="Merged ID: identifier for merged records.",
    )
    reasons: Mapped[str | None] = mapped_column(
        String(200),
        nullable=True,
        comment="Root cause of the bench status: why the employee is on bench (e.g. \"Project completion\", \"Skill shortage in current market\").",
    )
    status1: Mapped[str | None] = mapped_column(
        String(200),
        nullable=True,
        comment="Detailed staffing status (e.g. \"On Bench\", \"Looking for Assignment\").",
    )
    status: Mapped[str | None] = mapped_column(
        String(200),
        nullable=True,
        comment="KEY STATUS: deployment readiness (e.g. \"Open for Assignment\", \"Bench\").",
    )
    capability_cluster: Mapped[str | None] = mapped_column(
        String(200),
        nullable=True,
        comment="High-level grouping of related capabilities or skill domains (e.g. SAP Services). Used for strategic workforce planning.",
    )
    capability: Mapped[str | None] = mapped_column(
        String(200),
        nullable=True,
        comment="More granular classification within a capability cluster (e.g. SAP ECC).",
    )
    capability_lead: Mapped[str | None] = mapped_column(
        String(200),
        nullable=True,
        comment="Skill lead who owns the employee's skill domain (capability).",
    )
    l0: Mapped[str | None] = mapped_column(
        String(200),
        nullable=True,
        comment="Level-0 (top) organizational grouping (e.g. SAP Services).",
    )
    l1: Mapped[str | None] = mapped_column(
        String(200),
        nullable=True,
        comment="Level-1 (sub) organizational grouping (e.g. SAP Implementation).",
    )
    bucket: Mapped[str | None] = mapped_column(
        String(200),
        nullable=True,
        comment="Bench category (e.g. \"Long-term bench\", \"Short-term bench\").",
    )
    service_community: Mapped[str | None] = mapped_column(
        String(200),
        nullable=True,
        comment="Service line, practice or sub-category assignment (e.g. SAP Implementation).",
    )
    lead: Mapped[str | None] = mapped_column(
        String(200),
        nullable=True,
        comment="Manager responsible for the employee.",
    )
