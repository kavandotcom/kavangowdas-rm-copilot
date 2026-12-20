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
