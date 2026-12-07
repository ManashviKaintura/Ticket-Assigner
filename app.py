import os,json,sqlite3,re
from datetime import datetime
from functools import wraps
from flask import Flask,render_template,request,jsonify,redirect,url_for,session,flash
from werkzeug.security import generate_password_hash, check_password_hash
from services.core import *

BASE=os.path.dirname(os.path.abspath(__file__))
app=Flask(__name__)
app.secret_key=os.environ.get('FLASK_SECRET_KEY','dev-helpdesk-secret-change-me')
init_db()


def role_required(*roles):
 def deco(view):
  @wraps(view)
  def wrapped(*args,**kwargs):
   if not session.get('user_id'): return redirect(url_for('login',next=request.path))
   if session.get('role') not in roles:
    flash('You do not have permission to access that page.','error')
    return redirect(url_for('role_home'))
   return view(*args,**kwargs)
  return wrapped
 return deco

def login_required(view): return role_required('user','assigner','agent')(view)

@app.context_processor
def inject_user():
 return {'current_user': {'id':session.get('user_id'),'name':session.get('user_name'),'email':session.get('user_email'),'role':session.get('role')} if session.get('user_id') else None}

@app.route('/signup',methods=['GET','POST'])
def signup():
 if request.method=='POST':
  name=request.form.get('full_name','').strip(); email=request.form.get('email','').strip().lower(); password=request.form.get('password',''); confirm=request.form.get('confirm_password',''); role=request.form.get('role','user').strip(); agent_skills=request.form.get('agent_skills','').strip()
  if not name or not email or not password: flash('All fields are required.','error')
  elif role not in ('user','assigner','agent'): flash('Choose a valid account role.','error')
  elif not re.match(r'^[^@\s]+@[^@\s]+\.[^@\s]+$',email): flash('Enter a valid email address.','error')
  elif len(password)<6: flash('Password must be at least 6 characters.','error')
  elif password!=confirm: flash('Passwords do not match.','error')
  else:
   c=conn()
   if c.execute('select user_id from users where email=?',(email,)).fetchone(): c.close(); flash('An account with this email already exists.','error')
   else:
    c.execute('insert into users(full_name,email,password_hash,created_at,role) values(?,?,?,?,?)',(name,email,generate_password_hash(password),datetime.now().strftime('%Y-%m-%d %H:%M:%S'),role)); uid=c.execute('select last_insert_rowid() id').fetchone()['id']
    if role=='agent':
     # Create a real agent profile linked to this login. Skills can be edited later in SQLite/UI.
     next_num=c.execute("select count(*) n from agents").fetchone()['n']+1; aid=f'A{next_num:03d}'
     skills_value=agent_skills or 'Troubleshooting'
     c.execute('''insert into agents(Agent_ID,Agent_Name,Skills,Experience_Years,Availability_Status,Current_Open_Tickets,Maximum_Capacity,Total_Tickets_Resolved,Average_Resolution_Time,Resolution_Success_Rate,Customer_Satisfaction_Avg,user_id) values(?,?,?,?,?,?,?,?,?,?,?,?)''',(aid,name,skills_value,1,'Available',0,8,0,0,0.70,4.0,uid))
    c.commit(); c.close(); flash(f'{role.title()} account created. Please log in using the same role.','success'); return redirect(url_for('login'))
 return render_template('signup.html')

@app.route('/login',methods=['GET','POST'])
def login():
 if request.method=='POST':
  email=request.form.get('email','').strip().lower(); password=request.form.get('password',''); selected_role=request.form.get('role','').strip()
  if selected_role not in ('user','assigner','agent'):
   flash('Please choose how you want to enter the application.','error'); return render_template('login.html')
  c=conn(); u=c.execute('select * from users where email=?',(email,)).fetchone(); c.close()
  if u and check_password_hash(u['password_hash'],password) and u['role']==selected_role:
   session.clear(); session.update(user_id=u['user_id'],user_name=u['full_name'],user_email=u['email'],role=u['role']); return redirect(url_for('role_home'))
  if u and check_password_hash(u['password_hash'],password) and u['role']!=selected_role:
   flash(f"This account is registered as {u['role'].title()}. Choose the correct login role.",'error')
  else: flash('Invalid email or password.','error')
 return render_template('login.html')

@app.route('/logout')
def logout(): session.clear(); return redirect(url_for('login'))
@app.route('/go')
@login_required
def role_home():
 return redirect(url_for({'user':'user_dashboard','assigner':'assigner_dashboard','agent':'agent_dashboard'}[session['role']]))
@app.route('/')
def home(): return render_template('index.html')

# USER
@app.route('/user/dashboard')
@role_required('user')
def user_dashboard(): return render_template('user_dashboard.html')
@app.route('/my-dashboard')
@role_required('user')
def old_user_dashboard(): return redirect(url_for('user_dashboard'))
@app.route('/create')
@role_required('user')
def create(): return render_template('create_ticket.html')
@app.route('/my-tickets')
@role_required('user')
def my_tickets_page(): return render_template('my_tickets.html')
@app.route('/my-tickets/<tid>')
@role_required('user')
def my_ticket_detail(tid):
 c=conn(); r=c.execute('''select t.*,a.Agent_Name from tickets t left join agents a on t.Assigned_Agent_ID=a.Agent_ID where t.Ticket_ID=? and t.user_id=?''',(tid,session['user_id'])).fetchone(); c.close()
 if not r: flash('Ticket not found or you do not have permission to view it.','error'); return redirect(url_for('my_tickets_page'))
 d=dict(r); rs,h=risk(d); d.update(risk_status=rs,hours_open=h,expected_hours=expected_hours(d['Category'],d['Priority'])); return render_template('ticket_detail.html',ticket=d)
@app.route('/profile')
@login_required
def profile(): return render_template('profile.html')

# ASSIGNER
@app.route('/assigner/dashboard')
@role_required('assigner')
def assigner_dashboard(): return render_template('assigner_dashboard.html')
@app.route('/assigner/unassigned')
@role_required('assigner')
def unassigned_page(): return render_template('unassigned.html')
@app.route('/assigner/ticket/<tid>')
@role_required('assigner')
def assigner_ticket(tid): return render_template('assigner_ticket.html',ticket_id=tid)
@app.route('/dashboard')
@role_required('assigner')
def dash(): return render_template('dashboard.html')
@app.route('/tickets')
@role_required('assigner')
def tickets_page(): return render_template('tickets.html')
@app.route('/at-risk')
@role_required('assigner')
def risk_page(): return render_template('at_risk.html')
@app.route('/agents')
@role_required('assigner')
def agents_page(): return render_template('agents.html')
@app.route('/model')
@role_required('assigner')
def model_page(): return render_template('model.html')

# AGENT
@app.route('/agent/dashboard')
@role_required('agent')
def agent_dashboard(): return render_template('agent_dashboard.html')
@app.route('/agent/tickets')
@role_required('agent')
def agent_tickets_page(): return render_template('agent_tickets.html')
@app.route('/agent/ticket/<tid>')
@role_required('agent')
def agent_ticket_detail(tid): return render_template('agent_ticket.html',ticket_id=tid)

# APIs
@app.post('/api/analyze')
@role_required('user')
def analyze():
 d=request.get_json(); title=d.get('title','').strip(); desc=d.get('description','').strip()
 if not title or not desc:return jsonify(error='Title and description are required.'),400
 cat,p=classify(title,desc); req=skills(title+' '+desc,cat); recs=recommend(title,desc,req); sims=similar(title,desc,5)
 return jsonify(category=cat,category_confidence=round(p*100,1),required_skills=req,recommendations=recs,recommendation_confidence=confidence(recs),similar_tickets=sims,suggested_resolution=(sims[0]['resolution'] if sims else 'No sufficiently similar resolved ticket was found.'))

@app.post('/api/tickets')
@role_required('user')
def create_ticket():
 d=request.get_json(); title=d.get('title','').strip(); desc=d.get('description','').strip(); pr=d.get('priority','Medium')
 if not title or not desc:return jsonify(error='Title and description are required.'),400
 cat,_=classify(title,desc); req=skills(title+' '+desc,cat); recs=recommend(title,desc,req); c=conn(); n=c.execute('select count(*) n from tickets').fetchone()['n']+1; tid=f'NEW{n:05d}'; now=datetime.now().strftime('%Y-%m-%d %H:%M:%S')
 c.execute("insert into tickets (Ticket_ID,Title,Description,Category,Priority,Required_Skills,Created_Date,Assigned_Date,Resolved_Date,Status,Assigned_Agent_ID,Resolution_Time_Hours,Reopened,Customer_Satisfaction,Resolution_Text,user_id) values (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",(tid,title,desc,cat,pr,', '.join(req),now,'','','Waiting for Assignment','','',0,'','',session['user_id']))
 for rank,r in enumerate(recs,1): c.execute('insert or replace into ticket_recommendations(ticket_id,rank,agent_id,score,reason,created_at) values(?,?,?,?,?,?)',(tid,rank,r['agent_id'],r['score'],r['reason'],now))
 c.commit(); c.close(); return jsonify(ticket_id=tid,category=cat,required_skills=req,status='Waiting for Assignment'),201

@app.get('/api/my-tickets')
@role_required('user')
def my_tickets():
 c=conn(); rows=[dict(x) for x in c.execute('''select t.*,a.Agent_Name from tickets t left join agents a on t.Assigned_Agent_ID=a.Agent_ID where t.user_id=? order by t.Created_Date desc''',(session['user_id'],)).fetchall()]; c.close(); return jsonify(rows)
@app.get('/api/my-summary')
@role_required('user')
def my_summary():
 c=conn(); rows=[dict(x) for x in c.execute('''select t.*,a.Agent_Name from tickets t left join agents a on t.Assigned_Agent_ID=a.Agent_ID where t.user_id=? order by t.Created_Date desc''',(session['user_id'],)).fetchall()]; c.close()
 return jsonify(summary={'total':len(rows),'open':sum(r['Status'] in ('Open','Waiting for Assignment') for r in rows),'in_progress':sum(r['Status'] in ('Assigned','In Progress') for r in rows),'resolved':sum(r['Status'] in ('Resolved','Closed') for r in rows)},recent=rows[:6])

@app.get('/api/unassigned')
@role_required('assigner')
def unassigned():
 c=conn(); rows=[dict(x) for x in c.execute("select t.*,u.full_name requester from tickets t left join users u on t.user_id=u.user_id where t.Status in ('Waiting for Assignment','Open') and (t.Assigned_Agent_ID is null or t.Assigned_Agent_ID='') order by t.Created_Date desc limit 300").fetchall()]; c.close(); return jsonify(rows)
@app.get('/api/assigner/ticket/<tid>')
@role_required('assigner')
def assigner_ticket_api(tid):
 c=conn(); r=c.execute('select t.*,u.full_name requester,u.email requester_email from tickets t left join users u on t.user_id=u.user_id where t.Ticket_ID=?',(tid,)).fetchone(); c.close()
 if not r:return jsonify(error='Ticket not found'),404
 d=dict(r); req=[x.strip() for x in str(d['Required_Skills']).split(',') if x.strip()]; c=conn(); saved=c.execute('''select tr.rank,tr.agent_id,tr.score,tr.reason,a.Agent_Name name,a.Skills skills,a.Current_Open_Tickets,a.Maximum_Capacity,a.user_id,u.email from ticket_recommendations tr join agents a on a.Agent_ID=tr.agent_id join users u on u.user_id=a.user_id where tr.ticket_id=? and a.user_id is not null order by tr.rank''',(tid,)).fetchall(); c.close()
 # Old versions could store recommendations for historical agents with no login account.
 # If that happened, regenerate the Top 3 using only registered Support Agent accounts.
 if not saved:
  recs=recommend(d['Title'],d['Description'],req,d['Assigned_Agent_ID'] or None)
  c=conn(); c.execute('delete from ticket_recommendations where ticket_id=?',(tid,)); now=datetime.now().strftime('%Y-%m-%d %H:%M:%S')
  for rank,x in enumerate(recs,1): c.execute('insert or replace into ticket_recommendations(ticket_id,rank,agent_id,score,reason,created_at) values(?,?,?,?,?,?)',(tid,rank,x['agent_id'],x['score'],x['reason'],now))
  c.commit(); c.close()
 else:
  recs=[{'agent_id':x['agent_id'],'name':x['name'],'score':x['score'],'skills':x['skills'],'workload':f"{int(x['Current_Open_Tickets'])}/{int(x['Maximum_Capacity'])}",'category_experience':'Stored at submission','email':x['email'],'reason':x['reason']} for x in saved]
 sims=similar(d['Title'],d['Description'],3)
 return jsonify(ticket=d,recommendations=recs,confidence=confidence(recs),similar_tickets=sims,suggested_resolution=(sims[0]['resolution'] if sims else 'No similar solution found.'))
@app.post('/api/assign')
@role_required('assigner')
def assign():
 d=request.get_json(); tid=d.get('ticket_id'); aid=d.get('agent_id'); c=conn(); t=c.execute('select * from tickets where Ticket_ID=?',(tid,)).fetchone(); a=c.execute('select * from agents where Agent_ID=? and user_id is not null',(aid,)).fetchone()
 if not t or not a:c.close();return jsonify(error='Ticket or agent not found'),404
 allowed=c.execute('select 1 from ticket_recommendations where ticket_id=? and agent_id=?',(tid,aid)).fetchone()
 if not allowed and not t['Assigned_Agent_ID']:
  c.close(); return jsonify(error='Choose one of the AI Top 3 recommended agents for this ticket.'),400
 old=t['Assigned_Agent_ID']; now=datetime.now().strftime('%Y-%m-%d %H:%M:%S')
 if old and old!=aid: c.execute('update agents set Current_Open_Tickets=max(Current_Open_Tickets-1,0) where Agent_ID=?',(old,))
 if old!=aid: c.execute('update agents set Current_Open_Tickets=Current_Open_Tickets+1 where Agent_ID=?',(aid,))
 c.execute("update tickets set Assigned_Agent_ID=?,Assigned_Date=?,Status='Pending Agent Acceptance',assigned_by=? where Ticket_ID=?",(aid,now,session['user_id'],tid))
 c.execute('insert into assignment_history(ticket_id,agent_id,assigned_by,assigned_at,assignment_type) values(?,?,?,?,?)',(tid,aid,session['user_id'],now,'Reassignment' if old else 'Initial'))
 c.commit();c.close();return jsonify(ok=True)

@app.get('/api/agent/summary')
@role_required('agent')
def agent_summary():
 aid=session.get('agent_id') or get_agent_id(session['user_id']); session['agent_id']=aid
 c=conn(); rows=[dict(x) for x in c.execute('select * from tickets where Assigned_Agent_ID=? order by Created_Date desc',(aid,)).fetchall()]; c.close()
 return jsonify(agent_id=aid,summary={'assigned':sum(r['Status'] in ('Pending Agent Acceptance','Assigned') for r in rows),'in_progress':sum(r['Status']=='In Progress' for r in rows),'resolved':sum(r['Status'] in ('Resolved','Closed') for r in rows),'critical':sum(r['Priority']=='Critical' and r['Status'] not in ('Resolved','Closed') for r in rows)},recent=rows[:8])
@app.get('/api/agent/tickets')
@role_required('agent')
def agent_tickets():
 aid=session.get('agent_id') or get_agent_id(session['user_id']); c=conn(); rows=[dict(x) for x in c.execute('select * from tickets where Assigned_Agent_ID=? order by Created_Date desc',(aid,)).fetchall()]; c.close(); return jsonify(rows)
@app.get('/api/agent/ticket/<tid>')
@role_required('agent')
def agent_ticket_api(tid):
 aid=session.get('agent_id') or get_agent_id(session['user_id']); c=conn(); r=c.execute('select t.*,u.full_name requester from tickets t left join users u on t.user_id=u.user_id where t.Ticket_ID=? and t.Assigned_Agent_ID=?',(tid,aid)).fetchone(); c.close()
 if not r:return jsonify(error='Ticket not found or not assigned to you'),404
 d=dict(r); sims=similar(d['Title'],d['Description'],3); return jsonify(ticket=d,similar_tickets=sims,suggested_resolution=(sims[0]['resolution'] if sims else 'No similar solution found.'))
@app.post('/api/agent/accept/<tid>')
@role_required('agent')
def accept_ticket(tid):
 aid=session.get('agent_id') or get_agent_id(session['user_id']); c=conn(); cur=c.execute("update tickets set Status='Assigned' where Ticket_ID=? and Assigned_Agent_ID=? and Status='Pending Agent Acceptance'",(tid,aid)); c.commit(); c.close(); return (jsonify(ok=True) if cur.rowcount else (jsonify(error='Ticket cannot be accepted'),400))

@app.post('/api/agent/start/<tid>')
@role_required('agent')
def start_ticket(tid):
 aid=session.get('agent_id') or get_agent_id(session['user_id']); c=conn(); cur=c.execute("update tickets set Status='In Progress' where Ticket_ID=? and Assigned_Agent_ID=? and Status in ('Pending Agent Acceptance','Assigned')",(tid,aid)); c.commit(); c.close(); return (jsonify(ok=True) if cur.rowcount else (jsonify(error='Ticket cannot be started'),400))
@app.post('/api/agent/resolve/<tid>')
@role_required('agent')
def agent_resolve(tid):
 aid=session.get('agent_id') or get_agent_id(session['user_id']); d=request.get_json(); resolution=d.get('resolution','').strip()
 if not resolution:return jsonify(error='Resolution notes are required.'),400
 c=conn(); r=c.execute('select * from tickets where Ticket_ID=? and Assigned_Agent_ID=?',(tid,aid)).fetchone()
 if not r:c.close();return jsonify(error='Ticket not found or not assigned to you'),404
 now=datetime.now(); hours=round((now-datetime.fromisoformat(r['Created_Date'])).total_seconds()/3600,2); c.execute("update tickets set Status='Resolved',Resolved_Date=?,Resolution_Time_Hours=?,Resolution_Text=? where Ticket_ID=?",(now.strftime('%Y-%m-%d %H:%M:%S'),hours,resolution,tid)); c.execute('update agents set Current_Open_Tickets=max(Current_Open_Tickets-1,0),Total_Tickets_Resolved=Total_Tickets_Resolved+1 where Agent_ID=?',(aid,)); c.commit();c.close();return jsonify(ok=True)

@app.get('/api/tickets')
@role_required('assigner')
def list_tickets():
 c=conn(); rows=[dict(x) for x in c.execute('select * from tickets order by Created_Date desc limit 500').fetchall()]; c.close(); return jsonify(rows)
@app.get('/api/agents')
@role_required('assigner')
def list_agents():
 c=conn(); r=[dict(x) for x in c.execute('select * from agents order by Agent_Name').fetchall()]; c.close(); return jsonify(r)
@app.get('/api/at-risk')
@role_required('assigner')
def at_risk():
 c=conn(); rows=[dict(x) for x in c.execute("select * from tickets where Status not in ('Resolved','Closed')").fetchall()]; c.close(); out=[]
 for r in rows:
  rs,h=risk(r)
  if rs!='Normal': r.update(risk_status=rs,hours_open=h,expected_hours=expected_hours(r['Category'],r['Priority'])); out.append(r)
 return jsonify(sorted(out,key=lambda x:x['hours_open'],reverse=True))
@app.post('/api/reassign/<tid>')
@role_required('assigner')
def reassign(tid):
 c=conn(); r=c.execute('select * from tickets where Ticket_ID=?',(tid,)).fetchone(); c.close()
 if not r:return jsonify(error='Ticket not found'),404
 d=dict(r); req=[x.strip() for x in d['Required_Skills'].split(',') if x.strip()]; recs=recommend(d['Title'],d['Description'],req,d['Assigned_Agent_ID']); return jsonify(recommendations=recs,confidence=confidence(recs))
@app.get('/api/dashboard')
@role_required('assigner')
def dashboard():
 c=conn(); df=pd.read_sql_query('select * from tickets',c); agents=pd.read_sql_query('select * from agents',c); c.close(); resolved=pd.to_numeric(df.Resolution_Time_Hours,errors='coerce'); risk_count=0
 for _,r in df[~df.Status.isin(['Resolved','Closed'])].iterrows(): risk_count+=risk(r.to_dict())[0]=='At Risk'
 def counts(col):return df[col].fillna('Unknown').value_counts().to_dict()
 skill_demand={}
 for s in df.Required_Skills.fillna(''):
  for x in [z.strip() for z in s.split(',') if z.strip()]:skill_demand[x]=skill_demand.get(x,0)+1
 coverage={}
 for s in agents.Skills.fillna(''):
  for x in [z.strip() for z in s.split(',') if z.strip()]:coverage[x]=coverage.get(x,0)+1
 gaps=sorted([{'skill':k,'demand':v,'agents':coverage.get(k,0)} for k,v in skill_demand.items()],key=lambda x:x['demand']/max(x['agents'],1),reverse=True)[:6]
 return jsonify(summary={'total':len(df),'open':int(df.Status.isin(['Open','Waiting for Assignment']).sum()),'in_progress':int(df.Status.isin(['In Progress','Assigned']).sum()),'resolved':int(df.Status.isin(['Resolved','Closed']).sum()),'at_risk':risk_count,'critical':int((df.Priority=='Critical').sum()),'avg_resolution':round(float(resolved.mean()),1)},category=counts('Category'),priority=counts('Priority'),status=counts('Status'),workload={r.Agent_Name:int(r.Current_Open_Tickets) for _,r in agents.iterrows()},skill_gaps=gaps)
@app.get('/api/model-metrics')
@role_required('assigner')
def metrics():
 with open(os.path.join(BASE,'models','metrics.json')) as f:return jsonify(json.load(f))

if __name__=='__main__': app.run(debug=True)
