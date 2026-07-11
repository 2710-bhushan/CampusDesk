import os
from datetime import datetime
from flask import Flask, render_template, request, redirect, url_for, flash, jsonify
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager, UserMixin, login_user, logout_user, login_required, current_user
from werkzeug.security import generate_password_hash, check_password_hash

app = Flask(__name__)
app.config['SECRET_KEY'] = 'campus-secret-key-12345'
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///complaints.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db = SQLAlchemy(app)
login_manager = LoginManager(app)
login_manager.login_view = 'login'

# Models
class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(128), nullable=False)
    name = db.Column(db.String(100), nullable=False)
    role = db.Column(db.String(20), nullable=False) # student, staff, admin
    department = db.Column(db.String(100), nullable=True)

class Complaint(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(150), nullable=False)
    description = db.Column(db.Text, nullable=False)
    category = db.Column(db.String(50), nullable=False) # Hostel, Canteen, IT, Academics, Infrastructure
    location = db.Column(db.String(100), nullable=False)
    photo_url = db.Column(db.String(200), nullable=True)
    status = db.Column(db.String(20), default='Open') # Open, In Progress, Resolved
    student_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    assigned_to_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    student = db.relationship('User', foreign_keys=[student_id], backref='submitted_complaints')
    assigned_staff = db.relationship('User', foreign_keys=[assigned_to_id], backref='assigned_tasks')

class UpdateLog(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    complaint_id = db.Column(db.Integer, db.ForeignKey('complaint.id'), nullable=False)
    status_from = db.Column(db.String(20))
    status_to = db.Column(db.String(20))
    comment = db.Column(db.Text)
    updated_by_id = db.Column(db.Integer, db.ForeignKey('user.id'))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    updated_by = db.relationship('User')
    complaint = db.relationship('Complaint', backref='logs')

class Notification(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    message = db.Column(db.String(250), nullable=False)
    is_read = db.Column(db.Boolean, default=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

@login_manager.user_loader
def load_user(user_id):
    return db.session.get(User, int(user_id))

# Seeds
def seed_data():
    if User.query.first() is None:
        # Create users
        admin = User(email='admin@campus.edu', name='Admin User', role='admin', password_hash=generate_password_hash('admin123'))
        staff1 = User(email='staff1@campus.edu', name='John Doe (IT Support)', role='staff', department='IT Services', password_hash=generate_password_hash('staff123'))
        staff2 = User(email='staff2@campus.edu', name='Jane Smith (Hostel Warden)', role='staff', department='Hostel Management', password_hash=generate_password_hash('staff123'))
        student = User(email='student@campus.edu', name='Alex Mercer', role='student', password_hash=generate_password_hash('student123'))
        
        db.session.add_all([admin, staff1, staff2, student])
        db.session.commit()

        # Create demo complaints
        c1 = Complaint(
            title='Hostel Wi-Fi not working in Block B',
            description='The Wi-Fi router on the 3rd floor of Hostel Block B is blinking red and not transmitting internet. We are unable to access campus portals.',
            category='IT Services',
            location='Hostel Block B, 3rd Floor',
            status='Open',
            student_id=student.id,
            created_at=datetime.utcnow()
        )
        c2 = Complaint(
            title='Water leakage in Canteen Washroom',
            description='There is a major pipe burst under the washbasin in the main student canteen, causing water logging.',
            category='Infrastructure',
            location='Main Student Canteen Washroom',
            status='In Progress',
            student_id=student.id,
            assigned_to_id=staff2.id,
            created_at=datetime.utcnow()
        )
        c3 = Complaint(
            title='Broken chairs in Seminar Hall 102',
            description='At least 4 chairs in the front row are completely broken and unsafe to sit on.',
            category='Infrastructure',
            location='Academic Block A, Seminar Hall 102',
            status='Resolved',
            student_id=student.id,
            assigned_to_id=staff2.id,
            created_at=datetime.utcnow()
        )

        db.session.add_all([c1, c2, c3])
        db.session.commit()

        # Add log for resolved complaint
        log = UpdateLog(
            complaint_id=c3.id,
            status_from='In Progress',
            status_to='Resolved',
            comment='Repaired and replaced all broken chairs with new study chairs.',
            updated_by_id=staff2.id
        )
        db.session.add(log)
        db.session.commit()

# Routes
@app.route('/')
def index():
    if current_user.is_authenticated:
        return redirect(url_for('dashboard'))
    return redirect(url_for('login'))

@app.route('/login', methods=['GET', 'POST'])
def login():
    if current_user.is_authenticated:
        return redirect(url_for('dashboard'))
        
    if request.method == 'POST':
        email = request.form.get('email')
        password = request.form.get('password')
        user = User.query.filter_by(email=email).first()
        
        if user and check_password_hash(user.password_hash, password):
            login_user(user)
            flash('Logged in successfully!', 'success')
            return redirect(url_for('dashboard'))
        else:
            flash('Invalid email or password.', 'error')
            
    return render_template('login.html')

@app.route('/logout')
@login_required
def logout():
    logout_user()
    flash('Logged out successfully.', 'info')
    return redirect(url_for('login'))

@app.route('/dashboard')
@login_required
def dashboard():
    # Filter/Search Query Parameters
    status_filter = request.args.get('status', '')
    category_filter = request.args.get('category', '')
    search_query = request.args.get('search', '')
    
    # Query building based on role
    if current_user.role == 'student':
        query = Complaint.query.filter(Complaint.student_id == current_user.id)
    elif current_user.role == 'staff':
        query = Complaint.query.filter((Complaint.assigned_to_id == current_user.id) | (Complaint.status == 'Open'))
    else: # admin
        query = Complaint.query

    # Apply filters
    if status_filter:
        query = query.filter(Complaint.status == status_filter)
    if category_filter:
        query = query.filter(Complaint.category == category_filter)
    if search_query:
        query = query.filter((Complaint.title.contains(search_query)) | (Complaint.description.contains(search_query)))

    complaints = query.order_by(Complaint.created_at.desc()).all()

    # Get staff list for admin assign dropdown
    staff_members = User.query.filter_by(role='staff').all()

    # Stats
    if current_user.role == 'student':
        total = Complaint.query.filter_by(student_id=current_user.id).count()
        open_c = Complaint.query.filter_by(student_id=current_user.id, status='Open').count()
        progress_c = Complaint.query.filter_by(student_id=current_user.id, status='In Progress').count()
        resolved_c = Complaint.query.filter_by(student_id=current_user.id, status='Resolved').count()
    elif current_user.role == 'staff':
        total = Complaint.query.filter((Complaint.assigned_to_id == current_user.id) | (Complaint.status == 'Open')).count()
        open_c = Complaint.query.filter_by(status='Open').count()
        progress_c = Complaint.query.filter_by(assigned_to_id=current_user.id, status='In Progress').count()
        resolved_c = Complaint.query.filter_by(assigned_to_id=current_user.id, status='Resolved').count()
    else:
        total = Complaint.query.count()
        open_c = Complaint.query.filter_by(status='Open').count()
        progress_c = Complaint.query.filter_by(status='In Progress').count()
        resolved_c = Complaint.query.filter_by(status='Resolved').count()

    stats = {'total': total, 'open': open_c, 'progress': progress_c, 'resolved': resolved_c}

    # Unread notifications
    notifications = Notification.query.filter_by(user_id=current_user.id, is_read=False).order_by(Notification.created_at.desc()).all()

    return render_template('dashboard.html', complaints=complaints, staff_members=staff_members, stats=stats, notifications=notifications)

@app.route('/submit-complaint', methods=['GET', 'POST'])
@login_required
def submit_complaint():
    if current_user.role != 'student':
        flash('Only students can submit complaints.', 'error')
        return redirect(url_for('dashboard'))

    if request.method == 'POST':
        title = request.form.get('title')
        description = request.form.get('description')
        category = request.form.get('category')
        location = request.form.get('location')
        photo_url = request.form.get('photo_url', '')

        if not title or not description or not category or not location:
            flash('Please fill in all required fields.', 'error')
            return redirect(url_for('submit_complaint'))

        new_complaint = Complaint(
            title=title,
            description=description,
            category=category,
            location=location,
            photo_url=photo_url,
            student_id=current_user.id
        )
        db.session.add(new_complaint)
        db.session.commit()

        # Notify admins
        admins = User.query.filter_by(role='admin').all()
        for admin in admins:
            notif = Notification(
                user_id=admin.id,
                message=f"New complaint submitted: '{title}' by {current_user.name}"
            )
            db.session.add(notif)
        db.session.commit()

        flash('Complaint submitted successfully!', 'success')
        return redirect(url_for('dashboard'))

    return render_template('submit.html')

@app.route('/update-status/<int:complaint_id>', methods=['POST'])
@login_required
def update_status(complaint_id):
    complaint = Complaint.query.get_or_404(complaint_id)
    new_status = request.form.get('status')
    comment = request.form.get('comment', '')
    assigned_to = request.form.get('assigned_to')

    # Authorization
    if current_user.role not in ['admin', 'staff']:
        flash('Access denied.', 'error')
        return redirect(url_for('dashboard'))
    
    if current_user.role == 'staff' and complaint.assigned_to_id != current_user.id and new_status != 'In Progress':
        # staff can pick up open tasks (status change to In Progress)
        if complaint.status == 'Open' and new_status == 'In Progress':
            complaint.assigned_to_id = current_user.id
        else:
            flash('You are not assigned to this complaint.', 'error')
            return redirect(url_for('dashboard'))

    old_status = complaint.status
    
    if new_status:
        complaint.status = new_status
    if assigned_to and current_user.role == 'admin':
        complaint.assigned_to_id = int(assigned_to)
        staff_user = User.query.get(int(assigned_to))
        # Log and notify staff
        notif = Notification(
            user_id=staff_user.id,
            message=f"You have been assigned to: '{complaint.title}'"
        )
        db.session.add(notif)

    # Save log
    log = UpdateLog(
        complaint_id=complaint.id,
        status_from=old_status,
        status_to=complaint.status,
        comment=comment or f"Status updated by {current_user.name}",
        updated_by_id=current_user.id
    )
    db.session.add(log)

    # Notify student
    student_notif = Notification(
        user_id=complaint.student_id,
        message=f"Your complaint '{complaint.title}' status has changed to {complaint.status}."
    )
    db.session.add(student_notif)

    db.session.commit()
    flash('Complaint updated successfully!', 'success')
    return redirect(url_for('dashboard'))

# Admin decorator
def admin_required(f):
    from functools import wraps
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if not current_user.is_authenticated or current_user.role != 'admin':
            flash('Admin access required.', 'error')
            return redirect(url_for('dashboard'))
        return f(*args, **kwargs)
    return decorated_function

@app.route('/admin/panel')
@login_required
@admin_required
def admin_panel():
    complaints = Complaint.query.order_by(Complaint.created_at.desc()).all()
    users = User.query.all()
    logs = UpdateLog.query.order_by(UpdateLog.created_at.desc()).all()
    staff_members = User.query.filter_by(role='staff').all()
    
    # Calculate stats for Chart.js
    # 1. Status Counts
    status_counts = {
        'Open': Complaint.query.filter_by(status='Open').count(),
        'In Progress': Complaint.query.filter_by(status='In Progress').count(),
        'Resolved': Complaint.query.filter_by(status='Resolved').count()
    }
    
    # 2. Category Counts
    categories = ['IT Services', 'Infrastructure', 'Hostel Management', 'Academics', 'Canteen']
    category_counts = {cat: Complaint.query.filter_by(category=cat).count() for cat in categories}
    
    # 3. Daily Trend (last 7 days)
    from datetime import timedelta
    today = datetime.utcnow().date()
    trend_labels = []
    trend_data = []
    for i in range(6, -1, -1):
        day = today - timedelta(days=i)
        day_start = datetime.combine(day, datetime.min.time())
        day_end = datetime.combine(day, datetime.max.time())
        count = Complaint.query.filter(Complaint.created_at.between(day_start, day_end)).count()
        trend_labels.append(day.strftime('%b %d'))
        trend_data.append(count)
        
    stats = {
        'total': Complaint.query.count(),
        'open': status_counts['Open'],
        'progress': status_counts['In Progress'],
        'resolved': status_counts['Resolved']
    }
    
    notifications = Notification.query.filter_by(user_id=current_user.id, is_read=False).all()
    
    return render_template(
        'admin.html',
        complaints=complaints,
        users=users,
        logs=logs,
        staff_members=staff_members,
        status_counts=status_counts,
        category_counts=category_counts,
        trend_labels=trend_labels,
        trend_data=trend_data,
        stats=stats,
        notifications=notifications
    )

@app.route('/admin/user/add', methods=['POST'])
@login_required
@admin_required
def admin_add_user():
    name = request.form.get('name')
    email = request.form.get('email')
    password = request.form.get('password')
    role = request.form.get('role')
    department = request.form.get('department', '')
    
    if not name or not email or not password or not role:
        flash('All fields are required.', 'error')
        return redirect(url_for('admin_panel'))
        
    exists = User.query.filter_by(email=email).first()
    if exists:
        flash('Email already registered.', 'error')
        return redirect(url_for('admin_panel'))
        
    new_user = User(
        name=name,
        email=email,
        password_hash=generate_password_hash(password),
        role=role,
        department=department
    )
    db.session.add(new_user)
    db.session.commit()
    flash(f'User {name} registered successfully as {role}!', 'success')
    return redirect(url_for('admin_panel'))

@app.route('/admin/user/role/<int:user_id>', methods=['POST'])
@login_required
@admin_required
def admin_change_role(user_id):
    user = User.query.get_or_404(user_id)
    if user.id == current_user.id:
        flash('You cannot change your own admin role.', 'error')
        return redirect(url_for('admin_panel'))
        
    new_role = request.form.get('role')
    department = request.form.get('department', '')
    
    if new_role in ['student', 'staff', 'admin']:
        user.role = new_role
        user.department = department
        db.session.commit()
        flash(f'Role for {user.name} updated to {new_role}.', 'success')
    else:
        flash('Invalid role specified.', 'error')
        
    return redirect(url_for('admin_panel'))

@app.route('/admin/user/delete/<int:user_id>', methods=['POST'])
@login_required
@admin_required
def admin_delete_user(user_id):
    user = User.query.get_or_404(user_id)
    if user.id == current_user.id:
        flash('You cannot delete your own admin account.', 'error')
        return redirect(url_for('admin_panel'))
        
    # Set references to null or handle complaints/tasks assigned to avoid SQLite crash
    # To keep simple in demo db: delete user directly
    db.session.delete(user)
    db.session.commit()
    flash(f'User {user.name} deleted successfully.', 'info')
    return redirect(url_for('admin_panel'))

@app.route('/admin/complaint/delete/<int:complaint_id>', methods=['POST'])
@login_required
@admin_required
def admin_delete_complaint(complaint_id):
    complaint = Complaint.query.get_or_404(complaint_id)
    # Delete logs first to avoid FK constraints
    UpdateLog.query.filter_by(complaint_id=complaint_id).delete()
    db.session.delete(complaint)
    db.session.commit()
    flash(f'Complaint ticket #{complaint_id} deleted successfully.', 'info')
    return redirect(url_for('admin_panel'))

@app.route('/notifications/read-all', methods=['POST'])
@login_required
def read_all_notifications():
    Notification.query.filter_by(user_id=current_user.id, is_read=False).update({Notification.is_read: True})
    db.session.commit()
    return jsonify({'success': True})

if __name__ == '__main__':
    with app.app_context():
        db.create_all()
        seed_data()
    app.run(debug=True, port=5000)
