from .database import db
from datetime import datetime

#################
# models for user, trek and bookings.

class User(db.Model):

    __tablename__ = 'users'
    # User ke attributes 
    user_id = db.Column(db.Integer, primary_key=True)
    u_name = db.Column(db.String(length=20), nullable=False) # user name 
    email = db.Column(db.String(length=30), unique=True, nullable=False) # Contact details
    phone = db.Column(db.String(length=13), unique=True) # Contact details
    emergency_contact = db.Column(db.String(length=13), nullable=True) # good if have emergency details but not mandatory
    password = db.Column(db.String(length=25), nullable=False)
    role = db.Column(db.String(length=20), default="user", nullable=False)
    status = db.Column(db.String(length=30), default="Active") # Active, Blacklisted or for staff approval(pending) etc.
    joined_on = db.Column(db.DateTime, default=datetime.now) # when user created the account or registered itself

    #relationship
    bookings = db.relationship("Booking", backref="users")
    staff_assigned_treks = db.relationship("Trek", backref="staff_detail")


# Treks ko manage karne ke liye table
class Trek(db.Model):
    __tablename__ = 'treks' #agar nahi rakhunga table name to sqlalchemy automatic name de dega
    
    #attributes
    trek_id = db.Column(db.Integer, primary_key=True)
    trek_name = db.Column(db.String(length=50), nullable=False)
    location = db.Column(db.String(length=40), nullable=False)
    difficulty = db.Column(db.String(length=50), nullable=False) # Easy, Moderate, Hard
    duration = db.Column(db.Integer, nullable=False) # in days
    available_slots = db.Column(db.Integer, nullable=False)

    assigned_staff_id = db.Column(db.Integer, db.ForeignKey('users.user_id'), nullable=True) # For connection with User table for staff
    status = db.Column(db.String(length=30), default="Open") # Pending,approved,open,closed,completed
    start_date = db.Column(db.Date, nullable=False)
    end_date = db.Column(db.Date, nullable=False)
    
    # extra things which is not mandatory but i am suing this to look good and with some extra features. like bestseason image etc.
    trek_description = db.Column(db.Text)
    image_file = db.Column(db.String(), nullable=False) # image file name ke database me store karne ke liye
    best_season = db.Column(db.String(20), nullable=True) #like in summer or winter or rainy seaosn
    is_popular = db.Column(db.Boolean, default=False)
    
    #relationship
    trek_bookings = db.relationship("Booking", backref="booked_trek_detail")


# booking table important things
class Booking(db.Model):
    __tablename__ = 'bookings'

    booking_id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.user_id'), nullable=False)
    trek_id = db.Column(db.Integer, db.ForeignKey('treks.trek_id'), nullable=False)
    status = db.Column(db.String(length=30), default="Booked") # Booked, Cancelled, Completed
    booking_date = db.Column(db.DateTime, default=datetime.now)
    notes = db.Column(db.Text, nullable=True) #not mandatory but if any health or any note for guide then it is useful if user puts.