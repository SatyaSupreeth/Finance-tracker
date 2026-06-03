import streamlit as st
import pandas as pd
import sqlite3
import plotly.graph_objects as go
import plotly.express as px
import datetime
import os
import json

# ==========================================
# 1. PAGE CONFIGURATION & METADATA
# ==========================================
st.set_page_config(
    page_title="KharchuFi / PrivaFi",
    page_icon="💸",
    layout="centered",
    initial_sidebar_state="collapsed"
)

# ==========================================
# 2. PREMIUM VISUAL THEMING (CSS INJECTION)
# ==========================================
st.markdown("""
    <link href="https://fonts.googleapis.com/css2?family=Outfit:wght@300;400;600;700&display=swap" rel="stylesheet">
    <style>
        /* Global typography & background adjustment */
        html, body, [class*="css"], .stMarkdown {
            font-family: 'Outfit', sans-serif;
        }
        
        /* Premium Card/Form styling */
        form[data-testid="stForm"] {
            background: linear-gradient(135deg, #1e2030 0%, #151722 100%) !important;
            border-radius: 18px !important;
            padding: 24px !important;
            border: 1px solid rgba(255, 255, 255, 0.08) !important;
            box-shadow: 0 6px 25px rgba(0, 0, 0, 0.35) !important;
            margin-bottom: 24px !important;
        }
        
        /* Input borders and background */
        div[data-baseweb="input"], div[data-baseweb="select"] {
            border-radius: 10px !important;
        }
        
        /* Submit button: full width, high contrast thumb-tap gradient button */
        div[data-testid="stFormSubmitButton"] button {
            width: 100% !important;
            background: linear-gradient(90deg, #ff5e7e 0%, #a855f7 100%) !important;
            color: #ffffff !important;
            font-weight: 700 !important;
            font-size: 1.15rem !important;
            border: none !important;
            padding: 12px 24px !important;
            border-radius: 12px !important;
            transition: all 0.3s cubic-bezier(0.25, 0.8, 0.25, 1) !important;
            box-shadow: 0 4px 15px rgba(255, 94, 126, 0.3) !important;
            cursor: pointer;
        }
        div[data-testid="stFormSubmitButton"] button:hover {
            transform: translateY(-2px) !important;
            box-shadow: 0 8px 25px rgba(255, 94, 126, 0.55) !important;
            color: #ffffff !important;
        }
        div[data-testid="stFormSubmitButton"] button:active {
            transform: translateY(1px) !important;
        }
        
        /* App Header Center */
        .app-header {
            text-align: center;
            padding-bottom: 24px;
            margin-top: 10px;
        }
        .app-title {
            font-size: 2.2rem;
            font-weight: 800;
            background: linear-gradient(90deg, #ff5e7e 0%, #a855f7 100%);
            -webkit-background-clip: text;
            -webkit-text-fill-color: transparent;
            margin-bottom: 4px;
        }
        .app-subtitle {
            font-size: 0.95rem;
            color: #8b92b6;
            letter-spacing: 0.5px;
        }
        
        /* Metric Summary Tiles */
        .kpi-row {
            display: flex;
            gap: 12px;
            margin-bottom: 24px;
        }
        .kpi-card {
            flex: 1;
            background: linear-gradient(135deg, #1e2030 0%, #151722 100%);
            border: 1px solid rgba(255, 255, 255, 0.06);
            border-radius: 16px;
            padding: 16px 12px;
            text-align: center;
            box-shadow: 0 4px 15px rgba(0, 0, 0, 0.2);
        }
        .kpi-label {
            font-size: 0.75rem;
            color: #8b92b6;
            text-transform: uppercase;
            letter-spacing: 0.8px;
            font-weight: 600;
            margin-bottom: 8px;
        }
        .kpi-val {
            font-size: 1.45rem;
            font-weight: 700;
        }
        .val-debit {
            color: #ff5e7e;
        }
        .val-credit {
            color: #00e676;
        }
        .val-neutral {
            color: #ffffff;
        }
        
        /* Custom Ledger Mobile List */
        .ledger-container {
            max-height: 400px;
            overflow-y: auto;
            border: 1px solid rgba(255, 255, 255, 0.08);
            border-radius: 14px;
            padding: 8px 12px;
            background: rgba(30, 32, 48, 0.3);
            margin-bottom: 24px;
        }
        .ledger-row {
            display: flex;
            justify-content: space-between;
            align-items: center;
            border-bottom: 1px solid rgba(255, 255, 255, 0.05);
            padding: 12px 6px;
        }
        .ledger-row:last-child {
            border-bottom: none;
        }
        .ledger-info {
            display: flex;
            flex-direction: column;
            gap: 2px;
        }
        .ledger-purpose {
            font-weight: 600;
            font-size: 0.95rem;
            color: #ffffff;
        }
        .ledger-sub {
            font-size: 0.75rem;
            color: #8b92b6;
        }
        .ledger-notes {
            font-size: 0.8rem;
            color: #a855f7;
            font-style: italic;
            margin-top: 2px;
        }
        .ledger-amount {
            font-weight: 700;
            font-size: 1.1rem;
            text-align: right;
        }
    </style>
""", unsafe_allow_html=True)

# Header Render
st.markdown("""
    <div class="app-header">
        <h1 class="app-title">💸 KharchuFi / PrivaFi</h1>
        <p class="app-subtitle">Local, Offline Manual Ledger • Mobile Edition</p>
    </div>
""", unsafe_allow_html=True)

# ==========================================
# 3. CONFIG & DATABASE INITIALIZATION
# ==========================================
DB_NAME = "kharchufi.db"
CONFIG_FILE = "config.json"

def init_db():
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS expenses (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            date_time DATETIME DEFAULT CURRENT_TIMESTAMP,
            bank_name TEXT,
            transaction_type TEXT,
            amount REAL,
            purpose TEXT,
            notes TEXT
        )
    """)
    conn.commit()
    conn.close()

def load_budget():
    if os.path.exists(CONFIG_FILE):
        try:
            with open(CONFIG_FILE, 'r') as f:
                return json.load(f).get("monthly_budget", 20000.0)
        except Exception:
            pass
    return 20000.0

def save_budget(val):
    with open(CONFIG_FILE, 'w') as f:
        json.dump({"monthly_budget": val}, f)

# Initialize Database on boot
init_db()

# ==========================================
# 4. QUICK-ENTRY MOBILE FORM FRONTEND
# ==========================================
st.markdown("### ➕ Log New Transaction")

with st.form("manual_transaction_form", clear_on_submit=True):
    # Numeric amount field triggers mobile native numeric keypad
    amount = st.number_input(
        "Amount (₹)", 
        min_value=0.0, 
        step=1.0, 
        format="%.2f",
        help="Type transaction amount"
    )
    
    # Grid layout for other drop downs / inputs
    col_type, col_bank = st.columns(2)
    with col_type:
        transaction_type_ui = st.radio(
            "Transaction Type",
            options=["📉 Debit (Spent)", "📈 Credit (Received)"],
            index=0,
            horizontal=True
        )
    with col_bank:
        bank_name = st.selectbox(
            "Bank / Wallet Account",
            options=['HDFC Bank', 'Axis Bank', 'SBI', 'Paytm Wallet', 'Google Pay / UPI', 'Cash']
        )
        
    purpose = st.selectbox(
        "Spending Purpose / Category",
        options=[
            "🍽️ Food & Dining",
            "🛒 Groceries & Shopping",
            "🚗 Travel & Transport",
            "⚡ Bills & Utilities",
            "🍿 Entertainment & OTT",
            "🩺 Medical & Health",
            "🤝 Personal / Friends (P2P)"
        ]
    )
    
    notes = st.text_input("Notes (Optional Description)", placeholder="e.g. Swiggy lunch, Petrol, Rent refund")
    
    # Backdating expander for better UX
    with st.expander("📅 Backdate Transaction (Optional)"):
        custom_date = st.date_input("Transaction Date", value=datetime.date.today())
        custom_time = st.time_input("Transaction Time", value=datetime.datetime.now().time())
        override_datetime = st.checkbox("Use this custom date & time")
        
    submit = st.form_submit_button("Submit Transaction")
    
    if submit:
        if amount <= 0:
            st.error("⚠️ Please enter a valid transaction amount greater than zero.")
        else:
            # Map transaction type UI label to database string
            tx_type = "DEBIT" if "Debit" in transaction_type_ui else "CREDIT"
            
            # Formulate timestamp
            if override_datetime:
                combined_dt = datetime.datetime.combine(custom_date, custom_time)
                timestamp = combined_dt.strftime('%Y-%m-%d %H:%M:%S')
            else:
                timestamp = datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')
                
            # Write to database with parameterized query
            conn = sqlite3.connect(DB_NAME)
            cursor = conn.cursor()
            cursor.execute("""
                INSERT INTO expenses (date_time, bank_name, transaction_type, amount, purpose, notes)
                VALUES (?, ?, ?, ?, ?, ?)
            """, (timestamp, bank_name, tx_type, amount, purpose, notes.strip()))
            conn.commit()
            conn.close()
            
            st.success(f"✅ Successfully logged ₹{amount:,.2f} under {purpose}!")
            # Trigger page refresh to sync analytics instantly
            st.rerun()

# ==========================================
# 5. FETCH & PROCESS LEDGER DATA
# ==========================================
conn = sqlite3.connect(DB_NAME)
df = pd.read_sql_query("SELECT * FROM expenses", conn)
conn.close()

now = datetime.datetime.now()
current_year = now.year
current_month = now.month

# Convert date_time to pandas datetime
if not df.empty:
    df['date_time'] = pd.to_datetime(df['date_time'])
    # Extract month-to-date (MTD) data
    df_mtd = df[(df['date_time'].dt.year == current_year) & (df['date_time'].dt.month == current_month)]
else:
    df_mtd = pd.DataFrame()

# ==========================================
# 6. DASHBOARD: KPI & BUDGET TRACKER
# ==========================================
st.markdown("---")
st.markdown("### 📊 Monthly Dashboard")

if df.empty:
    st.info("👋 Welcome! Record your first transaction above to generate real-time metrics and charts.")
    # Placeholders for empty states
    col1, col2, col3 = st.columns(3)
    col1.markdown('<div class="kpi-card"><div class="kpi-label">💸 Expenses (MTD)</div><div class="kpi-val val-debit">₹0.00</div></div>', unsafe_allow_html=True)
    col2.markdown('<div class="kpi-card"><div class="kpi-label">💰 Income (MTD)</div><div class="kpi-val val-credit">₹0.00</div></div>', unsafe_allow_html=True)
    col3.markdown('<div class="kpi-card"><div class="kpi-label">🏦 Total Entries</div><div class="kpi-val val-neutral">0</div></div>', unsafe_allow_html=True)
else:
    # Calculations
    total_expenses = df_mtd[df_mtd['transaction_type'] == 'DEBIT']['amount'].sum() if not df_mtd.empty else 0.0
    total_income = df_mtd[df_mtd['transaction_type'] == 'CREDIT']['amount'].sum() if not df_mtd.empty else 0.0
    net_count = len(df) # Total logged entries
    
    # KPI Grid Row
    col1, col2, col3 = st.columns(3)
    with col1:
        st.markdown(f'<div class="kpi-card"><div class="kpi-label">💸 Expenses (MTD)</div><div class="kpi-val val-debit">₹{total_expenses:,.2f}</div></div>', unsafe_allow_html=True)
    with col2:
        st.markdown(f'<div class="kpi-card"><div class="kpi-label">💰 Income (MTD)</div><div class="kpi-val val-credit">₹{total_income:,.2f}</div></div>', unsafe_allow_html=True)
    with col3:
        st.markdown(f'<div class="kpi-card"><div class="kpi-label">🏦 Total Entries</div><div class="kpi-val val-neutral">{net_count}</div></div>', unsafe_allow_html=True)

    # Customizable Target Budget Tracker
    budget_limit = load_budget()
    ratio = total_expenses / budget_limit if budget_limit > 0 else 0.0
    percent = min(int(ratio * 100), 100)
    
    # Style logic based on threshold
    if ratio < 0.70:
        bar_color = "#00e676"  # Green
        bg_color = "rgba(0, 230, 118, 0.12)"
        badge = "🟢 Budget Safe"
        text_color = "#00e676"
    elif ratio < 0.90:
        bar_color = "#ff9100"  # Orange
        bg_color = "rgba(255, 145, 0, 0.12)"
        badge = "🟡 Warning"
        text_color = "#ff9100"
    else:
        bar_color = "#ff1744"  # Red
        bg_color = "rgba(255, 23, 68, 0.12)"
        badge = "🔴 Limit Exceeded ⚠️"
        text_color = "#ff1744"
        
    st.markdown(f"""
        <div style="background: {bg_color}; border: 1px solid rgba(255,255,255,0.06); border-radius: 16px; padding: 18px; margin-top: 8px; margin-bottom: 24px;">
            <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 6px;">
                <span style="font-weight: 600; color: #8b92b6; font-size: 0.85rem; uppercase; letter-spacing: 0.5px;">🎯 MONTHLY BUDGET TRACKER</span>
                <span style="font-weight: 700; color: {text_color}; font-size: 0.85rem;">{badge}</span>
            </div>
            <div style="display: flex; justify-content: space-between; align-items: baseline; margin-bottom: 12px;">
                <span style="font-size: 1.5rem; font-weight: 700; color: #ffffff;">₹{total_expenses:,.2f} <span style="font-size: 0.85rem; font-weight: 400; color: #8b92b6;">spent of ₹{budget_limit:,.2f}</span></span>
                <span style="font-size: 1.1rem; font-weight: 700; color: {text_color};">{ratio*100:.1f}%</span>
            </div>
            <div style="background-color: rgba(255,255,255,0.05); border-radius: 8px; height: 10px; width: 100%; overflow: hidden;">
                <div style="background: {bar_color}; width: {percent}%; height: 100%; border-radius: 8px; transition: width 0.5s ease-in-out;"></div>
            </div>
        </div>
    """, unsafe_allow_html=True)
    
    # Collapsible configurations for Target Budget
    with st.expander("⚙️ Configure Target Budget"):
        new_budget = st.number_input("Target Monthly Limit (₹)", min_value=100.0, value=budget_limit, step=500.0)
        if new_budget != budget_limit:
            save_budget(new_budget)
            st.success(f"Monthly limit updated to ₹{new_budget:,.2f}!")
            st.rerun()

    # ==========================================
    # 7. INTERACTIVE ANALYTICS & CHARTS
    # ==========================================
    df_debits = df_mtd[df_mtd['transaction_type'] == 'DEBIT']
    
    if df_debits.empty:
        st.info("💡 No debit entries logged in the current calendar month to display analytics.")
    else:
        # Chart Layouts
        chart_col1, chart_col2 = st.columns([1.1, 0.9])
        
        with chart_col1:
            # Bank accounts spending breakdown
            bank_data = df_debits.groupby('bank_name')['amount'].sum().reset_index()
            # Sort for clean horizontal order
            bank_data = bank_data.sort_values(by='amount', ascending=True)
            
            fig_bank = px.bar(
                bank_data,
                x='amount',
                y='bank_name',
                orientation='h',
                title="Spending by Bank Account",
                labels={'amount': 'Spent (₹)', 'bank_name': 'Bank/Card'},
                color='amount',
                color_continuous_scale='sunsetdark'
            )
            fig_bank.update_layout(
                template='plotly_dark',
                paper_bgcolor='rgba(0,0,0,0)',
                plot_bgcolor='rgba(0,0,0,0)',
                height=260,
                coloraxis_showscale=False,
                margin=dict(l=10, r=15, t=40, b=10),
                font=dict(family="Outfit")
            )
            st.plotly_chart(fig_bank, use_container_width=True)
            
        with chart_col2:
            # Purpose distribution
            purpose_data = df_debits.groupby('purpose')['amount'].sum().reset_index()
            fig_purpose = px.pie(
                purpose_data,
                names='purpose',
                values='amount',
                title="Category Distribution",
                hole=0.4,
                color_discrete_sequence=px.colors.sequential.Sunsetdark
            )
            fig_purpose.update_layout(
                template='plotly_dark',
                paper_bgcolor='rgba(0,0,0,0)',
                plot_bgcolor='rgba(0,0,0,0)',
                height=260,
                margin=dict(l=5, r=5, t=40, b=10),
                legend=dict(orientation="h", yanchor="bottom", y=-0.25, xanchor="center", x=0.5),
                font=dict(family="Outfit")
            )
            st.plotly_chart(fig_purpose, use_container_width=True)

# ==========================================
# 8. SEARCHABLE HISTORY LEDGER & FILTER
# ==========================================
st.markdown("---")
st.markdown("### 🔍 Searchable History Ledger")

if df.empty:
    st.info("No transaction records in the ledger.")
else:
    # Filter Section
    st.markdown("##### Filter Ledger")
    f_col1, f_col2 = st.columns(2)
    with f_col1:
        use_bank_filter = st.checkbox("Filter by Bank / Wallet")
        selected_bank = st.selectbox(
            "Select Bank Account", 
            options=['HDFC Bank', 'Axis Bank', 'SBI', 'Paytm Wallet', 'Google Pay / UPI', 'Cash'],
            disabled=not use_bank_filter
        )
    with f_col2:
        use_purpose_filter = st.checkbox("Filter by Purpose")
        selected_purpose = st.selectbox(
            "Select Purpose Category",
            options=[
                "🍽️ Food & Dining",
                "🛒 Groceries & Shopping",
                "🚗 Travel & Transport",
                "⚡ Bills & Utilities",
                "🍿 Entertainment & OTT",
                "🩺 Medical & Health",
                "🤝 Personal / Friends (P2P)"
            ],
            disabled=not use_purpose_filter
        )

    # Process filters
    filtered_df = df.copy()
    if use_bank_filter:
        filtered_df = filtered_df[filtered_df['bank_name'] == selected_bank]
    if use_purpose_filter:
        filtered_df = filtered_df[filtered_df['purpose'] == selected_purpose]
        
    # Sort newest timestamp first
    filtered_df = filtered_df.sort_values(by='date_time', ascending=False).reset_index(drop=True)
    
    # Toggle between Custom Mobile list and editable grid
    ledger_view = st.radio("Ledger Layout Mode", ["📱 Mobile View (List)", "💻 Table Editor (Data Grid)"], horizontal=True, label_visibility="collapsed")
    
    if filtered_df.empty:
        st.warning("⚠️ No transactions found matching selected filters.")
    else:
        if "Mobile" in ledger_view:
            # Custom Mobile List view
            html_rows = []
            for _, row in filtered_df.iterrows():
                # Formulate amount display
                amt = row['amount']
                is_debit = row['transaction_type'] == 'DEBIT'
                amt_color = "#ff5e7e" if is_debit else "#00e676"
                prefix = "-" if is_debit else "+"
                
                # Check for description notes
                notes_val = row['notes']
                notes_html = f'<div class="ledger-notes">{notes_val}</div>' if notes_val and len(notes_val.strip()) > 0 else ""
                
                # Date format
                formatted_date = row['date_time'].strftime('%b %d, %Y • %I:%M %p')
                
                row_html = f"""
                <div class="ledger-row">
                    <div class="ledger-info">
                        <div class="ledger-purpose">{row['purpose']}</div>
                        <div class="ledger-sub">{row['bank_name']} • {formatted_date}</div>
                        {notes_html}
                    </div>
                    <div class="ledger-amount" style="color: {amt_color};">
                        {prefix}₹{amt:,.2f}
                    </div>
                </div>
                """
                html_rows.append(row_html)
                
            full_ledger_html = f"""
            <div class="ledger-container">
                {"".join(html_rows)}
            </div>
            """
            st.markdown(full_ledger_html, unsafe_allow_html=True)
        else:
            # Editable database sheet with st.data_editor
            st.markdown("*Double-click values to modify database entries directly. Press Enter or click out to save modifications. Checkbox columns allow delete.*")
            
            # For data editor, let's keep all columns but cast timestamp to string for display/edit ease
            editor_df = filtered_df.copy()
            editor_df['date_time'] = editor_df['date_time'].dt.strftime('%Y-%m-%d %H:%M:%S')
            
            # Dynamic lists for selectbox validation
            bank_options = ['HDFC Bank', 'Axis Bank', 'SBI', 'Paytm Wallet', 'Google Pay / UPI', 'Cash']
            purpose_options = [
                "🍽️ Food & Dining",
                "🛒 Groceries & Shopping",
                "🚗 Travel & Transport",
                "⚡ Bills & Utilities",
                "🍿 Entertainment & OTT",
                "🩺 Medical & Health",
                "🤝 Personal / Friends (P2P)"
            ]
            
            edited_data = st.data_editor(
                editor_df,
                column_config={
                    "id": st.column_config.NumberColumn("ID", disabled=True),
                    "date_time": st.column_config.TextColumn("Date & Time (YYYY-MM-DD HH:MM:SS)", width="medium"),
                    "bank_name": st.column_config.SelectboxColumn("Bank / Wallet", options=bank_options, required=True),
                    "transaction_type": st.column_config.SelectboxColumn("Type", options=["DEBIT", "CREDIT"], required=True),
                    "amount": st.column_config.NumberColumn("Amount (₹)", min_value=0.0, format="₹%.2f"),
                    "purpose": st.column_config.SelectboxColumn("Purpose / Category", options=purpose_options, required=True),
                    "notes": st.column_config.TextColumn("Notes", width="large")
                },
                hide_index=True,
                num_rows="dynamic", # Allow row deletion
                key="db_editor_state"
            )
            
            # Sync edits back to SQLite
            is_updated = False
            
            if st.session_state.get("db_editor_state"):
                changes = st.session_state["db_editor_state"]
                
                # Commit updates
                if changes.get("edited_rows"):
                    conn = sqlite3.connect(DB_NAME)
                    cursor = conn.cursor()
                    for row_idx_str, row_changes in changes["edited_rows"].items():
                        row_idx = int(row_idx_str)
                        db_id = int(editor_df.iloc[row_idx]['id'])
                        
                        for col_name, new_val in row_changes.items():
                            cursor.execute(
                                f"UPDATE expenses SET {col_name} = ? WHERE id = ?",
                                (new_val, db_id)
                            )
                    conn.commit()
                    conn.close()
                    is_updated = True
                
                # Commit deletions
                if changes.get("deleted_rows"):
                    conn = sqlite3.connect(DB_NAME)
                    cursor = conn.cursor()
                    for row_idx in changes["deleted_rows"]:
                        db_id = int(editor_df.iloc[row_idx]['id'])
                        cursor.execute("DELETE FROM expenses WHERE id = ?", (db_id,))
                    conn.commit()
                    conn.close()
                    is_updated = True
                    
            if is_updated:
                st.success("💾 Database changes committed successfully!")
                st.rerun()

# ==========================================
# 9. DATA MANAGEMENT & LOGISTICS
# ==========================================
st.markdown("---")
st.markdown("### 💾 Export & Mobile Help")

exp_col1, exp_col2 = st.columns(2)

with exp_col1:
    st.markdown("##### Export Ledger")
    if not df.empty:
        csv_data = df.to_csv(index=False).encode('utf-8')
        st.download_button(
            label="📥 Download CSV History",
            data=csv_data,
            file_name="kharchufi_ledger_export.csv",
            mime="text/csv",
            help="Download the entire SQL transaction history locally as CSV"
        )
    else:
        st.write("No transaction data available for download.")

with exp_col2:
    st.markdown("##### 📱 Running Offline on Android")
    with st.expander("Show Termux Launch Guide"):
        st.markdown("""
        To run KharchuFi Offline inside Android Termux:
        
        1. **Launch Termux** and enter project folder:
           ```bash
           cd /sdcard/Documents/Finance\\ tracker
           ```
        2. **Run Streamlit host**:
           ```bash
           streamlit run app.py --server.port 8501
           ```
        3. **Open browser** at:
           [http://localhost:8501](http://localhost:8501)
           *(You can add this to your home screen as a shortcut!)*
        """)
