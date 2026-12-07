import os, random
from datetime import datetime, timedelta
import numpy as np
import pandas as pd

SEED=42
random.seed(SEED); np.random.seed(SEED)
BASE=os.path.dirname(os.path.abspath(__file__)); DATA=os.path.join(BASE,'data'); os.makedirs(DATA,exist_ok=True)

CAT={
'Hardware':(['Hardware','Windows','Troubleshooting'],['laptop overheating','monitor not detected','keyboard stops working','desktop will not boot'],['Reconnected or replaced the faulty hardware and verified device health.']),
'Software':(['Software Installation','Windows','Troubleshooting'],['application crashes on launch','software installation fails','application is very slow','update fails repeatedly'],['Repaired the installation, cleared cached files, and applied the latest supported update.']),
'Network':(['Networking','VPN','DNS'],['VPN authentication fails','internet connection drops','DNS lookup fails','cannot reach internal server'],['Reset network settings, verified DNS and VPN credentials, then restored connectivity.']),
'Security':(['Cybersecurity','Authentication','Windows'],['account shows suspicious login','endpoint security alert','access blocked by security policy','possible malware detected'],['Validated the alert, updated security controls, and completed endpoint remediation.']),
'Database':(['Database','SQL','Troubleshooting'],['database query times out','cannot connect to database','SQL report returns error','database service is unavailable'],['Validated connectivity and permissions, optimized the query, and restarted the affected database service.']),
'Email':(['Email','Microsoft 365','Authentication'],['email is not syncing','cannot send email','mailbox login fails','messages are stuck in outbox'],['Reauthenticated the mailbox, refreshed the profile, and verified mail flow.']),
'Account':(['Active Directory','Authentication','Password Management'],['password reset does not work','account is locked','cannot sign in to company portal','multi factor authentication fails'],['Reset credentials, unlocked the account, and verified authentication settings.']),
'Cloud':(['Cloud','AWS','Azure'],['cloud virtual machine unavailable','AWS console access denied','Azure deployment fails','cloud storage permission error'],['Corrected cloud permissions and configuration, then validated the affected resource.'])}
PRIOR=['Low','Medium','High','Critical']; PMULT={'Low':1.25,'Medium':1.0,'High':0.75,'Critical':0.5}
base_hours={'Hardware':18,'Software':14,'Network':12,'Security':9,'Database':16,'Email':8,'Account':6,'Cloud':15}

skills=sorted(set(s for v in CAT.values() for s in v[0]))
# ensure coverage plus cross-skilled agents
agents=[]
for i in range(1,31):
    primary=random.choice(list(CAT)); sk=set(random.sample(CAT[primary][0],k=2))
    while len(sk)<random.randint(4,7): sk.add(random.choice(skills))
    exp=random.randint(1,10); cap=random.randint(6,12); load=random.randint(0,cap-1)
    agents.append({'Agent_ID':f'A{i:03d}','Agent_Name':f'Agent {i:02d}','Skills':', '.join(sorted(sk)),
        'Experience_Years':exp,'Availability_Status':'Available' if random.random()>.12 else 'Busy',
        'Current_Open_Tickets':load,'Maximum_Capacity':cap,'Total_Tickets_Resolved':random.randint(80,650),
        'Resolution_Success_Rate':round(random.uniform(.78,.98),3),'Customer_Satisfaction_Avg':round(random.uniform(3.5,4.9),2),
        'Average_Resolution_Time':round(random.uniform(7,22),1)})
adf=pd.DataFrame(agents); adf.to_csv(os.path.join(DATA,'agents.csv'),index=False)

rows=[]; start=datetime.now()-timedelta(days=365)
for i in range(1,1801):
    cat=random.choice(list(CAT)); req=random.sample(CAT[cat][0],k=random.randint(1,len(CAT[cat][0])))
    issue=random.choice(CAT[cat][1]); pr=random.choices(PRIOR,[.25,.42,.25,.08])[0]
    created=start+timedelta(minutes=random.randint(0,365*24*60))
    candidates=[]
    for _,a in adf.iterrows():
        aset=set(x.strip() for x in a.Skills.split(',')); overlap=len(aset&set(req))/len(req)
        candidates.append((overlap+random.random()*.2,a))
    agent=max(candidates,key=lambda x:x[0])[1]
    raw=max(1,np.random.lognormal(np.log(base_hours[cat]*PMULT[pr]),.45)); resolved=created+timedelta(hours=float(raw))
    reopen_prob=.06 + (.08 if raw>base_hours[cat]*1.5 else 0)+(.06 if cat in ['Network','Software','Database'] else 0)
    reopened=random.random()<min(reopen_prob,.3); sat=int(np.clip(round(5-raw/(base_hours[cat]*1.3)+np.random.normal(.7,.8)),1,5))
    status=random.choices(['Resolved','Closed','Open','In Progress','Reopened'],[.52,.28,.07,.09,.04])[0]
    if status in ['Open','In Progress']: resolved_dt=''; resolution=''; rh=''
    else: resolved_dt=resolved.strftime('%Y-%m-%d %H:%M:%S'); resolution=CAT[cat][2][0]; rh=round(raw,2)
    desc=f"User reports that {issue}. The issue affects normal work and requires {', '.join(req).lower()} knowledge to investigate."
    rows.append({'Ticket_ID':f'T{i:05d}','Title':issue.title(),'Description':desc,'Category':cat,'Priority':pr,
        'Required_Skills':', '.join(req),'Created_Date':created.strftime('%Y-%m-%d %H:%M:%S'),'Assigned_Date':(created+timedelta(minutes=random.randint(5,90))).strftime('%Y-%m-%d %H:%M:%S'),
        'Resolved_Date':resolved_dt,'Status':status,'Assigned_Agent_ID':agent.Agent_ID,'Resolution_Time_Hours':rh,
        'Reopened':int(reopened or status=='Reopened'),'Customer_Satisfaction':sat,'Resolution_Text':resolution})
pd.DataFrame(rows).to_csv(os.path.join(DATA,'tickets.csv'),index=False)
print('Generated',len(rows),'tickets and',len(agents),'agents')
