import os
from flask import Flask
from application.database import db
from dotenv import load_dotenv

load_dotenv()

def create_app():
    app = Flask(__name__)
    
    app.config['SECRET_KEY'] = os.getenv('SECRET_KEY', 'secret123')

    if os.environ.get('VERCEL'):
        default_db = 'sqlite:////tmp/inventory.sqlite3'   #making the app ready for Vercel deployment
    else:
        default_db = 'sqlite:///inventory.sqlite3'

    app.config['SQLALCHEMY_DATABASE_URI'] = os.getenv('DATABASE_URI', default_db)
    app.debug = os.getenv('DEBUG', 'True').lower() in ('true', '1', 't')
    
    db.init_app(app)

    with app.app_context():
        from application import controllers
        from application.models import User
        db.create_all()
        manager = User.query.filter_by(role='manager').first()
        if manager is None:
            manager = User(
                username='manager',
                password='manager123',
                email='manager@gmail.com',
                phone='0000000000',
                address='Head Office',
                role='manager'
            )
            db.session.add(manager)
            db.session.commit()
        
    return app

app = create_app()

if __name__ == '__main__':
    app.run(debug=True)