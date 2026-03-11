from flask import Flask, render_template, request, jsonify, redirect, url_for, session, flash
import sqlite3
import os
from datetime import datetime
from functools import wraps

app = Flask(__name__)
app.secret_key = 'dwarkesh-secret-key-2024'  # Change this in production

DATABASE = os.path.join(os.path.dirname(__file__), 'enquiries.db')
ADMIN_USERNAME = 'admin'
ADMIN_PASSWORD = 'dwarkesh@123'  # Change this in production


# ─── Database Setup ────────────────────────────────────────────
def get_db():
    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    with get_db() as conn:
        conn.execute('''
            CREATE TABLE IF NOT EXISTS enquiries (
                id        INTEGER PRIMARY KEY AUTOINCREMENT,
                name      TEXT    NOT NULL,
                phone     TEXT    NOT NULL,
                loan_type TEXT    NOT NULL,
                message   TEXT,
                status    TEXT    DEFAULT 'નવી',
                submitted_at TEXT NOT NULL
            )
        ''')
        conn.commit()

# Initialize DB when app starts
with app.app_context():
    init_db()


# ─── Auth Helper ───────────────────────────────────────────────
def login_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if not session.get('admin_logged_in'):
            return redirect(url_for('admin_login'))
        return f(*args, **kwargs)
    return decorated


# ─── Public Routes ─────────────────────────────────────────────
@app.route('/')
def home():
    return render_template('index.html')

@app.route('/services')
def services():
    return render_template('services.html')

@app.route('/emi-calculator')
def emi_calculator():
    return render_template('emi_calculator.html')

@app.route('/contact', methods=['GET', 'POST'])
def contact():
    if request.method == 'POST':
        name      = request.form.get('name', '').strip()
        phone     = request.form.get('phone', '').strip()
        loan_type = request.form.get('loan_type', '').strip()
        message   = request.form.get('message', '').strip()

        # Basic validation
        if not name or not phone or not loan_type:
            return jsonify({'success': False, 'message': 'કૃપા કરી બધી * ફીલ્ડ ભરો.'})

        if not phone.isdigit() or len(phone) != 10:
            return jsonify({'success': False, 'message': 'કૃપા કરી સાચો 10 અંકનો મોબાઇલ નંબર દાખલ કરો.'})

        # Save to database
        submitted_at = datetime.now().strftime('%d-%m-%Y %H:%M:%S')
        with get_db() as conn:
            conn.execute(
                'INSERT INTO enquiries (name, phone, loan_type, message, submitted_at) VALUES (?, ?, ?, ?, ?)',
                (name, phone, loan_type, message, submitted_at)
            )
            conn.commit()

        return jsonify({'success': True, 'message': f'આભાર {name}! અમે ટૂંક સમયમાં {phone} પર સંપર્ક કરીશું. 🙏'})

    return render_template('contact.html')


# ─── Admin Routes ──────────────────────────────────────────────
@app.route('/admin/login', methods=['GET', 'POST'])
def admin_login():
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        if username == 'udaykamaliya' and password == 'dwarkesh@123':
            session['admin_logged_in'] = True
            return redirect(url_for('admin_dashboard'))
        flash('ખોટો યુઝરનેમ અથવા પાસવર્ડ.')
    return render_template('admin_login.html')

@app.route('/admin/logout')
def admin_logout():
    session.clear()
    return redirect(url_for('admin_login'))

@app.route('/admin')
@login_required
def admin_dashboard():
    status_filter = request.args.get('status', '')
    search        = request.args.get('search', '')

    query  = 'SELECT * FROM enquiries WHERE 1=1'
    params = []

    if status_filter:
        query += ' AND status = ?'
        params.append(status_filter)
    if search:
        query += ' AND (name LIKE ? OR phone LIKE ? OR loan_type LIKE ?)'
        params += [f'%{search}%', f'%{search}%', f'%{search}%']

    query += ' ORDER BY id DESC'

    with get_db() as conn:
        enquiries = conn.execute(query, params).fetchall()
        total     = conn.execute('SELECT COUNT(*) FROM enquiries').fetchone()[0]
        new_count = conn.execute("SELECT COUNT(*) FROM enquiries WHERE status='નવી'").fetchone()[0]
        done_count= conn.execute("SELECT COUNT(*) FROM enquiries WHERE status='પૂર્ણ'").fetchone()[0]

    return render_template('admin_dashboard.html',
        enquiries=enquiries, total=total,
        new_count=new_count, done_count=done_count,
        status_filter=status_filter, search=search
    )

@app.route('/admin/update-status/<int:enquiry_id>', methods=['POST'])
@login_required
def update_status(enquiry_id):
    new_status = request.form.get('status')
    with get_db() as conn:
        conn.execute('UPDATE enquiries SET status=? WHERE id=?', (new_status, enquiry_id))
        conn.commit()
    return redirect(url_for('admin_dashboard'))

@app.route('/admin/delete/<int:enquiry_id>', methods=['POST'])
@login_required
def delete_enquiry(enquiry_id):
    with get_db() as conn:
        conn.execute('DELETE FROM enquiries WHERE id=?', (enquiry_id,))
        conn.commit()
    return redirect(url_for('admin_dashboard'))


if __name__ == '__main__':
    app.run(debug=True)