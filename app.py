import os, sqlite3
from datetime import date
from functools import wraps
from io import BytesIO
from flask import Flask, render_template, request, redirect, url_for, flash, session, abort, send_file
from werkzeug.security import generate_password_hash, check_password_hash

ROOT=os.path.dirname(os.path.abspath(__file__)); os.makedirs(os.path.join(ROOT,'instance'),exist_ok=True)
DB=os.path.join(ROOT,'instance','ssms.db')
app=Flask(__name__); app.secret_key=os.environ.get('SECRET_KEY','development-key-change-before-deployment')
ROLES=('Administrator','Teacher','Student','Guardian')

def connect():
    c=sqlite3.connect(DB); c.row_factory=sqlite3.Row; c.execute('PRAGMA foreign_keys=ON'); return c

def init_db():
    c=connect(); c.executescript('''
    CREATE TABLE IF NOT EXISTS users(id INTEGER PRIMARY KEY,username TEXT UNIQUE NOT NULL,password_hash TEXT NOT NULL,role TEXT NOT NULL,student_id INTEGER,teacher_id INTEGER,status TEXT DEFAULT 'Active');
    CREATE TABLE IF NOT EXISTS classes(id INTEGER PRIMARY KEY,class_name TEXT NOT NULL,section TEXT DEFAULT '',class_teacher_id INTEGER,UNIQUE(class_name,section));
    CREATE TABLE IF NOT EXISTS students(id INTEGER PRIMARY KEY,student_code TEXT UNIQUE NOT NULL,name TEXT NOT NULL,class_id INTEGER,section TEXT,roll TEXT,dob TEXT,guardian_phone TEXT,status TEXT DEFAULT 'Active',FOREIGN KEY(class_id) REFERENCES classes(id));
    CREATE TABLE IF NOT EXISTS teachers(id INTEGER PRIMARY KEY,teacher_code TEXT UNIQUE NOT NULL,name TEXT NOT NULL,phone TEXT NOT NULL,email TEXT,subject TEXT NOT NULL,assigned_class_id INTEGER,status TEXT DEFAULT 'Active',FOREIGN KEY(assigned_class_id) REFERENCES classes(id));
    CREATE TABLE IF NOT EXISTS attendance(id INTEGER PRIMARY KEY,student_id INTEGER NOT NULL,class_id INTEGER NOT NULL,attendance_date TEXT NOT NULL,status TEXT NOT NULL,teacher_id INTEGER NOT NULL,UNIQUE(student_id,attendance_date),FOREIGN KEY(student_id) REFERENCES students(id),FOREIGN KEY(class_id) REFERENCES classes(id),FOREIGN KEY(teacher_id) REFERENCES teachers(id));
    CREATE TABLE IF NOT EXISTS fees(id INTEGER PRIMARY KEY,student_id INTEGER NOT NULL,fee_type TEXT NOT NULL,amount REAL NOT NULL CHECK(amount>0),payment_date TEXT NOT NULL,status TEXT NOT NULL,FOREIGN KEY(student_id) REFERENCES students(id));
    CREATE TABLE IF NOT EXISTS examinations(id INTEGER PRIMARY KEY,exam_name TEXT NOT NULL,exam_date TEXT NOT NULL,class_id INTEGER NOT NULL,FOREIGN KEY(class_id) REFERENCES classes(id));
    CREATE TABLE IF NOT EXISTS marks(id INTEGER PRIMARY KEY,exam_id INTEGER NOT NULL,student_id INTEGER NOT NULL,subject TEXT NOT NULL,obtained REAL NOT NULL CHECK(obtained>=0),maximum REAL NOT NULL CHECK(maximum>0),UNIQUE(exam_id,student_id,subject),FOREIGN KEY(exam_id) REFERENCES examinations(id),FOREIGN KEY(student_id) REFERENCES students(id));
    CREATE TABLE IF NOT EXISTS notices(id INTEGER PRIMARY KEY,title TEXT NOT NULL,message TEXT NOT NULL,publish_date TEXT NOT NULL,target TEXT NOT NULL,status TEXT DEFAULT 'Draft');
    ''')
    if not c.execute('SELECT id FROM users LIMIT 1').fetchone():
        c.execute('INSERT INTO users(username,password_hash,role) VALUES(?,?,?)',('admin',generate_password_hash('Admin@123'),'Administrator'))
        c.execute("INSERT INTO classes(class_name,section) VALUES('Class 6','A')")
        cid=c.execute('SELECT id FROM classes LIMIT 1').fetchone()['id']
        c.execute('INSERT INTO teachers(teacher_code,name,phone,email,subject,assigned_class_id) VALUES(?,?,?,?,?,?)',('T-001','Demo Teacher','01700000000','teacher@example.com','Mathematics',cid))
        tid=c.execute('SELECT id FROM teachers LIMIT 1').fetchone()['id']
        c.execute('INSERT INTO students(student_code,name,class_id,section,roll,dob,guardian_phone) VALUES(?,?,?,?,?,?,?)',('S-001','Demo Student',cid,'A','1','2012-01-15','01800000000'))
        sid=c.execute('SELECT id FROM students LIMIT 1').fetchone()['id']
        for uname,pwd,role,stu,teach in [('teacher','Teacher@123','Teacher',None,tid),('student','Student@123','Student',sid,None),('guardian','Guardian@123','Guardian',sid,None)]:
            c.execute('INSERT INTO users(username,password_hash,role,student_id,teacher_id) VALUES(?,?,?,?,?)',(uname,generate_password_hash(pwd),role,stu,teach))
    c.commit(); c.close()

def user():
    if 'uid' not in session:return None
    c=connect(); u=c.execute("SELECT * FROM users WHERE id=? AND status='Active'",(session['uid'],)).fetchone(); c.close(); return u

def login_required(f):
    @wraps(f)
    def w(*a,**k):
        if not user():return redirect(url_for('login'))
        return f(*a,**k)
    return w

def roles(*allowed):
    def deco(f):
        @wraps(f)
        @login_required
        def w(*a,**k):
            if user()['role'] not in allowed:abort(403)
            return f(*a,**k)
        return w
    return deco

@app.context_processor
def globals():return {'me':user(),'today':date.today().isoformat()}

@app.route('/')
def home():return redirect(url_for('dashboard') if user() else url_for('login'))

@app.route('/login',methods=['GET','POST'])
def login():
    if request.method=='POST':
        c=connect(); u=c.execute("SELECT * FROM users WHERE username=? AND status='Active'",(request.form.get('username','').strip(),)).fetchone(); c.close()
        if u and check_password_hash(u['password_hash'],request.form.get('password','')):
            session.clear();session['uid']=u['id'];return redirect(url_for('dashboard'))
        flash('Incorrect username/password or inactive account.','error')
    return render_template('login.html')

@app.route('/logout')
@login_required
def logout():session.clear();return redirect(url_for('login'))

@app.route('/dashboard')
@login_required
def dashboard():
    c=connect(); counts={t:c.execute(f"SELECT COUNT(*) n FROM {t}"+(" WHERE status='Active'" if t in ('students','teachers') else '')).fetchone()['n'] for t in ('students','teachers','classes','notices')}
    role=user()['role']; notices=c.execute("SELECT * FROM notices WHERE status='Published' AND (target='All' OR target=?) ORDER BY publish_date DESC,id DESC LIMIT 6",(role,)).fetchall(); c.close()
    return render_template('dashboard.html',counts=counts,notices=notices)

@app.route('/users',methods=['GET','POST'])
@roles('Administrator')
def users():
    c=connect()
    if request.method=='POST':
        role=request.form.get('role'); pwd=request.form.get('password',''); name=request.form.get('username','').strip()
        if role not in ROLES or not name or len(pwd)<8:flash('Provide username, valid role and password of at least 8 characters.','error')
        else:
            try:c.execute('INSERT INTO users(username,password_hash,role,student_id,teacher_id) VALUES(?,?,?,?,?)',(name,generate_password_hash(pwd),role,request.form.get('student_id') or None,request.form.get('teacher_id') or None));c.commit();flash('Account created.','success')
            except sqlite3.IntegrityError:flash('Username already exists or linked record is invalid.','error')
        c.close();return redirect(url_for('users'))
    rows=c.execute('SELECT * FROM users ORDER BY id DESC').fetchall(); students=c.execute('SELECT id,student_code,name FROM students').fetchall();teachers=c.execute('SELECT id,teacher_code,name FROM teachers').fetchall();c.close()
    return render_template('users.html',rows=rows,students=students,teachers=teachers)

@app.route('/users/<int:i>/toggle',methods=['POST'])
@roles('Administrator')
def toggle_user(i):
    c=connect();r=c.execute('SELECT * FROM users WHERE id=?',(i,)).fetchone()
    if r and r['username']!='admin':c.execute('UPDATE users SET status=? WHERE id=?',('Inactive' if r['status']=='Active' else 'Active',i));c.commit()
    c.close();return redirect(url_for('users'))

@app.route('/classes',methods=['GET','POST'])
@roles('Administrator')
def classes():
    c=connect()
    if request.method=='POST':
        try:c.execute('INSERT INTO classes(class_name,section) VALUES(?,?)',(request.form['class_name'].strip(),request.form.get('section','').strip()));c.commit();flash('Class added.','success')
        except sqlite3.IntegrityError:flash('Class/section already exists.','error')
        c.close();return redirect(url_for('classes'))
    rows=c.execute('SELECT * FROM classes ORDER BY class_name,section').fetchall();c.close();return render_template('classes.html',rows=rows)

@app.route('/students',methods=['GET','POST'])
@roles('Administrator')
def students():
    c=connect()
    if request.method=='POST':
        try:c.execute('INSERT INTO students(student_code,name,class_id,section,roll,dob,guardian_phone) VALUES(?,?,?,?,?,?,?)',(request.form['student_code'].strip(),request.form['name'].strip(),request.form.get('class_id') or None,request.form.get('section',''),request.form['roll'],request.form['dob'],request.form['guardian_phone']));c.commit();flash('Student saved.','success')
        except (sqlite3.IntegrityError,KeyError):flash('Check required fields and unique Student ID.','error')
        c.close();return redirect(url_for('students'))
    q=request.args.get('q','');rows=c.execute('SELECT s.*,c.class_name FROM students s LEFT JOIN classes c ON c.id=s.class_id WHERE s.name LIKE ? OR s.student_code LIKE ? ORDER BY s.id DESC',(f'%{q}%',f'%{q}%')).fetchall();cs=c.execute('SELECT * FROM classes').fetchall();c.close();return render_template('students.html',rows=rows,classes=cs,q=q)

@app.route('/students/<int:i>/toggle',methods=['POST'])
@roles('Administrator')
def student_toggle(i):
    c=connect();r=c.execute('SELECT status FROM students WHERE id=?',(i,)).fetchone()
    if r:c.execute('UPDATE students SET status=? WHERE id=?',('Inactive' if r['status']=='Active' else 'Active',i));c.commit()
    c.close();return redirect(url_for('students'))

@app.route('/teachers',methods=['GET','POST'])
@roles('Administrator')
def teachers():
    c=connect()
    if request.method=='POST':
        try:c.execute('INSERT INTO teachers(teacher_code,name,phone,email,subject,assigned_class_id) VALUES(?,?,?,?,?,?)',(request.form['teacher_code'],request.form['name'],request.form['phone'],request.form.get('email'),request.form['subject'],request.form.get('class_id') or None));c.commit();flash('Teacher saved.','success')
        except (sqlite3.IntegrityError,KeyError):flash('Check required fields and unique Teacher ID.','error')
        c.close();return redirect(url_for('teachers'))
    rows=c.execute('SELECT t.*,c.class_name FROM teachers t LEFT JOIN classes c ON c.id=t.assigned_class_id').fetchall();cs=c.execute('SELECT * FROM classes').fetchall();c.close();return render_template('teachers.html',rows=rows,classes=cs)

@app.route('/attendance',methods=['GET','POST'])
@roles('Administrator','Teacher')
def attendance():
    u=user();c=connect();tid=u['teacher_id'];assigned=None
    if u['role']=='Teacher':
        tr=c.execute('SELECT assigned_class_id FROM teachers WHERE id=?',(tid,)).fetchone();assigned=tr['assigned_class_id'] if tr else None
    if request.method=='POST':
        cid=int(request.form['class_id']);dt=request.form['attendance_date']
        if u['role']=='Teacher' and cid!=assigned:c.close();abort(403)
        teacher_id=tid if u['role']=='Teacher' else request.form.get('teacher_id')
        if not teacher_id:c.close();flash('Select the teacher responsible.','error');return redirect(url_for('attendance'))
        try:
            for s in c.execute("SELECT id FROM students WHERE class_id=? AND status='Active'",(cid,)).fetchall():
                st=request.form.get('s'+str(s['id']))
                if st in ('Present','Absent'):
                    c.execute('INSERT INTO attendance(student_id,class_id,attendance_date,status,teacher_id) VALUES(?,?,?,?,?) ON CONFLICT(student_id,attendance_date) DO UPDATE SET class_id=excluded.class_id,status=excluded.status,teacher_id=excluded.teacher_id',(s['id'],cid,dt,st,teacher_id))
            c.commit();flash('Attendance saved.','success')
        except sqlite3.IntegrityError:c.rollback();flash('Could not save attendance; check teacher assignment.','error')
        c.close();return redirect(url_for('attendance',class_id=cid,dt=dt))
    cs=c.execute('SELECT * FROM classes '+('WHERE id=?' if assigned else ''),(assigned,) if assigned else ()).fetchall();cid=request.args.get('class_id') or (str(assigned) if assigned else '');dt=request.args.get('dt') or date.today().isoformat()
    ss=c.execute('SELECT * FROM students WHERE class_id=? AND status="Active" ORDER BY roll',(cid,)).fetchall() if cid else []
    old={r['student_id']:r['status'] for r in c.execute('SELECT student_id,status FROM attendance WHERE class_id=? AND attendance_date=?',(cid,dt)).fetchall()} if cid else {}
    ts=c.execute("SELECT id,name FROM teachers WHERE status='Active'").fetchall();history=c.execute('SELECT a.*,s.name student_name,s.student_code FROM attendance a JOIN students s ON s.id=a.student_id ORDER BY attendance_date DESC LIMIT 30').fetchall();c.close()
    return render_template('attendance.html',classes=cs,students=ss,old=old,teachers=ts,cid=cid,dt=dt,history=history)

@app.route('/fees',methods=['GET','POST'])
@roles('Administrator')
def fees():
    c=connect()
    if request.method=='POST':
        try:
            amt=float(request.form['amount'])
            if amt<=0:raise ValueError()
            c.execute('INSERT INTO fees(student_id,fee_type,amount,payment_date,status) VALUES(?,?,?,?,?)',(request.form['student_id'],request.form['fee_type'],amt,request.form['payment_date'],request.form['status']));c.commit();flash('Fee record saved.','success')
        except (ValueError,KeyError,sqlite3.IntegrityError):flash('Enter valid student, fee type, positive amount, date and status.','error')
        c.close();return redirect(url_for('fees'))
    rows=c.execute('SELECT f.*,s.name,s.student_code FROM fees f JOIN students s ON s.id=f.student_id ORDER BY payment_date DESC').fetchall();ss=c.execute('SELECT * FROM students WHERE status="Active"').fetchall();summary=c.execute('SELECT status,SUM(amount) total FROM fees GROUP BY status').fetchall();c.close();return render_template('fees.html',rows=rows,students=ss,summary=summary)

@app.route('/exams',methods=['GET','POST'])
@roles('Administrator')
def exams():
    c=connect()
    if request.method=='POST':
        c.execute('INSERT INTO examinations(exam_name,exam_date,class_id) VALUES(?,?,?)',(request.form['exam_name'],request.form['exam_date'],request.form['class_id']));c.commit();c.close();return redirect(url_for('exams'))
    rows=c.execute('SELECT e.*,c.class_name,c.section FROM examinations e JOIN classes c ON c.id=e.class_id ORDER BY exam_date DESC').fetchall();cs=c.execute('SELECT * FROM classes').fetchall();c.close();return render_template('exams.html',rows=rows,classes=cs)

@app.route('/marks/<int:eid>',methods=['GET','POST'])
@roles('Administrator','Teacher')
def marks(eid):
    c=connect();e=c.execute('SELECT * FROM examinations WHERE id=?',(eid,)).fetchone()
    if not e:c.close();abort(404)
    u=user()
    if u['role']=='Teacher':
        t=c.execute('SELECT assigned_class_id FROM teachers WHERE id=?',(u['teacher_id'],)).fetchone()
        if not t or t['assigned_class_id']!=e['class_id']:c.close();abort(403)
    if request.method=='POST':
        subject=request.form['subject'].strip();maximum=float(request.form['maximum'])
        try:
            if maximum<=0 or not subject:raise ValueError()
            for s in c.execute('SELECT id FROM students WHERE class_id=? AND status="Active"',(e['class_id'],)).fetchall():
                raw=request.form.get('m'+str(s['id']),'').strip()
                if raw:
                    val=float(raw)
                    if val<0 or val>maximum:raise ValueError()
                    c.execute('INSERT INTO marks(exam_id,student_id,subject,obtained,maximum) VALUES(?,?,?,?,?) ON CONFLICT(exam_id,student_id,subject) DO UPDATE SET obtained=excluded.obtained,maximum=excluded.maximum',(eid,s['id'],subject,val,maximum))
            c.commit();flash('Marks saved.','success')
        except (ValueError,sqlite3.IntegrityError):c.rollback();flash('Invalid marks; values must be between zero and maximum marks.','error')
        c.close();return redirect(url_for('marks',eid=eid))
    ss=c.execute('SELECT * FROM students WHERE class_id=? AND status="Active" ORDER BY roll',(e['class_id'],)).fetchall();saved=c.execute('SELECT * FROM marks WHERE exam_id=?',(eid,)).fetchall();c.close();return render_template('marks.html',exam=e,students=ss,saved=saved)

@app.route('/results')
@login_required
def results():
    u=user();c=connect();sql='SELECT m.*,s.name,s.student_code,e.exam_name,e.exam_date FROM marks m JOIN students s ON s.id=m.student_id JOIN examinations e ON e.id=m.exam_id';args=[]
    if u['role'] in ('Student','Guardian'):sql+=' WHERE m.student_id=?';args=[u['student_id']]
    elif u['role']=='Teacher':
        t=c.execute('SELECT assigned_class_id FROM teachers WHERE id=?',(u['teacher_id'],)).fetchone();sql+=' WHERE s.class_id=?';args=[t['assigned_class_id'] if t else -1]
    rows=c.execute(sql+' ORDER BY e.exam_date DESC,s.name',args).fetchall();c.close();return render_template('results.html',rows=rows)

@app.route('/notices',methods=['GET','POST'])
@login_required
def notices():
    u=user();c=connect()
    if request.method=='POST':
        if u['role']!='Administrator':c.close();abort(403)
        c.execute('INSERT INTO notices(title,message,publish_date,target,status) VALUES(?,?,?,?,?)',(request.form['title'],request.form['message'],request.form.get('publish_date') or date.today().isoformat(),request.form['target'],request.form['status']));c.commit();c.close();return redirect(url_for('notices'))
    if u['role']=='Administrator':rows=c.execute('SELECT * FROM notices ORDER BY publish_date DESC,id DESC').fetchall()
    else:rows=c.execute("SELECT * FROM notices WHERE status='Published' AND (target='All' OR target=?) ORDER BY publish_date DESC,id DESC",(u['role'],)).fetchall()
    c.close();return render_template('notices.html',rows=rows,is_admin=u['role']=='Administrator')

@app.route('/notices/<int:i>/toggle',methods=['POST'])
@roles('Administrator')
def notice_toggle(i):
    c=connect();r=c.execute('SELECT status FROM notices WHERE id=?',(i,)).fetchone()
    if r:c.execute('UPDATE notices SET status=? WHERE id=?',('Draft' if r['status']=='Published' else 'Published',i));c.commit()
    c.close();return redirect(url_for('notices'))

@app.route('/notices/<int:i>/delete',methods=['POST'])
@roles('Administrator')
def notice_delete(i):
    c=connect();c.execute('DELETE FROM notices WHERE id=?',(i,));c.commit();c.close();return redirect(url_for('notices'))

@app.route('/profile')
@roles('Student','Guardian')
def profile():
    u=user();c=connect();s=c.execute('SELECT s.*,c.class_name FROM students s LEFT JOIN classes c ON c.id=s.class_id WHERE s.id=?',(u['student_id'],)).fetchone();fees=c.execute('SELECT * FROM fees WHERE student_id=?',(u['student_id'],)).fetchall();att=c.execute('SELECT * FROM attendance WHERE student_id=? ORDER BY attendance_date DESC LIMIT 30',(u['student_id'],)).fetchall();c.close();return render_template('profile.html',student=s,fees=fees,attendance=att)

@app.route('/backup')
@roles('Administrator')
def backup():
    with open(DB,'rb') as f:data=f.read()
    return send_file(BytesIO(data),as_attachment=True,download_name='ssms-backup-'+date.today().isoformat()+'.db',mimetype='application/octet-stream')

@app.errorhandler(403)
def forbidden(e):return render_template('error.html',code=403,message='You do not have permission to access this page.'),403
@app.errorhandler(404)
def missing(e):return render_template('error.html',code=404,message='The requested page was not found.'),404

if __name__=='__main__':
    init_db();app.run(debug=True)
