import os
from flask import Flask
from application.database import db

app = Flask(__name__, template_folder="templates")
app.secret_key = "my_super_secret_key_for_session" # For session management
app.config['SQLALCHEMY_DATABASE_URI'] = "sqlite:///database.sqlite3"
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db.init_app(app)

with app.app_context():
    #model import taaki table bana ske
    from application.model import User, Trek, Booking
    db.create_all()
    
    #yahi default admin hoga agar koi create na kiya jaye
    admin = User.query.filter_by(role='admin').first()
    if not admin:
        new_admin = User(u_name="Main Admin", email="divyanshu@gmail.com", phone="1234567890", password="admin", role="admin", status="Active")
        db.session.add(new_admin)
        db.session.commit()
        print("Default Admin Created: divyanshu@mail.com / admin")
    
    #import routes here inside app_context because controller uses current_app
    from application.controller import *

if __name__ == '__main__':
    app.run(debug=True, port=8000)