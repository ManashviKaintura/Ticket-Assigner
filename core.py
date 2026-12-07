import os, json, sqlite3, joblib, re
from datetime import datetime
import numpy as np, pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
from werkzeug.security import generate_password_hash
BASE=os.path.dirname(os.path.dirname(os.path.abspath(__file__))); DB=os.path.join(BASE,'helpdesk.db')
SKILL_MAP={'Network':['VPN','Networking','DNS'],'Security':['Cybersecurity','Authentication'],'Database':['Database','SQL'],'Email':['Email','Microsoft 365','Authentication'],'Account':['Active Directory','Authentication','Password Management'],'Cloud':['Cloud','AWS','Azure'],'Hardware':['Hardware','Windows','Troubleshooting'],'Software':['Software Installation','Windows','Troubleshooting']}
KEYWORDS={'vpn':'VPN','network':'Networking','dns':'DNS','sql':'SQL','database':'Database','password':'Password Management','login':'Authentication','authentication':'Authentication','email':'Email','mailbox':'Microsoft 365','aws':'AWS','azure':'Azure','cloud':'Cloud','security':'Cybersecurity','hardware':'Hardware','windows':'Windows','software':'Software Installation'}
def conn(): c=sqlite3.connect(DB); c.row_factory=sqlite3.Row; return c
def init_db():
 c=conn();
 for name in ['tickets','agents']:
  if not c.execute("SELECT name FROM sqlite_master WHERE type='table' AND name=?",(name,)).fetchone():
   pd.read_csv(os.path.join(BASE,'data',name+'.csv')).to_sql(name,c,index=False,if_exists='replace')
 # Authentication tables and ticket ownership migration.
 c.execute('''CREATE TABLE IF NOT EXISTS users (user_id INTEGER PRIMARY KEY AUTOINCREMENT, full_name TEXT NOT NULL, email TEXT NOT NULL UNIQUE, password_hash TEXT NOT NULL, created_at TEXT NOT NULL, role TEXT NOT NULL DEFAULT 'user')''')
 ucols=[r[1] for r in c.execute('PRAGMA table_info(users)').fetchall()]
 if 'role' not in ucols: c.execute("ALTER TABLE users ADD COLUMN role TEXT NOT NULL DEFAULT 'user'")
 cols=[r[1] for r in c.execute('PRAGMA table_info(tickets)').fetchall()]
 if 'user_id' not in cols: c.execute('ALTER TABLE tickets ADD COLUMN user_id INTEGER')
 if 'assigned_by' not in cols: c.execute('ALTER TABLE tickets ADD COLUMN assigned_by INTEGER')
 acols=[r[1] for r in c.execute('PRAGMA table_info(agents)').fetchall()]
 if 'user_id' not in acols: c.execute('ALTER TABLE agents ADD COLUMN user_id INTEGER')
 c.execute('''CREATE TABLE IF NOT EXISTS assignment_history (assignment_id INTEGER PRIMARY KEY AUTOINCREMENT,ticket_id TEXT NOT NULL,agent_id TEXT NOT NULL,assigned_by INTEGER,assigned_at TEXT NOT NULL,assignment_type TEXT NOT NULL)''')
 c.execute('''CREATE TABLE IF NOT EXISTS ticket_recommendations (ticket_id TEXT NOT NULL, rank INTEGER NOT NULL, agent_id TEXT NOT NULL, score REAL NOT NULL, reason TEXT, created_at TEXT NOT NULL, PRIMARY KEY(ticket_id,rank))''')
 c.execute('CREATE INDEX IF NOT EXISTS idx_tickets_user_id ON tickets(user_id)')
 # Give every historical support agent a real login account linked to the SAME Agent_ID.
 # Example: A029 -> agent29@helpdesk.com. All seeded agent accounts use Agent@123.
 # This is idempotent: existing linked agent accounts are never replaced.
 agent_rows=c.execute('select Agent_ID,Agent_Name,user_id from agents order by Agent_ID').fetchall()
 for ar in agent_rows:
  if ar['user_id'] is not None:
   continue
  digits=''.join(ch for ch in str(ar['Agent_ID']) if ch.isdigit())
  login_num=str(int(digits)) if digits else str(ar['Agent_ID']).lower().replace(' ','')
  email=f'agent{login_num}@helpdesk.com'
  existing=c.execute('select user_id,role from users where email=?',(email,)).fetchone()
  if existing:
   uid=existing['user_id']
   c.execute("update users set role='agent' where user_id=?",(uid,))
  else:
   display_name=str(ar['Agent_Name'] or f'Agent {login_num}')
   c.execute('insert into users(full_name,email,password_hash,created_at,role) values(?,?,?,?,?)',
             (display_name,email,generate_password_hash('Agent@123'),datetime.now().strftime('%Y-%m-%d %H:%M:%S'),'agent'))
   uid=c.execute('select last_insert_rowid() id').fetchone()['id']
  c.execute('update agents set user_id=? where Agent_ID=?',(uid,ar['Agent_ID']))
 c.commit(); c.close()
def classify(title,desc):
 v=joblib.load(os.path.join(BASE,'models','tfidf_vectorizer.pkl')); m=joblib.load(os.path.join(BASE,'models','ticket_classifier.pkl')); x=v.transform([title+' '+desc]); probs=m.predict_proba(x)[0]; i=int(np.argmax(probs)); return m.classes_[i],float(probs[i])
def skills(text,cat):
 out=set(SKILL_MAP.get(cat,[])); low=text.lower()
 for k,v in KEYWORDS.items():
  if k in low: out.add(v)
 return sorted(out)
def recommend(title,desc,req,exclude=None):
 c=conn(); agents=pd.read_sql_query("select a.*,u.email from agents a join users u on a.user_id=u.user_id where a.user_id is not null and u.role='agent'",c); hist=pd.read_sql_query("select * from tickets where Status in ('Resolved','Closed')",c); c.close(); query=title+' '+desc; results=[]
 # Continuous ticket/skill similarity prevents ties caused by coarse set-overlap scoring.
 skill_docs=agents.Skills.fillna('').astype(str).tolist()+[' '.join(req)+' '+query]
 sx=TfidfVectorizer(token_pattern=r"(?u)\b[\w+.-]+\b").fit_transform(skill_docs)
 skill_sims=cosine_similarity(sx[-1],sx[:-1]).ravel()
 texts=(hist.Title.fillna('')+' '+hist.Description.fillna('')).tolist()+[query]
 tx=TfidfVectorizer(stop_words='english').fit_transform(texts); ticket_sims=cosine_similarity(tx[-1],tx[:-1]).ravel() if len(hist) else np.array([])
 # infer target category once so category-specific history can differentiate agents
 try: target_cat,_=classify(title,desc)
 except Exception: target_cat=''
 for pos,(_,a) in enumerate(agents.iterrows()):
  if exclude and str(a.Agent_ID)==str(exclude): continue
  aset=set(x.strip() for x in str(a.Skills).split(',') if x.strip()); rset=set(req)
  exact=len(aset&rset)/max(1,len(rset)); semantic=float(skill_sims[pos]); skill=0.65*exact+0.35*semantic
  idx=np.where(hist.Assigned_Agent_ID.astype(str).values==str(a.Agent_ID))[0] if len(hist) else np.array([],dtype=int)
  top_sim=sorted((float(ticket_sims[i]) for i in idx),reverse=True)[:8] if len(idx) else []
  simexp=(sum(top_sim)/len(top_sim)) if top_sim else 0.0
  ah=hist.iloc[idx] if len(idx) else hist.iloc[0:0]
  cat_hist=ah[ah.Category.astype(str)==str(target_cat)] if len(ah) else ah
  # Category expertise rewards demonstrated relevant history but saturates to avoid domination.
  cat_count=len(cat_hist); cat_expertise=min(cat_count/18.0,1.0)
  success=float(a.Resolution_Success_Rate); capacity=max(1,float(a.Maximum_Capacity)); load=float(a.Current_Open_Tickets)
  workload=max(0.0,1.0-load/capacity); availability=1.0 if a.Availability_Status=='Available' else 0.25; workload*=availability
  exp=min(float(a.Experience_Years)/10.0,1.0)
  score=.38*skill+.20*simexp+.15*cat_expertise+.12*success+.10*workload+.05*exp
  matched=sorted(aset&rset)
  reason=(f"Matches {len(matched)}/{len(rset)} required skills"+(f" ({', '.join(matched)})" if matched else '')+
          f"; {cat_count} resolved {target_cat or 'related'} tickets; {int(success*100)}% historical success; "
          f"workload {int(load)}/{int(capacity)}; {a.Availability_Status.lower()}.")
  results.append({'agent_id':a.Agent_ID,'name':a.Agent_Name,'score':round(score*100,1),'skills':a.Skills,
                  'workload':f"{int(load)}/{int(capacity)}",'category_experience':cat_count,'email':a.email,'reason':reason})
 return sorted(results,key=lambda x:(x['score'],x['category_experience']),reverse=True)[:3]

def similar(title,desc,n=5):
 c=conn(); df=pd.read_sql_query("select * from tickets where Status in ('Resolved','Closed') and Resolution_Text is not null and Resolution_Text!=''",c); c.close()
 if df.empty:return []
 query=(str(title)+' '+str(desc)).strip()
 docs=(df.Title.fillna('').astype(str)+' '+df.Description.fillna('').astype(str)).tolist()
 # Blend word n-grams (meaning) with character n-grams (wording/detail). This produces a
 # more discriminating, deterministic score than the old unigram-only comparison.
 word=TfidfVectorizer(stop_words='english',ngram_range=(1,2),sublinear_tf=True).fit_transform(docs+[query])
 char=TfidfVectorizer(analyzer='char_wb',ngram_range=(3,5),min_df=1,sublinear_tf=True).fit_transform(docs+[query])
 ws=cosine_similarity(word[-1],word[:-1]).ravel(); cs=cosine_similarity(char[-1],char[:-1]).ravel()
 scores=.70*ws+.30*cs
 # Return distinct historical cases rather than several near-duplicate templates.
 order=np.argsort(scores)[::-1]; out=[]; seen_titles=set(); seen_text=set()
 for i in order:
  row=df.iloc[int(i)]; title_key=re.sub(r'[^a-z0-9]+',' ',str(row.Title).lower()).strip()
  text_key=re.sub(r'[^a-z0-9]+',' ',(str(row.Title)+' '+str(row.Description)).lower()).strip()
  if title_key in seen_titles or text_key in seen_text: continue
  seen_titles.add(title_key); seen_text.add(text_key)
  out.append({'ticket_id':row.Ticket_ID,'title':row.Title,'similarity':round(float(scores[int(i)])*100,2),'resolution':row.Resolution_Text})
  if len(out)>=n: break
 return out

def expected_hours(category,priority):
 c=conn(); df=pd.read_sql_query("select Resolution_Time_Hours from tickets where Category=? and Priority=? and Resolution_Time_Hours is not null and Resolution_Time_Hours!=''",c,params=(category,priority)); c.close(); vals=pd.to_numeric(df.Resolution_Time_Hours,errors='coerce').dropna(); return round(float(vals.median()) if len(vals) else 16,1)
def risk(row):
 if row['Status'] in ('Resolved','Closed'): return 'Normal',0
 created=datetime.fromisoformat(str(row['Created_Date'])); openh=(datetime.now()-created).total_seconds()/3600; exp=expected_hours(row['Category'],row['Priority']); ratio=openh/max(exp,1); return ('At Risk' if ratio>1.5 else 'Needs Attention' if ratio>1 else 'Normal'),round(openh,1)
def confidence(recs):
 if not recs:return 'Low'
 top=recs[0]['score']; gap=top-(recs[1]['score'] if len(recs)>1 else 0)
 return 'High' if top>=75 and gap>=5 else 'Medium' if top>=55 else 'Low'

def get_agent_id(user_id):
 c=conn(); r=c.execute('select Agent_ID from agents where user_id=?',(user_id,)).fetchone(); c.close(); return r['Agent_ID'] if r else None
