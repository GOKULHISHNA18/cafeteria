import streamlit as st
import sqlite3
from PIL import Image
import io
import base64
from datetime import datetime
import pandas as pd
import razorpay
import json
import qrcode
import time

# Razorpay configuration with your actual keys
RAZORPAY_KEY_ID = "rzp_test_x0xl9ekhCAEAg9"
RAZORPAY_KEY_SECRET = "w5uJji7gLZ42xypK0g01nXvA"

def get_connection():
    return sqlite3.connect("cafeteria.db", check_same_thread=False)

def setup_database():
    conn = get_connection()
    cur = conn.cursor()

    cur.execute("""
    CREATE TABLE IF NOT EXISTS menu (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        item_name TEXT NOT NULL,
        price REAL NOT NULL,
        category TEXT NOT NULL DEFAULT 'Food'
    )
    """)

    cur.execute("""
    CREATE TABLE IF NOT EXISTS orders (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        order_items TEXT,
        total REAL,
        timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
        payment_method TEXT,
        payment_status TEXT DEFAULT 'pending',
        razorpay_order_id TEXT,
        razorpay_payment_id TEXT,
        qr_code_data TEXT,
        payment_completed_at DATETIME
    )
    """)

    # Check if new columns exist, if not add them
    cur.execute("PRAGMA table_info(orders)")
    columns = [column[1] for column in cur.fetchall()]
    
    if 'payment_status' not in columns:
        cur.execute("ALTER TABLE orders ADD COLUMN payment_status TEXT DEFAULT 'pending'")
    if 'razorpay_order_id' not in columns:
        cur.execute("ALTER TABLE orders ADD COLUMN razorpay_order_id TEXT")
    if 'razorpay_payment_id' not in columns:
        cur.execute("ALTER TABLE orders ADD COLUMN razorpay_payment_id TEXT")
    if 'qr_code_data' not in columns:
        cur.execute("ALTER TABLE orders ADD COLUMN qr_code_data TEXT")
    if 'payment_completed_at' not in columns:
        cur.execute("ALTER TABLE orders ADD COLUMN payment_completed_at DATETIME")

    # Check if category column exists, if not add it
    cur.execute("PRAGMA table_info(menu)")
    columns = [column[1] for column in cur.fetchall()]
    if 'category' not in columns:
        cur.execute("ALTER TABLE menu ADD COLUMN category TEXT DEFAULT 'Food'")

    cur.execute("SELECT COUNT(*) FROM menu")
    if cur.fetchone()[0] == 0:
        sample_items = [
            # Burgers
            ("Classic Beef Burger", 180.00, "Burgers"),
            ("Chicken Burger", 160.00, "Burgers"),
            ("Veggie Burger", 140.00, "Burgers"),
            ("Cheese Burger", 200.00, "Burgers"),
            ("Fish Burger", 170.00, "Burgers"),
            
            # Pizza
            ("Margherita Pizza", 250.00, "Pizza"),
            ("Pepperoni Pizza", 300.00, "Pizza"),
            ("Vegetarian Pizza", 280.00, "Pizza"),
            ("BBQ Chicken Pizza", 320.00, "Pizza"),
            ("Hawaiian Pizza", 290.00, "Pizza"),
            
            # Sandwiches
            ("Club Sandwich", 120.00, "Sandwiches"),
            ("Grilled Cheese", 80.00, "Sandwiches"),
            ("BLT Sandwich", 100.00, "Sandwiches"),
            ("Chicken Sandwich", 110.00, "Sandwiches"),
            ("Tuna Sandwich", 95.00, "Sandwiches"),
            
            # Snacks
            ("French Fries", 60.00, "Snacks"),
            ("Chicken Wings", 150.00, "Snacks"),
            ("Nachos", 90.00, "Snacks"),
            ("Onion Rings", 70.00, "Snacks"),
            ("Mozzarella Sticks", 85.00, "Snacks"),
            
            # Juices
            ("Fresh Orange Juice", 45.00, "Juices"),
            ("Apple Juice", 50.00, "Juices"),
            ("Mango Juice", 55.00, "Juices"),
            ("Pineapple Juice", 60.00, "Juices"),
            ("Mixed Fruit Juice", 65.00, "Juices"),
            
            # Milkshakes
            ("Chocolate Milkshake", 80.00, "Milkshakes"),
            ("Vanilla Milkshake", 75.00, "Milkshakes"),
            ("Strawberry Milkshake", 85.00, "Milkshakes"),
            ("Oreo Milkshake", 90.00, "Milkshakes"),
            ("Banana Milkshake", 70.00, "Milkshakes"),
            
            # Cakes
            ("Chocolate Cake", 120.00, "Cakes"),
            ("Vanilla Sponge Cake", 100.00, "Cakes"),
            ("Red Velvet Cake", 140.00, "Cakes"),
            ("Cheesecake", 130.00, "Cakes"),
            ("Black Forest Cake", 150.00, "Cakes"),
            
            # Sweets
            ("Gulab Jamun", 40.00, "Sweets"),
            ("Rasgulla", 35.00, "Sweets"),
            ("Jalebi", 45.00, "Sweets"),
            ("Ladoo", 30.00, "Sweets"),
            ("Barfi", 50.00, "Sweets"),
            
            # Drinks
            ("Coffee", 30.00, "Drinks"),
            ("Tea", 25.00, "Drinks"),
            ("Hot Chocolate", 50.00, "Drinks"),
            ("Green Tea", 35.00, "Drinks"),
            ("Iced Coffee", 40.00, "Drinks")
        ]
        cur.executemany("INSERT INTO menu (item_name, price, category) VALUES (?, ?, ?)", sample_items)

    conn.commit()
    conn.close()

def add_menu_item(name, price, category):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("INSERT INTO menu (item_name, price, category) VALUES (?, ?, ?)", (name, price, category))
    conn.commit()
    conn.close()

def delete_menu_item(item_id):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("DELETE FROM menu WHERE id = ?", (item_id,))
    conn.commit()
    conn.close()

def update_menu_item(item_id, name, price, category):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("UPDATE menu SET item_name = ?, price = ?, category = ? WHERE id = ?", (name, price, category, item_id))
    conn.commit()
    conn.close()

def get_menu():
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("SELECT * FROM menu ORDER BY category, item_name")
    items = cur.fetchall()
    conn.close()
    return items

def get_menu_by_category(category):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("SELECT * FROM menu WHERE category = ? ORDER BY item_name", (category,))
    items = cur.fetchall()
    conn.close()
    return items

def get_categories():
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("SELECT DISTINCT category FROM menu ORDER BY category")
    categories = [row[0] for row in cur.fetchall()]
    conn.close()
    return categories

def place_order(order_items, total, payment_method, razorpay_order_id=None, qr_code_data=None):
    conn = get_connection()
    cur = conn.cursor()
    current_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    cur.execute("""INSERT INTO orders (order_items, total, payment_method, razorpay_order_id, qr_code_data, timestamp) 
                   VALUES (?, ?, ?, ?, ?, ?)""",
                (order_items, total, payment_method, razorpay_order_id, qr_code_data, current_time))
    order_id = cur.lastrowid
    conn.commit()
    conn.close()
    return order_id

def update_payment_status(order_id, payment_status, razorpay_payment_id=None):
    conn = get_connection()
    cur = conn.cursor()
    current_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    if razorpay_payment_id:
        cur.execute("""UPDATE orders SET payment_status = ?, razorpay_payment_id = ?, payment_completed_at = ? 
                       WHERE id = ?""",
                    (payment_status, razorpay_payment_id, current_time, order_id))
    else:
        cur.execute("""UPDATE orders SET payment_status = ?, payment_completed_at = ? WHERE id = ?""", 
                    (payment_status, current_time, order_id))
    conn.commit()
    conn.close()

def get_orders():
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("SELECT * FROM orders ORDER BY timestamp DESC")
    orders = cur.fetchall()
    conn.close()
    return orders

def create_razorpay_order(amount, order_id):
    """Create a Razorpay order"""
    try:
        client = razorpay.Client(auth=(RAZORPAY_KEY_ID, RAZORPAY_KEY_SECRET))
        
        # Amount should be in paisa (multiply by 100)
        amount_in_paisa = int(amount * 100)
        
        order_data = {
            'amount': amount_in_paisa,
            'currency': 'INR',
            'receipt': f'order_{order_id}',
            'notes': {
                'cafeteria_order_id': str(order_id)
            }
        }
        
        razorpay_order = client.order.create(data=order_data)
        return razorpay_order
    except Exception as e:
        st.error(f"Error creating Razorpay order: {str(e)}")
        return None

def generate_upi_qr_code(amount, order_id):
    """Generate UPI QR code for payment"""
    try:
        # UPI payment string - you can customize this with your UPI ID
        upi_id = "rgokulhishna@okicici"  # Replace with your actual UPI ID
        payee_name = "Delicious Cafe & Restaurant"
        
        # UPI URL format
        upi_url = f"upi://pay?pa={upi_id}&pn={payee_name}&am={amount}&cu=INR&tn=Order%20{order_id}"
        
        # Generate QR code
        qr = qrcode.QRCode(version=1, box_size=10, border=5)
        qr.add_data(upi_url)
        qr.make(fit=True)
        
        # Create QR code image
        qr_img = qr.make_image(fill_color="black", back_color="white")
        
        # Convert to bytes for display
        img_buffer = io.BytesIO()
        qr_img.save(img_buffer, format='PNG')
        img_buffer.seek(0)
        
        return img_buffer, upi_url
    except Exception as e:
        st.error(f"Error generating QR code: {str(e)}")
        return None, None

def check_payment_status(order_id):
    """Check if payment has been completed for an order"""
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("SELECT payment_status FROM orders WHERE id = ?", (order_id,))
    result = cur.fetchone()
    conn.close()
    return result[0] if result else "pending"

def verify_razorpay_payment(razorpay_order_id, razorpay_payment_id, razorpay_signature):
    """Verify Razorpay payment signature"""
    try:
        client = razorpay.Client(auth=(RAZORPAY_KEY_ID, RAZORPAY_KEY_SECRET))
        
        params_dict = {
            'razorpay_order_id': razorpay_order_id,
            'razorpay_payment_id': razorpay_payment_id,
            'razorpay_signature': razorpay_signature
        }
        
        client.utility.verify_payment_signature(params_dict)
        return True
    except Exception as e:
        st.error(f"Payment verification failed: {str(e)}")
        return False

# Initialize session state
if 'cart' not in st.session_state:
    st.session_state.cart = {}
if 'order_placed' not in st.session_state:
    st.session_state.order_placed = False
if 'current_order_id' not in st.session_state:
    st.session_state.current_order_id = None
if 'selected_category' not in st.session_state:
    st.session_state.selected_category = None
if 'admin_selected_category' not in st.session_state:
    st.session_state.admin_selected_category = None
if 'editing_item' not in st.session_state:
    st.session_state.editing_item = None
if 'form_reset_trigger' not in st.session_state:
    st.session_state.form_reset_trigger = 0
if 'razorpay_order' not in st.session_state:
    st.session_state.razorpay_order = None
if 'payment_checking' not in st.session_state:
    st.session_state.payment_checking = False
if 'qr_code_generated' not in st.session_state:
    st.session_state.qr_code_generated = False

setup_database()

# Page configuration
st.set_page_config(page_title="Delicious Café", page_icon="🍽️", layout="wide")

# Enhanced CSS with light background and dark fonts
st.markdown("""
<style>
    @import url('https://fonts.googleapis.com/css2?family=Playfair+Display:wght@400;600;700&family=Poppins:wght@300;400;500;600;700&display=swap');
    
    .stApp {
        background: linear-gradient(135deg, #f8fbff 0%, #e6f3ff 50%, #ffffff 100%);
        font-family: 'Poppins', sans-serif;
    }
    
    .main-header {
        font-size: 4rem;
        font-weight: 700;
        text-align: center;
        color: #1a365d;
        margin: 2rem 0;
        text-shadow: 2px 2px 4px rgba(0,0,0,0.1);
        background: linear-gradient(45deg, #ff6b6b, #ee5a24, #feca57);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        background-clip: text;
        font-family: 'Playfair Display', serif;
        animation: fadeInDown 1s ease-out;
    }
    
    @keyframes fadeInDown {
        0% { opacity: 0; transform: translateY(-30px); }
        100% { opacity: 1; transform: translateY(0); }
    }
    
    .qr-container {
        background: linear-gradient(135deg, #ffffff 0%, #f7fafc 100%);
        padding: 3rem;
        border-radius: 25px;
        box-shadow: 0 20px 50px rgba(0,0,0,0.15);
        border: 4px solid #63b3ed;
        margin: 2rem 0;
        text-align: center;
        color: #1a365d;
    }
    
    .qr-code-image {
        border: 5px solid #63b3ed;
        border-radius: 15px;
        box-shadow: 0 10px 30px rgba(0,0,0,0.2);
        margin: 2rem 0;
    }
    
    .payment-status-checking {
        background: linear-gradient(135deg, #feca57, #ff9ff3);
        color: white;
        padding: 2rem;
        border-radius: 20px;
        text-align: center;
        margin: 1rem 0;
        box-shadow: 0 15px 35px rgba(0,0,0,0.15);
    }
    
    .payment-success-animation {
        background: linear-gradient(135deg, #48bb78, #38a169);
        color: white;
        padding: 3rem;
        border-radius: 25px;
        text-align: center;
        margin: 2rem 0;
        box-shadow: 0 20px 40px rgba(0,0,0,0.15);
        animation: successPulse 2s ease-in-out;
    }
    
    @keyframes successPulse {
        0% { transform: scale(0.8); opacity: 0; }
        50% { transform: scale(1.05); }
        100% { transform: scale(1); opacity: 1; }
    }
    
    .section-header {
        font-size: 2.5rem;
        font-weight: 700;
        color: #1a365d;
        margin: 3rem 0 2rem 0;
        padding: 2rem;
        background: linear-gradient(135deg, #ffffff 0%, #f7fafc 100%);
        border-radius: 20px;
        text-align: center;
        box-shadow: 0 10px 30px rgba(0,0,0,0.1);
        border-left: 6px solid #63b3ed;
        font-family: 'Playfair Display', serif;
        position: relative;
        overflow: hidden;
    }
    
    .section-header::before {
        content: '';
        position: absolute;
        top: 0;
        left: 0;
        right: 0;
        height: 4px;
        background: linear-gradient(90deg, #63b3ed, #9f51e0, #63b3ed);
    }
    
    .menu-item {
        background: linear-gradient(135deg, #ffffff 0%, #f8fafc 100%);
        padding: 2rem;
        border-radius: 20px;
        box-shadow: 0 10px 30px rgba(0,0,0,0.08), 0 4px 15px rgba(0,0,0,0.05);
        margin: 1.5rem 0;
        border: 2px solid #e2e8f0;
        transition: all 0.3s cubic-bezier(0.4, 0, 0.2, 1);
        position: relative;
        overflow: hidden;
        color: #2d3748;
    }
    
    .menu-item::before {
        content: '';
        position: absolute;
        top: 0;
        left: 0;
        width: 5px;
        height: 100%;
        background: linear-gradient(135deg, #63b3ed, #9f51e0);
    }
    
    .menu-item:hover {
        transform: translateY(-8px);
        box-shadow: 0 20px 40px rgba(0,0,0,0.12), 0 8px 20px rgba(0,0,0,0.08);
        border-color: #63b3ed;
    }
    
    .menu-item-name {
        font-weight: 700;
        color: #1a365d;
        font-size: 1.4rem;
        margin-bottom: 0.8rem;
        font-family: 'Playfair Display', serif;
    }
    
    .menu-item-price {
        color: #e53e3e;
        font-weight: 800;
        font-size: 1.5rem;
        text-shadow: 1px 1px 2px rgba(0,0,0,0.1);
    }
    
    .cart-summary {
        background: linear-gradient(135deg, #ffffff 0%, #f7fafc 100%);
        padding: 2.5rem;
        border-radius: 25px;
        box-shadow: 0 15px 40px rgba(0,0,0,0.1);
        border: 3px solid #63b3ed;
        position: sticky;
        top: 20px;
        color: #2d3748;
    }
    
    .cart-item {
        background: linear-gradient(135deg, rgba(99, 179, 237, 0.1), rgba(155, 81, 224, 0.1));
        padding: 1.5rem;
        border-radius: 15px;
        margin: 1rem 0;
        border: 2px solid rgba(99, 179, 237, 0.2);
        color: #1a365d;
        font-weight: 500;
    }
    
    .order-success {
        background: linear-gradient(135deg, #48bb78, #38a169);
        color: white;
        padding: 3rem;
        border-radius: 25px;
        text-align: center;
        font-weight: 700;
        box-shadow: 0 20px 40px rgba(0,0,0,0.15);
        margin: 2rem 0;
        font-size: 1.2rem;
    }
    
    .bill-container {
        background: linear-gradient(135deg, #ffffff 0%, #f7fafc 100%);
        padding: 3rem;
        border-radius: 25px;
        box-shadow: 0 20px 50px rgba(0,0,0,0.15);
        border: 3px solid #1a365d;
        margin: 2rem 0;
        color: #1a365d;
    }
    
    .bill-header {
        text-align: center;
        color: #1a365d;
        font-size: 2.5rem;
        font-weight: 800;
        margin-bottom: 2rem;
        padding-bottom: 1.5rem;
        border-bottom: 4px solid #63b3ed;
        font-family: 'Playfair Display', serif;
    }
    
    .bill-item {
        display: flex;
        justify-content: space-between;
        padding: 1rem 0;
        border-bottom: 2px dashed #cbd5e0;
        color: #2d3748;
        font-weight: 600;
        font-size: 1.1rem;
    }
    
    .bill-total {
        font-size: 2rem;
        font-weight: 800;
        color: #e53e3e;
        text-align: center;
        margin-top: 2rem;
        padding-top: 2rem;
        border-top: 4px solid #63b3ed;
        text-shadow: 1px 1px 2px rgba(0,0,0,0.1);
    }
    
    .admin-container {
        background: linear-gradient(135deg, #ffffff 0%, #f7fafc 100%);
        padding: 3rem;
        border-radius: 25px;
        box-shadow: 0 15px 40px rgba(0,0,0,0.1);
        border: 3px solid #1a365d;
        margin: 2rem 0;
        color: #1a365d;
    }
    
    .thank-you {
        background: linear-gradient(135deg, #63b3ed 0%, #9f51e0 100%);
        color: white;
        padding: 4rem;
        border-radius: 30px;
        text-align: center;
        margin: 2rem 0;
        box-shadow: 0 20px 50px rgba(0,0,0,0.2);
        font-size: 1.1rem;
    }
    
    .stButton > button {
        background: linear-gradient(135deg, #63b3ed, #9f51e0);
        color: white;
        border: none;
        border-radius: 100px;
        padding: 1rem 2rem;
        font-weight: 600;
        transition: all 0.3s ease;
        box-shadow: 0 8px 20px rgba(0,0,0,0.15);
        text-transform: uppercase;
        letter-spacing: 0.5px;
    }
    
    .stButton > button:hover {
        transform: translateY(-3px);
        box-shadow: 0 12px 30px rgba(0,0,0,0.2);
    }
    
    .upi-instructions {
        background: linear-gradient(135deg, #f0f9ff, #e0f2fe);
        padding: 2rem;
        border-radius: 20px;
        border: 2px solid #0ea5e9;
        margin: 1rem 0;
        color: #0f172a;
    }
</style>
""", unsafe_allow_html=True)

st.markdown('<div class="main-header">🍽️ Delicious Café & Restaurant 🍰</div>', unsafe_allow_html=True)

# Sidebar navigation
st.sidebar.title("🧭 Navigation")
page = st.sidebar.selectbox("Choose your role:", ["👥 Customer", "🔐 Admin"])

if page == "👥 Customer":
    if not st.session_state.order_placed:
        if st.session_state.selected_category is None:
            # Display category selection
            st.markdown('<div class="section-header">🎯 Choose Your Favorite Category</div>', unsafe_allow_html=True)
            
            categories = ["Burgers", "Pizza", "Sandwiches", "Snacks", "Juices", "Milkshakes", "Cakes", "Sweets", "Drinks"]
            category_emojis = {
                "Burgers": "🍔",
                "Pizza": "🍕",
                "Sandwiches": "🥪",
                "Snacks": "🍟",
                "Juices": "🥤",
                "Milkshakes": "🥤",
                "Cakes": "🎂",
                "Sweets": "🍬",
                "Drinks": "☕"
            }
            
            # Create category grid
            cols = st.columns(3)
            for i, category in enumerate(categories):
                with cols[i % 3]:
                    if st.button(f"{category_emojis[category]} {category}", key=f"cat_{category}", use_container_width=True):
                        st.session_state.selected_category = category
                        st.rerun()
        
        else:
            # Display selected category menu
            selected_cat = st.session_state.selected_category
            category_emojis = {
                "Burgers": "🍔", "Pizza": "🍕", "Sandwiches": "🥪", "Snacks": "🍟",
                "Juices": "🥤", "Milkshakes": "🥤", "Cakes": "🎂", "Sweets": "🍬", "Drinks": "☕"
            }
            
            # Back button
            if st.button("← Back to Categories", key="back_to_categories"):
                st.session_state.selected_category = None
                st.rerun()
            
            st.markdown(f'<div class="section-header">{category_emojis.get(selected_cat, "🍽️")} {selected_cat} Menu</div>', unsafe_allow_html=True)
            
            col1, col2 = st.columns([3, 1])
            
            with col1:
                category_items = get_menu_by_category(selected_cat)
                if category_items:
                    for item in category_items:
                        if len(item) >= 4:
                            item_id, name, price, cat = item
                        else:
                            item_id, name, price = item
                        
                        with st.container():
                            st.markdown('<div class="menu-item">', unsafe_allow_html=True)
                            item_col1, item_col2, item_col3 = st.columns([3, 1, 1])
                            
                            with item_col1:
                                st.markdown(f'<div class="menu-item-name">{name}</div>', unsafe_allow_html=True)
                                st.markdown(f'<div class="menu-item-price">₹{price:.2f}</div>', unsafe_allow_html=True)
                            
                            with item_col2:
                                quantity = st.number_input("Qty", min_value=0, max_value=20, 
                                                         key=f"qty_{item_id}", step=1, label_visibility="collapsed")
                            
                            with item_col3:
                                if st.button("Add", key=f"add_{item_id}"):
                                    if quantity > 0:
                                        if item_id in st.session_state.cart:
                                            st.session_state.cart[item_id]['quantity'] += quantity
                                        else:
                                            st.session_state.cart[item_id] = {
                                                'name': name,
                                                'price': price,
                                                'quantity': quantity
                                            }
                                        st.success(f"Added {quantity} {name}(s)!")
                                        time.sleep(0.5)
                                        st.rerun()
                            
                            st.markdown('</div>', unsafe_allow_html=True)
                else:
                    st.info(f"No items available in {selected_cat} category.")
            
            with col2:
                st.markdown('<div class="section-header">🛒 Your Cart</div>', unsafe_allow_html=True)
                
                if st.session_state.cart:
                    st.markdown('<div class="cart-summary">', unsafe_allow_html=True)
                    total = 0
                    cart_items = []
                    
                    for item_id, details in st.session_state.cart.items():
                        subtotal = details['price'] * details['quantity']
                        total += subtotal
                        cart_items.append(f"{details['name']} x{details['quantity']}")
                        
                        st.markdown('<div class="cart-item">', unsafe_allow_html=True)
                        st.write(f"**{details['name']}**")
                        st.write(f"₹{details['price']:.2f} x {details['quantity']} = ₹{subtotal:.2f}")
                        
                        if st.button("Remove", key=f"remove_{item_id}"):
                            del st.session_state.cart[item_id]
                            st.rerun()
                        st.markdown('</div>', unsafe_allow_html=True)
                    
                    st.markdown(f'<div class="bill-total">Total: ₹{total:.2f}</div>', unsafe_allow_html=True)
                    st.markdown('</div>', unsafe_allow_html=True)
                    
                    st.subheader("💳 Payment Method")
                    payment_method = st.radio("Choose payment method:", 
                                            ["💵 Cash", "💳 UPI QR Code Payment"], label_visibility="collapsed")
                    
                    if st.button("🍽️ Place Order", type="primary"):
                        order_items_str = ", ".join(cart_items)
                        
                        if payment_method == "💳 UPI QR Code Payment":
                            # Generate QR code and create order
                            qr_buffer, upi_url = generate_upi_qr_code(total, len(cart_items))
                            if qr_buffer and upi_url:
                                order_id = place_order(order_items_str, total, payment_method, qr_code_data=upi_url)
                                st.session_state.current_order_id = order_id
                                st.session_state.order_placed = True
                                st.session_state.payment_method = payment_method
                                st.session_state.total_amount = total
                                st.session_state.cart_items = cart_items
                                st.session_state.qr_code_generated = True
                                st.session_state.qr_buffer = qr_buffer
                                st.session_state.upi_url = upi_url
                                st.rerun()
                            else:
                                st.error("Failed to generate QR code. Please try again.")
                        else:
                            # Cash payment
                            order_id = place_order(order_items_str, total, payment_method)
                            update_payment_status(order_id, "completed")
                            st.session_state.current_order_id = order_id
                            st.session_state.order_placed = True
                            st.session_state.payment_method = payment_method
                            st.session_state.total_amount = total
                            st.session_state.cart_items = cart_items
                            st.rerun()
                else:
                    st.info("🛒 Your cart is empty. Add some delicious items!")
    
    else:
        # Order success page
        st.markdown('<div class="order-success">✅ Order Placed Successfully!</div>', unsafe_allow_html=True)
        
        # Generate Bill
        st.markdown('<div class="bill-container">', unsafe_allow_html=True)
        st.markdown('<div class="bill-header">🧾 DELICIOUS CAFÉ BILL</div>', unsafe_allow_html=True)
        st.markdown('<div style="text-align: center; margin-bottom: 1rem;">📍 123 Food Street, Coimbatore </div>', unsafe_allow_html=True)
        st.markdown('<div style="text-align: center; margin-bottom: 1rem;">📞 +91 6380783175 | ✉️ gokulhishna1812@gmail.com</div>', unsafe_allow_html=True)
        
        st.markdown(f'<div style="text-align: center; margin: 1rem 0;">Order ID: #{st.session_state.current_order_id}</div>', unsafe_allow_html=True)
        st.markdown(f'<div style="text-align: center; margin-bottom: 1rem;">Date: {datetime.now().strftime("%Y-%m-%d %H:%M:%S")}</div>', unsafe_allow_html=True)
        
        # Bill items
        for item in st.session_state.cart_items:
            st.markdown(f'<div class="bill-item"><span>{item}</span></div>', unsafe_allow_html=True)
        
        st.markdown(f'<div class="bill-total">Total Amount: ₹{st.session_state.total_amount:.2f}</div>', unsafe_allow_html=True)
        st.markdown(f'<div style="text-align: center; margin-top: 1rem;">Payment Method: {st.session_state.payment_method}</div>', unsafe_allow_html=True)
        st.markdown('</div>', unsafe_allow_html=True)
        
        if st.session_state.payment_method == "💳 UPI QR Code Payment":
            # QR Code Payment Interface
            current_status = check_payment_status(st.session_state.current_order_id)
            
            if current_status == "completed":
                st.markdown(f"""
                <div class="payment-success-animation">
                    <h1>🎉 Payment Successful! 🎉</h1>
                    <h2>✅ ₹{st.session_state.total_amount:.2f} Received Successfully</h2>
                    <p>🕐 Payment completed at: {datetime.now().strftime("%Y-%m-%d %H:%M:%S")}</p>
                    <p>🙏 Thank you for choosing Delicious Café & Restaurant!</p>
                    <p>✨ We appreciate your business and hope you enjoy every bite!</p>
                    <p><strong>🍽️ Your order is being prepared! 👨‍🍳</strong></p>
                </div>
                """, unsafe_allow_html=True)
                
            else:
                st.markdown('<div class="qr-container">', unsafe_allow_html=True)
                st.markdown("### 📱 Scan QR Code to Pay")
                st.markdown(f"**Amount to Pay: ₹{st.session_state.total_amount:.2f}**")
                
                # Display QR code
                if hasattr(st.session_state, 'qr_buffer') and st.session_state.qr_buffer:
                    st.image(st.session_state.qr_buffer, caption="Scan this QR code with any UPI app", 
                            width=300)
                
                st.markdown(f"""
                <div class="upi-instructions">
                    <h4>📱 How to Pay:</h4>
                    <ol style="text-align: left; margin: 1rem 0;">
                        <li>Open any UPI app (GPay, PhonePe, Paytm, etc.)</li>
                        <li>Tap on "Scan QR Code" or "Pay" option</li>
                        <li>Scan the QR code above</li>
                        <li>Verify the amount: ₹{st.session_state.total_amount:.2f}</li>
                        <li>Complete the payment</li>
                        <li>Click "Check Payment Status" below after payment</li>
                    </ol>
                </div>
                """, unsafe_allow_html=True)
                
                # Payment status checker
                st.markdown('<div class="payment-status-checking">', unsafe_allow_html=True)
                st.markdown("⏳ **Waiting for Payment Confirmation...**")
                st.markdown("Please complete the payment using the QR code above")
                st.markdown('</div>', unsafe_allow_html=True)
                
                # Manual confirmation for demo
                st.markdown("---")
                st.markdown("### 🔧 Demo Mode - Manual Payment Confirmation")
                col1, col2 = st.columns(2)
                
                with col1:
                    if st.button("✅ Simulate Payment Success", type="primary"):
                        update_payment_status(st.session_state.current_order_id, "completed", f"upi_demo_{int(time.time())}")
                        st.success("🎉 Payment marked as successful!")
                        time.sleep(1)
                        st.rerun()
                
                with col2:
                    if st.button("🔄 Check Payment Status", type="secondary"):
                        st.info("Checking payment status...")
                        time.sleep(1)
                        st.rerun()
                
                st.markdown('</div>', unsafe_allow_html=True)
        
        else:
            # Cash payment confirmation
            st.markdown("""
            <div class="thank-you">
                <h2>🙏 Thank You for Choosing Us!</h2>
                <p>💵 Cash payment selected - Please pay at the counter</p>
                <p>✨ We appreciate your business and hope you enjoy every bite!</p>
                <p><strong>🍽️ Come back soon for more delicious treats! 😊</strong></p>
                <p>🌟 Rate us and share your experience!</p>
            </div>
            """, unsafe_allow_html=True)
        
        if st.button("🔄 Place Another Order"):
            # Reset all session state
            st.session_state.cart = {}
            st.session_state.order_placed = False
            st.session_state.current_order_id = None
            st.session_state.selected_category = None
            st.session_state.razorpay_order = None
            st.session_state.payment_checking = False
            st.session_state.qr_code_generated = False
            if hasattr(st.session_state, 'qr_buffer'):
                delattr(st.session_state, 'qr_buffer')
            if hasattr(st.session_state, 'upi_url'):
                delattr(st.session_state, 'upi_url')
            st.rerun()

elif page == "🔐 Admin":
    st.markdown('<div class="section-header">🔐 Admin Portal</div>', unsafe_allow_html=True)
    if 'admin_authenticated' not in st.session_state:
        st.session_state.admin_authenticated = False
    
    if not st.session_state.admin_authenticated:
        st.subheader("🔒 Admin Login")
        password = st.text_input("Enter admin password:", type="password")
        
        if st.button("Login"):
            if password == "admin123":
                st.session_state.admin_authenticated = True
                st.success("Login successful!")
                st.rerun()
            else:
                st.error("Incorrect password!")
    else:
        # Admin tabs
        admin_tab = st.selectbox("Choose Admin Function:", 
                    ["📊 Dashboard", "🗂️ Category Management", "📋 View Orders", "💳 Payment Analytics"])
    
        if admin_tab == "📊 Dashboard":
            # Dashboard with statistics
            st.markdown('<div class="admin-container">', unsafe_allow_html=True)
            st.markdown("### 📈 Restaurant Statistics")
            
            # Get statistics
            all_items = get_menu()
            all_orders = get_orders()
            categories = get_categories()
            
            col1, col2, col3, col4 = st.columns(4)
            
            with col1:
                st.metric("Total Menu Items", len(all_items))
            
            with col2:
                st.metric("Total Orders", len(all_orders))
            
            with col3:
                total_revenue = sum([order[2] for order in all_orders]) if all_orders else 0
                st.metric("Total Revenue", f"₹{total_revenue:.2f}")
            
            with col4:
                completed_orders = len([order for order in all_orders if len(order) > 5 and order[5] == "completed"])
                st.metric("Completed Orders", completed_orders)
            
            st.markdown('</div>', unsafe_allow_html=True)
            
            # Real-time payment status
            if all_orders:
                st.markdown("### 🔄 Recent Orders")
                recent_orders = all_orders[:10]
                
                for order in recent_orders:
                    order_id = order[0]
                    items = order[1]
                    total = order[2]
                    timestamp = order[3] if len(order) > 3 else "Unknown"
                    payment_method = order[4] if len(order) > 4 else "Unknown"
                    payment_status = order[5] if len(order) > 5 else "pending"
                    
                    status_color = "#48bb78" if payment_status == "completed" else "#ed8936"
                    status_icon = "✅" if payment_status == "completed" else "⏳"
                    
                    with st.expander(f"Order #{order_id} - ₹{total:.2f} - {status_icon} {payment_status.title()}"):
                        st.write(f"**Items:** {items}")
                        st.write(f"**Payment Method:** {payment_method}")
                        st.write(f"**Timestamp:** {timestamp}")
        
        elif admin_tab == "💳 Payment Analytics":
            st.markdown('<div class="section-header">💳 Payment Analytics Dashboard</div>', unsafe_allow_html=True)
            
            all_orders = get_orders()
            if all_orders:
                st.markdown('<div class="admin-container">', unsafe_allow_html=True)
                
                # Payment statistics
                payment_methods = {}
                payment_revenue = {}
                completed_payments = 0
                pending_payments = 0
                total_upi_payments = 0
                total_cash_payments = 0
                
                for order in all_orders:
                    method = order[4] if len(order) > 4 else "Unknown"
                    status = order[5] if len(order) > 5 else "pending"
                    amount = order[2]
                    
                    payment_methods[method] = payment_methods.get(method, 0) + 1
                    payment_revenue[method] = payment_revenue.get(method, 0) + amount
                    
                    if status == "completed":
                        completed_payments += 1
                        if "UPI" in method:
                            total_upi_payments += amount
                        elif "Cash" in method:
                            total_cash_payments += amount
                    else:
                        pending_payments += 1
                
                col1, col2, col3, col4 = st.columns(4)
                
                with col1:
                    st.metric("Completed Payments", completed_payments)
                
                with col2:
                    st.metric("Pending Payments", pending_payments)
                
                with col3:
                    st.metric("UPI Revenue", f"₹{total_upi_payments:.2f}")
                
                with col4:
                    st.metric("Cash Revenue", f"₹{total_cash_payments:.2f}")
                
                # Payment method charts
                col1, col2 = st.columns(2)
                
                with col1:
                    st.markdown("#### 📊 Payment Methods")
                    if payment_methods:
                        df_payment = pd.DataFrame(list(payment_methods.items()), columns=['Method', 'Count'])
                        st.bar_chart(df_payment.set_index('Method'))
                
                with col2:
                    st.markdown("#### 💰 Revenue by Method")
                    if payment_revenue:
                        df_revenue = pd.DataFrame(list(payment_revenue.items()), columns=['Method', 'Revenue'])
                        st.bar_chart(df_revenue.set_index('Method'))
                
                st.markdown('</div>', unsafe_allow_html=True)
            else:
                st.info("No payment data available yet.")
        
        elif admin_tab == "🗂️ Category Management":
            st.markdown('<div class="section-header">🗂️ Menu Category Management</div>', unsafe_allow_html=True)
            
            # Add new item
            st.markdown('<div class="admin-container">', unsafe_allow_html=True)
            st.markdown("### ➕ Add New Menu Item")
            
            with st.form("add_item_form", clear_on_submit=True):
                new_name = st.text_input("Item Name")
                new_price = st.number_input("Price (₹)", min_value=0.0, step=0.5, format="%.2f")
                new_category = st.text_input("Category")
                
                if st.form_submit_button("Add Item"):
                    if new_name and new_price and new_category:
                        add_menu_item(new_name, new_price, new_category)
                        st.success(f"Item '{new_name}' added successfully!")
                        time.sleep(1)
                        st.rerun()
                    else:
                        st.error("Please fill all fields")
            
            st.markdown('</div>', unsafe_allow_html=True)
            
            # Edit/Delete items
            st.markdown('<div class="admin-container">', unsafe_allow_html=True)
            st.markdown("### ✏️ Edit/Delete Menu Items")
            
            categories = get_categories()
            if categories:
                selected_category = st.selectbox("Select Category", categories)
                category_items = get_menu_by_category(selected_category)
                
                if category_items:
                    for item in category_items:
                        item_id, name, price, category = item
                        
                        with st.expander(f"{name} - ₹{price:.2f}"):
                            col1, col2 = st.columns(2)
                            
                            with col1:
                                if st.button("✏️ Edit", key=f"edit_{item_id}"):
                                    st.session_state.editing_item = {
                                        'id': item_id,
                                        'name': name,
                                        'price': price,
                                        'category': category
                                    }
                                    st.rerun()
                            
                            with col2:
                                if st.button("🗑️ Delete", key=f"delete_{item_id}"):
                                    delete_menu_item(item_id)
                                    st.success(f"Deleted '{name}'!")
                                    time.sleep(1)
                                    st.rerun()
                else:
                    st.info(f"No items in {selected_category}")
            else:
                st.info("No categories found")
            
            # Edit form
            if st.session_state.editing_item:
                st.markdown("### ✏️ Edit Item")
                
                with st.form("edit_form"):
                    edited_name = st.text_input("Name", value=st.session_state.editing_item['name'])
                    edited_price = st.number_input("Price", value=float(st.session_state.editing_item['price']))
                    edited_category = st.text_input("Category", value=st.session_state.editing_item['category'])
                    
                    col1, col2 = st.columns(2)
                    with col1:
                        if st.form_submit_button("💾 Save"):
                            update_menu_item(st.session_state.editing_item['id'], edited_name, edited_price, edited_category)
                            st.success("Updated!")
                            st.session_state.editing_item = None
                            time.sleep(1)
                            st.rerun()
                    
                    with col2:
                        if st.form_submit_button("❌ Cancel"):
                            st.session_state.editing_item = None
                            st.rerun()
            
            st.markdown('</div>', unsafe_allow_html=True)
        
        elif admin_tab == "📋 View Orders":
            st.markdown('<div class="section-header">📋 All Orders</div>', unsafe_allow_html=True)
            
            all_orders = get_orders()
            if all_orders:
                for order in all_orders:
                    order_id = order[0]
                    items = order[1]
                    total = order[2]
                    timestamp = order[3] if len(order) > 3 else "Unknown"
                    payment_method = order[4] if len(order) > 4 else "Unknown"
                    payment_status = order[5] if len(order) > 5 else "pending"
                    
                    status_icon = "✅" if payment_status == "completed" else "⏳"
                    
                    with st.expander(f"Order #{order_id} - {status_icon} {payment_status}"):
                        st.write(f"**Items:** {items}")
                        st.write(f"**Total:** ₹{total:.2f}")
                        st.write(f"**Method:** {payment_method}")
                        st.write(f"**Time:** {timestamp}")
            else:
                st.info("No orders yet")
        
        if st.sidebar.button("🚪 Logout"):
            st.session_state.admin_authenticated = False
            st.rerun()