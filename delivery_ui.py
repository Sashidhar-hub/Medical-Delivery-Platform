import streamlit as st
import sqlite3
from database import DB_NAME
from db_utils import (
    get_available_orders_for_delivery, assign_delivery,
    get_order_details, get_address_by_id, update_order_status
)

def get_assigned_orders(delivery_id):
    conn = sqlite3.connect(DB_NAME, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    c = conn.cursor()
    c.execute("SELECT * FROM orders WHERE delivery_id=? ORDER BY created_at DESC", (delivery_id,))
    orders = [dict(row) for row in c.fetchall()]
    conn.close()
    return orders

def show_dashboard():
    user = st.session_state.user
    st.markdown("<h2 class='main-header'>Delivery Partner Dashboard</h2>", unsafe_allow_html=True)
    
    tab1, tab2 = st.tabs(["Available Orders", "My Deliveries"])
    
    with tab1:
        st.subheader("Orders Ready for Pickup")
        orders = get_available_orders_for_delivery()
        if not orders:
            st.info("No orders currently available.")
        else:
            for order in orders:
                with st.expander(f"Order #{order['id']} - ₹{order['total_amount']}"):
                    details = get_order_details(order['id'])
                    if details:
                        addr = get_address_by_id(details['address_id'])
                        if addr:
                            st.write(f"**Drop-off Location:** {addr['street']}, {addr['area']} - {addr['landmark']}")
                    
                    if st.button("Accept Delivery", key=f"accept_{order['id']}", type="primary"):
                        assign_delivery(order['id'], user['id'])
                        st.success("Delivery assigned to you!")
                        st.rerun()

    with tab2:
        st.subheader("My Assigned Deliveries")
        my_orders = get_assigned_orders(user['id'])
        if not my_orders:
            st.info("You haven't accepted any deliveries yet.")
        else:
            for order in my_orders:
                with st.expander(f"Order #{order['id']} ({order['status']})"):
                    details = get_order_details(order['id'])
                    if details:
                        addr = get_address_by_id(details['address_id'])
                        if addr:
                            st.write(f"**Drop-off Location:** {addr['street']}, {addr['area']} - {addr['landmark']}")
                        
                        if order['status'] == 'OUT_FOR_DELIVERY':
                            if st.button("Mark as Picked Up", key=f"picked_{order['id']}"):
                                update_order_status(order['id'], 'ON_THE_WAY')
                                st.rerun()
                        elif order['status'] == 'ON_THE_WAY':
                            if st.button("Mark as Delivered", type="primary", key=f"deliv_{order['id']}"):
                                update_order_status(order['id'], 'DELIVERED')
                                st.rerun()
