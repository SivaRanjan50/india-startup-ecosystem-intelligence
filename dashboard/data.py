from time import perf_counter

import pandas as pd
import os

from sqlalchemy import create_engine
from sqlalchemy.engine import URL

from functools import lru_cache
from copy import deepcopy


# =========================================================
# 1. DATABASE CONFIGURATION
# =========================================================

DB_DRIVER = os.getenv(
    "STARTUP_DB_DRIVER",
    "ODBC Driver 17 for SQL Server"
)

DB_SERVER = os.getenv(
    "STARTUP_DB_SERVER",
    r".\SQLEXPRESS"
)

DB_NAME = os.getenv(
    "STARTUP_DB_NAME",
    "StartupEcoSystemDB"
)

CONN_STR = (
    f"DRIVER={{{DB_DRIVER}}};"
    f"SERVER={DB_SERVER};"
    f"DATABASE={DB_NAME};"
    "Trusted_Connection=yes;"
)

CONNECTION_URL = URL.create(
    "mssql+pyodbc",
    query={"odbc_connect": CONN_STR}
)

# =========================================================
# 2. CONNECTION POOL
# =========================================================

engine = create_engine(
    CONNECTION_URL,
    pool_size=5,
    max_overflow=5,
    pool_timeout=30,
    pool_recycle=1800,
    pool_pre_ping=True
)


def get_connection():
    return engine.connect()


def warm_up_connection():

    with get_connection() as conn:
        conn.exec_driver_sql("SELECT 1").scalar()


# =========================================================
# 3. CACHE CONFIGURATION
# =========================================================

# Process-local generation for a static dataset. Refresh only while serving is paused.
_dataset_version = 0


def get_dataset_version():
    return _dataset_version


def get_cache_bucket():
    """Compatibility alias for existing notebooks and imports."""
    return get_dataset_version()


# =========================================================
# 4. REUSABLE SQL QUERY FUNCTION
# =========================================================

def load_data(query, params=None):

    with get_connection() as conn:

        return pd.read_sql_query(
            query,
            conn,
            params=tuple(params or [])
        )


# =========================================================
# 5. GOLD LAYER - EXECUTIVE OVERVIEW
# =========================================================

def test_database_connection():

    query = """
        SELECT
            total_startups,
            approved_startups,
            cancelled_startups,
            expired_startups,
            approval_percentage
        FROM gold.vw_startup_ecosystem_overview;
    """

    return load_data(query)


# =========================================================
# 6. GOLD LAYER - STATE ANALYSIS
# =========================================================

def get_state_data():

    query = """
        SELECT *
        FROM gold.vw_state_startup_analysis
        ORDER BY total_startups DESC;
    """

    return load_data(query)


# =========================================================
# 7. GOLD LAYER - INDUSTRY ANALYSIS
# =========================================================

def get_industry_data():

    query = """
        SELECT *
        FROM gold.vw_industry_startup_analysis
        ORDER BY total_startups DESC;
    """

    return load_data(query)


# =========================================================
# 8. GOLD LAYER - YEARLY TRENDS
# =========================================================

def get_yearly_trend_data():

    query = """
        SELECT *
        FROM gold.vw_yearly_startup_trends
        ORDER BY recognition_financial_year;
    """

    return load_data(query)


# =========================================================
# 9. OPTIMIZED FILTER DIMENSIONS
# =========================================================

@lru_cache(maxsize=2)
def _get_cached_filter_options(dataset_version):

    query = """
        SELECT
            'years' AS filter_type,
            recognition_financial_year AS filter_value
        FROM gold.dim_financial_year

        UNION ALL

        SELECT
            'states',
            state
        FROM gold.dim_state

        UNION ALL

        SELECT
            'industries',
            industry
        FROM gold.dim_industry;
    """

    df = load_data(query)

    options = {}

    for filter_type in [
        "years",
        "states",
        "industries"
    ]:

        values = (
            df.loc[
                df["filter_type"] == filter_type,
                "filter_value"
            ]
            .dropna()
            .sort_values()
            .tolist()
        )

        options[filter_type] = [
            {
                "label": value,
                "value": value
            }
            for value in values
        ]

    options["statuses"] = [
        {
            "label": "Approved",
            "value": "APPROVE"
        },
        {
            "label": "Cancelled",
            "value": "CANCELLED"
        },
        {
            "label": "Expired",
            "value": "EXPIRED"
        }
    ]

    return options


def get_filter_options():

    return deepcopy(
        _get_cached_filter_options(
            get_dataset_version()
        )
    )


# =========================================================
# 10. PARAMETERIZED SQL FILTER CONDITIONS
# =========================================================

def build_filter_conditions(filters):

    filters = filters or {}

    column_mapping = {
        "financial_year": "recognition_financial_year",
        "state": "state",
        "industry": "industry",
        "status": "recognition_status"
    }

    conditions = []
    params = []

    for key, column in column_mapping.items():

        value = filters.get(key)

        if value not in (None, "", "__ALL__"):

            conditions.append(f"{column} = ?")
            params.append(value)

    where_clause = ""

    if conditions:

        where_clause = (
            " WHERE " + " AND ".join(conditions)
        )

    return where_clause, params


# =========================================================
# 11. CACHED DASHBOARD AGGREGATIONS
# =========================================================

@lru_cache(maxsize=128)
def _get_cached_dashboard_data(
    financial_year,
    state,
    industry,
    status,
    dataset_version
):

    filters = {
        "financial_year": financial_year,
        "state": state,
        "industry": industry,
        "status": status
    }

    where_clause, params = build_filter_conditions(
        filters
    )

    query = f"""
        SELECT GROUPING_ID(recognition_financial_year, state, industry) AS aggregation_id,
            recognition_financial_year, state, industry,
            COALESCE(SUM(total_startups), 0) AS total_startups,
            COALESCE(SUM(CASE WHEN recognition_status = 'APPROVE' THEN total_startups ELSE 0 END), 0) AS approved_startups,
            COALESCE(SUM(CASE WHEN recognition_status = 'CANCELLED' THEN total_startups ELSE 0 END), 0) AS cancelled_startups,
            COALESCE(SUM(CASE WHEN recognition_status = 'EXPIRED' THEN total_startups ELSE 0 END), 0) AS expired_startups,
            CAST(100.0 * SUM(CASE WHEN recognition_status = 'APPROVE' THEN total_startups ELSE 0 END)
                / NULLIF(SUM(total_startups), 0) AS DECIMAL(5,2)) AS approval_percentage
        FROM gold.agg_geography_state_dynamic
        {where_clause}
        GROUP BY GROUPING SETS ((), (recognition_financial_year), (state), (industry));
    """

    df = load_data(query, params)


    # Executive overview

    overview_df = df.loc[
        df["aggregation_id"] == 7,
        [
            "total_startups",
            "approved_startups",
            "cancelled_startups",
            "expired_startups",
            "approval_percentage"
        ]
    ].reset_index(drop=True)


    # Financial year analysis

    yearly_df = (
        df.loc[
            df["aggregation_id"] == 3,
            [
                "recognition_financial_year",
                "total_startups"
            ]
        ]
        .sort_values("recognition_financial_year")
        .reset_index(drop=True)
    )


    # State analysis

    state_df = (
        df.loc[
            df["aggregation_id"] == 5,
            [
                "state",
                "total_startups",
                "approved_startups",
                "approval_percentage"
            ]
        ]
        .sort_values(
            "total_startups",
            ascending=False
        )
        .reset_index(drop=True)
    )


    # Industry analysis

    industry_df = (
        df.loc[
            df["aggregation_id"] == 6,
            [
                "industry",
                "total_startups",
                "approved_startups",
                "approval_percentage"
            ]
        ]
        .sort_values(
            "total_startups",
            ascending=False
        )
        .reset_index(drop=True)
    )

    return {
        "overview": overview_df,
        "yearly": yearly_df,
        "states": state_df,
        "industries": industry_df
    }


# =========================================================
# 12. PUBLIC DASHBOARD DATA FUNCTION
# =========================================================


def get_filtered_dashboard_data(filters=None):

    filters = filters or {}

    def normalize(value):

        if value in (None, "", "__ALL__"):
            return None

        return value

    result = _get_cached_dashboard_data(

        normalize(filters.get("financial_year")),

        normalize(filters.get("state")),

        normalize(filters.get("industry")),

        normalize(filters.get("status")),

        get_dataset_version()
    )

    return {
        key: value.copy(deep=True)
        for key, value in result.items()
    }



# =========================================================
# GEOGRAPHICAL ANALYSIS - CACHED DATA LAYER
# =========================================================


# =========================================================
# GOLD GEOGRAPHICAL SERVING LAYER
# =========================================================

def load_gold_geography_data():

    # 1. State aggregation

    state_query = """
        SELECT
            state,
            total_startups,
            approved_startups,
            cancelled_startups,
            expired_startups,
            approval_percentage

        FROM gold.agg_geography_state

        ORDER BY
            total_startups DESC,
            state;
    """

    states_df = load_data(state_query)


    # 2. City aggregation

    city_query = """
        SELECT
            state,
            city,
            total_startups,
            approved_startups,
            approval_percentage

        FROM gold.agg_geography_top_cities

        ORDER BY
            total_startups DESC,
            state,
            city;
    """

    cities_df = load_data(city_query)


    # 3. National benchmark

    benchmark_query = """
        SELECT
            national_total,
            national_approved,
            national_approval_percentage

        FROM gold.agg_national_benchmark;
    """

    benchmark_df = load_data(benchmark_query)


    # 4. Validate serving table availability

    if states_df.empty or benchmark_df.empty:

        raise ValueError(
            "Gold geographical serving tables "
            "are missing required records."
        )


    # 5. Generate geographical summary

    total_startups = int(
        states_df["total_startups"].sum()
    )

    national_total = int(
        benchmark_df.iloc[0]["national_total"]
    )

    leading_state = states_df.iloc[0]["state"]

    leading_state_count = int(
        states_df.iloc[0]["total_startups"]
    )

    national_share = (

        round(
            100 * total_startups / national_total,
            2
        )

        if national_total > 0

        else None
    )


    summary_df = pd.DataFrame([{

        "total_startups": total_startups,

        "active_states": int(
            states_df["state"].nunique()
        ),

        "leading_state": leading_state,

        "leading_state_count": leading_state_count,

        "national_share_percentage": national_share

    }])


    # 6. Return existing dashboard data structure

    return {

        "summary": summary_df,

        "states": states_df,

        "cities": cities_df,

        "benchmark": benchmark_df
    }


@lru_cache(maxsize=64)
def _get_cached_geography_data(
    financial_year,
    state,
    industry,
    status,
    dataset_version
):
    if all(
        value is None
        for value in (
            financial_year,
            state,
            industry,
            status
        )
    ):

        return load_gold_geography_data()

    filters = {
        "financial_year": financial_year,
        "state": state,
        "industry": industry,
        "status": status
    }

    where_clause, params = build_filter_conditions(
        filters
    )

    # -----------------------------------------------------
    # 1. STATE PERFORMANCE
    # -----------------------------------------------------

    state_query = f"""
        SELECT
            state,

            SUM(total_startups) AS total_startups,

            SUM(CASE
                WHEN recognition_status = 'APPROVE'
                THEN total_startups ELSE 0
            END) AS approved_startups,

            SUM(CASE
                WHEN recognition_status = 'CANCELLED'
                THEN total_startups ELSE 0
            END) AS cancelled_startups,

            SUM(CASE
                WHEN recognition_status = 'EXPIRED'
                THEN total_startups ELSE 0
            END) AS expired_startups,

            CAST(
                100.0 * SUM(CASE
                    WHEN recognition_status = 'APPROVE'
                    THEN total_startups ELSE 0
                END) / NULLIF(SUM(total_startups), 0)
                AS DECIMAL(5,2)
            ) AS approval_percentage

        FROM gold.agg_geography_state_dynamic

        {where_clause}

        GROUP BY state

        ORDER BY total_startups DESC, state;
    """

    states_df = load_data(state_query, params)

    # -----------------------------------------------------
    # 2. CITY PERFORMANCE
    # -----------------------------------------------------

    city_query = f"""
        SELECT TOP (20)
            state, city,
            SUM(total_startups) AS total_startups,
            SUM(CASE WHEN recognition_status = 'APPROVE'
                THEN total_startups ELSE 0 END) AS approved_startups,
            CAST(100.0 * SUM(CASE WHEN recognition_status = 'APPROVE'
                THEN total_startups ELSE 0 END)
                / NULLIF(SUM(total_startups), 0) AS DECIMAL(5,2)) AS approval_percentage
        FROM gold.agg_geography_city_dynamic
        {where_clause}
        GROUP BY state, city
        ORDER BY total_startups DESC, state, city;
    """

    cities_df = load_data(city_query, params)

    # -----------------------------------------------------
    # 3. NATIONAL BENCHMARK
    # -----------------------------------------------------

    benchmark_filters = {
        "financial_year": financial_year,
        "state": None,
        "industry": industry,
        "status": None
    }

    benchmark_where, benchmark_params = (
        build_filter_conditions(benchmark_filters)
    )

    benchmark_query = f"""
        SELECT

            COALESCE(SUM(total_startups), 0) AS national_total,

            COALESCE(
                SUM(CASE
                    WHEN recognition_status = 'APPROVE'
                    THEN total_startups ELSE 0
                END), 0
            ) AS national_approved,

            CAST(
                100.0 * SUM(CASE
                    WHEN recognition_status = 'APPROVE'
                    THEN total_startups ELSE 0
                END) / NULLIF(SUM(total_startups), 0)
                AS DECIMAL(5,2)
            ) AS national_approval_percentage

        FROM gold.agg_geography_state_dynamic

        {benchmark_where};
    """

    benchmark_df = load_data(
        benchmark_query,
        benchmark_params
    )

    # -----------------------------------------------------
    # 4. GEOGRAPHICAL KPI SUMMARY
    # -----------------------------------------------------

    total_startups = int(
        states_df["total_startups"].sum()
    )

    national_total = int(
        benchmark_df.iloc[0]["national_total"]
    )

    leading_state = (
        states_df.iloc[0]["state"]
        if not states_df.empty
        else "N/A"
    )

    leading_state_count = (
        int(states_df.iloc[0]["total_startups"])
        if not states_df.empty
        else 0
    )

    national_share = (
        round(
            100 * total_startups / national_total,
            2
        )
        if national_total > 0
        else None
    )

    summary_df = pd.DataFrame([{
        "total_startups": total_startups,
        "active_states": int(
            states_df["state"].nunique()
        ),
        "leading_state": leading_state,
        "leading_state_count": leading_state_count,
        "national_share_percentage": national_share
    }])

    return {
        "summary": summary_df,
        "states": states_df,
        "cities": cities_df,
        "benchmark": benchmark_df
    }


# =========================================================
# PUBLIC GEOGRAPHICAL DATA FUNCTION
# =========================================================

def get_geography_data(filters=None):

    filters = filters or {}

    def normalize(value):

        return (
            None
            if value in (None, "", "__ALL__")
            else value
        )

    result = _get_cached_geography_data(

        normalize(filters.get("financial_year")),

        normalize(filters.get("state")),

        normalize(filters.get("industry")),

        normalize(filters.get("status")),

        get_dataset_version()
    )

    return {
        key: value.copy(deep=True)
        for key, value in result.items()
    }


# =========================================================
# INDUSTRY & SECTOR - CACHED GOLD DATA LAYER
# =========================================================

@lru_cache(maxsize=64)
def _get_cached_industry_sector_data(financial_year, state, industry,
                                     status, dataset_version):
    filters = dict(financial_year=financial_year, state=state,
                   industry=industry, status=status)
    where, params = build_filter_conditions(filters)
    measures = """
        SUM(total_startups) AS total_startups,
        SUM(CASE WHEN recognition_status = 'APPROVE'
            THEN total_startups ELSE 0 END) AS approved_startups,
        SUM(CASE WHEN recognition_status = 'CANCELLED'
            THEN total_startups ELSE 0 END) AS cancelled_startups,
        SUM(CASE WHEN recognition_status = 'EXPIRED'
            THEN total_startups ELSE 0 END) AS expired_startups
    """
    pairs = load_data(f"""
        SELECT industry, sector, {measures}
        FROM gold.agg_industry_sector_dynamic
        {where}
        GROUP BY industry, sector;
    """, params)
    counts = ['total_startups', 'approved_startups',
              'cancelled_startups', 'expired_startups']
    for col in counts:
        pairs[col] = pairs[col].astype('int64')

    def add_rates(frame):
        frame = frame.copy()
        denominator = frame['total_startups'].where(frame['total_startups'] > 0)
        for name, numerator in [('approval', 'approved_startups'),
                                ('cancellation', 'cancelled_startups'),
                                ('expiry', 'expired_startups')]:
            frame[name + '_percentage'] = (
                (100 * frame[numerator] / denominator).round(2)
                if status is None else float('nan'))
        frame['non_approval_percentage'] = (
            (100 * (frame['cancelled_startups'] + frame['expired_startups'])
             / denominator).round(2) if status is None else float('nan'))
        return frame

    def aggregate(key):
        result = pairs.groupby(key, dropna=False, as_index=False)[counts].sum()
        return add_rates(result).sort_values(
            ['total_startups', key], ascending=[False, True]).reset_index(drop=True)

    industries = aggregate('industry')
    sectors = aggregate('sector')
    combinations = add_rates(pairs).sort_values(
        ['total_startups', 'industry', 'sector'],
        ascending=[False, True, True]).reset_index(drop=True)
    totals = {col: int(pairs[col].sum()) for col in counts}
    total = totals['total_startups']
    named = sectors[~sectors['sector'].isin(['Others', 'MISSING_SECTOR'])]
    leader = industries.iloc[0] if not industries.empty else None
    summary = add_rates(pd.DataFrame([totals]))
    summary['active_industries'] = int(industries['industry'].nunique())
    summary['active_sectors'] = int(sectors.loc[sectors['sector'] != 'MISSING_SECTOR', 'sector'].nunique())
    summary['leading_industry'] = leader['industry'] if leader is not None else 'N/A'
    summary['leading_industry_count'] = int(leader['total_startups']) if leader is not None else 0
    summary['leading_industry_share'] = round(100 * int(leader['total_startups']) / total, 2) if total else None
    summary['leading_named_sector'] = named.iloc[0]['sector'] if not named.empty else 'N/A'
    summary['leading_named_sector_count'] = int(named.iloc[0]['total_startups']) if not named.empty else 0
    summary['status_selected'] = status is not None

    benchmark_where, benchmark_params = build_filter_conditions({'financial_year': financial_year})
    benchmark = load_data(f"""
        SELECT COALESCE(SUM(total_startups), 0) AS national_total,
            COALESCE(SUM(CASE WHEN recognition_status = 'APPROVE'
                THEN total_startups ELSE 0 END), 0) AS national_approved,
            CAST(100.0 * SUM(CASE WHEN recognition_status = 'APPROVE'
                THEN total_startups ELSE 0 END) /
                NULLIF(SUM(total_startups), 0) AS DECIMAL(5,2))
                AS national_approval_percentage
        FROM gold.agg_industry_sector_dynamic
        {benchmark_where};
    """, benchmark_params)
    rate = benchmark.iloc[0]['national_approval_percentage']
    industries['benchmark_gap'] = ((industries['approval_percentage'] - float(rate)).round(2)
                                    if pd.notna(rate) and status is None else float('nan'))
    # Apply the existing advanced SQL threshold: strictly more than 100 records.
    non_approval = sectors[(sectors['total_startups'] > 100) &
                           (sectors['sector'] != 'MISSING_SECTOR')].copy()
    if status is not None:
        non_approval = non_approval.iloc[0:0]
    non_approval = non_approval.sort_values(
        ['non_approval_percentage', 'sector'], ascending=[False, True]).reset_index(drop=True)
    return {'summary': summary, 'industries': industries, 'sectors': sectors,
            'industry_sector': combinations, 'benchmark': benchmark,
            'sector_non_approval': non_approval}


def get_industry_sector_data(filters=None):
    filters = filters or {}
    values = [None if filters.get(key) in (None, '', '__ALL__') else filters[key]
              for key in ('financial_year', 'state', 'industry', 'status')]
    result = _get_cached_industry_sector_data(*values, get_dataset_version())
    return {key: value.copy(deep=True) for key, value in result.items()}


# =========================================================
# STARTUP LIFECYCLE - CACHED GOLD DATA LAYER
# =========================================================

@lru_cache(maxsize=64)
def _get_cached_lifecycle_data(financial_year, state, industry, status, dataset_version):
    started = perf_counter()
    filters = dict(financial_year=financial_year, state=state,
                   industry=industry, status=status)
    where, params = build_filter_conditions(filters)
    dimensions = ['startup_age_category_completed', 'development_stage',
                  'incorporation_timing_category', 'recognition_timing_category']
    group = ', '.join(dimensions)
    counts = ['total_startups', 'approved_startups', 'cancelled_startups', 'expired_startups']
    if not where:
        serving_table = "gold.agg_lifecycle_static"
        query = f"""
            SELECT {group}, {', '.join(counts)}
            FROM gold.agg_lifecycle_static;
        """
    else:
        serving_table = "gold.agg_lifecycle_dynamic"
        query = f"""
            SELECT {group}, SUM(total_startups) AS total_startups,
                SUM(CASE WHEN recognition_status = 'APPROVE' THEN total_startups ELSE 0 END) AS approved_startups,
                SUM(CASE WHEN recognition_status = 'CANCELLED' THEN total_startups ELSE 0 END) AS cancelled_startups,
                SUM(CASE WHEN recognition_status = 'EXPIRED' THEN total_startups ELSE 0 END) AS expired_startups
            FROM gold.agg_lifecycle_dynamic
            {where}
            GROUP BY {group};
        """
    print(f"[LIFECYCLE DATA] serving_table={serving_table}")
    tick = perf_counter()
    with get_connection() as conn:
        print(f"[LIFECYCLE DATA] connection={(perf_counter()-tick)*1000:.2f} ms")
        tick = perf_counter()
        detail = pd.read_sql_query(query, conn, params=tuple(params))
        print(f"[LIFECYCLE DATA] query_and_fetch={(perf_counter()-tick)*1000:.2f} ms | rows={len(detail)}")
        tick = perf_counter()
    print(f"[LIFECYCLE DATA] connection_release={(perf_counter()-tick)*1000:.2f} ms")
    tick = perf_counter()
    for col in counts:
        detail[col] = detail[col].astype('int64')
    totals = {col: int(detail[col].sum()) for col in counts}
    total = totals['total_startups']

    print(f"[LIFECYCLE DATA] preparation={(perf_counter()-tick)*1000:.2f} ms")

    def add_rates(frame):
        frame = frame.copy()
        denominator = frame['total_startups'].where(frame['total_startups'] > 0)
        for name, col in [('approval', 'approved_startups'),
                          ('cancellation', 'cancelled_startups'), ('expiry', 'expired_startups')]:
            frame[name + '_percentage'] = ((100 * frame[col] / denominator).round(2)
                                           if status is None else float('nan'))
        frame['non_approval_percentage'] = ((100 * (frame['cancelled_startups'] + frame['expired_startups']) / denominator).round(2)
                                            if status is None else float('nan'))
        frame['share_percentage'] = (100 * frame['total_startups'] / total).round(2) if total else float('nan')
        return frame

    def aggregate(keys, order=None):
        tick = perf_counter()
        frame = add_rates(detail.groupby(keys, dropna=False, as_index=False)[counts].sum())
        if order:
            frame = frame.sort_values(keys[0], key=lambda s: s.map({v: i for i, v in enumerate(order)}), kind='stable')
        else:
            frame = frame.sort_values(['total_startups'] + keys, ascending=[False] + [True] * len(keys))
        frame = frame.reset_index(drop=True)
        print(f"[LIFECYCLE DATA] aggregate {keys}={(perf_counter()-tick)*1000:.2f} ms")
        return frame

    age_order = ['LESS_THAN_1_YEAR', '1_TO_3_YEARS', '4_TO_5_YEARS', '6_TO_10_YEARS', 'ABOVE_10_YEARS', 'REVIEW_REQUIRED']
    stage_order = ['Ideation', 'Validation', 'Early Traction', 'Scaling', 'MISSING_STAGE']
    ages = aggregate([dimensions[0]], age_order)
    stages = aggregate([dimensions[1]], stage_order)
    age_stage = aggregate(dimensions[:2], age_order)
    incorporation = aggregate([dimensions[2]], ['BEFORE_FINANCIAL_YEAR', 'WITHIN_FINANCIAL_YEAR', 'AFTER_FINANCIAL_YEAR'])
    recognition = aggregate([dimensions[3]], ['INCORPORATED_BEFORE_RECOGNITION_YEAR', 'SAME_YEAR', 'INCORPORATED_AFTER_RECOGNITION_YEAR'])
    tick = perf_counter()
    summary = add_rates(pd.DataFrame([totals]))
    def count_for(frame, col, value):
        return int(frame.loc[frame[col] == value, 'total_startups'].sum())
    known_stages = stages[stages['development_stage'] != 'MISSING_STAGE'].sort_values('total_startups', ascending=False, kind='stable')
    known_ages = ages[ages[dimensions[0]] != 'REVIEW_REQUIRED'].sort_values('total_startups', ascending=False, kind='stable')
    summary['leading_stage'] = known_stages.iloc[0]['development_stage'] if not known_stages.empty else 'N/A'
    summary['leading_stage_count'] = int(known_stages.iloc[0]['total_startups']) if not known_stages.empty else 0
    summary['leading_age_category'] = known_ages.iloc[0][dimensions[0]] if not known_ages.empty else 'N/A'
    summary['leading_age_count'] = int(known_ages.iloc[0]['total_startups']) if not known_ages.empty else 0
    summary['missing_stage_records'] = count_for(stages, dimensions[1], 'MISSING_STAGE')
    summary['review_required_records'] = count_for(ages, dimensions[0], 'REVIEW_REQUIRED')
    summary['after_financial_year_records'] = count_for(incorporation, dimensions[2], 'AFTER_FINANCIAL_YEAR')
    summary['early_stage_records'] = int(stages.loc[stages['development_stage'].isin(['Ideation', 'Validation']), 'total_startups'].sum())
    summary['scaling_records'] = count_for(stages, dimensions[1], 'Scaling')
    summary['status_selected'] = status is not None
    print(f"[LIFECYCLE DATA] summary={(perf_counter()-tick)*1000:.2f} ms")
    print(f"[LIFECYCLE DATA] cache_miss_total={(perf_counter()-started)*1000:.2f} ms")
    return {'summary': summary, 'ages': ages, 'stages': stages, 'age_stage': age_stage,
            'incorporation_timing': incorporation, 'recognition_timing': recognition}


def get_lifecycle_data(filters=None):
    filters = filters or {}
    values = [None if filters.get(key) in (None, '', '__ALL__') else filters[key]
              for key in ('financial_year', 'state', 'industry', 'status')]
    tick = perf_counter()
    result = _get_cached_lifecycle_data(*values, get_dataset_version())
    print(f"[LIFECYCLE DATA] cache_call={(perf_counter()-tick)*1000:.2f} ms")
    tick = perf_counter()
    copied = {key: value.copy(deep=True) for key, value in result.items()}
    print(f"[LIFECYCLE DATA] dataframe_copy={(perf_counter()-tick)*1000:.2f} ms")
    return copied


# =========================================================
# 13. CACHE MANAGEMENT
# =========================================================


# RECOGNITION STATUS INTELLIGENCE
# Only national scalar counts are retained, keyed by dataset generation and FY.
from collections import OrderedDict, namedtuple
_BenchmarkCacheInfo = namedtuple("BenchmarkCacheInfo", "hits misses maxsize currsize")
from threading import RLock

_recognition_benchmarks = OrderedDict()
_recognition_benchmark_lock = RLock()
_recognition_benchmark_limit = 32
_recognition_benchmark_hits = 0
_recognition_benchmark_misses = 0


def _recognition_benchmark_counts(financial_year, dataset_version, raw, national, profiled_load):
    global _recognition_benchmark_hits, _recognition_benchmark_misses
    key = (dataset_version, financial_year)
    with _recognition_benchmark_lock:
        if national:
            value = (int(raw.total_startups.sum()), int(raw.approved_startups.sum()))
            source = 'derived_detail'
        elif key in _recognition_benchmarks:
            value = _recognition_benchmarks[key]
            _recognition_benchmark_hits += 1
            source = 'cache_hit'
        else:
            _recognition_benchmark_misses += 1
            bw, bp = build_filter_conditions({'financial_year': financial_year})
            frame = profiled_load(f"""SELECT COALESCE(SUM(total_startups),0) AS national_total,
                COALESCE(SUM(CASE WHEN recognition_status='APPROVE' THEN total_startups ELSE 0 END),0) AS national_approved
                FROM gold.agg_geography_state_dynamic {bw}""", bp, "benchmark")
            value = (int(frame.iloc[0].national_total), int(frame.iloc[0].national_approved))
            source = 'sql_fallback'
        _recognition_benchmarks[key] = value
        _recognition_benchmarks.move_to_end(key)
        while len(_recognition_benchmarks) > _recognition_benchmark_limit:
            _recognition_benchmarks.popitem(last=False)
    print(f"[RECOGNITION DATA] benchmark_source={source} | financial_year={financial_year or 'ALL'}")
    return value


def _clear_recognition_benchmarks():
    global _recognition_benchmark_hits, _recognition_benchmark_misses
    with _recognition_benchmark_lock:
        _recognition_benchmarks.clear()
        _recognition_benchmark_hits = _recognition_benchmark_misses = 0


def _recognition_benchmark_statistics():
    with _recognition_benchmark_lock:
        return _BenchmarkCacheInfo(_recognition_benchmark_hits, _recognition_benchmark_misses,
                                   _recognition_benchmark_limit, len(_recognition_benchmarks))

@lru_cache(maxsize=64)
def _get_cached_recognition_data(financial_year, state, industry, status, dataset_version):
    started = perf_counter()
    def log(label, tick, extra=""):
        print(f"[RECOGNITION DATA] {label}={(perf_counter()-tick)*1000:.2f} ms{extra}")
    def profiled_load(query, params, label):
        tick = perf_counter()
        with get_connection() as conn:
            log(label + ".connection", tick)
            tick = perf_counter()
            frame = pd.read_sql_query(query, conn, params=tuple(params))
            log(label + ".query_and_fetch", tick, f" | rows={len(frame)}")
            tick = perf_counter()
        log(label + ".connection_release", tick)
        return frame
    filters = dict(financial_year=financial_year, state=state, industry=industry, status=status)
    where, params = build_filter_conditions(filters)
    counts = ['total_startups', 'approved_startups', 'cancelled_startups', 'expired_startups']
    raw = profiled_load(f"""SELECT recognition_financial_year, state, industry,
        SUM(total_startups) AS total_startups,
        SUM(CASE WHEN recognition_status='APPROVE' THEN total_startups ELSE 0 END) AS approved_startups,
        SUM(CASE WHEN recognition_status='CANCELLED' THEN total_startups ELSE 0 END) AS cancelled_startups,
        SUM(CASE WHEN recognition_status='EXPIRED' THEN total_startups ELSE 0 END) AS expired_startups
        FROM gold.agg_geography_state_dynamic {where}
        GROUP BY recognition_financial_year, state, industry""", params, "detail")
    tick = perf_counter()
    raw[counts] = raw[counts].astype('int64')
    log('preparation', tick)
    tick = perf_counter()
    national_total, national_approved = _recognition_benchmark_counts(
        financial_year, dataset_version, raw,
        state is None and industry is None and status is None, profiled_load)
    rate = 100 * national_approved / national_total if national_total else float('nan')
    benchmark = pd.DataFrame([dict(national_total=national_total,
                                  national_approved=national_approved,
                                  national_approval_percentage=rate)])
    log('benchmark_calculation', tick)
    def metrics(df):
        df = df.copy()
        df['non_approval_startups'] = df.cancelled_startups + df.expired_startups
        for name in ('approval','cancellation','expiry','non_approval'):
            col = {'approval':'approved_startups','cancellation':'cancelled_startups','expiry':'expired_startups','non_approval':'non_approval_startups'}[name]
            df[name+'_percentage'] = (100 * df[col] / df.total_startups.where(df.total_startups>0)) if status is None else float('nan')
        df['benchmark_gap_pp'] = df.approval_percentage - rate
        return df
    def group(keys):
        tick = perf_counter()
        frame = raw.groupby(keys, dropna=False, as_index=False)[counts].sum()
        log('groupby ' + '+'.join(keys), tick)
        tick = perf_counter()
        frame = metrics(frame)
        log('metrics ' + '+'.join(keys), tick)
        return frame
    tick = perf_counter()
    summary = metrics(pd.DataFrame([raw[counts].sum().to_dict()]))
    log('summary', tick)
    result = {'summary': summary,
            'yearly': group(['recognition_financial_year']), 'states': group(['state']),
            'industries': group(['industry']), 'cohorts': group(['state','industry']), 'benchmark': benchmark}
    log('cache_miss_total', started)
    return result


def get_recognition_data(filters=None):
    filters = filters or {}
    values = [None if filters.get(k) in (None, '', '__ALL__') else filters[k] for k in ('financial_year','state','industry','status')]
    tick = perf_counter()
    result = _get_cached_recognition_data(*values, get_dataset_version())
    print(f"[RECOGNITION DATA] cache_call={(perf_counter()-tick)*1000:.2f} ms")
    tick = perf_counter()
    copied = {k:v.copy(deep=True) for k,v in result.items()}
    print(f"[RECOGNITION DATA] dataframe_copy={(perf_counter()-tick)*1000:.2f} ms")
    return copied


# =========================================================
# GROWTH & TRENDS - CACHED GOLD DATA LAYER
# =========================================================

@lru_cache(maxsize=32)
def _get_cached_growth_trends_data(financial_year, state, industry, status, dataset_version):
    started = perf_counter()
    def log(label, tick, extra=""):
        print(f"[GROWTH DATA] {label}={(perf_counter()-tick)*1000:.2f} ms{extra}")
    # Snapshot-specific reporting cutoff; update after a new completed FY is loaded.
    partial_year = '2026-27'
    year_col = 'recognition_financial_year'
    counts = ['total_startups', 'approved_startups', 'cancelled_startups', 'expired_startups']
    tick = perf_counter()
    years = sorted(x['value'] for x in get_filter_options()['years'])
    if financial_year is not None and financial_year not in years:
        raise ValueError('Unknown financial year: ' + financial_year)
    end = financial_year or years[-1]
    years = [y for y in years if y <= end]
    completed_years = [y for y in years if y < partial_year]
    comparison_year = completed_years[-1] if completed_years else None
    previous_year = None
    if comparison_year:
        n = int(comparison_year[:4])-1
        candidate = f'{n}-{(n+1)%100:02d}'
        if candidate in years:
            previous_year = candidate
    where, params = build_filter_conditions(dict(state=state, industry=industry, status=status))
    prefix = where + ' AND ' if where else ' WHERE '
    # Match the original dimension-defined reporting calendar exactly.
    annual_where = prefix + year_col + ' IN (' + ','.join('?' for _ in years) + ')'
    annual_query = f'''SELECT recognition_financial_year,
        SUM(total_startups) AS total_startups,
        SUM(CASE WHEN recognition_status='APPROVE' THEN total_startups ELSE 0 END) AS approved_startups,
        SUM(CASE WHEN recognition_status='CANCELLED' THEN total_startups ELSE 0 END) AS cancelled_startups,
        SUM(CASE WHEN recognition_status='EXPIRED' THEN total_startups ELSE 0 END) AS expired_startups
        FROM gold.agg_geography_state_dynamic {annual_where}
        GROUP BY recognition_financial_year'''
    cohort_query = f'''SELECT recognition_financial_year, state, industry,
        SUM(total_startups) AS total_startups
        FROM gold.agg_geography_state_dynamic {prefix} recognition_financial_year IN (?,?)
        GROUP BY recognition_financial_year, state, industry'''
    log('reporting_calendar', tick)
    tick = perf_counter()
    with get_connection() as conn:
        log('connection', tick)
        query_started = perf_counter()
        annual_raw = pd.read_sql_query(annual_query, conn, params=tuple(params + years))
        log('annual_query_and_fetch', query_started, f' | rows={len(annual_raw)}')
        tick = perf_counter()
        if previous_year is not None:
            raw = pd.read_sql_query(cohort_query, conn, params=tuple(params + [previous_year, comparison_year]))
        else:
            raw = pd.DataFrame(columns=[year_col, 'state', 'industry', 'total_startups'])
        log('cohort_query_and_fetch', tick, f' | rows={len(raw)}')
        log('query_and_fetch', query_started, f' | rows={len(annual_raw)+len(raw)}')
        tick = perf_counter()
    log('connection_release', tick)
    tick = perf_counter()
    annual_raw[counts] = annual_raw[counts].astype('int64')
    raw['total_startups'] = raw['total_startups'].astype('int64')
    log('preparation_and_cutoff', tick, f' | annual_rows={len(annual_raw)} | cohort_rows={len(raw)}')
    tick = perf_counter()
    yearly = annual_raw.set_index(year_col)[counts].reindex(years, fill_value=0).rename_axis(year_col).reset_index()
    log('annual_groupby', tick)
    tick = perf_counter()
    yearly['previous_year_startups'] = yearly.total_startups.shift()
    # Do not compare across gaps in reporting years.
    consecutive = yearly[year_col].str[:4].astype(int).diff().eq(1)
    yearly.loc[~consecutive, 'previous_year_startups'] = float('nan')
    comparable = consecutive & yearly[year_col].lt(partial_year)
    yearly['absolute_growth'] = (yearly.total_startups - yearly.previous_year_startups).where(comparable)
    yearly['yoy_growth_percentage'] = 100 * yearly.absolute_growth / yearly.previous_year_startups.where(yearly.previous_year_startups > 0)
    yearly['cumulative_startups'] = yearly.total_startups.cumsum()
    yearly['reporting_period'] = yearly[year_col].map(lambda y: 'PARTIAL_YEAR' if y >= partial_year else 'COMPLETED_YEAR')
    for name, col in [('approval','approved_startups'),('cancellation','cancelled_startups'),('expiry','expired_startups')]:
        yearly[name+'_percentage'] = 100 * yearly[col] / yearly.total_startups.where(yearly.total_startups > 0) if status is None else float('nan')
    completed = yearly[yearly[year_col] < partial_year]
    current = completed.iloc[-1] if not completed.empty else None
    comparison_year = current[year_col] if current is not None else None
    previous_year = None
    if comparison_year:
        n = int(comparison_year[:4])-1
        candidate = f'{n}-{(n+1)%100:02d}'
        if candidate in years:
            previous_year = candidate
    def category(growth, previous, current):
        if previous == 0:
            return 'NEW_ACTIVITY' if current > 0 else 'INACTIVE'
        if growth < 0: return 'DECLINING'
        if growth == 0: return 'UNCHANGED'
        if growth >= 50: return 'HIGH_GROWTH'
        if growth >= 20: return 'STRONG_GROWTH'
        return 'MODERATE_GROWTH'
    yearly['growth_category'] = [
        'PARTIAL_YEAR' if y >= partial_year else 'BASE_YEAR' if pd.isna(p) else category(g,p,c)
        for y,p,g,c in zip(yearly[year_col],yearly.previous_year_startups,yearly.yoy_growth_percentage,yearly.total_startups)]
    net_growth = int(completed.total_startups.iloc[-1]-completed.total_startups.iloc[0]) if len(completed)>1 else 0
    yearly['growth_contribution_percentage'] = 100*yearly.absolute_growth/net_growth if net_growth else float('nan')
    log('annual_metrics', tick)
    tick = perf_counter()
    periods = []
    for label, intervals in [('LONG_TERM', None), ('5_YEAR',5), ('3_YEAR',3)]:
        row = dict(growth_period=label, beginning_financial_year=None, ending_financial_year=comparison_year,
                   growth_intervals=None, beginning_volume=None, ending_volume=None, absolute_growth=None,
                   total_growth_percentage=None, cagr_percentage=None)
        if current is not None:
            start_n = int(comparison_year[:4])-intervals if intervals is not None else int(completed.iloc[0][year_col][:4])
            start = completed[completed[year_col].str[:4].astype(int).eq(start_n)]
            if not start.empty:
                a,b = int(start.iloc[0].total_startups),int(current.total_startups)
                n = int(comparison_year[:4])-start_n
                row.update(beginning_financial_year=start.iloc[0][year_col], growth_intervals=n, beginning_volume=a, ending_volume=b, absolute_growth=b-a,
                           total_growth_percentage=100*(b-a)/a if a and n else None,
                           cagr_percentage=100*((b/a)**(1/n)-1) if a and n else None)
        periods.append(row)
    log('cagr', tick)
    def compare(keys):
        tick = perf_counter()
        subset = raw[raw[year_col].isin([previous_year,comparison_year])] if previous_year else raw.iloc[:0]
        def side(year, name):
            return subset[subset[year_col].eq(year)].groupby(keys,dropna=False,as_index=False).total_startups.sum().rename(columns={'total_startups':name})
        log('comparison_subset ' + '+'.join(keys), tick)
        tick = perf_counter()
        p,c = 'previous_year_startups','current_year_startups'
        frame = side(previous_year,p).merge(side(comparison_year,c),on=keys,how='outer')
        log('comparison_groupby_merge ' + '+'.join(keys), tick)
        tick = perf_counter()
        frame[[p,c]] = frame[[p,c]].fillna(0).astype('int64')
        frame['absolute_growth'] = frame[c]-frame[p]
        frame['yoy_growth_percentage'] = 100*frame.absolute_growth/frame[p].where(frame[p]>0)
        net = frame.absolute_growth.sum()
        frame['growth_contribution_percentage'] = 100*frame.absolute_growth/net if net else float('nan')
        for col,prefix in [(p,'previous'),(c,'current')]:
            total = frame[col].sum()
            frame[prefix+'_year_share_percentage'] = 100*frame[col]/total if total else float('nan')
        frame['share_change_pp'] = frame.current_year_share_percentage-frame.previous_year_share_percentage
        frame['growth_rank'] = frame.absolute_growth.rank(method='dense',ascending=False).astype('int64')
        frame['growth_category'] = [category(g,a,b) for g,a,b in zip(frame.yoy_growth_percentage,frame[p],frame[c])]
        frame['eligible_for_growth_comparison'] = frame[p]>=100
        frame = frame.sort_values(['absolute_growth']+keys,ascending=[False]+[True]*len(keys)).reset_index(drop=True)
        log('comparison_metrics_sort ' + '+'.join(keys), tick, f' | rows={len(frame)}')
        return frame
    states,industries,cohorts = compare(['state']),compare(['industry']),compare(['state','industry'])
    tick = perf_counter()
    selected = yearly[yearly[year_col].eq(financial_year)] if financial_year else yearly
    summary = {col:int(selected[col].sum()) for col in counts}
    summary.update(selected_financial_year=financial_year, comparison_financial_year=comparison_year,
                   previous_financial_year=previous_year, partial_year_selected=financial_year is not None and financial_year>=partial_year,
                   status_selected=status is not None, cumulative_startups=int(yearly.total_startups.sum()),
                   latest_completed_year_volume=int(current.total_startups) if current is not None else 0,
                   yoy_growth_percentage=current.yoy_growth_percentage if current is not None else None,
                   absolute_growth=current.absolute_growth if current is not None else None)
    result = dict(summary=pd.DataFrame([summary]), yearly=yearly, cagr=pd.DataFrame(periods), states=states, industries=industries, cohorts=cohorts)
    log('summary_and_result', tick)
    log('cache_miss_total', started)
    return result


def get_growth_trends_data(filters=None):
    filters = filters or {}
    values = [None if filters.get(k) in (None,'','__ALL__') else filters[k] for k in ('financial_year','state','industry','status')]
    tick = perf_counter()
    result = _get_cached_growth_trends_data(*values,get_dataset_version())
    print(f"[GROWTH DATA] cache_call={(perf_counter()-tick)*1000:.2f} ms")
    tick = perf_counter()
    copied = {k:v.copy(deep=True) for k,v in result.items()}
    print(f"[GROWTH DATA] dataframe_copy={(perf_counter()-tick)*1000:.2f} ms")
    return copied


def clear_dashboard_cache():
    """Invalidate data and navigation keys after a committed refresh (offline)."""
    global _dataset_version
    _dataset_version += 1
    _get_cached_growth_trends_data.cache_clear()
    _get_cached_recognition_data.cache_clear()
    _clear_recognition_benchmarks()

    _get_cached_filter_options.cache_clear()
    _get_cached_dashboard_data.cache_clear()
    _get_cached_geography_data.cache_clear()
    _get_cached_industry_sector_data.cache_clear()
    _get_cached_lifecycle_data.cache_clear()


def get_cache_statistics():

    return {
        "filter_options":
            _get_cached_filter_options.cache_info(),

        "dashboard_data":
            _get_cached_dashboard_data.cache_info(),
        "geography_data": _get_cached_geography_data.cache_info(),
        "industry_sector_data": _get_cached_industry_sector_data.cache_info(),
        "recognition_data": _get_cached_recognition_data.cache_info(),
        "recognition_benchmark": _recognition_benchmark_statistics(),
        "growth_trends_data": _get_cached_growth_trends_data.cache_info(),
        "lifecycle_data": _get_cached_lifecycle_data.cache_info()
    }


# =========================================================
# 14. APPLICATION STARTUP INITIALIZATION
# =========================================================

def initialize_dashboard_data():

    warm_up_connection()

    get_filter_options()

    get_filtered_dashboard_data()


# =========================================================
# 15. DATABASE VALIDATION
# =========================================================

if __name__ == "__main__":

    print("=" * 65)
    print("OPTIMIZED DASHBOARD DATA VALIDATION")
    print("=" * 65)

    initialize_dashboard_data()

    options = get_filter_options()

    print("\nFILTER DIMENSIONS")

    print("Financial years:", len(options["years"]))
    print("States:", len(options["states"]))
    print("Industries:", len(options["industries"]))
    print("Statuses:", len(options["statuses"]))

    print("\nEXECUTIVE OVERVIEW")

    data = get_filtered_dashboard_data()

    print(
        data["overview"].to_string(index=False)
    )

    print("\nCACHE STATISTICS")

    print(get_cache_statistics())

    print("=" * 65)
    print("VALIDATION COMPLETED")
    print("=" * 65)
