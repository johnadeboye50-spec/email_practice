from flask import render_template,redirect, request,url_for,flash,session
from werkzeug.security import generate_password_hash, check_password_hash
from pkg import app
from pkg.models import db,User

@app.route('/')
def home():
    return render_template('home.html')

@app.route('/register/', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        email = request.form.get('email')
        existing_user = User.query.filter_by(email=email).first()
        if existing_user:
            flash("Email already exists", category='error')
            return redirect(url_for('register'))
        
        password = request.form.get('password')
        if not email or not password:
            flash('all fiead are required', category='error')
            return redirect(url_for('register'))

        to_bestored = generate_password_hash(password)
        user = User(email=email,password_hash=to_bestored)
        
        db.session.add(user)
        db.session.commit()

        flash('Registration sucessful. please login', category='success')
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
                session['id'] = userid
                return redirect(url_for('home'))
            else:
                flash('Incorrect password.', category='error')
                return redirect(url_for('login'))
        else:
            flash('Email is incorrect.', category='error')
            return redirect(url_for('login'))

    return render_template('login.html')

@app.route('/logout/', methods=['GET', 'POST'])
def logout():
    session.pop('id', None)
    flash('Logged out successfully.', category='success')
    return redirect(url_for('login'))
