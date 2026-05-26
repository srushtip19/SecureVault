from flask import Flask, render_template
from flask import request, redirect
from flask import url_for, jsonify
from flask import send_file, session
from flask import flash

from flask_sqlalchemy import SQLAlchemy

from cryptography.hazmat.primitives.ciphers import Cipher
from cryptography.hazmat.primitives.ciphers import algorithms
from cryptography.hazmat.primitives.ciphers import modes

from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC

from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives import padding

from cryptography.hazmat.backends import default_backend

import os
import webbrowser

from threading import Timer

app = Flask(__name__)

# SECRET KEY
app.secret_key = "securevault_secret"

# DATABASE
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///vault.db'

db = SQLAlchemy(app)

# FOLDERS
UPLOAD_FOLDER = 'static/uploads/'
ENCRYPTED_FOLDER = 'static/encrypted/'
DECRYPTED_FOLDER = 'static/decrypted/'

os.makedirs(UPLOAD_FOLDER, exist_ok=True)
os.makedirs(ENCRYPTED_FOLDER, exist_ok=True)
os.makedirs(DECRYPTED_FOLDER, exist_ok=True)

# LOGIN CREDENTIALS
CORRECT_USERNAME = "admin"
CORRECT_PASSWORD = "admin123"

# DATABASE MODEL
class Activity(db.Model):

    id = db.Column(
        db.Integer,
        primary_key=True
    )

    filename = db.Column(
        db.String(200)
    )

    action = db.Column(
        db.String(200)
    )

# CREATE DATABASE
with app.app_context():
    db.create_all()

# =========================
# AES KEY GENERATION
# =========================

def generate_key(password, salt):

    kdf = PBKDF2HMAC(
        algorithm=hashes.SHA256(),
        length=32,
        salt=salt,
        iterations=100000,
        backend=default_backend()
    )

    return kdf.derive(
        password.encode()
    )

# =========================
# LOGIN PAGE
# =========================

@app.route('/')
def login():

    return render_template(
        'login.html'
    )

# =========================
# AUTHENTICATION
# =========================

@app.route('/auth', methods=['POST'])
def auth():

    username = request.form['username']

    password = request.form['password']

    # CHECK CREDENTIALS
    if (
        username == CORRECT_USERNAME
        and
        password == CORRECT_PASSWORD
    ):

        session['logged_in'] = True

        return redirect(
            url_for('dashboard')
        )

    # INVALID LOGIN
    flash("Invalid Username or Password")

    return redirect(
        url_for('login')
    )

# =========================
# DASHBOARD
# =========================

@app.route('/dashboard')
def dashboard():

    if not session.get('logged_in'):

        return redirect(
            url_for('login')
        )

    logs = Activity.query.all()

    return render_template(
        'dashboard.html',
        logs=logs
    )

# =========================
# LOGOUT
# =========================

@app.route('/logout')
def logout():

    Activity.query.delete()

    db.session.commit()

    session.clear()

    return redirect(
        url_for('login')
    )

# =========================
# ENCRYPT
# =========================

@app.route('/encrypt', methods=['POST'])
def encrypt():

    file = request.files['file']

    password = request.form['password']

    filepath = os.path.join(
        UPLOAD_FOLDER,
        file.filename
    )

    file.save(filepath)

    with open(filepath, 'rb') as f:
        data = f.read()

    salt = os.urandom(16)

    iv = os.urandom(16)

    key = generate_key(
        password,
        salt
    )

    padder = padding.PKCS7(128).padder()

    padded_data = padder.update(
        data
    ) + padder.finalize()

    cipher = Cipher(
        algorithms.AES(key),
        modes.CBC(iv),
        backend=default_backend()
    )

    encryptor = cipher.encryptor()

    encrypted_data = encryptor.update(
        padded_data
    ) + encryptor.finalize()

    encrypted_filename = file.filename + ".enc"

    encrypted_path = os.path.join(
        ENCRYPTED_FOLDER,
        encrypted_filename
    )

    with open(encrypted_path, 'wb') as f:

        f.write(
            salt +
            iv +
            encrypted_data
        )

    log = Activity(
        filename=encrypted_filename,
        action='Encrypted Successfully'
    )

    db.session.add(log)

    db.session.commit()

    return jsonify({
        "message":
        "File Encrypted Successfully"
    })

# =========================
# DECRYPT
# =========================

@app.route('/decrypt', methods=['POST'])
def decrypt():

    try:

        file = request.files['file']

        password = request.form['password']

        filepath = os.path.join(
            UPLOAD_FOLDER,
            file.filename
        )

        file.save(filepath)

        with open(filepath, 'rb') as f:

            file_data = f.read()

        salt = file_data[:16]

        iv = file_data[16:32]

        encrypted_data = file_data[32:]

        key = generate_key(
            password,
            salt
        )

        cipher = Cipher(
            algorithms.AES(key),
            modes.CBC(iv),
            backend=default_backend()
        )

        decryptor = cipher.decryptor()

        padded_data = decryptor.update(
            encrypted_data
        ) + decryptor.finalize()

        unpadder = padding.PKCS7(128).unpadder()

        original_data = unpadder.update(
            padded_data
        ) + unpadder.finalize()

        original_name = file.filename.replace(
            '.enc',
            ''
        )

        decrypted_path = os.path.join(
            DECRYPTED_FOLDER,
            original_name
        )

        with open(decrypted_path, 'wb') as f:

            f.write(original_data)

        log = Activity(
            filename=original_name,
            action='Decrypted Successfully'
        )

        db.session.add(log)

        db.session.commit()

        return send_file(
            decrypted_path,
            as_attachment=True
        )

    except Exception:

        log = Activity(
            filename=file.filename,
            action='Wrong Decryption Key Attempt'
        )

        db.session.add(log)

        db.session.commit()

        return jsonify({
            "error":
            "Wrong Security Key"
        }), 400

# =========================
# AUTO OPEN BROWSER
# =========================

def open_browser():

    webbrowser.open_new(
        'http://127.0.0.1:5000'
    )

# =========================
# RUN APP
# =========================

if __name__ == '__main__':

    Timer(1, open_browser).start()

    app.run(debug=True)