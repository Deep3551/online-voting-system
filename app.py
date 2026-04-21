from flask import Flask, render_template, request, redirect, url_for, flash, session, jsonify
import mysql.connector
import hashlib

app = Flask(__name__)
app.secret_key = 'votinghub-complete-2024-v2'

# 🔹 Database Connection
def get_db_connection():
    return mysql.connector.connect(
        host="localhost",
        user="root",
        password="",
        database="voting_db"
    )

def hash_password(password):
    return hashlib.sha256(password.encode()).hexdigest()

# 🔹 HOME
@app.route('/')
def index():
    return render_template('index.html')

# 🔹 SIGNUP
@app.route('/signup', methods=['GET', 'POST'])
def signup():
    if request.method == 'POST':
        email = request.form['email'].strip().lower()
        password = hash_password(request.form['password'])
        full_name = request.form['full_name'].strip()
        phone = request.form.get('phone', '').strip()

        conn = get_db_connection()
        c = conn.cursor()

        c.execute("SELECT id FROM users WHERE email=%s", (email,))
        if c.fetchone():
            flash('❌ Email already exists!', 'error')
            conn.close()
            return render_template('signup.html')

        c.execute(
            "INSERT INTO users (email, password, full_name, phone) VALUES (%s,%s,%s,%s)",
            (email, password, full_name, phone)
        )

        conn.commit()
        conn.close()

        flash('✅ Signup successful! Please login.', 'success')
        return redirect(url_for('login'))

    return render_template('signup.html')

# 🔹 LOGIN
@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        email = request.form['email'].strip().lower()
        password = hash_password(request.form['password'])

        conn = get_db_connection()
        c = conn.cursor()

        c.execute("SELECT id, full_name, has_voted, role FROM users WHERE email=%s AND password=%s",
                  (email, password))
        user = c.fetchone()
        conn.close()

        if user:
            session['user_id'] = user[0]
            session['full_name'] = user[1]
            session['email'] = email
            session['has_voted'] = bool(user[2])
            session['role'] = user[3]

            # 🔥 Admin redirect
            if user[3] == 'admin':
                return redirect(url_for('admin_panel'))

            return redirect(url_for('dashboard'))

        flash('❌ Wrong email/password!', 'error')

    return render_template('login.html')

# 🔹 USER DASHBOARD
@app.route('/dashboard')
def dashboard():
    if 'user_id' not in session:
        return redirect(url_for('login'))

    conn = get_db_connection()
    c = conn.cursor()

    c.execute("SELECT * FROM candidates ORDER BY id")
    candidates = c.fetchall()

    conn.close()
    return render_template('voting.html', candidates=candidates)

# 🔹 VOTE
@app.route('/vote/<int:candidate_id>')
def vote(candidate_id):
    if 'user_id' not in session:
        return redirect(url_for('login'))

    user_id = session['user_id']

    conn = get_db_connection()
    c = conn.cursor()

    c.execute("SELECT id FROM votes WHERE user_id=%s", (user_id,))
    if c.fetchone():
        flash('⚠️ You already voted!', 'error')
        conn.close()
        return redirect(url_for('dashboard'))

    c.execute("INSERT INTO votes (user_id, candidate_id) VALUES (%s,%s)", (user_id, candidate_id))
    c.execute("UPDATE candidates SET votes = votes + 1 WHERE id=%s", (candidate_id,))
    c.execute("UPDATE users SET has_voted = 1 WHERE id=%s", (user_id,))

    conn.commit()
    conn.close()

    session['has_voted'] = True
    return redirect(url_for('results'))

# 🔹 RESULTS
@app.route('/results')
def results():
    conn = get_db_connection()
    c = conn.cursor()

    c.execute("""
        SELECT c.*, COUNT(v.id) as vote_count
        FROM candidates c
        LEFT JOIN votes v ON c.id = v.candidate_id
        GROUP BY c.id
        ORDER BY vote_count DESC
    """)

    candidates = c.fetchall()
    winner = candidates[0] if candidates else None

    conn.close()
    return render_template('result.html', candidates=candidates, winner=winner)

# 🔹 ADMIN PANEL
@app.route('/admin')
def admin_panel():
    if 'user_id' not in session or session.get('role') != 'admin':
        return redirect(url_for('login'))

    conn = get_db_connection()
    c = conn.cursor()

    c.execute("SELECT * FROM candidates")
    candidates = c.fetchall()

    conn.close()
    return render_template('admin.html', candidates=candidates)

# 🔹 ADD CANDIDATE
@app.route('/add_candidate', methods=['POST'])
def add_candidate():
    if session.get('role') != 'admin':
        return redirect(url_for('login'))

    party = request.form['party']
    name = request.form['name']
    symbol = request.form['symbol']

    conn = get_db_connection()
    c = conn.cursor()

    c.execute(
        "INSERT INTO candidates (party_name, candidate_name, party_symbol) VALUES (%s,%s,%s)",
        (party, name, symbol)
    )

    conn.commit()
    conn.close()

    return redirect(url_for('admin_panel'))

# 🔹 LOGOUT
@app.route('/logout')
def logout():
    session.clear()
    flash('👋 Logout successful!', 'success')
    return redirect(url_for('index'))

# 🔹 RUN
if __name__ == '__main__':
    print("🚀 VotingHub Running...")
    app.run(debug=True)