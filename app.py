import sqlite3
import csv
from flask import Flask, render_template, request, redirect, url_for, session, flash, Response
# IMPORT FOR PASSWORD HASHING INSTEAD OF HASHLIB 
from werkzeug.security import generate_password_hash, check_password_hash  #EASIER TO USE: SOURCE: https://www.compilenrun.com/docs/framework/flask/flask-authentication/flask-password-hashing/
from functools import wraps
from datetime import datetime, timedelta


#SETUP OF THE FLASK APP
app = Flask(__name__)
#SET A SECRET KEY FOR SESSIONS
app.secret_key = "APWOERJA;SQWE-202492342354;LEFJWPEOWQI3" 


#FUNCTION TO GET A DATABASE CONNECTION
def get_db():
    #CONNECT TO THE SQLITE DATABASE
    conn = sqlite3.connect('crm_database.db')
    conn.row_factory = sqlite3.Row
    return conn


#FUNCTION TO ENSURE THE DATABASE EXISTS AND CREATE TABLES IF NEEDED
def init_db():
    #CONNECT TO THE DATABASE
    conn = get_db()
    c = conn.cursor()
    
    #//USERS TABLE//
    c.execute(
        '''CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT NOT NULL,
        email TEXT UNIQUE NOT NULL,
        password TEXT NOT NULL,
        role TEXT NOT NULL, 
        phone TEXT,
        status TEXT DEFAULT 'active' )'''
    )

    #//CUSTOMERS TABLE//
    c.execute(
        '''CREATE TABLE IF NOT EXISTS customers (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        first_name TEXT NOT NULL,
        last_name TEXT NOT NULL,
        email TEXT UNIQUE NOT NULL,
        phone TEXT NOT NULL,
        category TEXT DEFAULT 'Lead', 
        status TEXT DEFAULT 'active', 
        created_by INTEGER,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        last_contact_date TIMESTAMP)'''
    )

    #//INTERACTIONS TABLE//
    c.execute(
        '''CREATE TABLE IF NOT EXISTS interactions (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        customer_id INTEGER,
        user_id INTEGER,
        type TEXT, 
        notes TEXT,
        responded TEXT DEFAULT 'no', 
        date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY(customer_id) REFERENCES customers(id),
        FOREIGN KEY(user_id) REFERENCES users(id))'''
    )
    

    # CHECK IF AN ADMIN EXISTS IF NOT, CREATE A ONE
    admin = c.execute("SELECT * FROM users WHERE role='admin'").fetchone()
    if not admin:
        #HASH THE DEFAULT PASSWORD
        pw = generate_password_hash("1234")
        #INSERT THE DEFAULT ADMIN USER
        c.execute("INSERT INTO users (username, email, password, role, phone) VALUES (?, ?, ?, ?, ?)",
                  ("admin", "admin@crm.com", pw, "admin", "000-000-0000"))
        print("Default Admin Created: admin/1234")
    #COMMIT AND CLOSE
    conn.commit()
    conn.close()


#ENSURE USER IS LOGGED-IK
def login_required(f):
    #WRAP THE FUNCTION FOR DECORATION
    @wraps(f)
    def decorated_function(*args, **kwargs):    
        #IF NO USER_ID IN SESSION REDIRECT TO LOGIN
        if 'user_id' not in session:      
            return redirect(url_for('login')) 
        return f(*args, **kwargs) 
    #RETURN THE WRAPPER
    return decorated_function


#CHECK USER ROLE
def role_required(roles):
    def decorator(f):
        #WRAP THE FUNCTION FOR DECORATION
        @wraps(f)
        def decorated_function(*args, **kwargs):
            #CHECK IF THE USER ROLE IS ALLOWED
            if session.get('role') not in roles:
                #DENY ACCESS
                flash("Access Denied", "danger")
                return redirect(url_for('login'))
            #ALLOW ACCESS
            return f(*args, **kwargs)
        return decorated_function
    return decorator


#LOGIN ROUTE
@app.route('/', methods=['GET', 'POST'])
@app.route('/login', methods=['GET', 'POST'])
def login():
    session.clear()
    #IF POST REQUEST GO THROUGH LOGIN LOGIC
    if request.method == 'POST':
        #USERNAME AND PASSWORD
        username = request.form['username'] 
        password = request.form['password']
        
        #CONNECT TO DATABASE
        conn = get_db()
        #FIND USER
        user = conn.execute("SELECT * FROM users WHERE email = ? OR username = ?", (username, username)).fetchone()
        conn.close()
        
        #CHECK USER AND PASSWORD MATCH
        if user and check_password_hash(user['password'], password):
            #CHECK USER STATUS
            if user['status'] != 'active':
                #DENY LOGIN
                flash("Contact Admin. Account Disabled.", "danger")
                return redirect(url_for('login'))    
            #STORE USER INFO
            session['user_id'] = user['id']
            session['role'] = user['role']
            session['name'] = user['username']
            #REDIRECT BASED ON ROLE
            if user['role'] == 'admin': return redirect(url_for('admin_dashboard'))
            if user['role'] == 'manager': return redirect(url_for('manager_dashboard'))
            if user['role'] == 'employee': return redirect(url_for('employee_dashboard'))
        else:
            #INVALID CREDENTIALS
            flash("Invalid Credentials", "danger")
    #RENDER LOGIN TEMPLATE
    return render_template('login.html')


#LOGOUT ROUTE
@app.route('/logout')
def logout():
    #CLEAR THE SESSION AND LOGOUT 
    session.clear()
    return redirect(url_for('login'))


#==ADMIN DASHBOARD ROUTE==
@app.route('/admin')
@login_required
@role_required(['admin'])
def admin_dashboard():
    
    #SEARCHBAR ENTRY
    query = request.args.get('q', '')
    #SORTING PARAMETER
    sort = request.args.get('sort', 'id')
    conn = get_db()
    
    #SQL QUERY TO FETCH USERS
    sql = "SELECT * FROM users WHERE 1=1"
    params = []
    
    #IF SEARCH QUERY EXISTS, ADD FILTER
    if query:
        sql += " AND (username LIKE ? OR email LIKE ?)"
        params.extend([f'%{query}%', f'%{query}%'])
        
    #FILTERS FOR SORTING
    if sort == 'name':
        sql += " ORDER BY username ASC"
    elif sort == 'role':
        sql += " ORDER BY role ASC"
    elif sort == 'status':
        sql += " ORDER BY status ASC"
    else: 
        sql += " ORDER BY id DESC" 

    #RUN THE QUERY AND SHOW RESULTS
    users = conn.execute(sql, params).fetchall()
    conn.close()
    return render_template('admin/dashboard.html', users=users)


#ADD USER ROUTE
@app.route('/admin/add_user', methods=['GET', 'POST'])
@login_required
@role_required(['admin'])
def add_user():
    #USE METHOD POST
    if request.method == 'POST':
        conn = get_db()
        
        try:
            #HASH THE PASSWORD
            pw = generate_password_hash(request.form['password'])
            #ISERT NEW USER
            conn.execute("INSERT INTO users (username, email, phone, role, password) VALUES (?,?,?,?,?)",
                         (request.form['username'], request.form['email'], request.form['phone'], 
                          request.form['role'], pw))
            #COMMIT AND RETURN
            conn.commit()
            flash("User Created Successfully", "success")
            return redirect(url_for('admin_dashboard'))
        #HANDEL DUPLICATE EMAIL    
        except sqlite3.IntegrityError:
            flash("Email already exists!", "danger")
        #CLOSE CONECTION    
        finally:
            conn.close()
            
    #RETURN THE ADD UER FORM
    return render_template('admin/add_user.html')


#EDIT USER ROUTE
@app.route('/admin/edit_user/<int:user_id>', methods=['GET', 'POST'])
@login_required
@role_required(['admin'])
def edit_user(user_id):
    conn = get_db()
    
    #POST METHOD TO UPDATE USER
    if request.method == 'POST':
        #STOP ADMIN FROM DISABLING THEMSELVES
        if user_id == session['user_id'] and request.form.get('status') == 'disabled':
            flash("You cannot disable yourself.", "danger")
            #REDIRECT TO DASHBOARD
            return redirect(url_for('admin_dashboard'))

        #CHECK IF PASSWORD FIELD IS FILLED
        if request.form['password']: 
            #HASH AND UPDATE THE USER
            pw = generate_password_hash(request.form['password'])
            conn.execute("UPDATE users SET username=?, email=?, phone=?, role=?, status=?, password=? WHERE id=?",
                         (request.form['username'], request.form['email'], request.form['phone'], 
                          request.form['role'], request.form['status'], pw, user_id))
        #UPDATE WITHOUT PASSWORD CHANGE
        else:
            conn.execute("UPDATE users SET username=?, email=?, phone=?, role=?, status=? WHERE id=?",
                         (request.form['username'], request.form['email'], request.form['phone'], 
                          request.form['role'], request.form['status'], user_id))
        #COMMIT AND CLOSE
        conn.commit()
        conn.close()
        flash("User Updated", "success")
        return redirect(url_for('admin_dashboard'))
        
    #FETCH USER DATA TO PREFILL THE FORM
    user = conn.execute("SELECT * FROM users WHERE id=?", (user_id,)).fetchone()
    conn.close()
    #RETURN TO THE EDIT USER TAB
    return render_template('admin/edit_user.html', user=user)


#==EMPLOYEE DASHBOARD ROUTE==
@app.route('/employee')
@login_required
@role_required(['employee'])
def employee_dashboard():
    conn = get_db()
    
    #GET CURRENT DATES FOR INTEACTIONS
    today = datetime.now().strftime('%Y-%m-%d')
    month = datetime.now().strftime('%Y-%m')
    
    #COUNTERS
    #CUSTOMERS ADDED TODAY
    added_today = conn.execute("SELECT COUNT(*) FROM customers WHERE date(created_at) = ?", (today,)).fetchone()[0]
    #CUSTOMERS ADDED THIS MONTH
    added_month = conn.execute("SELECT COUNT(*) FROM customers WHERE strftime('%Y-%m', created_at) = ?", (month,)).fetchone()[0]
    #CUSTOMERS ACTIVE TOTAL
    active_total = conn.execute("SELECT COUNT(*) FROM customers WHERE status='active'").fetchone()[0]
    
    #RECENT INTERACTIONS LOGGED BY THE EMPLOYEE
    interactions = conn.execute("""
        SELECT i.*, c.first_name, c.last_name, c.status as c_status 
        FROM interactions i
        JOIN customers c ON i.customer_id = c.id
        WHERE i.user_id = ? ORDER BY i.date DESC LIMIT 5
    """, (session['user_id'],)).fetchall()
    
    #CLOSE CONNECTION AND RENDER THE NEW DASHBOARD
    conn.close()
    return render_template('employee/dashboard.html', 
                           stats={'today': added_today, 'month': added_month, 'active': active_total},
                           interactions=interactions)


#VIEW CUSTOMER LIST ROUTE
@app.route('/customers')
@login_required
@role_required(['employee'])
def customer_list():
    
    #SEARCH QUERY
    search_query = request.args.get('q', '') 
    sort_by = request.args.get('sort', 'newest')
    
    #CONNECT TO DATABASE
    conn = get_db()
    sql = "SELECT c.*, (SELECT MAX(date) FROM interactions WHERE customer_id=c.id) as last_int FROM customers c WHERE 1=1"
    params = []
    
    #SEARCH FILTERS
    if search_query:
        sql += " AND (first_name LIKE ? OR last_name LIKE ? OR email LIKE ?)"
        term = f"%{search_query}%"
        params.extend([term, term, term])
    
    #ADD SORTING
    if sort_by == 'oldest': 
        sql += " ORDER BY created_at ASC"
    elif sort_by == 'name': 
        sql += " ORDER BY first_name ASC"
    else: 
        sql += " ORDER BY created_at DESC" 
    
    #RUN QUERY AND CLOSE CONNECTION
    customers = conn.execute(sql, params).fetchall()
    conn.close()
    return render_template('employee/customers.html', customers=customers)


#ADD CUSTOMER ROUTE
@app.route('/customer/add', methods=['GET', 'POST'])
@login_required
@role_required(['employee'])
def add_customer():
    
    #POST METHOD TO ADD CUSTOMER
    if request.method == 'POST':
        conn = get_db()
        #ADD NEW CUSTOMER
        try:
            conn.execute("""
                INSERT INTO customers (first_name, last_name, email, phone, created_by, last_contact_date)
                VALUES (?,?,?,?,?,?)""",
                (request.form['first_name'], request.form['last_name'], request.form['email'], 
                 request.form['phone'], session['user_id'], datetime.now()))
            #COMMIT AND SAVE
            conn.commit()
            flash("Customer Added", "success")
            return redirect(url_for('customer_list'))
        #HAMDEL DUPLICATE EMAIL    
        except sqlite3.IntegrityError:
            flash("Customer with this email already exists", "danger")
            
        finally:
            conn.close()
            
    #RETURN TO ADD CUSTOMER FORM
    return render_template('employee/add_customer.html')


#VIEW CUSTOMER DETAILS ROUTE
@app.route('/customer/view/<int:cid>')
@login_required
@role_required(['employee'])
def view_customer(cid):
    conn = get_db()
    
    #FETCH CUSTOMER DETAILS AND INFO
    customer = conn.execute("SELECT * FROM customers WHERE id=?", (cid,)).fetchone()
    interactions = conn.execute("SELECT * FROM interactions WHERE customer_id=? ORDER BY date DESC", (cid,)).fetchall()
    
    #CALCULATE STATS
    total_int = len(interactions)
    no_resp_count = sum(1 for i in interactions if i['responded'] == 'no')
    
    #CALCULATE RESPONSE RATE
    resp_rate = 0
    if total_int > 0:
        resp_rate = int(((total_int - no_resp_count) / total_int) * 100)

    #FIND LOYALTY STATUS
    is_loyal = total_int > 5
    
    #CLOSE CONNECTION AND RENDER
    conn.close()
    return render_template('employee/view_customer.html', c=customer, logs=interactions, 
                           stats={'total': total_int, 'no_resp': no_resp_count, 'rate': resp_rate, 'loyal': is_loyal})


#EDIT CUSTOMER ROUTE
@app.route('/customer/edit/<int:cid>', methods=['GET', 'POST'])
@login_required
@role_required(['employee'])
def edit_customer(cid):
    conn = get_db()
    
    #POST METHOD TO UPDATE CUSTOMER
    if request.method == 'POST':
        conn.execute("""
            UPDATE customers SET first_name=?, last_name=?, email=?, phone=?, category=?, status=?
            WHERE id=?""",
            (request.form['first_name'], request.form['last_name'], request.form['email'], 
             request.form['phone'], request.form['category'], request.form['status'], cid))
        
        #COMMIT AND CLOSE
        conn.commit()
        conn.close() 
        flash("Customer Updated", "success")
        return redirect(url_for('customer_list'))
        
    #PREFILL FORM WITH EXISTING DATA
    customer = conn.execute("SELECT * FROM customers WHERE id=?", (cid,)).fetchone()

    #CLOSE AND RETURN
    conn.close()
    return render_template('employee/edit_customer.html', c=customer)


#ADD INTERACTION ROUTE
@app.route('/interaction/add/<int:cid>', methods=['POST'])
@login_required
@role_required(['employee'])
def add_interaction(cid):
    
    #CHECK IF THE CHECKBOX IS CLICKED
    responded = 'yes' if 'responded' in request.form else 'no'
    #OPEN DATABASE
    conn = get_db()

    #ADD NEW INTERACTION
    conn.execute("""
        INSERT INTO interactions (customer_id, user_id, type, notes, responded)
        VALUES (?,?,?,?,?)""",
        (cid, session['user_id'], request.form['type'], request.form['notes'], responded))
    
    #UPDATE LAST CONTACT DATE FOR CUSTOMER
    conn.execute("UPDATE customers SET last_contact_date=? WHERE id=?", (datetime.now(), cid))
    
    #COMMIT AND CLOSE
    conn.commit()
    conn.close()
    flash("Interaction Logged", "success")
    return redirect(url_for('view_customer', cid=cid))


#ADD STATISTICS ROUTE
@app.route('/employee/statistics')
@login_required
@role_required(['employee'])
def employee_statistics():
    conn = get_db()
    
    #GET USER ID AND CURRENT DATES
    uid = session['user_id']
    now = datetime.now()
    today_str = now.strftime('%Y-%m-%d')
    month_str = now.strftime('%Y-%m')
    
    #COUNTERS
    #CUSTOMERS ADDED TODAY
    added_today = conn.execute("SELECT COUNT(*) FROM customers WHERE created_by=? AND date(created_at)=?", (uid, today_str)).fetchone()[0]
   
    #CUSTOMERS ADDED THIS MONTH
    added_month = conn.execute("SELECT COUNT(*) FROM customers WHERE created_by=? AND strftime('%Y-%m', created_at)=?", (uid, month_str)).fetchone()[0]
    
    #TOTAL ACTIVE CUSTOMERS FOR USER
    active_count = conn.execute("SELECT COUNT(*) FROM customers WHERE created_by=? AND status='active'", (uid,)).fetchone()[0]
   
   #TOTAL DISABLED CUSTOMERS FOR USER
    disabled_count = conn.execute("SELECT COUNT(*) FROM customers WHERE created_by=? AND status='disabled'", (uid,)).fetchone()[0]
   
    #TOTAL INTERACTIONS THIS MONTH
    contacts_month = conn.execute("SELECT COUNT(*) FROM interactions WHERE user_id=? AND strftime('%Y-%m', date)=?", (uid, month_str)).fetchone()[0]
    
    #TOTAL 'NO RESPONSE' LOGGED
    no_resp_logged = conn.execute("SELECT COUNT(*) FROM interactions WHERE user_id=? AND responded='no'", (uid,)).fetchone()[0]
    
    #TOTAL CUSTOMERS WITH LAST INTERACTION 'NO RESPONSE'
    no_resp_cust = conn.execute("""SELECT COUNT(*) FROM customers c JOIN interactions i ON c.id = i.customer_id WHERE c.created_by = ? AND i.date = (SELECT MAX(date) FROM interactions WHERE customer_id = c.id)AND i.responded = 'no'""", (uid,)).fetchone()[0]
    
    #TOTAL FOLLOW-UPS NEEDED AFTER 14 DAYS
    limit_date = now - timedelta(days=14)
    follow_ups = conn.execute("SELECT COUNT(*) FROM customers WHERE created_by=? AND (last_contact_date < ? OR last_contact_date IS NULL)", (uid, limit_date)).fetchone()[0]
    
    #CLOSE AND COMPILE STATS
    conn.close()
    stats = {
        'added_today': added_today,
        'added_month': added_month,
        'active': active_count,
        'disabled': disabled_count,
        'contacts_month': contacts_month,
        'no_resp_logged': no_resp_logged,
        'no_resp_cust': no_resp_cust,
        'follow_ups': follow_ups
    }
    #RENDER THE PAGE
    return render_template('employee/statistics.html', stats=stats)


#==MANAGER DASHBOARD ROUTE==
@app.route('/manager')
@login_required
@role_required(['manager'])
def manager_dashboard():
    
    #FIND THE DAYS TO FILTER 
    days_param = request.args.get('days', '30')
    #FIND NUMBER OF DAYS
    if days_param == '30+': 
        days = 365
    #DEFAULT TO 30 DAYS IF INVALID    
    else: 
        try:
            days = int(days_param)
        except:
            days = 30
            
    #FIND START DATE
    start_date = (datetime.now() - timedelta(days=days)).strftime('%Y-%m-%d')
    conn = get_db()

    #COUNTERS
    #NEW CUSTOMERS ADDED
    new_customers = conn.execute("SELECT COUNT(*) FROM customers WHERE date(created_at) >= ?", (start_date,)).fetchone()[0]
    
    #TOTAL INTERACTIONS LOGGED
    interactions_count = conn.execute("SELECT COUNT(*) FROM interactions WHERE date(date) >= ?", (start_date,)).fetchone()[0]
    
    #TOTAL ACTIVE CUSTOMERS
    active_count = conn.execute("SELECT COUNT(*) FROM customers WHERE status='active'").fetchone()[0]
    
    #TOTAL AT RISK CUSTOMERS
    risk_count = conn.execute("""SELECT COUNT(*) FROM customers c JOIN interactions i ON c.id = i.customer_id WHERE i.responded = 'no' AND i.date = (SELECT MAX(date) FROM interactions WHERE customer_id = c.id)""").fetchone()[0]

    #EMPLOYEE STATS
    employees = conn.execute("""
        SELECT u.username,
        (SELECT COUNT(*) FROM interactions WHERE user_id=u.id AND date(date) >= ?) as total,
        (SELECT COUNT(*) FROM customers WHERE created_by=u.id AND date(created_at) >= ?) as new
        FROM users u WHERE u.role='employee'
    """, (start_date, start_date)).fetchall()

    #CLOSE AND RENDER
    conn.close()
    return render_template('manager/dashboard.html',  days=days_param, stats={ 'new': new_customers, 'interactions': interactions_count,  'active': active_count,  'risk': risk_count }, employees=employees)


#VIEW EMPLOYEES ROUTE
@app.route('/manager/employees')
@login_required
@role_required(['manager'])
def manager_employees():
    
    #GET SEARCH QUERY
    search_query = request.args.get('q', '')
    conn = get_db()
    
    #SQL QUERY TO FETCH EMPLOYEES
    sql = "SELECT * FROM users WHERE role='employee'"
    params = []
    
    #SEARCH FILTERS
    if search_query:
        sql += " AND (username LIKE ? OR email LIKE ? OR phone LIKE ?)"
        term = f"%{search_query}%"
        params.extend([term, term, term])
    employees = conn.execute(sql, params).fetchall()
    
    #CLOSE AND RETURN
    conn.close()
    return render_template('manager/employees.html', employees=employees)


#EXPORT CSV ROUTE
@app.route('/manager/export')
@login_required
@role_required(['manager'])
def export_csv():
    conn = get_db()
    cursor = conn.cursor()
    
    #GET ALL CUSTOMERS
    cursor.execute("SELECT * FROM customers")
    customers = cursor.fetchall()
    conn.close()
    
    #BUILD CSV STRING
    csv_data = "ID,First Name,Last Name,Email,Phone,Category,Status\n"
    
    #LOOP TO ADD ALL CUTOMERS
    for cust in customers:
        #SEPARATE THEM WITH COMMAS
        line = f"{cust['id']},{cust['first_name']},{cust['last_name']},{cust['email']},{cust['phone']},{cust['category']},{cust['status']}\n"
        csv_data += line
        
    #CREATE THE FILE 
    today = datetime.now().strftime('%Y-%m-%d')
    filename = f"CRM_Export_{today}.csv"
    
    #RETURN THE CSV AS A DOWNLOAD
    return Response(csv_data,mimetype="text/csv",headers={"Content-Disposition": f"attachment;filename={filename}"})


#VIEW EMPLOYEE STATS ROUTE
@app.route('/manager/employee/<int:user_id>')
@login_required
@role_required(['manager'])
def view_employee_stats(user_id):
    conn = get_db()
    
    #FETCH EMPLOYEE DETAILS
    employee = conn.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()
    
    #HANDLE INVALID EMPLOYEE ID
    if not employee:
        conn.close()
        return "Employee not found", 404 

    #COUNTERS
    #TOTAL CUSTOMERS ADDED
    total_customers = conn.execute("SELECT COUNT(*) FROM customers WHERE created_by = ?", (user_id,)).fetchone()[0]
    
    #TOTAL INTERACTIONS LOGGED
    total_interactions = conn.execute("SELECT COUNT(*) FROM interactions WHERE user_id = ?", (user_id,)).fetchone()[0]
    
    #RECENT ACTIVITY LOG 
    recent_activity = conn.execute(""" SELECT i.*, c.first_name, c.last_name  FROM interactions i JOIN customers c ON i.customer_id = c.id WHERE i.user_id = ? ORDER BY i.date DESC LIMIT 10""", (user_id,)).fetchall()
    
    #CLOSE AND RETURN
    conn.close()
    return render_template('manager/view_employee.html', employee=employee, stats={'customers': total_customers, 'interactions': total_interactions}, activity=recent_activity)


#RUN THE FLASK APP 
if __name__ == '__main__':
    #INITIALIZE THE DATABASE
    init_db()
    #RUN THE APP
    app.run(debug=True, port=5000)