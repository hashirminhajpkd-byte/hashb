import streamlit as st
import pandas as pd
import os

# --- File paths ---
TXN_FILE = "transactions.csv"
OB_FILE = "opening_balance.csv"
PIN_CODE = "1234" # A simple hardcoded PIN. For a real app, this should be more secure.

# --- Page Config ---
st.set_page_config(
    page_title="💰 Finance Tracker",
    page_icon="💸",
    layout="wide",
    initial_sidebar_state="expanded",
)

# --- Load data from CSV ---
def load_data():
    if os.path.exists(TXN_FILE):
        transactions = pd.read_csv(TXN_FILE)
    else:
        transactions = pd.DataFrame(columns=["Type", "Category", "Amount"])
    
    if os.path.exists(OB_FILE):
        opening_balance = pd.read_csv(OB_FILE, index_col=0)["Opening Balance"].to_dict()
    else:
        opening_balance = {"SSF": 0, "MDN": 0, "PM": 0}
    
    return transactions, opening_balance

# --- Save data to CSV ---
def save_data(transactions, opening_balance):
    transactions.to_csv(TXN_FILE, index=False)
    pd.DataFrame.from_dict(opening_balance, orient="index", columns=["Opening Balance"]).to_csv(OB_FILE)

# --- Initialize Session State ---
if "transactions" not in st.session_state or "opening_balance" not in st.session_state:
    st.session_state["transactions"], st.session_state["opening_balance"] = load_data()
if "authenticated" not in st.session_state:
    st.session_state["authenticated"] = False

# --- PIN Lock Screen ---
if not st.session_state["authenticated"]:
    st.title("🔒 Enter PIN to access")
    
    with st.form("pin_form"):
        pin_input = st.text_input("PIN", type="password", key="pin_input")
        submitted = st.form_submit_button("Log In")

        if submitted:
            if pin_input == PIN_CODE:
                st.session_state["authenticated"] = True
                st.success("Login successful! Redirecting...")
                st.rerun()
            else:
                st.error("Invalid PIN. Please try again.")

else:
    # --- Main App Content ---
    st.title("💰 Finance Tracker")
    
    # --- Set Opening Balance ---
    with st.sidebar:
        st.header("⚙️ Settings")
        with st.expander("Set Opening Balance"):
            for cat in ["SSF", "MDN", "PM"]:
                st.session_state["opening_balance"][cat] = st.number_input(
                    f"Opening Balance for {cat}",
                    min_value=0,
                    step=100,
                    value=st.session_state["opening_balance"].get(cat, 0),
                    key=f"opening_{cat}"
                )
            if st.button("💾 Save Opening Balance"):
                save_data(st.session_state["transactions"], st.session_state["opening_balance"])
                st.success("Opening balances saved ✅")

    # --- Add or Edit Transaction ---
    st.header("➕ Add Transaction")
    
    with st.form("transaction_form", clear_on_submit=True):
        col1, col2, col3 = st.columns(3)
        with col1:
            t_type = st.radio("Select Type", ["Income", "Expense"])
        with col2:
            category = st.selectbox("Select Category", ["SSF", "MDN", "PM"])
        with col3:
            amount = st.number_input("Enter Amount", min_value=0, step=1, value=0)
            
        submitted = st.form_submit_button("Add Transaction")
    
        if submitted:
            new_txn = {"Type": t_type, "Category": category, "Amount": amount}
            st.session_state["transactions"] = pd.concat(
                [st.session_state["transactions"], pd.DataFrame([new_txn])],
                ignore_index=True
            )
            st.success("Transaction added ✅")
            save_data(st.session_state["transactions"], st.session_state["opening_balance"])
            st.rerun()

    # --- Show Transactions ---
    st.header("📋 All Transactions")
    if not st.session_state["transactions"].empty:
        # Display as a table that can be edited
        edited_df = st.data_editor(
            st.session_state["transactions"],
            column_config={
                "Type": st.column_config.SelectboxColumn("Type", options=["Income", "Expense"]),
                "Category": st.column_config.SelectboxColumn("Category", options=["SSF", "MDN", "PM"]),
                "Amount": st.column_config.NumberColumn("Amount", format="₹%d"),
            },
            hide_index=False,
            key="transactions_editor"
        )
        
        # Check for changes and save
        if not edited_df.equals(st.session_state["transactions"]):
            st.session_state["transactions"] = edited_df
            save_data(st.session_state["transactions"], st.session_state["opening_balance"])
            st.success("Changes saved.")
            st.rerun()

        # Add a section to delete rows
        st.subheader("🗑️ Delete a Transaction")
        with st.form("delete_form"):
            row_to_delete = st.number_input("Enter the index of the row to delete:", min_value=0, max_value=len(st.session_state["transactions"])-1, step=1, format="%d")
            delete_submitted = st.form_submit_button("Delete Transaction")

            if delete_submitted:
                st.session_state["transactions"].drop(row_to_delete, inplace=True)
                st.session_state["transactions"].reset_index(drop=True, inplace=True)
                save_data(st.session_state["transactions"], st.session_state["opening_balance"])
                st.success(f"Row {row_to_delete} deleted successfully.")
                st.rerun()
    else:
        st.info("No transactions recorded yet.")

    # --- Show Balances ---
    st.header("📊 Balances")
    
    if not st.session_state["transactions"].empty:
        balances = st.session_state["transactions"].groupby(["Type", "Category"])["Amount"].sum().unstack(fill_value=0)
        income_series = balances.loc["Income"] if "Income" in balances.index else pd.Series(0, index=["SSF", "MDN", "PM"])
        expense_series = balances.loc["Expense"] if "Expense" in balances.index else pd.Series(0, index=["SSF", "MDN", "PM"])
        net_balance = (income_series - expense_series).fillna(0)
    else:
        net_balance = pd.Series({"SSF": 0, "MDN": 0, "PM": 0})
    
    # --- Opening Balance Table ---
    st.subheader("🏦 Opening Balance vs Current Balance")
    aligned_net_balance = pd.Series(0, index=st.session_state["opening_balance"].keys())
    aligned_net_balance.update(net_balance)
    
    opening_df = pd.DataFrame({
        "Opening Balance": st.session_state["opening_balance"],
        "Current Balance": aligned_net_balance,
    })
    opening_df["Difference"] = opening_df["Current Balance"] - opening_df["Opening Balance"]
    
    st.table(opening_df)
    
    # --- Total Balance ---
    total_balance = aligned_net_balance.sum()
    st.subheader("💡 Total Balance")
    st.success(f"₹ {total_balance}")
