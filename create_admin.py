import psycopg2
from werkzeug.security import generate_password_hash

try:
    print("Connecting to database...")
    conn = psycopg2.connect(dbname='civic_db', host='localhost')
    cur = conn.cursor()
    
    # 1. The exact credentials we will use
    master_email = "master@city.gov"
    master_password = "admin"
    
    # 2. Scramble the password securely
    hashed_password = generate_password_hash(master_password)
    
    # 3. Forcefully inject it as an 'officer'
    cur.execute(
        "INSERT INTO users (email, password_hash, role) VALUES (%s, %s, 'officer')",
        (master_email, hashed_password)
    )
    
    # 4. Lock it in!
    conn.commit()
    cur.close()
    conn.close()
    
    print("✅ SUCCESS! Master Admin created.")
    print(f"👉 Go to the website and log in with:")
    print(f"Email: {master_email}")
    print(f"Password: {master_password}")

except Exception as e:
    print(f"❌ Error: {e}")