# app.py
# TowfiiqStore - Final Streamlit app (Dashboard first)
# Save as C:\Users\hibo\Desktop\TowfiiqStore\app.py
# Run: python -m streamlit run app.py

import streamlit as st
import sqlite3
from sqlite3 import Connection
import pandas as pd
import plotly.express as px
import hashlib
import datetime
import time
import io
import base64
import os

# ---------------- Config ----------------
DB_FILE = "towfiiqstore.db"
SPLASH_SECONDS = 5
CURRENCY = "ETB"
AUTO_REFRESH_SECONDS = 30  # dashboard auto refresh

# ---------------- Utilities ----------------
def get_conn() -> Connection:
    conn = sqlite3.connect(DB_FILE, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn

def hash_pw(password: str) -> str:
    return hashlib.sha256(password.encode("utf-8")).hexdigest()

def init_db():
    conn = get_conn()
    c = conn.cursor()
    # tables
    c.executescript("""
    CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT UNIQUE,
        password TEXT,
        role TEXT,
        approved INTEGER DEFAULT 0
    );
    CREATE TABLE IF NOT EXISTS products (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT,
        category TEXT,
        unit TEXT,
        quantity REAL,
        cost_price REAL,
        sell_price REAL,
        low_stock_threshold REAL DEFAULT 5,
        expiry_date TEXT
    );
    CREATE TABLE IF NOT EXISTS sales (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        datetime TEXT,
        user_id INTEGER,
        items TEXT,
        total REAL
    );
    CREATE TABLE IF NOT EXISTS expenses (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        datetime TEXT,
        category TEXT,
        amount REAL,
        note TEXT,
        daily INTEGER DEFAULT 0
    );
    CREATE TABLE IF NOT EXISTS reg_requests (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT,
        password TEXT,
        role TEXT,
        created_at TEXT
    );
    CREATE TABLE IF NOT EXISTS settings (
        id INTEGER PRIMARY KEY CHECK (id = 1),
        shop_name TEXT,
        logo_path TEXT,
        currency TEXT
    );
    """)
    conn.commit()
    cur = conn.cursor()
    # default admin
    cur.execute("SELECT COUNT(*) FROM users WHERE role='Admin'")
    if cur.fetchone()[0] == 0:
        cur.execute("INSERT INTO users (username,password,role,approved) VALUES (?,?,?,1)",
                    ("admin", hash_pw("admin123"), "Admin", 1))
        conn.commit()
    # default settings row
    cur.execute("SELECT COUNT(*) FROM settings")
    if cur.fetchone()[0] == 0:
        cur.execute("INSERT INTO settings (id, shop_name, logo_path, currency) VALUES (1,?,?,?)",
                    ("Towfiiq General Store", "", CURRENCY))
        conn.commit()
    conn.close()

# inline TS SVG logo -> Data URI
TS_SVG = """
<svg width="120" height="120" viewBox="0 0 96 96" xmlns="http://www.w3.org/2000/svg">
  <defs>
    <linearGradient id="g1" x1="0" x2="1" y1="0" y2="1">
      <stop offset="0%" stop-color="#E4B126"/>
      <stop offset="100%" stop-color="#0A8754"/>
    </linearGradient>
  </defs>
  <circle cx="48" cy="48" r="44" fill="#0f1720"/>
  <text x="50%" y="52%" font-family="Poppins, Arial, sans-serif" font-size="36" font-weight="700"
        text-anchor="middle" fill="url(#g1)" dominant-baseline="middle">TS</text>
</svg>
"""
TS_DATAURI = "data:image/svg+xml;base64," + base64.b64encode(TS_SVG.encode()).decode()

# ---------------- Streamlit Page ----------------
st.set_page_config(page_title="Towfiiq General Store", layout="wide", page_icon=TS_DATAURI)
init_db()

# ---------------- Theme / session defaults ----------------
if "theme" not in st.session_state:
    st.session_state.theme = "Dark"  # default dark luxury
if "splash" not in st.session_state:
    st.session_state.splash = False
if "page" not in st.session_state:
    st.session_state.page = "Dashboard"   # Dashboard is first page now
if "user" not in st.session_state:
    # auto-login admin user (login disabled mode)
    conn_tmp = get_conn()
    cur_tmp = conn_tmp.cursor()
    cur_tmp.execute("SELECT * FROM users WHERE username=?", ("admin",))
    adm = cur_tmp.fetchone()
    conn_tmp.close()
    if adm:
        st.session_state.user = {"id": adm["id"], "username": adm["username"], "role": adm["role"]}
    else:
        st.session_state.user = {"id": 1, "username": "admin", "role": "Admin"}

# ---------------- Splash screen ----------------
def show_splash():
    splash_html = f"""
    <style>
    .splash-wrap {{
      display:flex;align-items:center;justify-content:center;height:70vh;flex-direction:column;
      background: linear-gradient(180deg,#081018 0%, #0e1a22 100%);
      color: #e6eef0;
    }}
    .spinner {{
      width:80px;height:80px;border-radius:50%;
      border:8px solid rgba(255,255,255,0.06);
      border-top:8px solid #E4B126;
      border-left:8px solid #0A8754;
      animation: spin 1.1s linear infinite;
      box-shadow: 0 8px 30px rgba(4,120,87,0.08);
      margin-bottom:18px;
    }}
    @keyframes spin {{0% {{transform:rotate(0deg);}} 100% {{transform:rotate(360deg);}}}}
    .loading-text {{ font-family:Poppins, Inter, Arial; font-size:18px; color:#cfeee0; margin-top:8px; }}
    </style>
    <div class="splash-wrap">
      <img src="{TS_DATAURI}" width="110" style="border-radius:14px;box-shadow:0 10px 30px rgba(0,0,0,0.6)"/>
      <div class="spinner"></div>
      <div class="loading-text">Loading TowfiiqStore... please wait 💚💛</div>
    </div>
    """
    st.markdown(splash_html, unsafe_allow_html=True)

if not st.session_state.splash:
    show_splash()
    time.sleep(SPLASH_SECONDS)
    st.session_state.splash = True
    st.rerun()

# ---------------- CSS (dark & gold luxury) ----------------
st.markdown("""
<style>
/* base */
body { background: linear-gradient(180deg,#07080a, #0b1220); color: #e6eef0; }
[data-testid="stSidebar"] { background: linear-gradient(180deg,#061116,#08202b); color: #fff; padding:16px; }
[data-testid="stSidebar"] .block-container { padding-top:8px; }
h1, h2, h3, h4 { color: #f8fafc; font-family: Poppins, Inter, Arial; }
.card { background: rgba(255,255,255,0.03); border-radius:12px; padding:14px; box-shadow: 0 8px 24px rgba(2,6,23,0.5); }
/* topbar small */
.topbar { display:flex;align-items:center;justify-content:space-between;padding:8px 12px;margin-bottom:8px; }
.metric { background: linear-gradient(180deg, rgba(255,255,255,0.03), rgba(255,255,255,0.01)); border-radius:10px; padding:12px; }
/* table style override */
.stDataFrame table { background: transparent; color: #e6eef0; border-collapse: collapse; }
.stButton>button { background-color: #0A8754; color: white; border-radius:8px; padding:6px 12px; border: none; }
.stButton>button:hover { background-color:#E4B126; color:#081018; transform: translateY(-1px); }
/* success */
.success-box { background-color: #074d1b; color: #dff8e2; padding:10px;border-radius:8px; }
/* small muted */
.small-muted { color: #9fb0b0; font-size:13px; }
/* responsive padding */
@media (max-width: 600px) {
  .card { padding:10px; }
}
</style>
""", unsafe_allow_html=True)

# ---------------- Sidebar ----------------
with st.sidebar:
    st.markdown(f"<div style='display:flex;align-items:center;gap:12px;margin-bottom:10px'>"
                f"<img src='{TS_DATAURI}' width='48' style='border-radius:10px;box-shadow:0 8px 24px rgba(4,120,87,0.06)'/>"
                f"<div style='font-family:Poppins,Inter,Arial;font-weight:700;font-size:18px;'>Towfiiq General Store</div></div>", unsafe_allow_html=True)
    st.markdown("<div class='small-muted'>Smart Business Management</div>", unsafe_allow_html=True)
    st.markdown("---")
    page = st.radio("Navigation", ["Dashboard","Inventory","Sales (POS)","Expenses","Reports","Users & Requests","Settings","Backup"],
                    index=["Dashboard","Inventory","Sales (POS)","Expenses","Reports","Users & Requests","Settings","Backup"].index(st.session_state.page))
    st.session_state.page = page
    st.markdown("---")
    st.markdown("**Theme**")
    theme_choice = st.selectbox("Mode", ["Dark","Light"], index=0 if st.session_state.theme=="Dark" else 1)
    if theme_choice != st.session_state.theme:
        st.session_state.theme = theme_choice
        if theme_choice == "Light":
            st.markdown("""
            <style>
            body { background: linear-gradient(180deg,#F9FAFB,#F3F7F4); color:#0b1720; }
            [data-testid="stSidebar"] { background: linear-gradient(180deg,#ffffff,#f3f6f8); color:#0b1720; }
            .card { background: white; color:#0b1720; box-shadow: 0 6px 18px rgba(0,0,0,0.04); }
            .stButton>button { background-color:#0A8754; color:white; }
            </style>
            """, unsafe_allow_html=True)
        else:
            st.experimental_rerun()
    st.markdown("---")
    st.markdown(f"Logged in as **{st.session_state.user['username']}** ({st.session_state.user['role']})")
    if st.button("Logout"):
        if "user" in st.session_state:
            del st.session_state["user"]
        st.experimental_rerun()

# ---------------- DB connection ----------------
conn = get_conn()
cur = conn.cursor()

# ---- helper functions ----
def fetch_products_df():
    return pd.read_sql_query("SELECT * FROM products ORDER BY id DESC", conn)

def low_stock_df():
    return pd.read_sql_query("SELECT id,name,quantity,low_stock_threshold FROM products WHERE quantity <= low_stock_threshold", conn)

def expiry_soon_df(days=7):
    return pd.read_sql_query("SELECT id,name,expiry_date FROM products WHERE expiry_date IS NOT NULL AND date(expiry_date) <= date('now', ?)", conn, params=(f'+{days} days',))

def export_df_to_excel(dfs: dict, filename="report.xlsx"):
    out = io.BytesIO()
    with pd.ExcelWriter(out, engine="openpyxl") as writer:
        for sheet_name, df in dfs.items():
            df.to_excel(writer, sheet_name=sheet_name, index=False)
    return out.getvalue()

# ---------------- Pages ----------------

# ---------- DASHBOARD (first page) ----------
if st.session_state.page == "Dashboard":
    st.markdown("<div class='topbar'><div><h2 style='margin:0'>Dashboard</h2><div class='small-muted'>Overview & quick insights</div></div></div>", unsafe_allow_html=True)
    # fetch data
    df_sales_all = pd.read_sql_query("SELECT * FROM sales", conn, parse_dates=["datetime"])
    df_exp_all = pd.read_sql_query("SELECT * FROM expenses", conn, parse_dates=["datetime"])
    df_prod = fetch_products_df()

    # compute today's metrics
    today_str = datetime.date.today().isoformat()
    if not df_sales_all.empty:
        df_sales_all['date'] = pd.to_datetime(df_sales_all['datetime']).dt.date
        today_sales_total = df_sales_all[df_sales_all['date'] == datetime.date.today()]['total'].sum()
    else:
        today_sales_total = 0.0
    if not df_exp_all.empty:
        df_exp_all['date'] = pd.to_datetime(df_exp_all['datetime']).dt.date
        today_exp_total = df_exp_all[df_exp_all['date'] == datetime.date.today()]['amount'].sum()
    else:
        today_exp_total = 0.0

    total_items_in_stock = df_prod['quantity'].sum() if not df_prod.empty else 0.0

    # profit today: approximate using sales items stored as strings (if available) or total - expenses
    # best-effort: use sales.total - today's expenses
    today_profit = today_sales_total - today_exp_total

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Today's Sales (ETB)", f"{today_sales_total:,.2f}")
    c2.metric("Today's Expenses (ETB)", f"{today_exp_total:,.2f}")
    c3.metric("Items in Stock", f"{total_items_in_stock:,.3f}")
    c4.metric("Today's Profit (ETB)", f"{today_profit:,.2f}")

    st.markdown("---")
    left, right = st.columns([2,1])
    with left:
        st.markdown("<div class='card'>", unsafe_allow_html=True)
        st.markdown("### Daily Sales Trend (last 30 days)")
        if not df_sales_all.empty:
            df_sales_all['date'] = pd.to_datetime(df_sales_all['datetime']).dt.date
            daily = df_sales_all.groupby('date').sum().reset_index().tail(30)
            fig = px.line(daily, x='date', y='total', title='Daily Sales (Last 30 days)', markers=True, color_discrete_sequence=["#4FC3F7"])
            fig.update_layout(template="plotly_dark", transition={'duration':800,'easing':'cubic-in-out'})
            st.plotly_chart(fig, use_container_width=True)
        else:
            st.info("No sales yet.")
        st.markdown("</div>", unsafe_allow_html=True)

        st.markdown("<div class='card' style='margin-top:12px'>", unsafe_allow_html=True)
        st.markdown("### Monthly Profit vs Expenses (last 12 months)")
        if not df_sales_all.empty or not df_exp_all.empty:
            # prepare monthly aggregates
            if not df_sales_all.empty:
                df_sales_all['month'] = pd.to_datetime(df_sales_all['datetime']).dt.to_period('M').astype(str)
                sales_month = df_sales_all.groupby('month')['total'].sum().reset_index()
            else:
                sales_month = pd.DataFrame(columns=['month','total'])
            if not df_exp_all.empty:
                df_exp_all['month'] = pd.to_datetime(df_exp_all['datetime']).dt.to_period('M').astype(str)
                exp_month = df_exp_all.groupby('month')['amount'].sum().reset_index()
            else:
                exp_month = pd.DataFrame(columns=['month','amount'])
            months = pd.date_range(end=datetime.date.today(), periods=12, freq='M').to_period('M').astype(str)
            dfm = pd.DataFrame({'month': months})
            dfm = dfm.merge(sales_month, on='month', how='left').merge(exp_month, on='month', how='left')
            dfm = dfm.fillna(0)
            fig2 = px.bar(dfm, x='month', y=['total','amount'], barmode='group', title='Monthly Sales vs Expenses', labels={'value':'ETB','variable':'Series'})
            fig2.update_layout(template="plotly_dark", transition={'duration':900,'easing':'cubic-in-out'})
            st.plotly_chart(fig2, use_container_width=True)
        else:
            st.info("No sales or expenses data yet.")
        st.markdown("</div>", unsafe_allow_html=True)

    with right:
        st.markdown("<div class='card'>", unsafe_allow_html=True)
        st.markdown("### Notifications")
        low = low_stock_df()
        exp_soon = expiry_soon_df(7)
        if not low.empty:
            st.warning(f"Low stock items: {len(low)}")
            st.dataframe(low)
        else:
            st.success("No low-stock items.")
        if not exp_soon.empty:
            st.warning("Expiry soon:")
            st.dataframe(exp_soon)
        st.markdown("</div>", unsafe_allow_html=True)

    # auto refresh
    st.markdown(f"<div style='font-size:12px;color:#9fb0b0;margin-top:8px'>Auto-refresh every {AUTO_REFRESH_SECONDS}s</div>", unsafe_allow_html=True)
    st.query_params["_refresh"] = int(time.time())  # keep url state change
  # keep url state change
    # simple auto-refresh trigger: rerun after AUTO_REFRESH_SECONDS by using st.experimental_rerun with timeout via sleep in background not ideal,
    # Instead show manual refresh button and timestamp
    if st.button("Refresh Now"):
        st.experimental_rerun()
    st.markdown(f"<div style='font-size:12px;color:#9fb0b0;margin-top:6px'>Last checked: {datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')}</div>", unsafe_allow_html=True)

# ---------- INVENTORY ----------
if st.session_state.page == "Inventory":
    st.markdown("<div style='display:flex;align-items:center;justify-content:space-between'><div><h2 style='margin:0'>Inventory</h2><div class='small-muted'>Products & stock overview</div></div><div style='text-align:right'><b>Currency: ETB</b></div></div>", unsafe_allow_html=True)
    colL, colR = st.columns([2,1])
    with colL:
        st.markdown("<div class='card'>", unsafe_allow_html=True)
        st.markdown("### Add / Edit Product")
        with st.form("add_product_form", clear_on_submit=True):
            pname = st.text_input("Product name")
            pcat = st.text_input("Category")
            unit = st.text_input("Unit (e.g. kg, pc)", value="pc")
            qty = st.number_input("Quantity", min_value=0.0, format="%.3f", value=0.0)
            cost_price = st.number_input("Cost price (ETB)", min_value=0.0, format="%.2f", value=0.0)
            sell_price = st.number_input("Selling price (ETB)", min_value=0.0, format="%.2f", value=0.0)
            low_thresh = st.number_input("Low stock threshold", min_value=0.0, value=5.0)
            expiry = st.date_input("Expiry date (optional)", value=None)
            if st.form_submit_button("Save Product"):
                cur.execute("""INSERT INTO products (name,category,unit,quantity,cost_price,sell_price,low_stock_threshold,expiry_date)
                            VALUES (?,?,?,?,?,?,?,?)""",
                            (pname, pcat, unit, qty, cost_price, sell_price, low_thresh, expiry.isoformat() if expiry else None))
                conn.commit()
                st.success("Product saved.")
        st.markdown("</div>", unsafe_allow_html=True)

        st.markdown("<div style='margin-top:12px' class='card'>", unsafe_allow_html=True)
        st.markdown("### All Products")
        dfp = fetch_products_df()
        if dfp.empty:
            st.info("No products yet. Add using the form above.")
        else:
            st.dataframe(dfp, use_container_width=True)
            st.markdown("#### Quick operations")
            p_id = st.number_input("Product ID (for quick ops)", min_value=0, step=1)
            op = st.selectbox("Operation", ["--select--","Reduce quantity (sell)","Increase quantity (purchase)","Delete product"])
            if op == "Reduce quantity (sell)":
                amt = st.number_input("Quantity to reduce (decimal allowed)", min_value=0.001, format="%.3f", key="r_amt")
                if st.button("Apply reduce"):
                    cur.execute("SELECT quantity,name,unit FROM products WHERE id=?", (p_id,))
                    r = cur.fetchone()
                    if r:
                        if amt <= r["quantity"]:
                            newq = r["quantity"] - amt
                            cur.execute("UPDATE products SET quantity=? WHERE id=?", (newq, p_id))
                            conn.commit()
                            st.success(f"Sold {amt} {r['unit']} of {r['name']}. New qty: {newq:.3f}")
                        else:
                            st.error("Not enough quantity.")
                    else:
                        st.error("Product not found.")
            elif op == "Increase quantity (purchase)":
                amt2 = st.number_input("Quantity to add", min_value=0.001, format="%.3f", key="inc_amt")
                if st.button("Apply increase"):
                    cur.execute("SELECT quantity,name FROM products WHERE id=?", (p_id,))
                    r = cur.fetchone()
                    if r:
                        newq = r["quantity"] + amt2
                        cur.execute("UPDATE products SET quantity=? WHERE id=?", (newq, p_id))
                        conn.commit()
                        st.success(f"Increased {r['name']} by {amt2}. New qty: {newq:.3f}")
                    else:
                        st.error("Product not found.")
            elif op == "Delete product":
                if st.button("Delete product now"):
                    cur.execute("DELETE FROM products WHERE id=?", (p_id,))
                    conn.commit()
                    st.success("Product deleted (if existed).")
        st.markdown("</div>", unsafe_allow_html=True)

    with colR:
        st.markdown("<div class='card'>", unsafe_allow_html=True)
        st.markdown("### Quick Stats")
        df_sales_all = pd.read_sql_query("SELECT * FROM sales", conn, parse_dates=["datetime"])
        df_exp_all = pd.read_sql_query("SELECT * FROM expenses", conn, parse_dates=["datetime"])
        total_sales = df_sales_all["total"].sum() if not df_sales_all.empty else 0.0
        total_exp = df_exp_all["amount"].sum() if not df_exp_all.empty else 0.0
        df_prod = fetch_products_df()
        stock_value = (df_prod["quantity"] * df_prod["cost_price"]).sum() if not df_prod.empty else 0.0
        st.metric("Total Sales (ETB)", f"{total_sales:,.2f}")
        st.metric("Total Expenses (ETB)", f"{total_exp:,.2f}")
        st.metric("Stock Value (ETB)", f"{stock_value:,.2f}")
        low = low_stock_df()
        if not low.empty:
            st.warning(f"Low stock items: {len(low)}")
            st.dataframe(low)
        else:
            st.success("No low-stock items.")
        # expiry soon
        exp_soon = expiry_soon_df(7)
        if not exp_soon.empty:
            st.warning("Expiry Soon:")
            st.dataframe(exp_soon)
        st.markdown("</div>", unsafe_allow_html=True)

# ---------- SALES (POS) ----------
if st.session_state.page == "Sales (POS)":
    st.header("Point of Sale (POS)")
    dfp = fetch_products_df()
    if dfp.empty:
        st.info("No products available.")
    else:
        prod_map = {row["id"]: row for row in dfp.to_dict(orient="records")}
        with st.form("pos_form"):
            sel = st.selectbox("Select product", options=dfp["id"], format_func=lambda x: f"{prod_map[x]['name']} ({prod_map[x]['quantity']} {prod_map[x]['unit']})")
            qty = st.number_input("Quantity to sell (supports decimals)", min_value=0.001, format="%.3f", value=1.0)
            discount = st.number_input("Discount (ETB)", min_value=0.0, format="%.2f", value=0.0)
            item = prod_map[sel]
            line_total = qty * item["sell_price"] - discount
            st.write(f"Line total: {line_total:,.2f} {CURRENCY}")
            if st.form_submit_button("Make Sale"):
                if qty <= item["quantity"]:
                    new_qty = item["quantity"] - qty
                    cur.execute("UPDATE products SET quantity=? WHERE id=?", (new_qty, sel))
                    items_str = f"{item['name']}|{qty}|{item['sell_price']}"
                    cur.execute("INSERT INTO sales (datetime,user_id,items,total) VALUES (?,?,?,?)",
                                (datetime.datetime.now().isoformat(), st.session_state.user["id"], items_str, line_total))
                    conn.commit()
                    st.success(f"✅ Sale recorded: {qty} {item['unit']} of {item['name']}.")
                    st.markdown('<div class="success-box">Sale recorded successfully</div>', unsafe_allow_html=True)
                else:
                    st.error("Not enough stock.")

# ---------- EXPENSES ----------
if st.session_state.page == "Expenses":
    st.header("Expense Management")
    colL, colR = st.columns([2,1])
    with colL:
        with st.form("expense_form", clear_on_submit=True):
            cat = st.selectbox("Category", ["Rent","Transport","Salaries","Utilities","Daily - Food","Other"])
            amt = st.number_input("Amount (ETB)", min_value=0.0, format="%.2f")
            note = st.text_input("Note (optional)")
            daily = 1 if "Daily" in cat else 0
            if st.form_submit_button("Add Expense"):
                cur.execute("INSERT INTO expenses (datetime,category,amount,note,daily) VALUES (?,?,?,?,?)",
                            (datetime.datetime.now().isoformat(), cat, amt, note, daily))
                conn.commit()
                st.success("Expense recorded.")
    with colR:
        st.markdown("<div class='card'><h4>Expense Summary</h4>", unsafe_allow_html=True)
        df_exp_all = pd.read_sql_query("SELECT * FROM expenses ORDER BY datetime DESC", conn, parse_dates=["datetime"])
        total_exp = df_exp_all["amount"].sum() if not df_exp_all.empty else 0.0
        st.metric("Total Expenses (ETB)", f"{total_exp:,.2f}")
        st.markdown("</div>", unsafe_allow_html=True)

    st.markdown("---")
    if not df_exp_all.empty:
        df_exp_all["month"] = pd.to_datetime(df_exp_all["datetime"]).dt.to_period("M").astype(str)
        dfm = df_exp_all.groupby("month").sum().reset_index()
        fig_m = px.bar(dfm, x="month", y="amount", title="Monthly Expenses", text="amount", color_discrete_sequence=["#E4B126"])
        fig_m.update_layout(transition={'duration':900,'easing':'cubic-in-out'}, xaxis_title="Month", yaxis_title=f"Amount ({CURRENCY})", template="plotly_dark")
        st.plotly_chart(fig_m, use_container_width=True)
        df_exp_all["day"] = pd.to_datetime(df_exp_all["datetime"]).dt.date
        dfd = df_exp_all.groupby("day").sum().tail(30).reset_index()
        fig_d = px.line(dfd, x="day", y="amount", title="Daily Expenses (30 days)", markers=True, color_discrete_sequence=["#0A8754"])
        fig_d.update_layout(transition={'duration':900,'easing':'cubic-in-out'}, template="plotly_dark")
        st.plotly_chart(fig_d, use_container_width=True)
    else:
        st.info("No expenses yet.")

    st.markdown("### Expense History")
    st.dataframe(df_exp_all, use_container_width=True)

# ---------- REPORTS ----------
if st.session_state.page == "Reports":
    st.header("Reports")
    option = st.selectbox("Report Type", ["Daily","Weekly","Monthly","Yearly","Custom"])
    if option != "Custom":
        today = datetime.date.today()
        if option == "Daily":
            start = datetime.datetime.combine(today, datetime.time.min)
            end = datetime.datetime.combine(today, datetime.time.max)
        elif option == "Weekly":
            start = datetime.datetime.combine(today - datetime.timedelta(days=7), datetime.time.min)
            end = datetime.datetime.combine(today, datetime.time.max)
        elif option == "Monthly":
            start = datetime.datetime.combine(today.replace(day=1), datetime.time.min)
            end = datetime.datetime.combine(today, datetime.time.max)
        elif option == "Yearly":
            start = datetime.datetime.combine(today.replace(month=1, day=1), datetime.time.min)
            end = datetime.datetime.combine(today, datetime.time.max)
    else:
        sdate = st.date_input("Start date", value=datetime.date.today() - datetime.timedelta(days=30))
        edate = st.date_input("End date", value=datetime.date.today())
        start = datetime.datetime.combine(sdate, datetime.time.min)
        end = datetime.datetime.combine(edate, datetime.time.max)

    cur.execute("SELECT * FROM sales WHERE datetime BETWEEN ? AND ?", (start.isoformat(), end.isoformat()))
    srows = cur.fetchall()
    sales_df = pd.DataFrame(srows, columns=srows[0].keys()) if srows else pd.DataFrame(columns=["id","datetime","user_id","items","total"])
    cur.execute("SELECT * FROM expenses WHERE datetime BETWEEN ? AND ?", (start.isoformat(), end.isoformat()))
    erows = cur.fetchall()
    exp_df = pd.DataFrame(erows, columns=erows[0].keys()) if erows else pd.DataFrame(columns=["id","datetime","category","amount","note","daily"])

    st.markdown("### Summary")
    st.write(f"Total Sales: ETB {sales_df['total'].sum() if not sales_df.empty else 0:.2f}")
    st.write(f"Total Expenses: ETB {exp_df['amount'].sum() if not exp_df.empty else 0:.2f}")
    st.write(f"Net: ETB {(sales_df['total'].sum() if not sales_df.empty else 0) - (exp_df['amount'].sum() if not exp_df.empty else 0):.2f}")

    # animated charts
    if not sales_df.empty:
        sales_df["date"] = pd.to_datetime(sales_df["datetime"]).dt.date
        ss = sales_df.groupby("date").sum().reset_index()
        fig_s = px.line(ss, x="date", y="total", title="Sales over time", markers=True, color_discrete_sequence=["#4FC3F7"])
        fig_s.update_layout(transition={'duration':900,'easing':'cubic-in-out'}, template="plotly_dark")
        st.plotly_chart(fig_s, use_container_width=True)
    if not exp_df.empty:
        exp_df["date"] = pd.to_datetime(exp_df["datetime"]).dt.date
        es = exp_df.groupby("date").sum().reset_index()
        fig_e = px.bar(es, x="date", y="amount", title="Expenses over time", color_discrete_sequence=["#E4B126"])
        fig_e.update_layout(transition={'duration':900,'easing':'cubic-in-out'}, template="plotly_dark")
        st.plotly_chart(fig_e, use_container_width=True)

    if st.button("Export report to Excel"):
        dfs = {"sales": sales_df, "expenses": exp_df}
        xldata = export_df_to_excel(dfs, filename=f"report_{option}.xlsx")
        st.download_button("Download Excel", data=xldata, file_name=f"report_{option}.xlsx")

# ---------- USERS & REQUESTS ----------
if st.session_state.page == "Users & Requests":
    st.header("Users & Registration Requests")
    if st.session_state.user["role"] != "Admin":
        st.error("Only Admin can manage users and requests.")
    else:
        pending = pd.read_sql_query("SELECT * FROM reg_requests ORDER BY created_at DESC", conn)
        st.subheader("Pending Requests")
        st.dataframe(pending, use_container_width=True)
        req_id = st.number_input("Approve Request ID", min_value=0, step=1)
        if st.button("Approve Request"):
            cur.execute("SELECT * FROM reg_requests WHERE id=?", (req_id,))
            rr = cur.fetchone()
            if rr:
                try:
                    cur.execute("INSERT INTO users (username,password,role,approved) VALUES (?,?,?,1)", (rr["username"], rr["password"], rr["role"]))
                    cur.execute("DELETE FROM reg_requests WHERE id=?", (req_id,))
                    conn.commit()
                    st.success("User approved.")
                except Exception as e:
                    st.error("Error: " + str(e))
            else:
                st.error("Request not found.")
        st.markdown("---")
        st.subheader("All Users")
        users_df = pd.read_sql_query("SELECT id,username,role,approved FROM users", conn)
        st.dataframe(users_df, use_container_width=True)
        delu = st.number_input("Delete user ID", min_value=0, step=1, key="delu")
        if st.button("Delete user"):
            if delu and delu != st.session_state.user["id"]:
                cur.execute("DELETE FROM users WHERE id=?", (delu,))
                conn.commit()
                st.success("User deleted.")
            else:
                st.error("Cannot delete current admin or invalid ID.")

# ---------- SETTINGS ----------
if st.session_state.page == "Settings":
    st.header("Settings (Admin only)")
    if st.session_state.user["role"] != "Admin":
        st.error("Only Admin can access settings.")
    else:
        s = pd.read_sql_query("SELECT * FROM settings WHERE id=1", conn).iloc[0]
        shop_name = st.text_input("Shop name", value=s["shop_name"])
        logo = st.text_input("Logo URL or local path", value=s["logo_path"])
        st.write(f"Currency: {s['currency']} (fixed)")
        if st.button("Save settings"):
            cur.execute("UPDATE settings SET shop_name=?, logo_path=? WHERE id=1", (shop_name, logo))
            conn.commit()
            st.success("Settings saved.")
        st.markdown("---")
        st.subheader("Admin: Change password for a user")
        uid = st.number_input("User ID to change password", min_value=1, step=1)
        newpw = st.text_input("New password", type="password", key="newpw2")
        if st.button("Change password now"):
            cur.execute("UPDATE users SET password=? WHERE id=?", (hash_pw(newpw), uid))
            conn.commit()
            st.success("Password changed.")

# ---------- BACKUP ----------
if st.session_state.page == "Backup":
    st.header("Backup & Restore")
    if st.session_state.user["role"] != "Admin":
        st.error("Only Admin can backup.")
    else:
        if st.button("Download DB backup"):
            with open(DB_FILE, "rb") as f:
                st.download_button("Download DB", data=f, file_name=DB_FILE)
        st.markdown("Restore: upload a sqlite .db file to replace current DB")
        up = st.file_uploader("Upload .db file", type=["db","sqlite"])
        if up is not None:
            with open(DB_FILE, "wb") as f:
                f.write(up.read())
            st.success("Database replaced. Please refresh the app.")

# ---------- Footer ----------
conn.close()
st.markdown("<div style='text-align:center;margin-top:24px;opacity:0.7'>© TowfiiqStore • Designed with ❤️</div>", unsafe_allow_html=True)
