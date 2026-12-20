from datetime import date
from decimal import Decimal

from sqlalchemy import Date, Integer, Numeric, String
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base

SCHEMA = "forecast_actuals_geo_hc"

ALL_GEO_FORECAST_FINAL_TABLE_COMMENT = (
    "Monthly employee utilization forecast for 5 months (the current month plus "
    "the next 4 months). Each record represents one employee for one month and "
    "holds forecast capacity (base), billable hours (chargeable), non-billable "
    "approved project hours (nap), pre-sales hours (proforma) and FTE, together "
    "with the employee's geography, cost center, capability and organizational "
    "hierarchy. Utilization = chargeable / base. Refreshed monthly with the "
    "latest forecast; used for utilization forecasting, capacity planning and "
    "spotting potential future bench."
)


ALL_GEO_FORECAST_FINAL_AF_TABLE_COMMENT = (
    "Combined actual + forecast view of monthly employee allocation, with a "
    "detailed breakdown of chargeable, NAP, pro-forma (pre-sales) and available "
    "hours. Instead of querying all_geo_forecast_final (forecast data) and a "
    "separate actuals table, this table combines both for simpler reporting: "
    "past months hold actual allocation (historical data) and the current and "
    "future months hold forecast allocation (planning data). Each month's "
    "records are loaded with an auto-incrementing id."
)


CY_PLAN_TABLE_COMMENT = (
    "Current-year (CY) planning and year-to-date (YTD) tracking table. Holds the "
    "annual plan with YTD actuals and utilization targets per employee per month: "
    "current-month chargeable, NAP, business development and available hours, "
    "Jan-Dec YTD chargeable / non-chargeable / total hours, the hours used in the "
    "utilization calculation, and the planned target utilization level. "
    "Planning = target_util_level (e.g. 0.80 = 80% target utilization); tracking "
    "= YTD utilization = total_chbl / total_hours. Updated monthly with the new "
    "month's data."
)


MAPPING_TABLE_COMMENT = (
    "Organizational structure master: maps each geography and cost center to its "
    "group, capability hierarchy (capability cluster, capability, service "
    "community), skill, capability lead and L0/L1 organizational levels. Used to "
    "look up where an employee sits in the org when hiring/assigning and to roll "
    "up forecasts and bench reporting by org structure. Refreshed quarterly when "
    "the organization changes."
)


class AllGeoForecastFinal(Base):
    __tablename__ = "all_geo_forecast_final"
    __table_args__ = {"comment": ALL_GEO_FORECAST_FINAL_TABLE_COMMENT, "schema": SCHEMA}

    employee_id: Mapped[str] = mapped_column(
        String(200),
        primary_key=True,
        nullable=False,
        comment="Unique identifier assigned to each employee.",
    )
    month_starts_on: Mapped[date] = mapped_column(
        Date,
        primary_key=True,
        nullable=False,
        comment="Month start date: first day of the forecast month (e.g. 2024-12-01). One row per employee per month.",
    )
    employee_name: Mapped[str | None] = mapped_column(
        String(200),
        nullable=True,
        comment="Name of the employee.",
    )
    geo: Mapped[str | None] = mapped_column(
        String(200),
        nullable=True,
        comment="Geography of the employee (e.g. KGS, US, UK).",
    )
    job_level: Mapped[str | None] = mapped_column(
        String(200),
        nullable=True,
        comment="Employee seniority or designation within the organizational hierarchy (e.g. Analyst, Consultant, Manager).",
    )
    employee_type: Mapped[str | None] = mapped_column(
        String(200),
        nullable=True,
        comment="Employment category / type of engagement (e.g. Full-time, Borrowed, Contractor).",
    )
    cost_center: Mapped[str | None] = mapped_column(
        String(200),
        nullable=True,
        comment="Business unit to which the employee's cost is allocated (e.g. Consulting Engineering, Cloud Engineering).",
    )
    source: Mapped[str | None] = mapped_column(
        String(200),
        nullable=True,
        comment="Employee origin: where the resource comes from (e.g. KGS, US, Contractor).",
    )
    proforma: Mapped[Decimal | None] = mapped_column(
        Numeric(12, 2),
        nullable=True,
        comment="Forecast pre-sales hours: hours on proposals / pre-sales activities in the month.",
    )
    nap: Mapped[Decimal | None] = mapped_column(
        Numeric(12, 2),
        nullable=True,
        comment="Forecast NAP hours: non-billable approved project hours in the month.",
    )
    base: Mapped[Decimal | None] = mapped_column(
        Numeric(12, 2),
        nullable=True,
        comment="Total capacity: available working hours for the month (net working days x standard hours per day).",
    )
    chargeable: Mapped[Decimal | None] = mapped_column(
        Numeric(12, 2),
        nullable=True,
        comment="KEY: forecast billable hours for the month, i.e. hours charged to the customer. Utilization = chargeable / base.",
    )
    fte: Mapped[Decimal | None] = mapped_column(
        Numeric(12, 4),
        nullable=True,
        comment="Full-time equivalent (1.0 = full-time, 0.5 = half-time).",
    )
    capability_cluster: Mapped[str | None] = mapped_column(
        String(200),
        nullable=True,
        comment="High-level grouping of related capabilities or skill domains (e.g. Data & Analytics). Used for strategic workforce planning.",
    )
    capability: Mapped[str | None] = mapped_column(
        String(200),
        nullable=True,
        comment="More granular classification within a capability cluster (e.g. Data Engineering).",
    )
    l0: Mapped[str | None] = mapped_column(
        String(200),
        nullable=True,
        comment="Level-0 (top) organizational grouping (e.g. Data & Analytics).",
    )
    l1: Mapped[str | None] = mapped_column(
        String(200),
        nullable=True,
        comment="Level-1 (sub) organizational grouping (e.g. Data Engineering).",
    )
    email_id: Mapped[str | None] = mapped_column(
        String(200),
        nullable=True,
        comment="Official employee email address.",
    )
    employee_status: Mapped[str | None] = mapped_column(
        String(200),
        nullable=True,
        comment="Current employment status (e.g. Active, On Leave).",
    )
    primary_skill: Mapped[str | None] = mapped_column(
        String(200),
        nullable=True,
        comment="Employee's main technical skill or primary expertise (e.g. Python, Spark).",
    )
    lead: Mapped[str | None] = mapped_column(
        String(200),
        nullable=True,
        comment="Manager responsible for the employee.",
    )
    service_community: Mapped[str | None] = mapped_column(
        String(200),
        nullable=True,
        comment="Service line, practice or sub-category assignment (e.g. Real-time Analytics).",
    )
    geo_emp_id: Mapped[str | None] = mapped_column(
        String(200),
        nullable=True,
        comment="Composite identifier: geography-prefixed employee ID (e.g. KGS-EMP12345).",
    )
    l0_1: Mapped[str | None] = mapped_column(
        String(200),
        nullable=True,
        comment="Duplicate of l0 (Level 0), kept for redundancy.",
    )
    l1_1: Mapped[str | None] = mapped_column(
        String(200),
        nullable=True,
        comment="Duplicate of l1 (Level 1), kept for redundancy.",
    )
    ytd_actual_util_per: Mapped[str | None] = mapped_column(
        String(200),
        nullable=True,
        comment="KEY: year-to-date actual utilization rate, stored as a STRING (e.g. '0.80' = 80%). Cast to numeric before doing arithmetic.",
    )
    ind_id: Mapped[str | None] = mapped_column(
        String(200),
        nullable=True,
        comment="Internal ID: reference identifier for the record.",
    )
    merged: Mapped[str | None] = mapped_column(
        String(200),
        nullable=True,
        comment="Merged ID: identifier for merged records.",
    )


class AllGeoForecastFinalAF(Base):
    __tablename__ = "all_geo_forecast_final_a_f"
    __table_args__ = {"comment": ALL_GEO_FORECAST_FINAL_AF_TABLE_COMMENT, "schema": SCHEMA}

    id: Mapped[int] = mapped_column(
        Integer,
        primary_key=True,
        autoincrement=True,
        nullable=False,
        comment="Auto-increment surrogate key; unique identifier of the record.",
    )
    chargeable: Mapped[Decimal | None] = mapped_column(
        Numeric(12, 2),
        nullable=True,
        comment="Billable hours: hours charged to the customer (actual for past months, forecast for current/future months).",
    )
    nap: Mapped[Decimal | None] = mapped_column(
        Numeric(12, 2),
        nullable=True,
        comment="NAP hours: non-billable approved project hours.",
    )
    proforma: Mapped[Decimal | None] = mapped_column(
        Numeric(12, 2),
        nullable=True,
        comment="Pro-forma hours: proposal / pre-sales activity hours.",
    )
    base: Mapped[Decimal | None] = mapped_column(
        Numeric(12, 2),
        nullable=True,
        comment="Total capacity: available working hours for the month.",
    )
    month_starts_on: Mapped[date | None] = mapped_column(
        Date,
        nullable=True,
        comment="Month start date: first day of the reporting month.",
    )
    employee_id: Mapped[str | None] = mapped_column(
        String(200),
        nullable=True,
        comment="Unique identifier assigned to each employee.",
    )
    employee_name: Mapped[str | None] = mapped_column(
        String(200),
        nullable=True,
        comment="Name of the employee.",
    )
    ind_id: Mapped[str | None] = mapped_column(
        String(200),
        nullable=True,
        comment="Internal ID: reference identifier for the record.",
    )
    cost_center: Mapped[str | None] = mapped_column(
        String(200),
        nullable=True,
        comment="Business unit to which the employee's cost is allocated (e.g. Consulting Engineering).",
    )
    source: Mapped[str | None] = mapped_column(
        String(200),
        nullable=True,
        comment="Employee origin: where the resource comes from (e.g. KGS, US, Contractor).",
    )
    employee_status: Mapped[str | None] = mapped_column(
        String(200),
        nullable=True,
        comment="Current employment status (e.g. Active, On Leave).",
    )
    fte: Mapped[Decimal | None] = mapped_column(
        Numeric(12, 4),
        nullable=True,
        comment="Full-time equivalent (1.0 = full-time).",
    )
    primary_skill: Mapped[str | None] = mapped_column(
        String(200),
        nullable=True,
        comment="Employee's main technical skill or primary expertise (e.g. Python, SAP MM).",
    )
    avbl_hours: Mapped[Decimal | None] = mapped_column(
        Numeric(12, 2),
        nullable=True,
        comment="Available hours: spare capacity for the month.",
    )
    geo: Mapped[str | None] = mapped_column(
        String(200),
        nullable=True,
        comment="Geography of the employee (e.g. KGS, US).",
    )
    employee_type: Mapped[str | None] = mapped_column(
        String(200),
        nullable=True,
        comment="Employment category / type of engagement (e.g. Full-time, Contractor).",
    )
    job_level: Mapped[str | None] = mapped_column(
        String(200),
        nullable=True,
        comment="Employee seniority or designation within the organizational hierarchy (e.g. Analyst, Consultant).",
    )
    capability_cluster: Mapped[str | None] = mapped_column(
        String(200),
        nullable=True,
        comment="High-level grouping of related capabilities or skill domains (e.g. Data & Analytics).",
    )
    capability: Mapped[str | None] = mapped_column(
        String(200),
        nullable=True,
        comment="More granular classification within a capability cluster (e.g. Data Engineering).",
    )
    service_community: Mapped[str | None] = mapped_column(
        String(200),
        nullable=True,
        comment="Service line, practice or sub-category assignment (e.g. Real-time Analytics).",
    )
    chbl_hours: Mapped[str | None] = mapped_column(
        String(200),
        nullable=True,
        comment="Chargeable hours summary: free-text description field (e.g. \"Chargeable: 128, Available: 13\"). Use chargeable / avbl_hours for numeric values.",
    )
    lead: Mapped[str | None] = mapped_column(
        String(200),
        nullable=True,
        comment="Manager responsible for the employee.",
    )
    l0: Mapped[str | None] = mapped_column(
        String(200),
        nullable=True,
        comment="Level-0 (top) organizational grouping (e.g. Data & Analytics).",
    )
    l1: Mapped[str | None] = mapped_column(
        String(200),
        nullable=True,
        comment="Level-1 (sub) organizational grouping (e.g. Data Engineering).",
    )
    start_date: Mapped[date | None] = mapped_column(
        Date,
        nullable=True,
        comment="Employee start (hire) date.",
    )
    employee_group: Mapped[str | None] = mapped_column(
        String(200),
        nullable=True,
        comment="Employee classification / grouping category (e.g. India_Onshore, US_Onshore).",
    )
    actual_hours: Mapped[str | None] = mapped_column(
        String(200),
        nullable=True,
        comment="Actual allocation summary: actual chargeable hours stored as a STRING (e.g. \"128.00\"). Cast to numeric before doing arithmetic.",
    )


class CYPlan(Base):
    __tablename__ = "cy_plan"
    __table_args__ = {"comment": CY_PLAN_TABLE_COMMENT, "schema": SCHEMA}

    employee_id: Mapped[str] = mapped_column(
        String(200),
        primary_key=True,
        nullable=False,
        comment="Unique identifier assigned to each employee.",
    )
    month_starts_on: Mapped[date | None] = mapped_column(
        Date,
        nullable=True,
        comment="Month start date: first day of the month (e.g. 2024-12-01).",
    )
    category: Mapped[str | None] = mapped_column(
        String(200),
        nullable=True,
        comment="Record category / type of record (e.g. Chargeable, NAP, Forecast).",
    )
    month: Mapped[str] = mapped_column(
        String(200),
        primary_key=True,
        nullable=False,
        comment="Human-readable month string (e.g. \"December 2024\").",
    )
    usid: Mapped[str | None] = mapped_column(
        String(200),
        nullable=True,
        comment="US employee ID: identifier for US employees.",
    )
    ukid: Mapped[str | None] = mapped_column(
        String(200),
        nullable=True,
        comment="UK employee ID: identifier for UK employees.",
    )
    us_level: Mapped[str | None] = mapped_column(
        String(200),
        nullable=True,
        comment="US organizational level of the employee (e.g. L2, L3).",
    )
    position: Mapped[str] = mapped_column(
        String(200),
        primary_key=True,
        nullable=False,
        comment="Job title / role (e.g. Consultant, Manager, Analyst).",
    )
    full_name: Mapped[str | None] = mapped_column(
        String(200),
        nullable=True,
        comment="Full name of the employee.",
    )
    chbl: Mapped[Decimal | None] = mapped_column(
        Numeric(12, 2),
        nullable=True,
        comment="Chargeable hours for the current month (current month billable hours).",
    )
    du_ndu: Mapped[str | None] = mapped_column(
        String(200),
        nullable=True,
        comment="Delivery Unit / Non-Delivery Unit classification (DU, Non-DU).",
    )
    nap: Mapped[Decimal | None] = mapped_column(
        Numeric(12, 2),
        nullable=True,
        comment="Current month NAP (non-billable approved project) hours.",
    )
    bd: Mapped[Decimal | None] = mapped_column(
        Numeric(12, 2),
        nullable=True,
        comment="Current month business development hours.",
    )
    avbl: Mapped[Decimal | None] = mapped_column(
        Numeric(12, 2),
        nullable=True,
        comment="Current month available hours (spare capacity).",
    )
    total_chbl: Mapped[Decimal | None] = mapped_column(
        Numeric(12, 2),
        nullable=True,
        comment="KEY: YTD chargeable total: Jan-Dec total chargeable hours.",
    )
    total_non_chbl: Mapped[Decimal | None] = mapped_column(
        Numeric(12, 2),
        nullable=True,
        comment="KEY: YTD non-chargeable total: Jan-Dec total NAP, BD and training hours.",
    )
    total_hours: Mapped[Decimal | None] = mapped_column(
        Numeric(12, 2),
        nullable=True,
        comment="KEY: YTD grand total: Jan-Dec all hours (chargeable + non-chargeable).",
    )
    cost_center: Mapped[str] = mapped_column(
        String(200),
        primary_key=True,
        nullable=False,
        comment="Business unit to which the employee's cost is allocated (e.g. Consulting Engineering).",
    )
    geo: Mapped[str] = mapped_column(
        String(200),
        primary_key=True,
        nullable=False,
        comment="Geography of the employee (e.g. KGS, US).",
    )
    emp_type: Mapped[str] = mapped_column(
        String(200),
        primary_key=True,
        nullable=False,
        comment="Employment category / type of engagement (e.g. Full-time, Contractor).",
    )
    source: Mapped[str | None] = mapped_column(
        String(200),
        nullable=True,
        comment="Employee source / origin (e.g. KGS, US, Contractor).",
    )
    location: Mapped[str] = mapped_column(
        String(200),
        primary_key=True,
        nullable=False,
        comment="Physical work location (e.g. Bangalore, Austin, TX).",
    )
    chbl_hrs_for_util: Mapped[Decimal | None] = mapped_column(
        Numeric(12, 2),
        nullable=True,
        comment="Chargeable hours used in the utilization calculation.",
    )
    non_chbl_hrs_for_util: Mapped[Decimal | None] = mapped_column(
        Numeric(12, 2),
        nullable=True,
        comment="Non-chargeable (NAP/BD) hours used in the utilization formula.",
    )
    total_hrs_for_util: Mapped[Decimal | None] = mapped_column(
        Numeric(12, 2),
        nullable=True,
        comment="Total (base) hours used as the denominator in the utilization calculation.",
    )
    target_util_level: Mapped[Decimal | None] = mapped_column(
        Numeric(12, 4),
        nullable=True,
        comment="KEY: target utilization as a FRACTION on a 0.0-1.0 scale (e.g. 0.80 = 80%); the planned utilization target.",
    )
    start_date: Mapped[date | None] = mapped_column(
        Date,
        nullable=True,
        comment="Employee start (hire) date.",
    )
    employee_group: Mapped[str | None] = mapped_column(
        String(200),
        nullable=True,
        comment="Employee classification / grouping category (e.g. India_Onshore, US_Onshore).",
    )
    geo_1: Mapped[str | None] = mapped_column(
        String(200),
        nullable=True,
        comment="Duplicate of geo, kept for redundancy.",
    )
    emp_type_1: Mapped[str | None] = mapped_column(
        String(200),
        nullable=True,
        comment="Duplicate of emp_type, kept for redundancy.",
    )
    source_1: Mapped[str | None] = mapped_column(
        String(200),
        nullable=True,
        comment="Duplicate of source, kept for redundancy.",
    )
    location_1: Mapped[str | None] = mapped_column(
        String(200),
        nullable=True,
        comment="Duplicate of location, kept for redundancy.",
    )


class ForecastMapping(Base):
    __tablename__ = "mapping"
    __table_args__ = {"comment": MAPPING_TABLE_COMMENT, "schema": SCHEMA}

    geo: Mapped[str] = mapped_column(
        String(200),
        primary_key=True,
        nullable=False,
        comment="Geography code: part of the primary key (e.g. US, UK, KGS). Never null.",
    )
    cost_center: Mapped[str] = mapped_column(
        String(200),
        primary_key=True,
        nullable=False,
        comment="Business unit / cost center: part of the primary key (e.g. Consulting Engineering, SAP Services). Never null.",
    )
    group: Mapped[str | None] = mapped_column(
        String(200),
        nullable=True,
        comment="Service line / business division (e.g. Core Consulting, Managed Services).",
    )
    geography: Mapped[str | None] = mapped_column(
        String(200),
        nullable=True,
        comment="Region category / region bucketing (e.g. US, UK, ROW (Rest of World), India).",
    )
    group_category: Mapped[str | None] = mapped_column(
        String(200),
        nullable=True,
        comment="Descriptive group type (e.g. US Core Consulting, India Managed Services).",
    )
    skill: Mapped[str | None] = mapped_column(
        String(200),
        nullable=True,
        comment="Technology / skill focus: primary technical skill (e.g. Python, SAP, AWS, Splunk, Hadoop).",
    )
    us_uk_kdn_category: Mapped[str | None] = mapped_column(
        String(200),
        nullable=True,
        comment="Regional classification category used for reporting (e.g. Core, Non-Core).",
    )
    capability_cluster: Mapped[str | None] = mapped_column(
        String(200),
        nullable=True,
        comment="High-level grouping of related capabilities or skill domains (e.g. Data & Analytics, Cloud Engineering, Cyber Security).",
    )
    capability: Mapped[str | None] = mapped_column(
        String(200),
        nullable=True,
        comment="More granular classification within a capability cluster (e.g. Data Engineering, AWS Migration, SAP ECC).",
    )
    service_community: Mapped[str | None] = mapped_column(
        String(200),
        nullable=True,
        comment="Service sub-category / specific service type (e.g. Real-time Analytics, SAP Implementation, AWS Infrastructure).",
    )
    service_community_normalized: Mapped[str | None] = mapped_column(
        String(200),
        nullable=True,
        comment="Standardized lowercase, underscore-separated version of service_community (e.g. real_time_analytics, sap_implementation). Use for matching and grouping.",
    )
    capability_lead: Mapped[str | None] = mapped_column(
        String(200),
        nullable=True,
        comment="Capability owner / manager: person responsible for this skill (e.g. Priya Sharma, Amit Patel, James Wilson).",
    )
    l0: Mapped[str | None] = mapped_column(
        String(200),
        nullable=True,
        comment="Level 0 organizational unit: highest org level (e.g. Data & Analytics, Cloud Engineering).",
    )
    l1: Mapped[str | None] = mapped_column(
        String(200),
        nullable=True,
        comment="Level 1 organizational unit: sub-division, second tier of the org hierarchy (e.g. Data Engineering, Cloud Architecture).",
    )
