import streamlit as st
from db_utils import authenticate_user, create_user

def init_session():
    if 'user' not in st.session_state:
        st.session_state.user = None

def login():
    st.subheader("Login")
    with st.form("login_form"):
        email = st.text_input("Email")
        password = st.text_input("Password", type="password")
        submit = st.form_submit_button("Login")
        
        if submit:
            user = authenticate_user(email, password)
            if user:
                st.session_state.user = user
                st.success(f"Logged in successfully as {user['name']}!")
                st.rerun()
            else:
                st.error("Invalid email or password")

def register():
    st.subheader("Register")
    with st.form("register_form"):
        name = st.text_input("Full Name")
        phone = st.text_input("Phone Number")
        email = st.text_input("Email")
        password = st.text_input("Password", type="password")
        role = st.selectbox("Register As", ["CUSTOMER", "SHOP_OWNER", "DELIVERY", "ADMIN"])
        submit = st.form_submit_button("Register")
        
        if submit:
            if not all([name, phone, email, password]):
                st.error("Please fill all fields")
            else:
                success = create_user(name, phone, email, password, role)
                if success:
                    st.success("Registration successful! Please login.")
                else:
                    st.error("Email already exists!")

def auth_page():
    st.title("💊 Medicine Delivery Platform")
    tab1, tab2 = st.tabs(["Login", "Register"])
    with tab1:
        login()
    with tab2:
        register()

def logout():
    st.session_state.user = None
    st.rerun()
