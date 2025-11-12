from flask import Flask, render_template, request, redirect, url_for, session, g # Ditambahkan: session, g
from flask_sqlalchemy import SQLAlchemy
from sqlalchemy import text
import sqlite3
from functools import wraps # Ditambahkan: wraps untuk decorator

app = Flask(__name__)
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///students.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
# WAJIB: Atur Secret Key untuk mengamankan session
app.config['SECRET_KEY'] = 'sangat_rahasia_dan_sulit_ditebak' 
db = SQLAlchemy(app)

# ===============================================
# MODEL DATABASE
# ===============================================

class Student(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    age = db.Column(db.Integer, nullable=False)
    grade = db.Column(db.String(10), nullable=False)

    def __repr__(self):
        return f'<Student {self.name}>'

# Model baru untuk Otentikasi Pengguna
class User(db.Model):
    __tablename__ = 'user' 
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    # Peringatan: Dalam aplikasi nyata, simpan password yang di-HASH!
    password = db.Column(db.String(200), nullable=False) 

    def __repr__(self):
        return f'<User {self.username}>'


# ===============================================
# FUNGSI AUTENTIKASI
# ===============================================

def login_required(f):
    """
    Decorator yang memastikan pengguna sudah login
    """
    @wraps(f)
    def decorated_function(*args, **kwargs):
        # Jika 'logged_in' tidak ada dalam session, redirect ke halaman login
        if 'logged_in' not in session:
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated_function

# Hook untuk memuat data pengguna ke objek global 'g'
@app.before_request
def load_logged_in_user():
    # Menggunakan session.get('username') yang kita simpan saat login
    g.user = session.get('username') 

@app.route('/login', methods=['GET', 'POST'])
def login():
    error = None
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        
        # Cari pengguna di database
        user = User.query.filter_by(username=username).first()
        
        # Cek pengguna dan kata sandi (TIDAK AMAN TANPA HASHING!)
        if user is None or user.password != password:
            error = 'Nama pengguna atau kata sandi salah.'
        
        if error is None:
            # Login berhasil
            session.clear()
            session['logged_in'] = True
            session['user_id'] = user.id
            session['username'] = user.username # Simpan username di session
            return redirect(url_for('index'))
        
        # Jika ada error, render ulang halaman login dengan pesan error
        return render_template('login.html', error=error)
        
    # Tampilkan form login (GET request)
    return render_template('login.html')

@app.route('/logout')
def logout():
    session.clear() # Hapus semua data dari session
    return redirect(url_for('login'))


# ===============================================
# RUTE APLIKASI UTAMA (DILINDUNGI)
# ===============================================

@app.route('/')
@login_required # Terapkan perlindungan
def index():
    # RAW Query
    students = db.session.execute(text('SELECT * FROM student')).fetchall()
    # Kirim username ke template
    return render_template('index.html', students=students, username=g.user)

@app.route('/add', methods=['POST'])
@login_required # Terapkan perlindungan
def add_student():
    name = request.form['name']
    age = request.form['age']
    grade = request.form['grade']
    

    connection = sqlite3.connect('instance/students.db')
    cursor = connection.cursor()

    # RAW Query (Masih rentan terhadap SQL Injection, seperti kode asli)
    query = f"INSERT INTO student (name, age, grade) VALUES ('{name}', {age}, '{grade}')"
    cursor.execute(query)
    connection.commit()
    connection.close()
    return redirect(url_for('index'))


@app.route('/delete/<string:id>') 
@login_required # Terapkan perlindungan
def delete_student(id):
    # RAW Query
    db.session.execute(text(f"DELETE FROM student WHERE id={id}"))
    db.session.commit()
    return redirect(url_for('index'))


@app.route('/edit/<int:id>', methods=['GET', 'POST'])
@login_required # Terapkan perlindungan
def edit_student(id):
    if request.method == 'POST':
        name = request.form['name']
        age = request.form['age']
        grade = request.form['grade']
        
        # RAW Query
        db.session.execute(text(f"UPDATE student SET name='{name}', age={age}, grade='{grade}' WHERE id={id}"))
        db.session.commit()
        return redirect(url_for('index'))
    else:
        # RAW Query
        student = db.session.execute(text(f"SELECT * FROM student WHERE id={id}")).fetchone()
        return render_template('edit.html', student=student)

# ===============================================
# SETUP DAN RUN
# ===============================================

if __name__ == '__main__':
    with app.app_context():
        db.create_all()
        # Buat pengguna awal (admin/admin123) jika tabel User masih kosong
        if not User.query.first():
            print("Membuat pengguna awal: admin/admin123")
            initial_user = User(username='admin', password='admin123') 
            db.session.add(initial_user)
            db.session.commit()
            
    app.run(host='0.0.0.0', port=5000, debug=True)