import os, json, joblib, pandas as pd
from sklearn.model_selection import train_test_split
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score,precision_recall_fscore_support,confusion_matrix
BASE=os.path.dirname(os.path.abspath(__file__)); df=pd.read_csv(os.path.join(BASE,'data','tickets.csv'))
X=(df.Title.fillna('')+' '+df.Description.fillna('')); y=df.Category
Xtr,Xte,ytr,yte=train_test_split(X,y,test_size=.2,random_state=42,stratify=y)
vec=TfidfVectorizer(stop_words='english',ngram_range=(1,2),max_features=6000); A=vec.fit_transform(Xtr); B=vec.transform(Xte)
model=LogisticRegression(max_iter=1500,class_weight='balanced'); model.fit(A,ytr); pred=model.predict(B)
p,r,f,_=precision_recall_fscore_support(yte,pred,average='weighted',zero_division=0)
metrics={'accuracy':round(accuracy_score(yte,pred),4),'precision':round(p,4),'recall':round(r,4),'f1':round(f,4),'labels':list(model.classes_),'confusion_matrix':confusion_matrix(yte,pred,labels=model.classes_).tolist()}
os.makedirs(os.path.join(BASE,'models'),exist_ok=True); joblib.dump(vec,os.path.join(BASE,'models','tfidf_vectorizer.pkl')); joblib.dump(model,os.path.join(BASE,'models','ticket_classifier.pkl'))
with open(os.path.join(BASE,'models','metrics.json'),'w') as f: json.dump(metrics,f,indent=2)
print(metrics)
