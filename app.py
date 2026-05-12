import psycopg2
from flask import Flask, jsonify, request, render_template, redirect, session
from flask_cors import CORS
from werkzeug.security import generate_password_hash, check_password_hash
import google.generativeai as genai
import smtplib
import random
from email.mime.text import MIMEText

# --- EMAIL OTP SETTINGS ---
GMAIL_ADDRESS = "stevenseth9966@gmail.com" # Replace with your email
GMAIL_APP_PASSWORD = "wfxg rerd vups mbwg"     # Replace with your 16-letter code

# This temporarily stores the codes. E.g., {'citizen@gmail.com': '123456'}
otp_storage = {}
# --- CONFIGURATION ---
# IMPORTANT: Paste your actual Gemini API key here!
genai.configure(api_key="AIzaSyBCRsSu_n-55S9D7F24bqomXnzFBD-6JvA")
model = genai.GenerativeModel('gemini-2.5-flash')

app = Flask(__name__)
app.secret_key = 'super_secret_capstone_key'
CORS(app)

def get_db_connection():
    return psycopg2.connect(dbname='civic_db', host='localhost')

# --- 1. HOME ROUTE ---
@app.route('/', methods=['GET'])
def home():
    return jsonify({"message": "Smart Civic API with AI is running!"})

# --- 1. SEND THE OTP ---
@app.route('/send_otp', methods=['POST'])
def send_otp():
    email = request.json.get('email')
    
    # Generate a random 6-digit number
    otp = str(random.randint(100000, 999999))
    otp_storage[email] = otp # Save it in our temporary dictionary

    # Format the email
    msg = MIMEText(f"Welcome to Smart Civic! Your login verification code is: {otp}")
    msg['Subject'] = 'Smart Civic Login Code'
    msg['From'] = GMAIL_ADDRESS
    msg['To'] = email

    try:
        # Connect to Google's Email Server and send it
        with smtplib.SMTP_SSL('smtp.gmail.com', 465) as server:
            server.login(GMAIL_ADDRESS, GMAIL_APP_PASSWORD)
            server.send_message(msg)
            
        print(f"📧 OTP '{otp}' successfully sent to {email}")
        return jsonify({"status": "success"})
    except Exception as e:
        print("❌ Email error:", e)
        return jsonify({"status": "error", "message": "Could not send email"}), 500

# --- 2. VERIFY THE OTP ---
@app.route('/verify_otp', methods=['POST'])
def verify_otp():
    email = request.json.get('email')
    user_otp = request.json.get('otp')

    # Check if the email exists in our storage and the code matches
    if email in otp_storage and otp_storage[email] == user_otp:
        print(f"✅ {email} verified successfully!")
        del otp_storage[email] # Clear it out so it can't be used twice

        # Get or Create the user in the database
        conn = get_db_connection()
        cur = conn.cursor()
        cur.execute("SELECT id, full_name FROM users WHERE email = %s", (email,))
        user = cur.fetchone()

        is_profile_complete = False

        if not user:
            # First time logging in! Register them as a citizen automatically.
            cur.execute("INSERT INTO users (email, role, password_hash) VALUES (%s, 'citizen', 'otp_auth') RETURNING id", (email,))
            user_id = cur.fetchone()[0]
            conn.commit()
        else:
            user_id = user[0]
            # If they have a name saved, their profile is complete
            if user[1] is not None:
                is_profile_complete = True

        cur.close()
        conn.close()

        return jsonify({"status": "success", "user_id": user_id, "is_profile_complete": is_profile_complete})
    else:
        print(f"❌ Failed verification for {email}")
        return jsonify({"status": "error", "message": "Invalid or expired code"}), 401
    
    # --- 3. SAVE USER PROFILE ---
@app.route('/update_profile', methods=['POST'])
def update_profile():
    data = request.json
    user_id = data.get('user_id')
    name = data.get('name')
    age = data.get('age')
    locality = data.get('locality')
    gender = data.get('gender')
    profile_pic = data.get('profile_pic') # This will be a base64 string

    try:
        conn = get_db_connection()
        cur = conn.cursor()
        cur.execute("""
            UPDATE users 
            SET full_name = %s, age = %s, locality = %s, gender = %s, profile_pic = %s 
            WHERE id = %s
        """, (name, age, locality, gender, profile_pic, user_id))
        
        conn.commit()
        cur.close()
        conn.close()
        
        print(f"👤 Profile updated for User ID {user_id}")
        return jsonify({"status": "success"})
    except Exception as e:
        print("❌ Profile Update Error:", e)
        return jsonify({"status": "error"}), 500
    
    # --- 4. UPDATE PROFILE PICTURE ONLY ---
@app.route('/update_profile_pic', methods=['POST'])
def update_profile_pic():
    data = request.json
    user_id = data.get('user_id')
    profile_pic = data.get('profile_pic') # This is the new base64 string

    try:
        conn = get_db_connection()
        cur = conn.cursor()
        cur.execute("UPDATE users SET profile_pic = %s WHERE id = %s", (profile_pic, user_id))
        conn.commit()
        cur.close()
        conn.close()
        
        print(f"📸 Profile picture updated for User ID {user_id}")
        return jsonify({"status": "success"})
    except Exception as e:
        print("❌ Profile Pic Update Error:", e)
        return jsonify({"status": "error"}), 500
    
    # --- 5. REPORT LIFECYCLE ROUTING ---

@app.route('/assign_report', methods=['POST'])
def assign_report():
    data = request.json
    report_id = data.get('report_id')
    department = data.get('department')
    
    try:
        conn = get_db_connection()
        cur = conn.cursor()
        # Move the status to 'Assigned' and lock in the department
        cur.execute("UPDATE reports SET status = 'Assigned', assigned_department = %s WHERE id = %s", (department, report_id))
        conn.commit()
        cur.close()
        conn.close()
        
        print(f"📋 Report {report_id} assigned to {department}")
        return jsonify({"status": "success", "message": f"Assigned to {department}"})
    except Exception as e:
        print("❌ Assign Report Error:", e)
        return jsonify({"status": "error"}), 500


@app.route('/upload_resolution', methods=['POST'])
def upload_resolution():
    data = request.json
    report_id = data.get('report_id')
    resolution_pic = data.get('resolution_pic') # This will be the new Base64 image
    
    try:
        conn = get_db_connection()
        cur = conn.cursor()
        # Move the status to 'Pending Approval' and save the proof photo
        cur.execute("UPDATE reports SET status = 'Pending Approval', resolution_pic = %s WHERE id = %s", (resolution_pic, report_id))
        conn.commit()
        cur.close()
        conn.close()
        
        print(f"📸 Proof uploaded for Report {report_id}. Awaiting Officer approval.")
        return jsonify({"status": "success", "message": "Resolution photo uploaded for officer review."})
    except Exception as e:
        print("❌ Upload Resolution Error:", e)
        return jsonify({"status": "error"}), 500


@app.route('/approve_resolution', methods=['POST'])
def approve_resolution():
    data = request.json
    report_id = data.get('report_id')
    
    try:
        conn = get_db_connection()
        cur = conn.cursor()
        # Final step! The Officer verified the photo, so mark it fully resolved.
        cur.execute("UPDATE reports SET status = 'Resolved' WHERE id = %s", (report_id,))
        conn.commit()
        cur.close()
        conn.close()
        
        print(f"✅ Report {report_id} officially RESOLVED by Officer.")
        return jsonify({"status": "success", "message": "Report fully resolved!"})
    except Exception as e:
        print("❌ Approve Resolution Error:", e)
        return jsonify({"status": "error"}), 500

# --- 2. AUTHENTICATION ROUTES ---
@app.route('/register', methods=['POST'])
def register():
    try:
        data = request.json
        email = data.get('email')
        password = data.get('password')
        role = data.get('role', 'citizen')

        if not email or not password:
            return jsonify({"status": "error", "message": "Email and password required"}), 400

        hashed_password = generate_password_hash(password)
        conn = get_db_connection()
        cur = conn.cursor()
        cur.execute("INSERT INTO users (email, password_hash, role) VALUES (%s, %s, %s)", (email, hashed_password, role))
        conn.commit()
        cur.close()
        conn.close()

        return jsonify({"status": "success", "message": "User registered successfully!"})
    except Exception as e:
        return jsonify({"status": "error", "message": f"Registration failed: {e}"}), 500

@app.route('/login', methods=['POST'])
def login():
    try:
        data = request.json
        email = data.get('email')
        password = data.get('password')

        conn = get_db_connection()
        cur = conn.cursor()
        cur.execute("SELECT id, password_hash, role FROM users WHERE email = %s", (email,))
        user = cur.fetchone()
        cur.close()
        conn.close()

        if user and check_password_hash(user[1], password):
            return jsonify({"status": "success", "message": "Login successful!", "user_id": user[0], "role": user[2]})
        else:
            return jsonify({"status": "error", "message": "Invalid email or password"}), 401
    except Exception as e:
        return jsonify({"status": "error", "message": f"Login failed: {e}"}), 500

# --- 3. CORE REPORTING ROUTES ---
# --- SUBMIT REPORT ROUTE ---
@app.route('/submit_report', methods=['POST'])
def submit_report():
    data = request.json
    description = data.get('description')
    location = data.get('location')
    image_base64 = data.get('imageBase64') 
    user_id = data.get('userId') 

    category = "Uncategorized"
    priority = "Medium"
    department = "General Administration" # The default fallback

    if image_base64:
        try:
            print("\n🧠 Sending image to AI for analysis...")
            prompt = """
            Analyze this image of a civic issue. 
            1. Categorize it strictly into one of these: Pothole, Water Leak, Garbage Dump, Broken Streetlight, Fallen Tree, Dead Animal, Open Drain.
            2. Assign it to the EXACT corresponding department from this list: 
               - Roads & Highways (for Potholes)
               - Water Supply & Sewage (for Leaks, Open Drains)
               - Sanitation & Solid Waste (for Garbage, Dead Animals)
               - Electricity Board (for Streetlights)
               - Parks & Forestry (for Fallen Trees)
            3. What should the priority be based on danger to the public? (High, Medium, or Low)
            
            Format your response exactly like this:
            Category: [Your Category]
            Department: [Your Department]
            Priority: [Your Priority]
            """
            response = model.generate_content([prompt, {"mime_type": "image/jpeg", "data": image_base64}])
            ai_text = response.text
            print(f"🤖 AI Response:\n{ai_text}")
            
            for line in ai_text.split('\n'):
                if line.startswith('Category:'): category = line.split(':')[1].strip()
                elif line.startswith('Department:'): department = line.split(':')[1].strip()
                elif line.startswith('Priority:'): priority = line.split(':')[1].strip()
        except Exception as e:
            print(f"❌ AI Error: {e}")

    try:
        conn = get_db_connection()
        cur = conn.cursor()
        # Make sure 'department' is included here!
        cur.execute(
            'INSERT INTO reports (description, location, image_uri, category, priority, user_id, department) VALUES (%s, %s, %s, %s, %s, %s, %s)',
            (description, location, image_base64, category, priority, user_id, department)
        )
        conn.commit()
        cur.close()
        conn.close()
        
        print(f"✅ SAVED TO DB -> Dept: {department} | Priority: {priority}\n")
        return jsonify({"status": "success", "message": "Report analyzed and saved!"})
    except Exception as e:
        print("\n❌ DATABASE ERROR: ", e)
        return jsonify({"status": "error", "message": "Failed to save."}), 500

@app.route('/my_reports/<int:user_id>', methods=['GET'])
def my_reports(user_id):
    try:
        conn = get_db_connection()
        cur = conn.cursor()
        cur.execute("SELECT id, category, priority, description, location, status, created_at FROM reports WHERE user_id = %s ORDER BY created_at DESC;", (user_id,))
        reports = cur.fetchall()
        cur.close()
        conn.close()

        reports_list = [{"id": r[0], "category": r[1], "priority": r[2], "description": r[3], "location": r[4], "status": r[5]} for r in reports]
        return jsonify({"status": "success", "reports": reports_list})
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500

# --- 4. ADMIN PORTAL ROUTES ---
@app.route('/admin_login', methods=['GET', 'POST'])
def admin_login():
    if request.method == 'POST':
        email = request.form.get('email')
        password = request.form.get('password')
        
        # 🕵️ X-RAY DEBUGGING: See exactly what the browser sent
        print(f"\n--- NEW LOGIN ATTEMPT ---")
        print(f"Email typed: '{email}'")
        print(f"Password typed: '{password}'")

        conn = get_db_connection()
        cur = conn.cursor()
        cur.execute("SELECT id, password_hash, role FROM users WHERE email = %s AND role = 'officer'", (email,))
        user = cur.fetchone()
        cur.close()
        conn.close()

        if user:
            print(f"✅ Found officer in DB! Checking password...")
            if check_password_hash(user[1], password):
                print("✅ Password matched! Opening the gates...")
                session['user_id'] = user[0]
                session['role'] = user[2]
                return redirect('/admin')
            else:
                print("❌ ERROR: Wrong password!")
        else:
            print("❌ ERROR: Email not found, or role is not 'officer'!")

        return render_template('admin_login.html', error="Access Denied. Invalid credentials or you are not an Officer.")
    return render_template('admin_login.html', error=None)

@app.route('/admin', methods=['GET'])
def admin_dashboard():
    if session.get('role') != 'officer':
        return redirect('/admin_login') 
    try:
        conn = get_db_connection()
        cur = conn.cursor()
        cur.execute("SELECT id, category, priority, description, location, status, created_at, image_uri, department, verification_status, assigned_department, resolution_pic FROM reports ORDER BY created_at DESC")
        reports = cur.fetchall()
        cur.close()
        conn.close()
        
        total_reports = len(reports)
        resolved_reports = sum(1 for r in reports if r[5] == 'Resolved')
        pending_reports = total_reports - resolved_reports
        high_priority = sum(1 for r in reports if r[2] == 'High' and r[5] == 'Pending')
        stats = {"total": total_reports, "resolved": resolved_reports, "pending": pending_reports, "high_priority": high_priority}
        
        return render_template('admin.html', reports=reports, stats=stats)
    except Exception as e:
        return f"Database Error: {e}"

@app.route('/update_status/<int:report_id>', methods=['POST'])
def update_status(report_id):
    try:
        conn = get_db_connection()
        cur = conn.cursor()
        cur.execute("UPDATE reports SET status = 'Resolved' WHERE id = %s", (report_id,))
        conn.commit()
        cur.close()
        conn.close()
        return redirect('/admin')
    except Exception as e:
        return f"Database Error: {e}"

@app.route('/admin_logout')
def admin_logout():
    session.clear() 
    return redirect('/admin_login')
# --- QUICK UPDATE ROUTE (Overrides AI) ---
@app.route('/update_ticket', methods=['POST'])
def update_ticket():
    # Make sure only officers can edit!
    if 'user_id' not in session or session.get('role') != 'officer':
        return jsonify({"status": "error", "message": "Unauthorized"}), 403
    
    data = request.json
    ticket_id = data.get('id')
    field = data.get('field') 
    new_value = data.get('value')
    
    # Security check: only allow updating specific columns
    # Security check: only allow updating specific columns
    if field not in ['department', 'priority', 'verification_status']:
        return jsonify({"status": "error", "message": "Invalid field"}), 400
        
    try:
        conn = get_db_connection()
        cur = conn.cursor()
        # Update the specific field for this ticket
        query = f"UPDATE reports SET {field} = %s WHERE id = %s"
        cur.execute(query, (new_value, ticket_id))
        conn.commit()
        cur.close()
        conn.close()
        
        print(f"✏️ Manual Override: Ticket #{ticket_id} {field} changed to '{new_value}'")
        return jsonify({"status": "success"})
    except Exception as e:
        print("❌ Update Error:", e)
        return jsonify({"status": "error"}), 500
    # --- CITIZEN RATING ROUTE ---
@app.route('/rate_ticket', methods=['POST'])
def rate_ticket():
    data = request.json
    ticket_id = data.get('id')
    rating = data.get('rating')
    
    try:
        conn = get_db_connection()
        cur = conn.cursor()
        # We save the rating in the description for now as a quick log!
        cur.execute(
            "UPDATE reports SET description = description || %s WHERE id = %s", 
            (f" [Citizen Rating: {rating}⭐]", ticket_id)
        )
        conn.commit()
        cur.close()
        conn.close()
        print(f"⭐ TICKET #{ticket_id} received a {rating}-star rating!")
        return jsonify({"status": "success"})
    except Exception as e:
        print("❌ Rating Error:", e)
        return jsonify({"status": "error"}), 500
    

    # --- 6. DEPARTMENT WORKER PORTAL ---
@app.route('/department')
def department_dashboard():
    try:
        conn = get_db_connection()
        cur = conn.cursor()
        # Fetch only reports that have been assigned to a department
        cur.execute("SELECT id, category, description, location, assigned_department, image_uri FROM reports WHERE status = 'Assigned' ORDER BY created_at DESC")
        reports = cur.fetchall()
        cur.close()
        conn.close()
        
        return render_template('department.html', reports=reports)
    except Exception as e:
        return f"Database Error: {e}"

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5001, debug=True)