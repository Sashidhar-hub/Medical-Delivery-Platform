import streamlit as st
from db_utils import (
    get_user_addresses, add_address, search_medicines,
    create_order, get_orders_by_customer, get_order_details
)

def show_dashboard():
    user = st.session_state.user
    st.markdown(f"<h2 class='main-header'>Welcome {user['name']}</h2>", unsafe_allow_html=True)
    
    tab1, tab2, tab3, tab4 = st.tabs(["Search Medicines", "My Addresses", "Cart", "My Orders"])
    
    with tab1:
        search_tab()
    with tab2:
        addresses_tab()
    with tab3:
        cart_tab()
    with tab4:
        orders_tab()

def addresses_tab():
    st.subheader("My Addresses")
    user = st.session_state.user
    
    addresses = get_user_addresses(user['id'])
    for addr in addresses:
        st.markdown(f"""
        <div class="card">
            <b>{addr['street']}, {addr['area']}</b> { '(Default)' if addr['is_default'] else '' }<br>
            {addr['state']} - {addr['pincode']}<br>
            Landmark: {addr['landmark']}<br>
            <small>Lat: {addr['lat']}, Lng: {addr['lng']}</small>
        </div>
        """, unsafe_allow_html=True)
    
    st.subheader("Add New Address")
    with st.form("add_address"):
        street = st.text_input("Street/House No")
        area = st.text_input("Area/Village/City")
        state = st.text_input("State")
        pincode = st.text_input("Pincode")
        landmark = st.text_input("Landmark")
        st.markdown("<small>Use mock GPS coordinates (default: Delhi)</small>", unsafe_allow_html=True)
        col1, col2 = st.columns(2)
        with col1: lat = st.number_input("Latitude", value=28.6139, format="%.6f")
        with col2: lng = st.number_input("Longitude", value=77.2090, format="%.6f")
        
        is_default = st.checkbox("Set as default address")
        submit = st.form_submit_button("Add Address")
        
        if submit:
            add_address(user['id'], street, area, state, pincode, landmark, lat, lng, 1 if is_default else 0)
            st.success("Address added!")
            st.rerun()

def search_tab():
    st.subheader("Search Medicines Nearby")
    user = st.session_state.user
    
    addresses = get_user_addresses(user['id'])
    if not addresses:
        st.warning("Please add an address first to discover nearby shops.")
        return
        
    address_options = {f"{a['street']}, {a['area']}": a for a in addresses}
    selected_addr_label = st.selectbox("Delivery Location", list(address_options.keys()))
    selected_addr = address_options[selected_addr_label]
    
    query = st.text_input("Search Medicine Name")
    if st.button("Search"):
        if query:
            results = search_medicines(query, selected_addr['lat'], selected_addr['lng'])
            if not results:
                st.info("No medicines found within 5km.")
            else:
                for r in results:
                    col1, col2 = st.columns([3, 1])
                    with col1:
                        st.markdown(f"""
                        <div class="card" style="margin-bottom: 5px;">
                            <h4>{r['med_name']} (₹{r['price']})</h4>
                            <b>Shop:</b> {r['shop_name']} { '✅ Verified' if r['verified'] else '' }<br>
                            <b>Distance:</b> {r['distance']} km &nbsp;&nbsp;|&nbsp;&nbsp; <b>Status:</b> {r['stock_status']}
                        </div>
                        """, unsafe_allow_html=True)
                    with col2:
                        if r['stock_status'] == "In Stock":
                            if st.button("Add to Cart", key=f"add_{r['med_id']}_{r['shop_id']}"):
                                if 'cart' not in st.session_state:
                                    st.session_state.cart = {}
                                if 'shop_id' not in st.session_state.cart or st.session_state.cart.get('shop_id') != r['shop_id']:
                                    st.session_state.cart = {'shop_id': r['shop_id'], 'items': []}
                                
                                exists = False
                                for item in st.session_state.cart['items']:
                                    if item['med_id'] == r['med_id']:
                                        item['quantity'] += 1
                                        exists = True
                                        break
                                if not exists:
                                    st.session_state.cart['items'].append({
                                        'med_id': r['med_id'],
                                        'name': r['med_name'],
                                        'price': r['price'],
                                        'quantity': 1
                                    })
                                st.success("Added!")

def cart_tab():
    st.subheader("Your Cart")
    if 'cart' not in st.session_state or not st.session_state.cart.get('items'):
        st.info("Your cart is empty.")
        return
        
    user = st.session_state.user
    addresses = get_user_addresses(user['id'])
    if not addresses:
        st.warning("Please add an address to proceed.")
        return
        
    address_options = {f"{a['street']}, {a['area']}": a for a in addresses}
    selected_addr_label = st.selectbox("Confirm Delivery Address", list(address_options.keys()))
    selected_addr = address_options[selected_addr_label]
    
    total = 0
    st.markdown("<div class='card'>", unsafe_allow_html=True)
    for item in st.session_state.cart['items']:
        st.write(f"**{item['name']}** - Qty: {item['quantity']} - ₹{item['price'] * item['quantity']}")
        total += item['price'] * item['quantity']
    st.markdown("</div>", unsafe_allow_html=True)
    
    st.write(f"### Total Amount: ₹{total}")
    
    if st.button("Place Order", type="primary"):
        cart_items = [{'medicine_id': i['med_id'], 'quantity': i['quantity'], 'price': i['price']} for i in st.session_state.cart['items']]
        order_id = create_order(user['id'], st.session_state.cart['shop_id'], selected_addr['id'], total, cart_items)
        if order_id:
            st.session_state.cart = {} # Clear cart
            st.success("Order placed successfully!")
            st.rerun()
        else:
            st.error("Failed to place order.")

def orders_tab():
    st.subheader("My Orders")
    user = st.session_state.user
    orders = get_orders_by_customer(user['id'])
    
    if not orders:
        st.info("No orders found.")
        return
        
    for order in orders:
        with st.expander(f"Order #{order['id']} - ₹{order['total_amount']} - {order['status']}"):
            details = get_order_details(order['id'])
            if details:
                for item in details['items']:
                    st.write(f"- {item['medicine_name']} (Qty: {item['quantity']}) - ₹{item['price']}")
                from db_utils import get_address_by_id
                addr = get_address_by_id(details['address_id'])
                if addr:
                    st.caption(f"Delivered to: {addr['street']}, {addr['area']}")
