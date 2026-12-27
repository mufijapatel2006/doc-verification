"""Authentication and Session Management Blueprint.

Handles user registration, authentication, password verification, and session control.
"""
from functools import wraps
from flask import Blueprint, render_template, request, redirect, url_for, flash, session, g
from database.database import db
from database.models import User, AuditLog

auth_bp = Blueprint('auth', __name__)

def login_required(f):
    """Decorator to require user session authentication for protected views."""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            flash('Please log in to access this page.', 'warning')
            return redirect(url_for('auth.login', next=request.url))
        return f(*args, **kwargs)
    return decorated_function

@auth_bp.before_app_request
def load_logged_in_user():
    """Load current authenticated user object into Flask's g global."""
    user_id = session.get('user_id')
    if user_id is None:
        g.user = None
    else:
        g.user = User.query.get(user_id)

@auth_bp.route('/login', methods=['GET', 'POST'])
def login():
    if g.user:
        return redirect(url_for('dashboard.dashboard_view'))

    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        password = request.form.get('password', '')

        if not username or not password:
            flash('Both username and password are required.', 'danger')
            return render_template('login.html')

        user = User.query.filter(
            (User.username == username) | (User.email == username)
        ).first()

        if user and user.check_password(password):
            session.clear()
            session['user_id'] = user.id
            session['username'] = user.username
            session['role'] = user.role

            # Log login event (no password or sensitive tokens)
            audit = AuditLog(
                user_id=user.id,
                event_type='USER_LOGIN',
                details=f"User {user.username} authenticated successfully",
                ip_address=request.remote_addr
            )
            db.session.add(audit)
            db.session.commit()

            flash(f'Welcome back, {user.username}!', 'success')
            next_page = request.args.get('next')
            return redirect(next_page or url_for('dashboard.dashboard_view'))
        else:
            flash('Invalid username or password. Please try again.', 'danger')

    return render_template('login.html')

@auth_bp.route('/register', methods=['GET', 'POST'])
def register():
    if g.user:
        return redirect(url_for('dashboard.dashboard_view'))

    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        email = request.form.get('email', '').strip().lower()
        password = request.form.get('password', '')
        confirm_password = request.form.get('confirm_password', '')

        # Validation
        if not username or not email or not password:
            flash('All fields are required.', 'danger')
            return render_template('register.html')

        if len(password) < 6:
            flash('Password must be at least 6 characters long.', 'danger')
            return render_template('register.html')

        if password != confirm_password:
            flash('Passwords do not match.', 'danger')
            return render_template('register.html')

        if User.query.filter_by(username=username).first():
            flash('Username is already registered. Please choose another.', 'warning')
            return render_template('register.html')

        if User.query.filter_by(email=email).first():
            flash('Email is already registered. Please login.', 'warning')
            return render_template('register.html')

        new_user = User(username=username, email=email, role='analyst')
        new_user.set_password(password)

        db.session.add(new_user)
        db.session.commit()

        flash('Registration successful! You can now log in.', 'success')
        return redirect(url_for('auth.login'))

    return render_template('register.html')

@auth_bp.route('/logout')
def logout():
    user_id = session.get('user_id')
    if user_id:
        audit = AuditLog(
            user_id=user_id,
            event_type='USER_LOGOUT',
            details='User logged out',
            ip_address=request.remote_addr
        )
        db.session.add(audit)
        db.session.commit()

    session.clear()
    flash('You have been logged out safely.', 'info')
    return redirect(url_for('dashboard.index'))
