import streamlit as st
import pandas as pd
from sqlalchemy import create_engine, text
import urllib


@st.cache_resource
def get_engine():
    """Create a cached SQLAlchemy engine connected to Microsoft SQL Server."""
    secrets = st.secrets["connections"]["sqlserver"]
    params = urllib.parse.quote_plus(
        f"DRIVER={{{secrets['driver']}}};"
        f"SERVER={secrets['server']};"
        f"DATABASE={secrets['database']};"
        f"UID={secrets['username']};"
        f"PWD={secrets['password']};"
        "Encrypt=yes;"
        "TrustServerCertificate=no;"
    )
    engine = create_engine(f"mssql+pyodbc:///?odbc_connect={params}")
    return engine


def run_query(query: str) -> pd.DataFrame:
    """Execute a SQL query and return the result as a DataFrame."""
    engine = get_engine()
    with engine.connect() as conn:
        return pd.read_sql_query(text(query), conn)


# --- Streamlit UI ---

st.set_page_config(page_title="SQL Server Explorer", layout="wide")
st.title("SQL Server Explorer")

# Sidebar: connection status
with st.sidebar:
    st.header("Connection")
    try:
        engine = get_engine()
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        st.success("Connected to SQL Server")
    except Exception as e:
        st.error(f"Connection failed: {e}")
        st.stop()

    # List tables
    tables_df = run_query(
        "SELECT TABLE_SCHEMA, TABLE_NAME "
        "FROM INFORMATION_SCHEMA.TABLES "
        "WHERE TABLE_TYPE = 'BASE TABLE' "
        "ORDER BY TABLE_SCHEMA, TABLE_NAME"
    )
    table_options = [
        f"{row.TABLE_SCHEMA}.{row.TABLE_NAME}" for row in tables_df.itertuples()
    ]
    selected_table = st.selectbox("Select a table", table_options)

# Main area: preview selected table
if selected_table:
    st.subheader(f"Preview: {selected_table}")
    schema, table = selected_table.split(".", 1)
    preview_df = run_query(
        f"SELECT TOP 100 * FROM [{schema}].[{table}]"
    )
    st.dataframe(preview_df, use_container_width=True)

# Custom query section
st.subheader("Custom Query")
query = st.text_area("Enter a SQL query", height=150, placeholder="SELECT TOP 10 * FROM ...")

if st.button("Run Query"):
    if query.strip():
        try:
            result_df = run_query(query)
            st.dataframe(result_df, use_container_width=True)
            st.caption(f"{len(result_df)} rows returned")
        except Exception as e:
            st.error(f"Query error: {e}")
