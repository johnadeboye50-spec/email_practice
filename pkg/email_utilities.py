import os
import secrets
from datetime import datetime,timedelta
from flask import render_template,redirect, request,url_for,flash,session
from werkzeug.security import generate_password_hash, check_password_hash
from pkg import app
from pkg.models import db,User
from pkg.email_verification_helpers import generate_email_token, send_email, send_verification_message, send_password_reset_message 

def send_verification_email(user):
    token = generate_email_token()
    user.email_verification_token = token
    user.email_verification_expires_at = datetime.utcnow() + timedelta(hours=24)
    db.session.commit()

    verify_link = (url_for("verify_user_email", token=token, _external=True))
    return send_verification_message(user.email,verify_link, expiry_hours=24)

def send_password_reset_email(user):
    token = generate_email_token()
    user.password_reset_token = token
    user.password_reset_expires_at = datetime.utcnow() + timedelta(hours=1)
    db.session.commit()

    reset_link = (url_for('verify_user_password_email',token=token, _external=True))
    return send_password_reset_message(user.email,reset_link,expiry_hours=1)


@app.route('/')
def home():
    return render_template('home.html')

@app.route('/register/', methods=['GET', 'POST'])
def register():
    # Registration flow
    # Handles user registration and email verification

    if request.method == 'POST':
        email = request.form.get('email')
        existing_user = User.query.filter_by(email=email).first()
        if existing_user:
            flash("Email already exists", category='error')
            return redirect(url_for('register'))
        
        password = request.form.get('password')        
        if not email or not password:
            flash('All fields are required.', category='error')
            return redirect(url_for('register'))

        to_bestored = generate_password_hash(password)
        user = User(email=email,password_hash=to_bestored,email_verified=False)
        
        db.session.add(user)
        db.session.commit()

        send_ok = send_verification_email(user)
        if send_ok:
            flash('Registration successful, please check your email to verify your account.', category='success')
        else:
            flash('Registration successful but email could not be sent. Please contact support.', category='error')
        return redirect(url_for('login'))
    return render_template('register.html')

@app.route('/login/', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        email = request.form.get('email')
        password = request.form.get('password')

        record = User.query.filter(User.email==email).first()
        if record:
            stored_hash = record.password_hash
            userid = record.id
            chk = check_password_hash(stored_hash,password)
            if chk:
                if not record.email_verified:
                    flash('Please verify your email before login', category='error')
                    return redirect(url_for('resend_user_verification', email=record.email))
                session['id'] = userid
                return redirect(url_for('home'))
            else:
                flash('Incorrect password.', category='error')
                return redirect(url_for('login'))
        else:
            flash('Email is incorrect.', category='error')
            return redirect(url_for('login'))

    return render_template('login.html')

@app.get('/user/verify-email/<token>')
def verify_user_email(token):
    if not token:
        flash('Invalid verification link.', category='error')
        return redirect(url_for('login'))
    
    user = User.query.filter_by(email_verification_token=token).first()
    if not user:
        flash('verification link is invalid or expired.', category='error')
        return redirect(url_for('login'))
    
    if user.email_verified:
        flash('Email already verified. Please login.', category='info')
        return redirect(url_for('login'))
    
    if user.email_verification_expires_at and user.email_verification_expires_at < datetime.utcnow():
        flash('Verification link expired. Please request a new one.', category='error')
        return redirect(url_for('login'))
    
    user.email_verified = True
    user.email_verified_at = datetime.utcnow()
    user.email_verification_token = None
    user.email_verification_expires_at = None
    db.session.commit()

    flash('Email verification successful. You can now login.', category='success')
    return redirect(url_for('login'))

@app.route('/user/resend-verification/', methods=['GET','POST'])
def resend_user_verification():
    if request.method == 'GET':
        email = request.args.get('email', '').strip()
    else:
        email = request.form.get('email', '').strip()
    
    if not email:
        flash('Please provide a valid email address.', category='error')
        return redirect(url_for('login'))
    
    user = User.query.filter_by(email=email).first()
    if not user:
        flash('No user account found with that email.', category='error')
        return redirect(url_for('login'))
    
    if user.email_verified:
        flash('Email already verified. Please login.', category='info')
        return redirect(url_for('login'))
    
    send_ok = send_verification_email(user)
    if send_ok:
        flash('Verification email sent. Please check your inbox.', category='success')
    else:
        flash('Verification email could not be sent.', category='error')

    return redirect(url_for('login'))

@app.route('/forgot_password/', methods=['GET','POST'])
def forgot_password():
    if request.method == 'POST':
        email = request.form.get('email')
        
        record = User.query.filter(User.email==email).first()
        if record:
            send_ok = send_password_reset_email(record)
            if send_ok:
                flash('Password reset link sent successfully. Please check your email.', category='success')
                return redirect(url_for('login'))
            else:
                flash('Password reset email could not be sent. Please contact support.', category='error')
        else:
            flash('No account found with that email.', category='error')
            return redirect(url_for('forgot_password'))
    return render_template('forgot_password.html')

@app.get('/user/verify-password/<token>')
def verify_user_password_email(token):
    if not token:
        flash('Invalid password reset link.', category='error')
        return redirect(url_for('forgot_password'))
    
    user =User.query.filter_by(password_reset_token=token).first()
    if not user:
        flash('Password reset link is invalid or expired.', category='error')
        return redirect(url_for('forgot_password'))
    
    if user.password_reset_expires_at and user.password_reset_expires_at < datetime.utcnow():
        flash('Password reset link expired. Please request a new one.', category='error')
        return redirect(url_for('forgot_password'))
    
    return redirect(url_for('password_reset',token=token))

@app.route('/password-reset/<token>/', methods=['GET', 'POST'])
def password_reset(token):
    user = User.query.filter_by(password_reset_token=token).first()
    if not user:
        flash('Invalid password reset link.', category='error')
        return redirect(url_for('forgot_password'))

    if user.password_reset_expires_at and user.password_reset_expires_at < datetime.utcnow():
        flash('Password reset link expired. Please request a new one.', category='error')
        return redirect(url_for('forgot_password'))

    if request.method == 'POST':
        password = request.form.get('password')
        confirm_password = request.form.get('confirm_password')

        if not password or not confirm_password:
            flash('Please enter both password fields.', category='error')
            return render_template('reset_password.html', token=token)

        if password != confirm_password:
            flash('Passwords do not match.', category='error')
            return render_template('reset_password.html', token=token)

        user.password_hash = generate_password_hash(password)
        user.password_reset_token = None
        user.password_reset_expires_at = None
        db.session.commit()

        flash('Password changed successfully. You can now login.', category='success')
        return redirect(url_for('login'))

    return render_template('reset_password.html', token=token)
@app.route('/logout/', methods=['GET', 'POST'])
def logout():
    session.pop('id', None)
    flash('Logged out successfully.', category='success')
    return redirect(url_for('login'))
