import streamlit as st
from db_utils import get_all_users, get_all_shops, toggle_shop_verification

def show_dashboard():
    st.markdown("<h2 class='main-header'>Admin Dashboard</h2>", unsafe_allow_html=True)
    
    tab1, tab2 = st.tabs(["Users", "Medical Shops"])
    
    with tab1:
        st.subheader("All Users")
        users = get_all_users()
        if users:
            for u in users:
                st.markdown(f"""
                <div class="card" style="padding: 10px; margin-bottom: 5px;">
                    <b>{u['name']}</b> ({u['role']})<br>
                    {u['email']} | {u['phone']}
                </div>
                """, unsafe_allow_html=True)
                
    with tab2:
        st.subheader("Medical Shops")
        shops = get_all_shops()
        if shops:
            for s in shops:
                status_text = "Verified ✅" if s['verified'] else "Pending Verification ⏳"
                st.markdown(f"""
                <div class="card" style="padding: 10px; margin-bottom: 5px;">
                    <h4>{s['name']} - {status_text}</h4>
                    Owner: {s['owner_name']}<br>
                    Location: {s['street']} (Lat: {s['lat']}, Lng: {s['lng']})
                </div>
                """, unsafe_allow_html=True)
                
                new_status = not s['verified']
                btn_text = "Revoke Verification" if s['verified'] else "Verify Shop"
                btn_type = "secondary" if s['verified'] else "primary"
                if st.button(btn_text, key=f"verify_{s['id']}", type=btn_type):
                    toggle_shop_verification(s['id'], 1 if new_status else 0)
                    st.rerun()
