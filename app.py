import os
from flask import Flask
from application.database import db
from dotenv import load_dotenv

load_dotenv()

def create_app():
    is_vercel = bool(os.environ.get('VERCEL') or os.environ.get('VERCEL_ENV') or os.environ.get('AWS_LAMBDA_FUNCTION_NAME'))
    
    if is_vercel:
        app = Flask(__name__, instance_path='/tmp')
        default_db = 'sqlite:////tmp/inventory.sqlite3'
    else:
        app = Flask(__name__)
        default_db = 'sqlite:///inventory.sqlite3'
    
    app.config['SECRET_KEY'] = os.getenv('SECRET_KEY') or 'secret123'
    
    db_uri = (os.getenv('DATABASE_URI') or '').strip()
    app.config['SQLALCHEMY_DATABASE_URI'] = db_uri if db_uri else default_db
    app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
    app.debug = (os.getenv('DEBUG') or 'False').lower() in ('true', '1', 't')
    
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
