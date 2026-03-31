import streamlit as st
from db_utils import (
    get_shop_by_owner, add_shop, get_user_addresses, add_address,
    add_medicine, get_shop_medicines, update_medicine_stock,
    get_orders_by_shop, update_order_status, get_order_details, get_address_by_id
)

def show_dashboard():
    user = st.session_state.user
    st.markdown(f"<h2 class='main-header'>Shop Owner Dashboard</h2>", unsafe_allow_html=True)
    
    shop = get_shop_by_owner(user['id'])
    
    if not shop:
        st.warning("You have not registered your shop yet.")
        setup_shop(user['id'])
        return
        
    st.success(f"Managing Shop: **{shop['name']}**")
    if not shop['verified']:
        st.warning("Your shop is currently pending verification by an Admin. Customers won't see the verified badge.")
        
    tab1, tab2 = st.tabs(["Manage Inventory", "Incoming Orders"])
    
    with tab1:
        inventory_tab(shop['id'])
    with tab2:
        orders_tab(shop['id'])

def setup_shop(owner_id):
    st.subheader("Setup Your Medical Shop")
    
    addresses = get_user_addresses(owner_id)
    if not addresses:
        st.info("You need to add an address for your shop first.")
        with st.form("add_shop_address"):
            street = st.text_input("Street/House No")
            area = st.text_input("Area/Village/City")
            state = st.text_input("State")
            pincode = st.text_input("Pincode")
            landmark = st.text_input("Landmark")
            col1, col2 = st.columns(2)
            with col1: lat = st.number_input("Latitude", value=28.6139, format="%.6f")
            with col2: lng = st.number_input("Longitude", value=77.2090, format="%.6f")
            
            submit = st.form_submit_button("Add Shop Address")
            if submit:
                add_address(owner_id, street, area, state, pincode, landmark, lat, lng, 1)
                st.success("Address added! Please close config to continue setup.")
                st.rerun()
        return

    address_options = {f"{a['street']}, {a['area']}": a for a in addresses}
    
    with st.form("register_shop"):
        shop_name = st.text_input("Shop Name")
        selected_addr_label = st.selectbox("Shop Address", list(address_options.keys()))
        selected_addr = address_options[selected_addr_label]
        
        submit = st.form_submit_button("Register Shop")
        if submit and shop_name:
            add_shop(owner_id, shop_name, selected_addr['id'])
            st.success("Shop registered successfully!")
            st.rerun()

def inventory_tab(shop_id):
    st.subheader("Add Medicine")
    with st.form("add_medicine"):
        name = st.text_input("Medicine Name")
        price = st.number_input("Price (₹)", min_value=1.0, step=1.0)
        stock_status = st.selectbox("Stock Status", ["In Stock", "Out of Stock"])
        submit = st.form_submit_button("Add Medicine")
        if submit and name:
            add_medicine(shop_id, name, stock_status, price)
            st.success(f"{name} added to inventory!")
            st.rerun()
            
    st.subheader("Current Inventory")
    medicines = get_shop_medicines(shop_id)
    if not medicines:
        st.info("No medicines added yet.")
    else:
        for med in medicines:
            col1, col2, col3 = st.columns([3, 1, 1])
            with col1:
                st.write(f"**{med['name']}** - ₹{med['price']}")
            with col2:
                new_status = st.selectbox("Status", ["In Stock", "Out of Stock"], 
                                          index=0 if med['stock_status'] == "In Stock" else 1,
                                          key=f"status_{med['id']}",
                                          label_visibility="collapsed")
            with col3:
                if st.button("Update", key=f"update_{med['id']}"):
                    update_medicine_stock(med['id'], new_status)
                    st.success("Updated!")
                    st.rerun()

def orders_tab(shop_id):
    st.subheader("Manage Orders")
    orders = get_orders_by_shop(shop_id)
    if not orders:
        st.info("No orders yet.")
        return
        
    for order in orders:
        with st.expander(f"Order #{order['id']} - ₹{order['total_amount']} ({order['status']})"):
            details = get_order_details(order['id'])
            if details:
                for item in details['items']:
                    st.write(f"- {item['medicine_name']} (Qty: {item['quantity']})")
                
                addr = get_address_by_id(details['address_id'])
                if addr:
                    st.write(f"**Delivery to:** {addr['street']}, {addr['area']}")
                
                if order['status'] == 'PENDING':
                    col1, col2 = st.columns(2)
                    with col1:
                        if st.button("Accept Order", key=f"accept_{order['id']}", type="primary"):
                            update_order_status(order['id'], 'ACCEPTED')
                            st.rerun()
                    with col2:
                        if st.button("Reject Order", key=f"reject_{order['id']}"):
                            update_order_status(order['id'], 'REJECTED')
                            st.rerun()
