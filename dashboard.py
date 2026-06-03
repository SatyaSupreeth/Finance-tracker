import streamlit as st
import pandas as pd
import plotly.graph_objects as go
import plotly.express as px
import datetime
import json
import os
import calendar
import db_manager

# Ensure SQLite schema is initialized
db_manager.init_db()

# Streamlit page layout configurations
st.set_page_config(
    page_title="KharchuFi Dashboard",
    page_icon="🏦",
    layout="centered",
    initial_sidebar_state="collapsed"
)

# Custom Premium Styling Injection
st.markdown("""
    <link href="https://fonts.googleapis.com/css2?family=Outfit:wght@300;400;600;700&display=swap" rel="stylesheet">
    <style>
        /* Apply Google Font */
        html, body, [class*="css"], .stMarkdown {
            font-family: 'Outfit', sans-serif;
        }
        
        /* Premium Card styling */
        .metric-card {
            background: linear-gradient(135deg, #1e2030 0%, #151722 100%);
            border-radius: 16px;
            padding: 20px;
            border: 1px solid rgba(255, 255, 255, 0.08);
            box-shadow: 0 4px 20px rgba(0, 0, 0, 0.2);
            margin-bottom: 12px;
            text-align: center;
        }
        .metric-title {
            font-size: 0.9rem;
            color: #8b92b6;
            margin-bottom: 8px;
            text-transform: uppercase;
            letter-spacing: 1px;
            font-weight: 600;
        }
        .metric-val {
            font-size: 1.8rem;
            font-weight: 700;
            color: #ffffff;
        }
        .debit-val {
            color: #ff5e7e;
        }
        .credit-val {
            color: #00e676;
        }
        
        /* Center dashboard logo and title */
        .app-header {
            text-align: center;
            padding-bottom: 20px;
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
        }
        
        /* Calendar Grid Heatmap */
        .calendar-grid {
            display: grid;
            grid-template-columns: repeat(7, 1fr);
            gap: 6px;
            margin-top: 15px;
            margin-bottom: 25px;
        }
        .calendar-header {
            text-align: center;
            font-weight: 700;
            color: #8b92b6;
            font-size: 0.8rem;
            padding-bottom: 5px;
            border-bottom: 1px solid rgba(255,255,255,0.08);
            text-transform: uppercase;
        }
        .calendar-cell {
            background: rgba(255, 255, 255, 0.02);
            border: 1px solid rgba(255, 255, 255, 0.05);
            border-radius: 8px;
            aspect-ratio: 1;
            padding: 4px 6px;
            display: flex;
            flex-direction: column;
            justify-content: space-between;
            min-height: 50px;
        }
        .calendar-cell-empty {
            visibility: hidden;
        }
        .day-num {
            font-size: 0.75rem;
            font-weight: 600;
            color: #8b92b6;
        }
        .day-amount {
            font-size: 0.7rem;
            font-weight: 700;
            color: #ff5e7e;
            text-align: right;
            margin-top: 4px;
        }
        .day-today {
            border: 1.5px solid #a855f7;
            background: rgba(168, 85, 247, 0.08);
        }
        .day-today .day-num {
            color: #a855f7;
            font-weight: 700;
        }
    </style>
""", unsafe_allow_html=True)

CONFIG_FILE = "config.json"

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

def render_calendar(df_mtd, year, month):
    import calendar
    now = datetime.datetime.now()
    
    # Get total spent per day in MTD
    daily_spent = {}
    if not df_mtd.empty:
        debits = df_mtd[df_mtd['transaction_type'] == 'DEBIT']
        if not debits.empty:
            grouped = debits.groupby(debits['timestamp'].dt.day)['amount'].sum()
            daily_spent = grouped.to_dict()
            
    # Generate month calendar grid
    cal = calendar.Calendar(firstweekday=6) # 6 = Sunday
    month_days = cal.monthdayscalendar(year, month)
    
    headers = ["Sun", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat"]
    
    html = []
    html.append('<div class="calendar-grid">')
    
    # Day headers
    for h in headers:
        html.append(f'<div class="calendar-header">{h}</div>')
        
    for week in month_days:
        for day in week:
            if day == 0:
                html.append('<div class="calendar-cell-empty"></div>')
            else:
                is_today = (year == now.year and month == now.month and day == now.day)
                cell_class = "calendar-cell day-today" if is_today else "calendar-cell"
                
                amount = daily_spent.get(day, 0.0)
                
                bg_style = ""
                amount_str = ""
                if amount > 0:
                    bg_style = ' style="background: rgba(255, 94, 126, 0.06); border: 1px solid rgba(255, 94, 126, 0.15);"'
                    amount_str = f'<div class="day-amount">₹{int(amount)}</div>'
                
                html.append(f'''
                    <div class="{cell_class}"{bg_style}>
                        <div class="day-num">{day}</div>
                        {amount_str}
                    </div>
                ''')
                
    html.append('</div>')
    return "\n".join(html)

# Header Section
st.markdown("""
    <div class="app-header">
        <h1 class="app-title">💸 KharchuFi</h1>
        <p class="app-subtitle">Automated Local Expense Tracker & Personal Ledger</p>
    </div>
""", unsafe_allow_html=True)

# Fetch transaction data from SQLite database
conn = db_manager.get_connection()
df = pd.read_sql_query("SELECT * FROM transactions", conn)
conn.close()

if not df.empty:
    df['timestamp'] = pd.to_datetime(df['timestamp'])

# Define Navigation Tabs (Mobile Optimised Layout)
tab_dashboard, tab_manual, tab_settings = st.tabs(["📊 Analytics", "📝 Cash Entry", "⚙️ Settings & Backup"])

# ==========================================
# TAB 1: ANALYTICS & DASHBOARD VIEW
# ==========================================
with tab_dashboard:
    if df.empty:
        st.info("👋 Welcome to KharchuFi! Your database is currently empty. Record a transaction in 'Cash Entry' or configure an SMS interceptor to feed webhook alerts.")
        
        # Display zero placeholders
        cols = st.columns(3)
        with cols[0]:
            st.markdown('<div class="metric-card"><div class="metric-title">Expenses MTD</div><div class="metric-val debit-val">₹0.00</div></div>', unsafe_allow_html=True)
        with cols[1]:
            st.markdown('<div class="metric-card"><div class="metric-title">Income MTD</div><div class="metric-val credit-val">₹0.00</div></div>', unsafe_allow_html=True)
        with cols[2]:
            st.markdown('<div class="metric-card"><div class="metric-title">Net Balance</div><div class="metric-val">₹0.00</div></div>', unsafe_allow_html=True)
    else:
        now = datetime.datetime.now()
        
        # Subsetting Month-to-Date (MTD) Transactions
        df_mtd = df[(df['timestamp'].dt.year == now.year) & (df['timestamp'].dt.month == now.month)]
        
        mtd_debits = df_mtd[df_mtd['transaction_type'] == 'DEBIT']
        mtd_credits = df_mtd[df_mtd['transaction_type'] == 'CREDIT']
        
        total_mtd_expenses = mtd_debits['amount'].sum()
        total_mtd_income = mtd_credits['amount'].sum()
        net_balance = total_mtd_income - total_mtd_expenses
        
        # A. Real-Time Summary Cards with Icons
        col1, col2, col3 = st.columns(3)
        with col1:
            st.markdown(f'<div class="metric-card"><div class="metric-title">💸 Expenses MTD</div><div class="metric-val debit-val">₹{total_mtd_expenses:,.2f}</div></div>', unsafe_allow_html=True)
        with col2:
            st.markdown(f'<div class="metric-card"><div class="metric-title">💰 Income MTD</div><div class="metric-val credit-val">₹{total_mtd_income:,.2f}</div></div>', unsafe_allow_html=True)
        with col3:
            net_color = "credit-val" if net_balance >= 0 else "debit-val"
            st.markdown(f'<div class="metric-card"><div class="metric-title">🏦 Net Balance</div><div class="metric-val {net_color}">₹{net_balance:,.2f}</div></div>', unsafe_allow_html=True)
            
        st.write("---")
        
        # D. Dynamic Budgeting Indicator & Gauge Chart
        budget_limit = load_budget()
        ratio = total_mtd_expenses / budget_limit if budget_limit > 0 else 0
        
        # Gauge logic
        if ratio < 0.7:
            gauge_bar_color = "lightgreen"
            banner_icon = "✅"
            status_color = "green"
            warning_msg = f"Good Job! You have spent {ratio*100:.1f}% of your monthly limit."
        elif ratio < 0.9:
            gauge_bar_color = "orange"
            banner_icon = "⚠️"
            status_color = "orange"
            warning_msg = f"Alert: You have consumed {ratio*100:.1f}% of your budget!"
        else:
            gauge_bar_color = "red"
            banner_icon = "⚠️"
            status_color = "red"
            warning_msg = f"Critical! Spending at {ratio*100:.1f}% has crossed your target ceiling!"
            
        st.subheader("🎯 Budget Tracker")
        
        # Gauge Plot
        fig_gauge = go.Figure(go.Indicator(
            mode="gauge+number",
            value=total_mtd_expenses,
            domain={'x': [0, 1], 'y': [0, 1]},
            title={'text': "Expenses vs Monthly Limit", 'font': {'size': 16, 'color': '#8b92b6'}},
            gauge={
                'axis': {'range': [0, max(budget_limit, total_mtd_expenses * 1.15)], 'tickcolor': '#8b92b6'},
                'bar': {'color': gauge_bar_color},
                'steps': [
                    {'range': [0, 0.7 * budget_limit], 'color': "rgba(76, 175, 80, 0.15)"},
                    {'range': [0.7 * budget_limit, 0.9 * budget_limit], 'color': "rgba(255, 152, 0, 0.15)"},
                    {'range': [0.9 * budget_limit, budget_limit], 'color': "rgba(244, 67, 54, 0.15)"}
                ],
                'threshold': {
                    'line': {'color': "red", 'width': 4},
                    'thickness': 0.75,
                    'value': budget_limit
                }
            }
        ))
        fig_gauge.update_layout(
            template='plotly_dark',
            height=260,
            margin=dict(l=20, r=20, t=40, b=20),
            paper_bgcolor='rgba(0,0,0,0)',
            plot_bgcolor='rgba(0,0,0,0)'
        )
        st.plotly_chart(fig_gauge, use_container_width=True)
        
        # Display the custom colored banner message
        if ratio >= 0.9:
            st.error(f"{banner_icon} **{warning_msg}**")
        elif ratio >= 0.7:
            st.warning(f"{banner_icon} **{warning_msg}**")
        else:
            st.success(f"{banner_icon} **{warning_msg}**")
            
        st.write("---")
        
        # Calendar Heatmap View
        st.subheader("📅 Daily Spending Calendar")
        st.markdown(f"*Heatmap of spending for **{now.strftime('%B %Y')}***")
        
        calendar_html = render_calendar(df_mtd, now.year, now.month)
        st.markdown(calendar_html, unsafe_allow_html=True)
        
        st.write("---")
        
        # E. Advanced Data Analytics (Historical Trends & Time of Day)
        st.subheader("📈 Spending Analytics")
        
        # Cumulative Expense comparison (Current Month vs Previous Month)
        prev_year = now.year - 1 if now.month == 1 else now.year
        prev_month = 12 if now.month == 1 else now.month - 1
        
        df_prev_mtd = df[(df['timestamp'].dt.year == prev_year) & (df['timestamp'].dt.month == prev_month)]
        prev_debits = df_prev_mtd[df_prev_mtd['transaction_type'] == 'DEBIT']
        
        def get_cumulative_daily(debit_df, year, month):
            _, num_days = calendar.monthrange(year, month)
            daily_series = pd.DataFrame({'day': range(1, num_days + 1)})
            if debit_df.empty:
                daily_series['amount'] = 0.0
            else:
                grouped = debit_df.groupby(debit_df['timestamp'].dt.day)['amount'].sum().reset_index()
                grouped.columns = ['day', 'amount']
                daily_series = pd.merge(daily_series, grouped, on='day', how='left').fillna(0.0)
            daily_series['cumulative'] = daily_series['amount'].cumsum()
            return daily_series
            
        curr_cumulative = get_cumulative_daily(mtd_debits, now.year, now.month)
        prev_cumulative = get_cumulative_daily(prev_debits, prev_year, prev_month)
        
        # Plotting comparison line chart
        fig_trend = go.Figure()
        fig_trend.add_trace(go.Scatter(
            x=curr_cumulative['day'],
            y=curr_cumulative['cumulative'],
            mode='lines+markers',
            name=f'Current Month ({now.strftime("%B")})',
            line=dict(color='#ff5e7e', width=3)
        ))
        fig_trend.add_trace(go.Scatter(
            x=prev_cumulative['day'],
            y=prev_cumulative['cumulative'],
            mode='lines',
            name=f'Previous Month ({datetime.date(1900, prev_month, 1).strftime("%B")})',
            line=dict(color='#8b92b6', width=2, dash='dash')
        ))
        fig_trend.update_layout(
            title="Cumulative Expense Growth vs Last Month",
            xaxis_title="Day of Month",
            yaxis_title="Cumulative Spending (₹)",
            template="plotly_dark",
            height=280,
            legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
            margin=dict(l=10, r=10, t=50, b=10),
            paper_bgcolor='rgba(0,0,0,0)',
            plot_bgcolor='rgba(0,0,0,0)'
        )
        st.plotly_chart(fig_trend, use_container_width=True)
        
        # Time of Day Allocation
        debits_only = df[df['transaction_type'] == 'DEBIT'].copy()
        if not debits_only.empty:
            def get_tod_bucket(hour):
                if 6 <= hour < 12:
                    return "🌅 Morning (6am-12pm)"
                elif 12 <= hour < 17:
                    return "☀️ Afternoon (12pm-5pm)"
                elif 17 <= hour < 22:
                    return "🌆 Evening (5pm-10pm)"
                else:
                    return "🌃 Night (10pm-6am)"
                    
            debits_only['hour'] = debits_only['timestamp'].dt.hour
            debits_only['tod'] = debits_only['hour'].apply(get_tod_bucket)
            tod_spend = debits_only.groupby('tod')['amount'].sum().reset_index()
            
            # Sort categories
            tod_order = ["🌅 Morning (6am-12pm)", "☀️ Afternoon (12pm-5pm)", "🌆 Evening (5pm-10pm)", "🌃 Night (10pm-6am)"]
            tod_spend['tod'] = pd.Categorical(tod_spend['tod'], categories=tod_order, ordered=True)
            tod_spend = tod_spend.sort_values('tod')
            
            fig_tod = px.bar(
                tod_spend,
                x='tod',
                y='amount',
                labels={'tod': 'Time Block', 'amount': 'Expenses (₹)'},
                title="Expenses by Time of Day",
                color='tod',
                color_discrete_sequence=px.colors.sequential.Sunsetdark
            )
            fig_tod.update_layout(
                template="plotly_dark",
                height=260,
                showlegend=False,
                margin=dict(l=10, r=10, t=50, b=10),
                paper_bgcolor='rgba(0,0,0,0)',
                plot_bgcolor='rgba(0,0,0,0)'
            )
            st.plotly_chart(fig_tod, use_container_width=True)
            
        st.write("---")
        
        # Searchable Ledger Section
        st.subheader("🔍 Searchable Transaction Ledger")
        
        # Filter Layouts
        filter_col1, filter_col2, filter_col3 = st.columns(3)
        with filter_col1:
            banks = sorted(df['bank_name'].unique().tolist())
            selected_banks = st.multiselect("🏦 Bank Filter", options=banks, default=banks)
        with filter_col2:
            modes = sorted(df['payment_mode'].unique().tolist())
            selected_modes = st.multiselect("💳 Card/UPI Filter", options=modes, default=modes)
        with filter_col3:
            categories_options = [
                "🍽️ Food & Dining", 
                "🛒 Groceries & Shopping", 
                "🚗 Travel & Transport", 
                "⚡ Bills & Utilities", 
                "🏷️ Uncategorized"
            ]
            unique_cats = df['category'].unique().tolist()
            for uc in unique_cats:
                if uc not in categories_options:
                    categories_options.append(uc)
            selected_cats = st.multiselect("🏷️ Category Filter", options=categories_options, default=unique_cats)
            
        # Apply Filters
        filtered_df = df[
            df['bank_name'].isin(selected_banks) &
            df['payment_mode'].isin(selected_modes) &
            df['category'].isin(selected_cats)
        ].sort_values('timestamp', ascending=False).reset_index(drop=True)
        
        if filtered_df.empty:
            st.warning("No transactions match the selected filters.")
        else:
            st.markdown("*Double-click in the **Category** column to alter transactions. Changes write back directly to SQLite.*")
            
            # Create category dropdown configs inside data editor
            edited_df = st.data_editor(
                filtered_df,
                column_config={
                    "category": st.column_config.SelectboxColumn(
                        "Category",
                        options=categories_options,
                        required=True
                    ),
                    "id": st.column_config.NumberColumn("ID", disabled=True),
                    "timestamp": st.column_config.DatetimeColumn("Date/Time", disabled=True),
                    "raw_sms": st.column_config.TextColumn("Raw SMS Text", disabled=True),
                    "bank_name": st.column_config.TextColumn("Bank 🏦", disabled=True),
                    "payment_mode": st.column_config.TextColumn("Payment Mode", disabled=True),
                    "transaction_type": st.column_config.TextColumn("Type", disabled=True),
                    "amount": st.column_config.NumberColumn("Amount (₹)", disabled=True, format="₹%.2f"),
                    "merchant": st.column_config.TextColumn("Merchant Recipient", disabled=True),
                },
                hide_index=True,
                key="ledger_data_editor"
            )
            
            # Detect changes from Session State and commit to SQLite
            if st.session_state.get("ledger_data_editor"):
                state_changes = st.session_state["ledger_data_editor"].get("edited_rows")
                if state_changes:
                    for row_idx_str, changes in state_changes.items():
                        row_idx = int(row_idx_str)
                        if "category" in changes:
                            db_id = int(filtered_df.iloc[row_idx]["id"])
                            new_category_val = changes["category"]
                            db_manager.update_transaction_category(db_id, new_category_val)
                    st.success("Changes committed! Database synchronized.")
                    st.rerun()

# ==========================================
# TAB 2: MANUAL CASH TRANSACTION FORM
# ==========================================
with tab_manual:
    st.subheader("📝 Record Out-of-Pocket Expense")
    st.markdown("For cash-based payments or when no automated SMS notifications were triggered, manually record your expense details below.")
    
    with st.form("manual_cash_form", clear_on_submit=True):
        col_date, col_time = st.columns(2)
        with col_date:
            manual_date = st.date_input("Transaction Date", value=datetime.date.today())
        with col_time:
            manual_time = st.time_input("Transaction Time", value=datetime.datetime.now().time())
            
        manual_amount = st.number_input("Amount (₹)", min_value=0.0, step=1.0, format="%.2f")
        manual_merchant = st.text_input("Merchant / Payee Name", placeholder="e.g. Local Veg Vendor, Auto Fair")
        manual_category = st.selectbox(
            "Expense Category",
            options=["🍽️ Food & Dining", "🛒 Groceries & Shopping", "🚗 Travel & Transport", "⚡ Bills & Utilities", "🏷️ Uncategorized"]
        )
        
        submit_form = st.form_submit_button("💾 Save Cash Transaction")
        
        if submit_form:
            if manual_amount <= 0:
                st.error("Please enter a positive numeric transaction amount.")
            elif not manual_merchant.strip():
                st.error("Merchant name cannot be empty.")
            else:
                timestamp_combined = f"{manual_date} {manual_time.strftime('%H:%M:%S')}"
                db_manager.insert_transaction(
                    raw_sms="MANUAL_ENTRY",
                    bank_name="CASH",
                    payment_mode="CASH",
                    transaction_type="DEBIT",
                    amount=manual_amount,
                    merchant=manual_merchant.strip(),
                    category=manual_category,
                    timestamp=timestamp_combined
                )
                st.success(f"Added ₹{manual_amount:.2f} spent at '{manual_merchant.strip()}' under '{manual_category}'!")
                st.rerun()

# ==========================================
# TAB 3: APP SETTINGS, EXPORT & BACKUPS
# ==========================================
with tab_settings:
    st.subheader("⚙️ System Thresholds")
    current_val = load_budget()
    adjusted_budget = st.number_input("Monthly Target Cap limit (₹)", min_value=500.0, value=current_val, step=500.0)
    if adjusted_budget != current_val:
        save_budget(adjusted_budget)
        st.success(f"Monthly ceiling threshold updated to ₹{adjusted_budget:,.2f}!")
        
    st.divider()
    
    st.subheader("💾 Export Utilities")
    st.markdown("Download your current ledger database parsed entries directly as standard CSV data sheets suitable for spreadsheet imports.")
    
    if not df.empty:
        csv_bytes = df.to_csv(index=False).encode('utf-8')
        st.download_button(
            label="📥 Download Ledger (CSV)",
            data=csv_bytes,
            file_name="kharchufi_ledger_export.csv",
            mime="text/csv"
        )
    else:
        st.write("No transaction data available for export.")
        
    st.divider()
    
    st.subheader("🔐 Password-Encrypted Backups")
    st.markdown("Directly encrypt the binary SQLite database file and download it, or save the output directly onto your storage. No internet connection or external libraries required.")
    
    backup_side, restore_side = st.columns(2)
    
    with backup_side:
        st.markdown("#### Create Backup")
        bkp_pwd = st.text_input("Encryption Password", type="password", key="bkp_pwd_field", help="Set a password. You will need this identical password to restore database later.")
        bkp_out_dir = st.text_input("Destination Directory", value=os.getcwd(), help="Absolute directory path where backup file 'kharchufi_backup.enc' will be output.")
        
        if st.button("🔐 Generate Encrypted Backup"):
            if not bkp_pwd:
                st.error("Encryption password is required to generate encrypted backups.")
            elif not os.path.exists(bkp_out_dir):
                st.error(f"Target directory '{bkp_out_dir}' does not exist.")
            else:
                try:
                    out_path = os.path.join(bkp_out_dir, "kharchufi_backup.enc")
                    db_manager.encrypt_database(bkp_pwd, backup_path=out_path)
                    st.success(f"Backup succeeded! Output file written to:\n`{out_path}`")
                except Exception as e:
                    st.error(f"Backup failed: {str(e)}")
                    
    with restore_side:
        st.markdown("#### Restore Backup")
        rst_pwd = st.text_input("Decryption Password", type="password", key="rst_pwd_field")
        uploaded_backup = st.file_uploader("Upload encrypted backup (.enc)", type=["enc"])
        
        if st.button("🔓 Decrypt & Restore Ledger"):
            if not rst_pwd:
                st.error("Please enter the decryption password.")
            elif not uploaded_backup:
                st.error("Please upload a '.enc' backup file.")
            else:
                try:
                    temp_file = "temp_restore_payload.enc"
                    with open(temp_file, "wb") as f:
                        f.write(uploaded_backup.getbuffer())
                    
                    db_manager.decrypt_database(rst_pwd, backup_path=temp_file)
                    
                    if os.path.exists(temp_file):
                        os.remove(temp_file)
                        
                    st.success("Ledger restored! Decrypted database successfully swapped.")
                    st.rerun()
                except Exception as e:
                    st.error(f"Decryption failed: {str(e)}")
