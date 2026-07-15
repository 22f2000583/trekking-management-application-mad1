from flask import render_template, request, redirect, session
from app import app
from application.database import db
from application.model import User, Trek, Booking
from datetime import datetime
import os
import json
from werkzeug.utils import secure_filename

#homepage
@app.route("/")
def home_page():
    #homepage par popular aur open tracks ko hi sirf dikhayenge jo user ko attract kre book karne ko
    open_treks = Trek.query.filter_by(status='Open').all()
    popular_treks = Trek.query.filter_by(status='Open', is_popular=True).limit(3).all()
    return render_template("home.html", treks=open_treks, popular_treks=popular_treks)

#authentication milestone 2 ke liye jisme hum admin, staff aur user ka role ke hissab se login aur dashboard page par le jayenge
@app.route("/signup", methods=['GET', 'POST'])
def signup():
    if request.method == 'POST':
        #form se data uthanyenge
        u_name = request.form.get("username")
        email = request.form.get("email")
        phone = request.form.get("phone")
        emergency_contact = request.form.get("emergency_contact") #optional rahega
        password = request.form.get("password")
        role = request.form.get("role") # trekker ya staff(guide ya expert) admin already hum predefine rakhenge
        
        check_email = User.query.filter_by(email=email).first() # kahi emil phle se database me to nhi hai. #check
        if check_email:
            return "Email already registerd with another account"

        check_phone = User.query.filter_by(phone=phone).first()
        if check_phone:
            return "Phone number already registerd" #to check if phone already registered and in our database.
            
        new_account = User(
            u_name=u_name,
            email=email,
            phone=phone,
            emergency_contact=emergency_contact,
            password=password,
            role=role,
            # Agar user ne staff chuna hai, toh admin approval ke liye Pending rahega
            status="Pending" if role == 'staff' else "Active"
        )
        db.session.add(new_account)
        db.session.commit()
        
        if role == 'staff':
            return redirect("/signin?msg=staff_pending")
        return redirect("/signin?msg=signup_success")
        
    return render_template("signup_page.html")

@app.route("/signin", methods=['GET', 'POST'])
def signin():
    if request.method == 'POST':
        login_email = request.form.get("email")
        login_pass = request.form.get("password")
        
        #database me user dhundenge agar hai fir aage badhenge
        user_db = User.query.filter_by(email=login_email).first()
        
        #agar user mil gaya aur password match ho gaya to login karwadenge
        if user_db and user_db.password == login_pass:
            if user_db.status == "Blacklisted":
                return "Your account is blocked by Admin. Contact Support."
            if user_db.status == "Pending":
                return "Wait for Admin approval."
                
            session['user_id'] = user_db.user_id
            session['role'] = user_db.role
            
            return redirect("/dashboard")
        else:
            return redirect("/signin?error=wrong_credentials")
            
    return render_template("user_login.html")

@app.route("/logout")
def logout():
    session.clear() # logout karne ke liye session ka data delete kar denge
    return redirect("/signin")

#dashboard admin staff aur urser ka setup
# Ye ek hi dashboard sab roles ko handle karega unke data ke hisab se
@app.route("/dashboard")
def dashboard():
    # Agar bina login kiye dashboard kholna chahe.
    if 'user_id' not in session:
        return redirect("/signin")
        
    my_role = session['role']
    my_id = session['user_id']
    me = User.query.get(my_id) # current logged in user ka object
    
    if my_role == 'admin':
        total_treks = Trek.query.count()
        total_users_count = User.query.filter_by(role='trekker').count()
        total_staff_count = User.query.filter_by(role='staff').count()
        total_bookings_count = Booking.query.count()
        
        blacklisted_users_count = User.query.filter_by(role='trekker', status='Blacklisted').count()
        pending_staffs = User.query.filter_by(role='staff', status='Pending').all() #for approval of pending trek staffs.(guises)
        
        #search karne ke liye
        trek_query = Trek.query
        staff_query = User.query.filter_by(role='staff')
        user_query = User.query.filter_by(role='trekker')
        
        #parameter ke hissab se search kar payenge
        search_trek = request.args.get('search_trek', '')
        search_staff = request.args.get('search_staff', '')
        search_user = request.args.get('search_user', '')
        
        if search_staff:
            if search_staff.isdigit():
                staff_query = staff_query.filter((User.user_id == int(search_staff)) | User.phone.like(f"%{search_staff}%"))
            else:
                staff_query = staff_query.filter((User.u_name.like(f"%{search_staff}%")) | (User.email.like(f"%{search_staff}%")) | (User.phone.like(f"%{search_staff}%")))
                
        if search_user:
            if search_user.isdigit():
                user_query = user_query.filter((User.user_id == int(search_user)) | User.phone.like(f"%{search_user}%"))
            else:
                user_query = user_query.filter((User.u_name.like(f"%{search_user}%")) | (User.email.like(f"%{search_user}%")) | (User.phone.like(f"%{search_user}%")))
                
        if search_trek:
            if search_trek.isdigit():
                trek_query = trek_query.filter(Trek.trek_id == int(search_trek))
            else:
                trek_query = trek_query.filter((Trek.trek_name.like(f"%{search_trek}%")) | (Trek.location.like(f"%{search_trek}%")))
        
        all_treks = trek_query.all()
        active_staffs = staff_query.filter_by(status='Active').all()
        blacklisted_staffs = staff_query.filter_by(status='Blacklisted').all()
        
        all_users_list = user_query.all()
        all_bookings = Booking.query.all()#bookings ki history aur latest bookings dekhne ke liye
    
        # Chart 1: Bookings per Trek (Bar Chart)
        trek_labels = [t.trek_name for t in all_treks]
        trek_data = [Booking.query.filter_by(trek_id=t.trek_id).count() for t in all_treks]
        chart_treks = json.dumps({'labels': trek_labels, 'data': trek_data})
        
        # Chart 2: User jo Active hai (Pie Chart)
        active_users_c = User.query.filter_by(role='trekker', status='Active').count()
        chart_users = json.dumps({'labels': ['Active Trekkers', 'Blocked Trekkers'], 'data': [active_users_c, blacklisted_users_count]})
        
        return render_template("AdminDashboard.html", 
                               me=me, 
                               total_treks=total_treks,
                               total_users_count=total_users_count,
                               total_staff_count=total_staff_count,
                               total_bookings_count=total_bookings_count,
                               blacklisted_users=blacklisted_users_count,
                               pending_staffs=pending_staffs,
                               treks=all_treks, 
                               active_staffs=active_staffs,
                               blacklisted_staffs=blacklisted_staffs,
                               users=all_users_list, 
                               bookings=all_bookings,
                               search_staff=search_staff,
                               search_user=search_user,
                               search_trek=search_trek,
                               chart_treks=chart_treks,
                               chart_users=chart_users)
        
    elif my_role == 'staff':
        my_assigned_treks = Trek.query.filter_by(assigned_staff_id=my_id).all() #staff dekh sakega jo usne treks ke liye wo assigned hai
        my_trek_ids = [t.trek_id for t in my_assigned_treks]

        if my_trek_ids:
            my_bookings = Booking.query.filter(Booking.trek_id.in_(my_trek_ids)).all()
        else:
            my_bookings = []
        return render_template("staffDashboard.html", me=me, my_treks=my_assigned_treks, bookings=my_bookings)
        
    elif my_role == 'trekker':
        query = Trek.query.filter_by(status='Open')
        
        search_name = request.args.get('search_name', '')
        search_loc = request.args.get('search_loc', '')
        search_diff = request.args.get('search_diff', '')
        
        if search_name:
            query = query.filter(Trek.trek_name.like(f"%{search_name}%"))
        if search_loc:
            query = query.filter(Trek.location.like(f"%{search_loc}%"))
        if search_diff:
            query = query.filter(Trek.difficulty == search_diff)
            
        available_treks = query.all()
        my_bookings = Booking.query.filter_by(user_id=my_id).all()
        popular_treks = Trek.query.filter_by(status='Open', is_popular=True).limit(3).all()
        
        return render_template("user_home_dash.html", me=me, treks=available_treks, bookings=my_bookings, 
                               search_name=search_name, search_loc=search_loc, search_diff=search_diff, popular_treks=popular_treks)

@app.route("/trekker/view_trek/<int:trek_id>")
def view_trek(trek_id):
    if 'role' not in session or session['role'] != 'trekker':
        return redirect("/signin")
        
    trek = Trek.query.get(trek_id)
    if not trek:
        return "Trek Not Found"
        
    ongoing_bookings = Booking.query.filter_by(trek_id=trek_id, status="Booked").count()
    return render_template("trek_details.html", trek=trek, ongoing_bookings=ongoing_bookings)

#user profile changes
@app.route("/user/edit_profile", methods=['GET', 'POST'])
def edit_profile():
    if 'user_id' not in session or session.get('role') not in ['trekker', 'staff']:
        return redirect("/signin")
        
    user = User.query.get(session['user_id'])
    
    if request.method == 'POST':
        user.u_name = request.form.get('u_name')
        user.phone = request.form.get('phone')
        user.emergency_contact = request.form.get('emergency_contact')
        
        new_pass = request.form.get('password')
        if new_pass and new_pass.strip() != "":
            user.password = new_pass
            
        db.session.commit()
        return redirect("/dashboard")
        
    return render_template("my_profile_edit.html", me=user)


#naye trek ko add karne ke liye
@app.route("/admin/add_trek", methods=['GET', 'POST']) 
def admin_add_trek():
    if 'role' not in session or session['role'] != 'admin': #sirf admin allowed hai baaki koi nahi
        return "Not Allowed"
        
    if request.method == 'POST': #naye trek ke data ke liye
        t_name = request.form.get("t_name")
        t_loc = request.form.get("t_loc")
        t_diff = request.form.get("t_diff")
        t_days = request.form.get("t_days")
        t_slots = request.form.get("t_slots")
        
        start_d = datetime.strptime(request.form.get("s_date"), '%Y-%m-%d').date() #jo form(html) me date diya hai usko python me convert
        end_d = datetime.strptime(request.form.get("e_date"), '%Y-%m-%d').date()
        
        #image upload dekhenge
        t_img_file = request.files.get("t_img")
        image_name = "default.png"
        if t_img_file and t_img_file.filename != '':
            filename = secure_filename(t_img_file.filename)
            image_name = filename
            
            save_path = os.path.join(app.root_path, 'static', 'images', filename)
            os.makedirs(os.path.dirname(save_path), exist_ok=True)
            t_img_file.save(save_path)
        
        is_pop_str = request.form.get("is_popular")
        is_pop = True if is_pop_str == "yes" else False
        
        if is_pop:
            curr_popular_count = Trek.query.filter_by(is_popular=True).count()
            if curr_popular_count >= 3:
                return "<script>alert('Error: You can only have a maximum of 3 popular treks at a time! Please unmark another trek first.'); window.history.back();</script>"
        
        #database ko object banakar save karne ke liye
        trek_obj = Trek(
            trek_name=t_name, location=t_loc, difficulty=t_diff,
            duration=t_days, available_slots=t_slots,
            start_date=start_d, end_date=end_d,
            image_file=image_name, # uploaded image ya default.png
            trek_description=request.form.get("t_desc"),
            is_popular=is_pop
        )
        db.session.add(trek_obj)
        db.session.commit()
        return redirect("/dashboard")
        
    return render_template("add_trek_form.html")

# Existing trek ko edit karne ke liye
@app.route("/admin/edit_trek/<int:t_id>", methods=['GET', 'POST'])
def admin_edit_trek(t_id):
    if 'role' not in session or session['role'] != 'admin':
        return "Not Allowed"
        
    trek_obj = Trek.query.get(t_id)
    if not trek_obj:
        return "Trek Not Found"
        
    if request.method == 'POST':
        trek_obj.trek_name = request.form.get("t_name")
        trek_obj.location = request.form.get("t_loc")
        trek_obj.difficulty = request.form.get("t_diff")
        trek_obj.duration = request.form.get("t_days")
        trek_obj.available_slots = request.form.get("t_slots")
        trek_obj.start_date = datetime.strptime(request.form.get("s_date"), '%Y-%m-%d').date()
        trek_obj.end_date = datetime.strptime(request.form.get("e_date"), '%Y-%m-%d').date()
        trek_obj.trek_description = request.form.get("t_desc")
        
        new_status = request.form.get("t_status")
        if new_status:
            trek_obj.status = new_status
            
        is_pop_str = request.form.get("is_popular")
        is_pop = True if is_pop_str == "yes" else False
        
        if is_pop and not trek_obj.is_popular:
            curr_popular_count = Trek.query.filter_by(is_popular=True).count()
            if curr_popular_count >= 3:
                return "<script>alert('Error: You can only have a maximum of 3 popular treks at a time! Please unmark another trek first.'); window.history.back();</script>"
        
        trek_obj.is_popular = is_pop
        
        # Check if new image uploaded
        t_img_file = request.files.get("t_img")
        if t_img_file and t_img_file.filename != '':
            filename = secure_filename(t_img_file.filename)
            trek_obj.image_file = filename
            save_path = os.path.join(app.root_path, 'static', 'images', filename)
            os.makedirs(os.path.dirname(save_path), exist_ok=True)
            t_img_file.save(save_path)
            
        db.session.commit()
        return redirect("/dashboard")
        
    return render_template("editTrek.html", trek=trek_obj)

# Trek delete karne ke liye route
@app.route("/admin/delete_trek/<int:t_id>")
def admin_delete_trek(t_id):
    if 'role' not in session or session['role'] != 'admin':
        return "Not Allowed"
        
    trek_obj = Trek.query.get(t_id)
    if trek_obj:
        db.session.delete(trek_obj)
        db.session.commit()
        
    return redirect("/dashboard")

@app.route("/admin/cancel_booking/<int:b_id>")
def admin_cancel_booking(b_id):
    if session.get('role') != 'admin':
        return "Not Allowed"
        
    booking = Booking.query.get(b_id)
    if booking and booking.status == 'Booked':
        booking.status = 'Cancelled'
        
        # Ek seat wapas badha denge kyunki booking cancel ho gayi
        trek = Trek.query.get(booking.trek_id)
        if trek:
            trek.available_slots = int(trek.available_slots) + 1
            
        db.session.commit()
    return redirect("/dashboard#manage-bookings")

@app.route("/admin/change_user_status/<int:u_id>/<new_status>")
def change_user_status(u_id, new_status):
    #ye route kisi bhi staff ko approve, ya user ko blacklist karne ke kaam aayeg
    if session.get('role') == 'admin':
        target_user = User.query.get(u_id)
        if target_user:
            target_user.status = new_status
            db.session.commit()
    return redirect("/dashboard")

@app.route("/admin/assign_guide/<int:trk_id>", methods=['GET', 'POST']) #admin guide assign etc.
def assign_guide(trk_id):
    if session.get('role') != 'admin':
        return "Access Denied"
        
    trek_data = Trek.query.get(trk_id)
    if request.method == 'POST':
        staff_id_selected = request.form.get("assigned_guide")
        trek_data.assigned_staff_id = staff_id_selected
        db.session.commit()
        return redirect("/dashboard")
        
    # sirf unhi staff ki list dikhega jo active hain
    free_staff = User.query.filter_by(role='staff', status='Active').all()
    return render_template("AssignGuidePage.html", trek=trek_data, staff_list=free_staff)

# staff ke routes
@app.route("/staff/update_trek/<int:trk_id>", methods=['POST'])
def staff_update_trek(trk_id):
    if session.get('role') != 'staff':
        return "Go away"
        
    my_trek = Trek.query.get(trk_id)
    # verify karenge ki ye trek isi staff ka hai
    if my_trek.assigned_staff_id == session['user_id']:
        new_slots = request.form.get("slots")
        new_status = request.form.get("status")
        
        my_trek.available_slots = new_slots
        my_trek.status = new_status
        
        db.session.commit()
        
    return redirect("/dashboard")

# trekker routes
@app.route("/trekker/book/<int:trk_id>")
def book_a_trek(trk_id):
    if session.get('role') != 'trekker':
        return "Only trekkers can book"
        
    me_id = session['user_id']
    
    # check karenge ki user ne pehle se toh nahi book kiya ye trek
    old_booking = Booking.query.filter_by(user_id=me_id, trek_id=trk_id).first()
    if old_booking:
        return redirect(f"/trekker/view_trek/{trk_id}?error=already_booked")
        
    trek = Trek.query.get(trk_id)
    # condition: slots zero se zyada hone chahiye aur status open hona chahiye
    if trek.available_slots > 0 and trek.status == 'Open':
        new_b = Booking(user_id=me_id, trek_id=trk_id)
        trek.available_slots = int(trek.available_slots) - 1 # ek slot kam kar diya( kyunki kisi ne book kiya)
        db.session.add(new_b)
        db.session.commit()
        return redirect("/dashboard")
    else:
        return redirect(f"/trekker/view_trek/{trk_id}?error=no_slots")

@app.route("/search_action", methods=['POST'])
def search_action():
    s_query = request.form.get("search_query")
    #isse hum search karke location aur name dono me dhund payenge
    found_treks = Trek.query.filter(Trek.trek_name.like(f"%{s_query}%") | Trek.location.like(f"%{s_query}%")).all()
    return render_template("searchResult.html", treks=found_treks, keyword=s_query)