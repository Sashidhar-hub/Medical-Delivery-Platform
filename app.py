import streamlit as st

# Configure page before any other streamlit commands
st.set_page_config(page_title="Medicine Delivery Platform", page_icon="💊", layout="wide")

from auth import init_session, auth_page, logout
import customer_ui
import shop_ui
import delivery_ui
import admin_ui

def inject_custom_css():
    st.markdown("""
        <style>
            :root {
                --primary-blue: #007BFF;
                --secondary-green: #28A745;
                --bg-light: #F8F9FA;
            }
            .stApp {
                background-color: var(--bg-light);
            }
            div[data-testid="stSidebar"] {
                background-color: white;
                border-right: 1px solid #e0e0e0;
            }
            .main-header {
                color: var(--primary-blue);
                font-weight: bold;
                margin-bottom: 20px;
            }
            .card {
                background: white;
                padding: 20px;
                border-radius: 10px;
                box-shadow: 0 4px 6px rgba(0,0,0,0.1);
                margin-bottom: 20px;
            }
            .stButton>button {
                width: 100%;
                border-radius: 8px;
                background-color: var(--primary-blue);
                color: white;
            }
            .stButton>button:hover {
                background-color: #0056b3;
                color: white;
            }
            .success-text {
                color: var(--secondary-green);
                font-weight: bold;
            }
        </style>
    """, unsafe_allow_html=True)

def main():
    inject_custom_css()
    init_session()
    
    if not st.session_state.user:
        auth_page()
    else:
        user = st.session_state.user
        with st.sidebar:
            st.write(f"### Welcome, {user['name']}!")
            st.write(f"**Role:** {user['role']}")
            st.divider()
            if st.button("Logout"):
                logout()
                
        if user['role'] == "CUSTOMER":
            customer_ui.show_dashboard()
        elif user['role'] == "SHOP_OWNER":
            shop_ui.show_dashboard()
        elif user['role'] == "DELIVERY":
            delivery_ui.show_dashboard()
        elif user['role'] == "ADMIN":
            admin_ui.show_dashboard()

if __name__ == "__main__":
    main()
