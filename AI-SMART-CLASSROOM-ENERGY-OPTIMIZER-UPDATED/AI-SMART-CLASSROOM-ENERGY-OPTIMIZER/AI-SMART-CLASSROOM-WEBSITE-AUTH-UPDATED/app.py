import os, sqlite3, secrets
from datetime import datetime, timedelta
from functools import wraps
from flask import Flask, render_template, request, redirect, url_for, session, jsonify, flash
from werkzeug.security import generate_password_hash, check_password_hash

app=Flask(__name__)
app.secret_key=os.getenv("SECRET_KEY","change-this-secret-before-deployment")
DB=os.getenv("DATABASE_PATH",os.path.join(app.instance_path,"smart_classroom.db"))
os.makedirs(os.path.dirname(DB),exist_ok=True)

def db():
    c=sqlite3.connect(DB); c.row_factory=sqlite3.Row; return c

def init_db():
    with db() as c:
        c.executescript("""
        CREATE TABLE IF NOT EXISTS users(id INTEGER PRIMARY KEY, name TEXT NOT NULL, email TEXT UNIQUE NOT NULL, password TEXT NOT NULL, role TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS classrooms(id INTEGER PRIMARY KEY, name TEXT UNIQUE NOT NULL, building TEXT DEFAULT 'Main Block', floor TEXT DEFAULT 'Ground', capacity INTEGER DEFAULT 60);
        CREATE TABLE IF NOT EXISTS sensor_readings(id INTEGER PRIMARY KEY, classroom_id INTEGER, pir INTEGER DEFAULT 0, temperature REAL, humidity REAL, ldr INTEGER, voltage REAL, current REAL, power REAL, energy REAL, light_relay INTEGER DEFAULT 0, fan_relay INTEGER DEFAULT 0, recorded_at TEXT NOT NULL, FOREIGN KEY(classroom_id) REFERENCES classrooms(id));
        CREATE TABLE IF NOT EXISTS alerts(id INTEGER PRIMARY KEY, classroom_id INTEGER, type TEXT, message TEXT, severity TEXT DEFAULT 'warning', status TEXT DEFAULT 'Open', created_at TEXT, FOREIGN KEY(classroom_id) REFERENCES classrooms(id));
        CREATE TABLE IF NOT EXISTS bookings(id INTEGER PRIMARY KEY, classroom_id INTEGER, user_id INTEGER, purpose TEXT, booking_date TEXT, start_time TEXT, end_time TEXT, status TEXT DEFAULT 'Pending', created_at TEXT);
        CREATE TABLE IF NOT EXISTS appliances(id INTEGER PRIMARY KEY, classroom_id INTEGER, name TEXT, kind TEXT, relay_channel INTEGER, is_on INTEGER DEFAULT 0);
        CREATE TABLE IF NOT EXISTS audit_logs(id INTEGER PRIMARY KEY, user_id INTEGER, action TEXT, created_at TEXT);
        """)
        if c.execute("SELECT COUNT(*) FROM users").fetchone()[0]==0:
            c.execute("INSERT INTO users(name,email,password,role) VALUES(?,?,?,?)",("System Admin","admin@classroom.local",generate_password_hash("Admin@123"),"admin"))
            c.execute("INSERT INTO users(name,email,password,role) VALUES(?,?,?,?)",("Faculty User","faculty@classroom.local",generate_password_hash("Faculty@123"),"faculty"))
            c.execute("INSERT INTO users(name,email,password,role) VALUES(?,?,?,?)",("Student User","student@classroom.local",generate_password_hash("Student@123"),"student"))
        if c.execute("SELECT COUNT(*) FROM classrooms").fetchone()[0]==0:
            c.executemany("INSERT INTO classrooms(name,building,floor,capacity) VALUES(?,?,?,?)",[
                ("Classroom 101","Main Block","1",60),("Classroom 102","Main Block","1",60),("Lab 201","CS Block","2",40)])
            rooms=c.execute("SELECT id FROM classrooms").fetchall()
            now=datetime.now()
            for idx,r in enumerate(rooms):
                occupied=1 if idx==0 else 0
                c.execute("""INSERT INTO sensor_readings(classroom_id,pir,temperature,humidity,ldr,voltage,current,power,energy,light_relay,fan_relay,recorded_at)
                VALUES(?,?,?,?,?,?,?,?,?,?,?,?)""",(r["id"],occupied,26.5+idx,55+idx,420+idx*50,230,0.32+idx*.05,73.6+idx*11.5,0.08+idx*.02,occupied,occupied,now.isoformat(timespec="seconds")))
                c.execute("INSERT INTO appliances(classroom_id,name,kind,relay_channel,is_on) VALUES(?,?,?,?,?)",(r["id"],"Light 1","light",1,occupied))
                c.execute("INSERT INTO appliances(classroom_id,name,kind,relay_channel,is_on) VALUES(?,?,?,?,?)",(r["id"],"Fan 1","fan",2,occupied))
        c.commit()

def login_required(f):
    @wraps(f)
    def wrapped(*a,**k):
        if "user_id" not in session: return redirect(url_for("login"))
        return f(*a,**k)
    return wrapped

def role_required(*roles):
    def deco(f):
        @wraps(f)
        def wrapped(*a,**k):
            if session.get("role") not in roles: return "Access denied",403
            return f(*a,**k)
        return wrapped
    return deco

@app.route("/")
def home():
    if "user_id" in session: return redirect(url_for("dashboard"))
    return render_template("index.html")

@app.route("/register", methods=["GET", "POST"])
def register():
    if "user_id" in session:
        return redirect(url_for("dashboard"))
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip().lower()
        role = request.form.get("role", "student").strip().lower()
        password = request.form.get("password", "")
        confirm = request.form.get("confirm_password", "")
        if not name or not email or not password:
            flash("Please complete all required fields.", "error")
        elif role not in ("student", "faculty"):
            flash("Please select a valid account role.", "error")
        elif len(password) < 8:
            flash("Password must contain at least 8 characters.", "error")
        elif password != confirm:
            flash("Passwords do not match.", "error")
        else:
            try:
                with db() as c:
                    c.execute("INSERT INTO users(name,email,password,role) VALUES(?,?,?,?)",
                              (name, email, generate_password_hash(password), role))
                    c.commit()
                flash("Your account was created. Please sign in.", "success")
                return redirect(url_for("login"))
            except sqlite3.IntegrityError:
                flash("This email is already registered. Please sign in instead.", "error")
    return render_template("register.html")

@app.route("/login",methods=["GET","POST"])
def login():
    if request.method=="POST":
        email=request.form.get("email","").strip().lower(); password=request.form.get("password","")
        with db() as c: u=c.execute("SELECT * FROM users WHERE email=?",(email,)).fetchone()
        if u and check_password_hash(u["password"],password):
            session.update(user_id=u["id"],name=u["name"],role=u["role"])
            return redirect(url_for("dashboard"))
        flash("Invalid email or password.","error")
    return render_template("login.html")

@app.route("/logout")
def logout():
    session.clear(); return redirect(url_for("login"))

@app.route("/dashboard")
@login_required
def dashboard():
    return render_template("dashboard.html",name=session["name"],role=session["role"])

@app.route("/api/overview")
@login_required
def overview():
    with db() as c:
        rooms=c.execute("""SELECT cl.*, sr.*,
        (SELECT id FROM appliances WHERE classroom_id=cl.id AND kind='light' ORDER BY id LIMIT 1) AS light_appliance_id,
        (SELECT is_on FROM appliances WHERE classroom_id=cl.id AND kind='light' ORDER BY id LIMIT 1) AS light_is_on,
        (SELECT id FROM appliances WHERE classroom_id=cl.id AND kind='fan' ORDER BY id LIMIT 1) AS fan_appliance_id,
        (SELECT is_on FROM appliances WHERE classroom_id=cl.id AND kind='fan' ORDER BY id LIMIT 1) AS fan_is_on
        FROM classrooms cl LEFT JOIN sensor_readings sr ON sr.id=(SELECT MAX(id) FROM sensor_readings WHERE classroom_id=cl.id) ORDER BY cl.id""").fetchall()
        alerts=c.execute("SELECT a.*,cl.name classroom FROM alerts a JOIN classrooms cl ON cl.id=a.classroom_id ORDER BY a.id DESC LIMIT 8").fetchall()
        total=c.execute("SELECT COALESCE(SUM(energy),0) FROM sensor_readings WHERE date(recorded_at)=date('now','localtime')").fetchone()[0]
        active=c.execute("SELECT COUNT(*) FROM sensor_readings WHERE id IN (SELECT MAX(id) FROM sensor_readings GROUP BY classroom_id) AND recorded_at >= datetime('now','-10 minutes','localtime')").fetchone()[0]
    return jsonify(classrooms=[dict(x) for x in rooms],alerts=[dict(x) for x in alerts],total_energy=round(total or 0,3),active_sensors=active)

@app.route("/api/telemetry",methods=["POST"])
def telemetry():
    token=os.getenv("DEVICE_API_TOKEN","")
    if token and request.headers.get("X-Device-Token")!=token: return jsonify(error="Unauthorized device"),401
    data=request.get_json(silent=True) or {}
    required=["classroom_id","temperature","humidity","ldr","voltage","current"]
    if any(k not in data for k in required): return jsonify(error="Missing required fields",required=required),400
    try:
        cid=int(data["classroom_id"]); pir=int(bool(data.get("pir",0)))
        temp=float(data["temperature"]); hum=float(data["humidity"]); ldr=int(data["ldr"])
        voltage=float(data["voltage"]); current=float(data["current"])
        power=float(data.get("power",voltage*current)); energy=float(data.get("energy",power/1000/60))
        light=int(bool(data.get("light_relay",0))); fan=int(bool(data.get("fan_relay",0)))
    except (ValueError,TypeError): return jsonify(error="Invalid sensor value"),400
    with db() as c:
        if not c.execute("SELECT id FROM classrooms WHERE id=?",(cid,)).fetchone(): return jsonify(error="Unknown classroom"),404
        c.execute("""INSERT INTO sensor_readings(classroom_id,pir,temperature,humidity,ldr,voltage,current,power,energy,light_relay,fan_relay,recorded_at)
        VALUES(?,?,?,?,?,?,?,?,?,?,?,?)""",(cid,pir,temp,hum,ldr,voltage,current,power,energy,light,fan,datetime.now().isoformat(timespec="seconds")))
        if not pir and (light or fan):
            c.execute("INSERT INTO alerts(classroom_id,type,message,severity,created_at) VALUES(?,?,?,?,?)",(cid,"Wastage","Appliance is ON while classroom occupancy is not detected.","warning",datetime.now().isoformat(timespec="seconds")))
        c.commit()
    return jsonify(status="stored",message="Sensor reading saved")

@app.route("/api/appliance",methods=["POST"])
@login_required
@role_required("admin","faculty")
def appliance():
    data=request.get_json(force=True); aid=int(data.get("appliance_id",0)); state=int(bool(data.get("is_on")))
    with db() as c:
        row=c.execute("SELECT * FROM appliances WHERE id=?",(aid,)).fetchone()
        if not row:return jsonify(error="Appliance not found"),404
        c.execute("UPDATE appliances SET is_on=? WHERE id=?",(state,aid)); c.commit()
    # This stores requested state. Physical relay control requires an online ESP32 command channel.
    return jsonify(status="saved",physical_control="Requires connected ESP32 relay command integration")

@app.route("/api/alerts/<int:alert_id>/resolve",methods=["POST"])
@login_required
@role_required("admin","faculty")
def resolve_alert(alert_id):
    with db() as c:
        c.execute("UPDATE alerts SET status='Resolved' WHERE id=?",(alert_id,)); c.commit()
    return jsonify(status="resolved")

@app.route("/api/bookings",methods=["GET","POST"])
@login_required
def api_bookings():
    if request.method=="GET":
        with db() as c:
            rows=c.execute("""SELECT b.*, cl.name AS classroom, u.name AS faculty
                FROM bookings b JOIN classrooms cl ON cl.id=b.classroom_id
                LEFT JOIN users u ON u.id=b.user_id
                ORDER BY b.booking_date DESC,b.start_time""").fetchall()
        return jsonify([dict(x) for x in rows])
    data=request.get_json(silent=True) or {}
    required=["classroom_id","purpose","booking_date","start_time","end_time"]
    if any(not data.get(k) for k in required):
        return jsonify(error="Please complete all booking fields."),400
    if data["start_time"] >= data["end_time"]:
        return jsonify(error="End time must be later than start time."),400
    with db() as c:
        room=c.execute("SELECT id FROM classrooms WHERE id=?",(data["classroom_id"],)).fetchone()
        if not room: return jsonify(error="Classroom not found."),404
        conflict=c.execute("""SELECT id FROM bookings WHERE classroom_id=? AND booking_date=?
            AND status!='Cancelled' AND start_time < ? AND end_time > ?""",
            (data["classroom_id"],data["booking_date"],data["end_time"],data["start_time"])).fetchone()
        if conflict: return jsonify(error="This classroom is already booked for that time."),409
        c.execute("""INSERT INTO bookings(classroom_id,user_id,purpose,booking_date,start_time,end_time,status,created_at)
            VALUES(?,?,?,?,?,?,?,?)""",(data["classroom_id"],session["user_id"],data["purpose"],data["booking_date"],data["start_time"],data["end_time"],"Confirmed",datetime.now().isoformat(timespec="seconds")))
        c.commit()
    return jsonify(status="saved",message="Classroom booking saved."),201

@app.route("/classrooms",methods=["GET","POST"])
@login_required
@role_required("admin")
def classrooms():
    if request.method=="POST":
        name=request.form["name"].strip()
        with db() as c:
            try:c.execute("INSERT INTO classrooms(name,building,floor,capacity) VALUES(?,?,?,?)",(name,request.form.get("building","Main Block"),request.form.get("floor","Ground"),int(request.form.get("capacity",60))));c.commit()
            except sqlite3.IntegrityError:flash("Classroom already exists.","error")
        return redirect(url_for("classrooms"))
    with db() as c: rows=c.execute("SELECT * FROM classrooms ORDER BY id").fetchall()
    return render_template("classrooms.html",classrooms=rows)

@app.route("/users",methods=["GET","POST"])
@login_required
@role_required("admin")
def users():
    if request.method=="POST":
        with db() as c:
            try:c.execute("INSERT INTO users(name,email,password,role) VALUES(?,?,?,?)",(request.form["name"],request.form["email"].lower(),generate_password_hash(request.form["password"]),request.form["role"]));c.commit()
            except sqlite3.IntegrityError:flash("Email already registered.","error")
        return redirect(url_for("users"))
    with db() as c: rows=c.execute("SELECT id,name,email,role FROM users ORDER BY id").fetchall()
    return render_template("users.html",users=rows)

@app.route("/reports")
@login_required
def reports():
    with db() as c:
        rows=c.execute("""SELECT cl.name,COUNT(sr.id) readings,ROUND(AVG(sr.temperature),1) temperature,ROUND(AVG(sr.power),1) power,ROUND(SUM(sr.energy),3) energy
        FROM classrooms cl LEFT JOIN sensor_readings sr ON sr.classroom_id=cl.id GROUP BY cl.id""").fetchall()
    return render_template("reports.html",rows=rows)

@app.route("/api/history/<int:cid>")
@login_required
def history(cid):
    with db() as c: rows=c.execute("SELECT recorded_at,power,energy,temperature,humidity FROM sensor_readings WHERE classroom_id=? ORDER BY id DESC LIMIT 30",(cid,)).fetchall()
    return jsonify([dict(x) for x in rows][::-1])

@app.route("/health")
def health(): return jsonify(status="ok",service="AI Smart Classroom Energy Optimizer")

init_db()
if __name__=="__main__": app.run(host="0.0.0.0",port=int(os.getenv("PORT",5000)),debug=os.getenv("FLASK_DEBUG")=="1")
