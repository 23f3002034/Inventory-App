from flask import render_template, request, redirect, session, url_for
from flask import current_app as app
from .models import db, User, Product, CartItem, Request

@app.route('/')
def landing():
    return render_template('landing.html')

@app.route('/products')
def public_products():
    all_prod = Product.query.all()
    return render_template('public_products.html', all_prod=all_prod)

@app.route('/login', methods=['GET', 'POST'])
def login():
    role_hint = request.args.get('role', 'user')
    next_prod = request.args.get('next_prod', '')
    
    if request.method == 'POST':
        identifier = request.form['identifier'].strip()
        pwd = request.form['pwd']
        next_prod = request.form.get('next_prod', '')
        
        this_user = User.query.filter(
            (User.username == identifier) | (User.email == identifier)
        ).first()
        
        if this_user and this_user.password == pwd:
            session['user_id'] = this_user.id
            session['role'] = this_user.role
            if this_user.role == 'manager':
                return redirect('/manager')
            else:
                if next_prod:
                    return redirect(f'/home/{this_user.id}#prod-{next_prod}')
                return redirect(f'/home/{this_user.id}')
        else:
            return render_template('invalid_credentials.html')
            
    return render_template('login.html', role_hint=role_hint, next_prod=next_prod)

@app.route('/register', methods=['GET', 'POST'])
def register():
    next_prod = request.args.get('next_prod', '')
    
    if request.method == 'POST':
        username = request.form['username'].strip()
        email = request.form['email'].strip()
        phone_raw = request.form.get('phone', '').strip()
        phone = phone_raw if phone_raw else None
        address = request.form['address'].strip()
        pwd = request.form['pwd']
        next_prod = request.form.get('next_prod', '')
        
        if User.query.filter_by(username=username).first():
            return render_template('existing_name.html')
        if User.query.filter_by(email=email).first():
            return render_template('existing_email_phone.html')
        if phone and User.query.filter_by(phone=phone).first():
            return render_template('existing_email_phone.html')
            
        new_user = User(
            username=username,
            email=email,
            phone=phone,
            address=address,
            password=pwd,
            role='user'
        )
        db.session.add(new_user)
        db.session.commit()
        
        if next_prod:
            return redirect(f'/login?next_prod={next_prod}')
        return redirect('/login')
        
    return render_template('register.html', next_prod=next_prod)

@app.route('/logout')
def logout():
    session.clear()
    return redirect('/')

# MANAGER FUNCTIONALITIES

@app.route('/manager')
def manager():
    if session.get('role') != 'manager':
        return redirect('/login?role=manager')
        
    this_user = User.query.filter_by(id=session['user_id']).first()
    search_query = request.args.get('q', '').strip()
    
    if search_query:
        all_prod = Product.query.filter(
            (Product.name.ilike(f'%{search_query}%')) |
            (Product.category.ilike(f'%{search_query}%'))
        ).all()
    else:
        all_prod = Product.query.all()
        
    raw_requests = Request.query.filter_by(status='requested').order_by(Request.user_id, Request.product_id, Request.id).all()
    
    # Grouping orders from same username together
    grouped = {}
    for req in raw_requests:
        key = (req.user_id, req.product_id, req.product_name)
        if key not in grouped:
            grouped[key] = {
                'user_id': req.user_id,
                'product_id': req.product_id,
                'user': req.user,
                'product_name': req.product_name,
                'product_units': req.product_units,
                'product_cost': req.product_cost,
                'total_quantity': 0,
                'net_amount': 0,
                'req_ids': []
            }
        grouped[key]['total_quantity'] += req.quantity
        grouped[key]['net_amount'] += req.quantity * req.product_cost
        grouped[key]['req_ids'].append(req.id)
        
    grouped_requests = sorted(grouped.values(), key=lambda x: (x['user_id'] or 0, x['product_id'] or 0))
    
    return render_template(
        'manager_dashboard.html',
        this_user=this_user,
        all_prod=all_prod,
        grouped_requests=grouped_requests,
        search_query=search_query
    )

@app.route('/create', methods=['GET', 'POST'])
def create_product():
    if session.get('role') != 'manager':
        return redirect('/login?role=manager')
        
    if request.method == 'POST':
        name = request.form['name'].strip()
        cat = request.form['cat'].strip()
        iq = int(request.form['iq'])
        units = request.form['units'].strip()
        cu = int(request.form['cu'])
        
        existing_prod = Product.query.filter(Product.name.ilike(name)).first()
        if existing_prod:
            return render_template('existing_product.html', prod=existing_prod)
            
        new_prod = Product(name=name, category=cat, quantity=iq, units=units, cost=cu)
        db.session.add(new_prod)
        db.session.commit()
        return redirect('/manager')
        
    return render_template('create_product.html')

@app.route('/update/<int:prod_id>', methods=['GET', 'POST'])
def update(prod_id):
    if session.get('role') != 'manager':
        return redirect('/login?role=manager')
        
    prod = Product.query.filter_by(id=prod_id).first()
    if request.method == 'POST':
        prod.name = request.form['name']
        prod.category = request.form['cat']
        prod.quantity = int(request.form['qu'])
        prod.units = request.form['units']
        prod.cost = int(request.form['cu'])
        db.session.commit()
        return redirect('/manager')
        
    return render_template('update_product.html', prod=prod)

@app.route('/delete/<int:prod_id>')
def delete(prod_id):
    if session.get('role') != 'manager':
        return redirect('/login?role=manager')
        
    prod = Product.query.filter_by(id=prod_id).first()
    active_req = Request.query.filter_by(product_id=prod.id, status='requested').first()
    if active_req:
        return render_template('cannot_delete.html', prod=prod)
        
    db.session.delete(prod)
    db.session.commit()
    return redirect('/manager')

@app.route('/manager/group_status/<string:status>', methods=['POST'])
def change_group_request_status(status):
    if session.get('role') != 'manager':
        return redirect('/login?role=manager')
        
    if status in ('fulfilled', 'cancelled'):
        req_ids_str = request.form.get('req_ids', '')
        req_ids = [int(rid) for rid in req_ids_str.split(',') if rid.strip().isdigit()]
        reqs = Request.query.filter(Request.id.in_(req_ids), Request.status == 'requested').all()
        for req in reqs:
            req.status = status
            if status == 'cancelled' and req.product:
                req.product.quantity += req.quantity
        db.session.commit()
        
    return redirect('/manager')

# USER FUNCTIONALITIES

@app.route('/home/<int:user_id>')
def home(user_id):
    if session.get('user_id') != user_id:
        return redirect('/login')
        
    this_user = User.query.filter_by(id=user_id).first()
    search_query = request.args.get('q', '').strip()
    
    if search_query:
        all_prod = Product.query.filter(
            (Product.name.ilike(f'%{search_query}%')) |
            (Product.category.ilike(f'%{search_query}%'))
        ).all()
    else:
        all_prod = Product.query.all()
        
    cart_count = sum(item.quantity for item in this_user.cart_items)
    return render_template(
        'user_dashboard.html',
        this_user=this_user,
        all_prod=all_prod,
        cart_count=cart_count,
        search_query=search_query
    )

@app.route('/user/profile/<int:user_id>', methods=['GET', 'POST'])
def user_profile(user_id):
    if session.get('user_id') != user_id:
        return redirect('/login')
        
    this_user = User.query.filter_by(id=user_id).first()
    if request.method == 'POST':
        username = request.form['username'].strip()
        email = request.form['email'].strip()
        phone_raw = request.form.get('phone', '').strip()
        phone = phone_raw if phone_raw else None
        
        if User.query.filter(User.username == username, User.id != user_id).first():
            return render_template('existing_name.html')
        if User.query.filter(User.email == email, User.id != user_id).first():
            return render_template('existing_email_phone.html')
        if phone and User.query.filter(User.phone == phone, User.id != user_id).first():
            return render_template('existing_email_phone.html')
            
        this_user.username = username
        this_user.email = email
        this_user.phone = phone
        this_user.address = request.form['address'].strip()
        if request.form.get('pwd'):
            this_user.password = request.form['pwd']
        db.session.commit()
        return redirect(f'/home/{user_id}')
        
    return render_template('user_profile.html', this_user=this_user)

@app.route('/user/delete/<int:user_id>', methods=['POST'])
def delete_profile(user_id):
    if session.get('user_id') != user_id:
        return redirect('/login')
        
    this_user = User.query.filter_by(id=user_id).first()
    # Marking all unfulfilled orders as cancelled and restore product stock
    for req in this_user.requests:
        if req.status == 'requested':
            req.status = 'cancelled'
            if req.product:
                req.product.quantity += req.quantity
        req.user_id = None
        
    db.session.delete(this_user)
    db.session.commit()
    session.clear()
    return redirect('/')

@app.route('/cart/add/<int:prod_id>/<int:user_id>', methods=['POST'])
def add_to_cart(prod_id, user_id):
    if session.get('user_id') != user_id:
        return redirect(f'/login?next_prod={prod_id}')
        
    qty = int(request.form.get('quantity', 1))
    prod = Product.query.filter_by(id=prod_id).first()
    
    if prod and qty > 0 and qty <= prod.quantity:
        existing_item = CartItem.query.filter_by(user_id=user_id, product_id=prod_id).first()
        if existing_item:
            if existing_item.quantity + qty <= prod.quantity:
                existing_item.quantity += qty
        else:
            new_item = CartItem(user_id=user_id, product_id=prod_id, quantity=qty)
            db.session.add(new_item)
        db.session.commit()
        
    return redirect(f'/home/{user_id}#prod-{prod_id}')

@app.route('/cart/<int:user_id>')
def view_cart(user_id):
    if session.get('user_id') != user_id:
        return redirect('/login')
        
    this_user = User.query.filter_by(id=user_id).first()
    items = CartItem.query.filter_by(user_id=user_id).all()
    
    # Adjusting cart items if available stock decreased after adding to cart
    updated = False
    for item in items:
        if item.product.quantity <= 0:
            db.session.delete(item)
            updated = True
        elif item.quantity > item.product.quantity:
            item.quantity = item.product.quantity
            updated = True
    if updated:
        db.session.commit()
        items = CartItem.query.filter_by(user_id=user_id).all()
        
    total_amount = sum(item.quantity * item.product.cost for item in items)
    return render_template('cart.html', this_user=this_user, items=items, total_amount=total_amount)

@app.route('/cart/remove/<int:item_id>/<int:user_id>', methods=['POST'])
def remove_cart_item(item_id, user_id):
    if session.get('user_id') != user_id:
        return redirect('/login')
        
    item = CartItem.query.filter_by(id=item_id, user_id=user_id).first()
    if item:
        db.session.delete(item)
        db.session.commit()
    return redirect(f'/cart/{user_id}')

@app.route('/cart/place_order/<int:user_id>', methods=['POST'])
def place_order(user_id):
    if session.get('user_id') != user_id:
        return redirect('/login')
        
    items = CartItem.query.filter_by(user_id=user_id).all()
    for item in items:
        available = item.product.quantity
        if available > 0:
            order_qty = min(item.quantity, available)
            item.product.quantity -= order_qty
            new_req = Request(
                user_id=user_id,
                product_id=item.product_id,
                product_name=item.product.name,
                product_category=item.product.category,
                product_units=item.product.units,
                product_cost=item.product.cost,
                quantity=order_qty,
                status='requested'
            )
            db.session.add(new_req)
        db.session.delete(item)
            
    db.session.commit()
    return redirect(f'/user/requests/{user_id}')

@app.route('/user/requests/<int:user_id>')
def u_requests(user_id):
    if session.get('user_id') != user_id:
        return redirect('/login')
        
    this_user = User.query.filter_by(id=user_id).first()
    all_requests = Request.query.filter_by(user_id=user_id).all()
    return render_template('all_user_requests.html', this_user=this_user, all_requests=all_requests)

@app.route('/user/cancel_request/<int:req_id>/<int:user_id>', methods=['POST'])
def cancel_user_request(req_id, user_id):
    if session.get('user_id') != user_id:
        return redirect('/login')
        
    req = Request.query.filter_by(id=req_id, user_id=user_id).first()
    if req and req.status == 'requested':
        req.status = 'cancelled'
        if req.product:
            req.product.quantity += req.quantity
        db.session.commit()
        
    return redirect(f'/user/requests/{user_id}')

@app.route('/user/review/<int:req_id>/<int:user_id>', methods=['POST'])
def review_order(req_id, user_id):
    if session.get('user_id') != user_id:
        return redirect('/login')
        
    req = Request.query.filter_by(id=req_id, user_id=user_id).first()
    if req and req.status == 'fulfilled':
        rating_val = request.form.get('rating', '').strip()
        review_val = request.form.get('review', '').strip()
        
        if rating_val:
            req.rating = int(rating_val)
        if review_val:
            req.review = review_val
            
        if rating_val or review_val:
            db.session.commit()
        
    return redirect(f'/user/requests/{user_id}')