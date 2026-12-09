import os
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
import streamlit as st
from sqlalchemy import create_engine
import urllib

sns.set_theme()
st.set_page_config(page_title="Space Tourism EDA & Cleaning", page_icon="🚀", layout="wide")

st.markdown("""
<style>
[data-testid="stMetricValue"] { font-size: 1.6rem; }
.stTabs [data-baseweb="tab-list"] { gap: 8px; }
.stTabs [data-baseweb="tab"] { padding: 8px 18px; }
</style>
""", unsafe_allow_html=True)

CHANGE_NOTES = {
    'age': "Values outside the valid range (18–90) were treated as invalid and imputed with the column mean, then rounded to a whole number.",
    'gforce_tolerance_score': "Values above the valid maximum (10) were treated as invalid and imputed with the column mean, then rounded to 2 decimals.",
    'health_clearance_score': "Values outside the valid range (0–100) were treated as invalid and imputed with the column mean, then rounded to 2 decimals.",
    'post_flight_rating': "Values outside the valid range (1–5) were treated as invalid. Imputation was applied only to Confirmed, already-flown bookings; every other row is intentionally left missing since a rating doesn't logically exist for it yet.",
    'price_local_currency': "Missing values were imputed with the column mean.",
    'luggage_weight_kg': "Zero values were treated as missing along with existing gaps, then imputed with the most frequent (mode) weight, rounded to 2 decimals.",
    'training_hours_completed': "Missing values were imputed with the column mean, then rounded to a whole number.",
    'ticket_price_usd': "Missing values were imputed with the column mean, and outliers were removed using the IQR method.",
    'spacesuit_size': "Missing values were imputed with the most frequent size.",
    'insurance_purchased': "Missing values were filled with False.",
    'launch_date': "Mixed date formats were parsed into a single datetime format; missing values were filled with the most common date.",
    'booking_created_at': "Mixed date formats were parsed into a single datetime format; missing values were filled with the most common date.",
    'nationality': "Missing values were filled with 'Unknown' instead of dropping the row.",
    'days_before_launch': "New engineered column: days between booking and launch (launch_date − booking_created_at). Rows with a negative value were removed.",
}
DEFAULT_NUMERIC_NOTE = "No range or missing-value fixes were applied to this column."
DEFAULT_CATEGORY_NOTE = "Text was trimmed, lowercased, and extra whitespace was collapsed to fix inconsistent casing."
SKEWED_COLS_FOR_LOG_VIEW = ['ticket_price_usd', 'price_local_currency', 'days_before_launch']
OUTLIER_COLS = ['age', 'ticket_price_usd', 'training_hours_completed', 'gforce_tolerance_score', 'health_clearance_score', 'luggage_weight_kg']


def _env(name, default):
    """Environment variable if it is set and not empty, otherwise the default."""
    value = os.environ.get(name)
    return value if value else default


# Connection defaults. Set the SPACE_TOURISM_* variables in the environment to
# change them without editing this file; the sidebar fields start from these
# values and can still be changed per run. Credentials are never read from the
# sidebar and never stored in the repository.
DEFAULT_DRIVER = _env("SPACE_TOURISM_DRIVER", "ODBC Driver 18 for SQL Server")
DEFAULT_SERVER = _env("SPACE_TOURISM_SERVER", r".\SQLEXPRESS")
DEFAULT_DATABASE = _env("SPACE_TOURISM_DATABASE", "space tourism bookings")
DEFAULT_SOURCE_TABLE = _env("SPACE_TOURISM_SOURCE_TABLE", "space_tourism_bookings")
DEFAULT_TARGET_TABLE = _env("SPACE_TOURISM_TARGET_TABLE", "space tourismB_clean")
DEFAULT_USER = _env("SPACE_TOURISM_USER", "")
DEFAULT_PASSWORD = _env("SPACE_TOURISM_PASSWORD", "")


def get_engine(server, database, driver=None, username=None, password=None):
    """SQL Server engine. SQL authentication when a username is given, Windows
    authentication (Trusted_Connection) when it is not."""
    driver = driver or DEFAULT_DRIVER
    username = DEFAULT_USER if username is None else username
    password = DEFAULT_PASSWORD if password is None else password
    parts = [
        f"Driver={{{driver}}}",
        f"Server={server}",
        f"Database={database}",
        "TrustServerCertificate=yes",
    ]
    if username:
        parts += [f"UID={username}", f"PWD={password}"]
    else:
        parts.append("Trusted_Connection=yes")
    params = urllib.parse.quote_plus(";".join(parts) + ";")
    return create_engine(f"mssql+pyodbc:///?odbc_connect={params}")


def quote_table(name):
    """[schema].[table] for each dotted part, so a name with a space in it or a
    schema prefix reads correctly instead of breaking the query."""
    return ".".join("[" + part.strip().strip("[]") + "]" for part in name.split("."))


def read_table(engine, table_name):
    return pd.read_sql(f"SELECT * FROM {quote_table(table_name)}", engine)


def write_table(engine, df, table_name, schema="dbo", if_exists="replace"):
    df.to_sql(table_name, con=engine, schema=schema, if_exists=if_exists, index=False)


def get_num_cols(data, exclude=('launch_date', 'booking_created_at', 'previous_spaceflights')):
    cols = data.select_dtypes(exclude='object').columns.tolist()
    return [c for c in cols if not any(e in c for e in exclude)]


def get_cat_cols(data, drop_cols=('booking_id', 'passenger_name', 'special_requests', 'agent_notes', 'discount_code_used'), max_unique=20):
    cols = data.select_dtypes(include='object').columns
    return [c for c in cols if c not in drop_cols and data[c].nunique() < max_unique]


def plot_single_histogram(data, col, color='coral'):
    fig, ax = plt.subplots(figsize=(5, 3.5))
    sns.histplot(data=data, x=col, ax=ax, kde=True, color=color, bins=30)
    ax.set_title(col, fontsize=11, fontweight='bold')
    ax.set_ylabel('Count')
    plt.tight_layout()
    return fig


def plot_single_boxplot(data, col, color='skyblue'):
    fig, ax = plt.subplots(figsize=(5, 3.5))
    sns.boxplot(data=data, y=col, ax=ax, color=color)
    ax.set_title(col, fontsize=11, fontweight='bold')
    ax.set_ylabel('')
    plt.tight_layout()
    return fig


def plot_single_countplot(data, col, color='lightgreen', top_n=15):
    order = data[col].value_counts().index[:top_n]
    fig, ax = plt.subplots(figsize=(6, max(2.5, 0.35 * len(order))))
    sns.countplot(data=data, y=col, ax=ax, color=color, order=order)
    ax.set_title(col, fontsize=12, fontweight='bold')
    ax.set_ylabel('')
    ax.set_xlabel('Count')
    plt.tight_layout()
    return fig


def plot_correlation_heatmap(data, cols):
    fig, ax = plt.subplots(figsize=(10, 8))
    sns.heatmap(data[cols].corr(numeric_only=True), annot=True, fmt=".2f", cmap="coolwarm", ax=ax)
    ax.set_title("Correlation Heatmap")
    plt.tight_layout()
    return fig


def plot_single_log_histogram(data, col, color='mediumpurple'):
    values = np.log1p(data[col].clip(lower=0))
    fig, ax = plt.subplots(figsize=(5, 3.5))
    sns.histplot(x=values, ax=ax, kde=True, fill=True, color=color, bins=30)
    ax.set_title(f"Log-transformed {col}", fontsize=11, fontweight='bold')
    ax.set_xlabel(col)
    ax.set_ylabel('Density')
    plt.tight_layout()
    return fig


def plot_previous_spaceflights_bar(data, color='#1f77b4'):
    counts = data['previous_spaceflights'].value_counts().sort_index()
    fig, ax = plt.subplots(figsize=(6, 4))
    sns.barplot(x=counts.index, y=counts.values, color=color, ax=ax)
    ax.set_title("Distribution of Previous Spaceflights Count", fontsize=12, fontweight='bold')
    ax.set_xlabel("Number of Previous Spaceflights")
    ax.set_ylabel("Number of Passengers")
    plt.tight_layout()
    return fig


def plot_flown_before_pie(data):
    has_flown_before = data['previous_spaceflights'] > 0
    counts = has_flown_before.value_counts().sort_index()
    labels = ['First Flight', 'Flew Before']
    colors = ['#1f77b4', '#ff7f0e']
    fig, ax = plt.subplots(figsize=(5, 5))
    wedges, texts, autotexts = ax.pie(
        counts, labels=labels, autopct='%1.1f%%', startangle=140, colors=colors,
        wedgeprops={'edgecolor': 'white', 'linewidth': 2}, textprops={'fontsize': 11},
    )
    for autotext in autotexts:
        autotext.set_color('white')
        autotext.set_fontweight('bold')
    ax.set_title("First-Time vs. Repeat Flyers", fontsize=12, fontweight='bold')
    plt.tight_layout()
    return fig


def clean_data(raw_df):
    stats = {"rows_before": len(raw_df)}

    dropped_cols = ['special_requests', 'agent_notes', 'discount_code_used']
    df_clean = raw_df.drop(columns=dropped_cols)
    stats["dropped_columns"] = dropped_cols

    rows_before_dedup = len(df_clean)
    df_clean = df_clean.drop_duplicates()
    stats["duplicates_removed"] = rows_before_dedup - len(df_clean)

    stats["nationality_filled"] = int(df_clean['nationality'].isna().sum())
    df_clean = df_clean.fillna({'nationality': 'Unknown'})

    df_clean.loc[~df_clean['age'].between(18, 90), 'age'] = np.nan
    df_clean.loc[df_clean['gforce_tolerance_score'] > 10, 'gforce_tolerance_score'] = np.nan
    df_clean.loc[~df_clean['health_clearance_score'].between(0, 100), 'health_clearance_score'] = np.nan
    df_clean.loc[~df_clean['post_flight_rating'].between(1, 5), 'post_flight_rating'] = np.nan
    df_clean.loc[df_clean['previous_spaceflights'] < 0, 'previous_spaceflights'] = np.nan
    df_clean.loc[df_clean['luggage_weight_kg'] == 0, 'luggage_weight_kg'] = np.nan

    stats["missing_before_impute"] = int(df_clean.isnull().sum().sum())

    df_clean = df_clean.fillna({
        'price_local_currency': df_clean['price_local_currency'].mean(),
        'luggage_weight_kg': df_clean['luggage_weight_kg'].dropna().mode()[0],
        'training_hours_completed': df_clean['training_hours_completed'].mean(),
        'ticket_price_usd': df_clean['ticket_price_usd'].mean(),
        'spacesuit_size': df_clean['spacesuit_size'].mode()[0],
        'insurance_purchased': False,
        'age': df_clean['age'].mean(),
        'gforce_tolerance_score': df_clean['gforce_tolerance_score'].mean(),
        'health_clearance_score': df_clean['health_clearance_score'].mean(),
        'previous_spaceflights': df_clean['previous_spaceflights'].mode()[0],
    })

    stats["missing_after_impute"] = int(df_clean.isnull().sum().sum())

    date_cols = ['launch_date', 'booking_created_at']
    for col in date_cols:
        df_clean[col] = pd.to_datetime(df_clean[col], errors='coerce')
        df_clean[col] = df_clean[col].fillna(df_clean[col].mode()[0])

    df_clean['days_before_launch'] = (df_clean['launch_date'] - df_clean['booking_created_at']).dt.days
    rows_before_lead_filter = len(df_clean)
    df_clean = df_clean[df_clean['days_before_launch'] >= 0]
    stats["negative_lead_time_removed"] = rows_before_lead_filter - len(df_clean)

    text_cols = df_clean.select_dtypes(include=['object', 'string']).columns
    for col in text_cols:
        if col == 'booking_id':
            continue
        df_clean[col] = df_clean[col].astype(str).str.strip().str.lower().str.replace(r'\s+', ' ', regex=True)

    flown_mask = (df_clean['booking_status'] == 'confirmed') & (df_clean['launch_date'] < pd.Timestamp.now())
    rating_mean = df_clean.loc[flown_mask, 'post_flight_rating'].mean()
    df_clean.loc[flown_mask & df_clean['post_flight_rating'].isna(), 'post_flight_rating'] = rating_mean
    stats["post_flight_rating_still_missing"] = int(df_clean['post_flight_rating'].isna().sum())

    fx_check = df_clean[df_clean['ticket_price_usd'] > 0].copy()
    fx_check['implied_rate'] = fx_check['price_local_currency'] / fx_check['ticket_price_usd']
    stats["fx_summary"] = fx_check.groupby('currency')['implied_rate'].agg(['mean', 'std', 'count'])

    top_outliers = pd.DataFrame()
    bottom_outliers = pd.DataFrame()
    rows_before_outliers = len(df_clean)
    outlier_cols_present = [c for c in OUTLIER_COLS if c in df_clean.columns]

    for col in outlier_cols_present:
        Q1 = df_clean[col].quantile(0.25)
        Q3 = df_clean[col].quantile(0.75)
        IQR = Q3 - Q1
        lower_bound = Q1 - 1.5 * IQR
        upper_bound = Q3 + 1.5 * IQR

        top_outliers = pd.concat([top_outliers, df_clean[df_clean[col] > upper_bound]])
        bottom_outliers = pd.concat([bottom_outliers, df_clean[df_clean[col] < lower_bound]])
        df_clean = df_clean[(df_clean[col] >= lower_bound) & (df_clean[col] <= upper_bound)]

    stats["outlier_columns"] = outlier_cols_present
    stats["outliers_removed"] = rows_before_outliers - len(df_clean)

    df_clean[['age', 'training_hours_completed', 'previous_spaceflights']] = df_clean[['age', 'training_hours_completed', 'previous_spaceflights']].round(0)
    df_clean['post_flight_rating'] = df_clean['post_flight_rating'].round(1)
    round_cols = ['gforce_tolerance_score', 'health_clearance_score', 'luggage_weight_kg']
    df_clean[round_cols] = df_clean[round_cols].round(2)

    stats["rows_after"] = len(df_clean)

    return df_clean, top_outliers.drop_duplicates(), bottom_outliers.drop_duplicates(), stats


if "df" not in st.session_state:
    st.session_state.df = None
if "df_clean" not in st.session_state:
    st.session_state.df_clean = None
if "clean_stats" not in st.session_state:
    st.session_state.clean_stats = None
if "engine" not in st.session_state:
    st.session_state.engine = None

st.title("🚀 Space Tourism Bookings — EDA & Data Cleaning Pipeline")
st.caption("Extract from SQL Server → Explore → Clean → Explore again → Load back to SQL Server")

with st.sidebar:
    st.header("🔌 Database Connection")
    server = st.text_input("Server", DEFAULT_SERVER)
    database = st.text_input("Database", DEFAULT_DATABASE)
    source_table = st.text_input("Source table", DEFAULT_SOURCE_TABLE)
    target_table = st.text_input("Target table (cleaned)", DEFAULT_TARGET_TABLE)
    st.caption(
        "The defaults come from the SPACE_TOURISM_SERVER, _DATABASE, _SOURCE_TABLE, "
        "_TARGET_TABLE and _DRIVER environment variables. Credentials come from "
        "SPACE_TOURISM_USER and _PASSWORD: set a user for SQL authentication, leave it "
        "unset for Windows authentication. Neither is entered here or stored in the repo."
    )
    load_clicked = st.button("Load Data", use_container_width=True, type="primary")

    st.divider()
    with st.expander("📋 Known data-quality issues in this dataset"):
        st.markdown("""
        - Missing values across ~12 columns (2–10% each)
        - 180 injected exact duplicate rows
        - Inconsistent categorical casing/whitespace (e.g. "SPACEX" vs " Virgin Galactic ")
        - Mixed date formats in `launch_date`
        - Logical missingness in `post_flight_rating` (only set for completed, confirmed flights)
        - `previous_spaceflights` is a count, not a flag — values above 1 are real, not errors
        - Currency mismatch between `ticket_price_usd` and `price_local_currency`
        - A handful of negative/zero `luggage_weight_kg` values (data-entry errors)
        - Some bookings show a launch date earlier than the booking date
        """)

if load_clicked:
    engine = get_engine(server, database)
    st.session_state.df = read_table(engine, source_table)
    st.session_state.df_clean = None
    st.session_state.clean_stats = None
    st.session_state.engine = engine
    st.session_state.target_table = target_table

df = st.session_state.df

if df is None:
    st.info("👈 Enter your connection details in the sidebar and click **Load Data** to begin.")
else:
    top1, top2, top3, top4 = st.columns(4)
    top1.metric("Rows loaded", f"{len(df):,}")
    top2.metric("Columns loaded", df.shape[1])
    if "launch_provider" in df.columns:
        top3.metric("Launch providers", df["launch_provider"].nunique())
    if "destination" in df.columns:
        top4.metric("Destinations", df["destination"].nunique())

    tab_overview, tab_before, tab_cleaning, tab_after, tab_write = st.tabs([
        "🏠 Overview", "🔍 Step 1 · Before Cleaning", "🧹 Step 2 · Cleaning", "✨ Step 3 · After Cleaning", "💾 Step 4 · Save to SQL Server"
    ])

    with tab_overview:
        st.subheader("What this pipeline does")
        st.markdown("""
        1. **Extract** — reads the raw bookings table from SQL Server.
        2. **Explore (before)** — profiles the raw data: shape, missing values, distributions, category frequencies.
        3. **Clean** — drops irrelevant columns, flags out-of-range values, imputes missing values, standardizes text and dates, engineers `days_before_launch`, and removes duplicates/outliers.
        4. **Explore (after)** — re-runs the same profiling on the cleaned data, column by column, so the impact of each fix is visible.
        5. **Load** — writes the cleaned dataset back into SQL Server as a new table.
        """)
        st.subheader("Raw data preview")
        st.dataframe(df.head(10), use_container_width=True)

    with tab_before:
        st.subheader("Dataset profile — raw data")
        col1, col2 = st.columns(2)
        with col1:
            st.write("Missing values (%)")
            st.dataframe((df.isnull().mean() * 100).round(2), use_container_width=True)
        with col2:
            st.write("Numeric summary")
            st.dataframe(df.describe(), use_container_width=True)

        num_cols = get_num_cols(df)
        cat_cols = get_cat_cols(df)

        st.subheader("Numeric columns — distribution & spread")
        for col in num_cols:
            left, right = st.columns(2)
            with left:
                fig = plot_single_histogram(df, col)
                st.pyplot(fig)
                plt.close(fig)
            with right:
                fig = plot_single_boxplot(df, col)
                st.pyplot(fig)
                plt.close(fig)

        st.subheader("Categorical columns")
        for col in cat_cols:
            fig = plot_single_countplot(df, col)
            st.pyplot(fig)
            plt.close(fig)

        st.subheader("Correlation heatmap")
        fig = plot_correlation_heatmap(df, num_cols)
        st.pyplot(fig)
        plt.close(fig)

    with tab_cleaning:
        st.subheader("Cleaning rules applied")
        st.markdown("""
        | Step | Rule |
        |---|---|
        | Drop columns | `special_requests`, `agent_notes`, `discount_code_used` |
        | Remove duplicates | Exact duplicate rows |
        | Missing nationality | Filled with `"Unknown"` |
        | Range validation | `age` in [18, 90], `gforce_tolerance_score` ≤ 10, `health_clearance_score` in [0, 100], `post_flight_rating` in [1, 5], `previous_spaceflights` ≥ 0, `luggage_weight_kg` ≠ 0 — invalid values set to missing, then imputed |
        | Missing-value imputation | Mean for continuous numeric columns, mode for `spacesuit_size` / `luggage_weight_kg` / `previous_spaceflights`, `False` default for `insurance_purchased` |
        | Date standardization | `launch_date`, `booking_created_at` parsed to a single datetime format |
        | Feature engineering | `days_before_launch` = `launch_date` − `booking_created_at`; negative values (launch before booking) removed |
        | Text standardization | Trimmed, lowercased, whitespace-normalized across all text columns (except `booking_id`) |
        | Structural missingness | `post_flight_rating` is only imputed for `Confirmed`, already-flown bookings — every other row is left missing on purpose |
        | Currency check | Implied exchange rate (`price_local_currency` / `ticket_price_usd`) is computed per currency as a diagnostic; correcting mismatches is left to the analyst |
        | Outlier treatment | IQR method on `age`, `ticket_price_usd`, `training_hours_completed`, `gforce_tolerance_score`, `health_clearance_score`, `luggage_weight_kg` |
        | Rounding | Whole numbers for `age` / `training_hours_completed` / `previous_spaceflights`, 1 decimal for `post_flight_rating`, 2 decimals for `gforce_tolerance_score` / `health_clearance_score` / `luggage_weight_kg` |
        """)

        run_clicked = st.button("▶ Run Cleaning", type="primary")

        if run_clicked:
            df_clean, top_outliers, bottom_outliers, stats = clean_data(df)
            st.session_state.df_clean = df_clean
            st.session_state.top_outliers = top_outliers
            st.session_state.bottom_outliers = bottom_outliers
            st.session_state.clean_stats = stats

        stats = st.session_state.clean_stats
        df_clean = st.session_state.df_clean

        if df_clean is None:
            st.info("Click **Run Cleaning** to execute the steps above.")
        else:
            st.success("Cleaning complete.")
            m1, m2, m3, m4 = st.columns(4)
            m1.metric("Rows before → after", f"{stats['rows_before']:,} → {stats['rows_after']:,}", delta=f"-{stats['rows_before'] - stats['rows_after']:,}")
            m2.metric("Duplicate rows removed", f"{stats['duplicates_removed']:,}")
            m3.metric("Outlier rows removed", f"{stats['outliers_removed']:,}")
            m4.metric("Missing values before → after impute", f"{stats['missing_before_impute']:,} → {stats['missing_after_impute']:,}")

            with st.expander("Full breakdown"):
                st.write(f"Columns dropped: {', '.join(stats['dropped_columns'])}")
                st.write(f"Nationality values filled with 'Unknown': {stats['nationality_filled']:,}")
                st.write(f"Rows removed for a negative lead time (launch before booking): {stats['negative_lead_time_removed']:,}")
                st.write(f"post_flight_rating still missing (bookings not Confirmed/flown yet, left as-is): {stats['post_flight_rating_still_missing']:,}")
                st.write(f"Outlier check applied to: {', '.join(stats['outlier_columns'])}")
                st.write("Top outliers detected:")
                st.dataframe(st.session_state.top_outliers.head(), use_container_width=True)
                st.write("Bottom outliers detected:")
                st.dataframe(st.session_state.bottom_outliers.head(), use_container_width=True)

            with st.expander("💱 Currency consistency check"):
                st.caption("Implied exchange rate per currency (price_local_currency / ticket_price_usd). A high std relative to the mean signals inconsistent conversions worth investigating.")
                st.dataframe(stats["fx_summary"], use_container_width=True)

    with tab_after:
        df_clean = st.session_state.df_clean

        if df_clean is None:
            st.info("Run cleaning in the previous tab first.")
        else:
            st.subheader("Dataset profile — cleaned data")
            col1, col2 = st.columns(2)
            with col1:
                st.write("Missing values")
                st.dataframe(df_clean.isnull().sum(), use_container_width=True)
            with col2:
                st.write("Numeric summary")
                st.dataframe(df_clean.describe(), use_container_width=True)

            num_cols = get_num_cols(df_clean)
            cat_cols = get_cat_cols(df_clean)

            st.subheader("Numeric columns — before vs. after")
            for col in num_cols:
                if col in df.columns:
                    left, right = st.columns(2)
                    with left:
                        st.caption("Before")
                        fig = plot_single_boxplot(df, col, color='lightcoral')
                        st.pyplot(fig)
                        plt.close(fig)
                    with right:
                        st.caption("After")
                        fig = plot_single_boxplot(df_clean, col, color='skyblue')
                        st.pyplot(fig)
                        plt.close(fig)
                else:
                    st.caption("🆕 New engineered column")
                    fig = plot_single_boxplot(df_clean, col, color='mediumpurple')
                    st.pyplot(fig)
                    plt.close(fig)
                st.info(CHANGE_NOTES.get(col, DEFAULT_NUMERIC_NOTE))
                st.divider()

            st.subheader("Previous spaceflights — handled separately")
            st.info("This column is a count, not a flag, so it's excluded from the generic grid above and validated on its own: only negative (impossible) values are treated as invalid, real counts of 2, 3, 4… are kept.")
            left, right = st.columns(2)
            with left:
                fig = plot_previous_spaceflights_bar(df_clean)
                st.pyplot(fig)
                plt.close(fig)
            with right:
                fig = plot_flown_before_pie(df_clean)
                st.pyplot(fig)
                plt.close(fig)
            st.divider()

            st.subheader("Categorical columns — before vs. after")
            for col in cat_cols:
                left, right = st.columns(2)
                with left:
                    st.caption("Before")
                    if col in df.columns:
                        fig = plot_single_countplot(df, col, color='lightcoral')
                        st.pyplot(fig)
                        plt.close(fig)
                with right:
                    st.caption("After")
                    fig = plot_single_countplot(df_clean, col, color='lightgreen')
                    st.pyplot(fig)
                    plt.close(fig)
                st.info(CHANGE_NOTES.get(col, DEFAULT_CATEGORY_NOTE))
                st.divider()

            st.subheader("Correlation heatmap (cleaned)")
            fig = plot_correlation_heatmap(df_clean, num_cols)
            st.pyplot(fig)
            plt.close(fig)

            skewed_present = [c for c in SKEWED_COLS_FOR_LOG_VIEW if c in df_clean.columns]
            if skewed_present:
                with st.expander("📉 Log-transformed view (for right-skewed columns)"):
                    st.caption("These columns are heavily right-skewed; a log1p transform makes the shape easier to read.")
                    for col in skewed_present:
                        fig = plot_single_log_histogram(df_clean, col)
                        st.pyplot(fig)
                        plt.close(fig)

    with tab_write:
        df_clean = st.session_state.df_clean

        if df_clean is None:
            st.info("Run cleaning first before writing to SQL Server.")
        else:
            st.write(f"Ready to write **{len(df_clean):,} rows** into `dbo.{st.session_state.target_table}`.")
            if st.button("💾 Write Cleaned Data to SQL Server", type="primary"):
                write_table(st.session_state.engine, df_clean, st.session_state.target_table)
                st.success(f"Inserted {len(df_clean):,} rows into dbo.{st.session_state.target_table}")
