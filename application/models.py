from .database import db

class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(), unique=True, nullable=False)
    email = db.Column(db.String(), unique=True, nullable=False)
    phone = db.Column(db.String(), unique=True, nullable=True)
    address = db.Column(db.String(), nullable=False)
    password = db.Column(db.String(), nullable=False)
    role = db.Column(db.String(), nullable=False, default='user')
    
    requests = db.relationship('Request', backref='user', lazy=True)
    cart_items = db.relationship('CartItem', backref='user', cascade='all, delete-orphan', lazy=True) #associated data not loaded until expressly called for, making the application faster by loading only the immediately required portions at once

class Product(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(), unique=True, nullable=False)
    category = db.Column(db.String(), nullable=False)
    quantity = db.Column(db.Integer, nullable=False)  # available quantity
    units = db.Column(db.String(), nullable=False)     # kg, litre, pieces, etc.
    cost = db.Column(db.Integer, nullable=False)       # cost per unit
    
    requests = db.relationship('Request', backref='product', lazy=True)
    cart_items = db.relationship('CartItem', backref='product', cascade='all, delete-orphan', lazy=True) #cascade ensures that if a parent entity is deleted, all child entities are deleted with it

class CartItem(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    product_id = db.Column(db.Integer, db.ForeignKey('product.id'), nullable=False)
    quantity = db.Column(db.Integer, nullable=False, default=1)

class Request(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=True)
    product_id = db.Column(db.Integer, db.ForeignKey('product.id'), nullable=True)
    product_name = db.Column(db.String(), nullable=False)
    product_category = db.Column(db.String(), nullable=False)
    product_units = db.Column(db.String(), nullable=False)
    product_cost = db.Column(db.Integer, nullable=False)
    quantity = db.Column(db.Integer, nullable=False, default=1)
    status = db.Column(db.String(), nullable=False, default='requested') # requested / fulfilled / cancelled
    rating = db.Column(db.Integer, nullable=True)
    review = db.Column(db.String(), nullable=True)