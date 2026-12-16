import numpy as np
from sklearn.ensemble import RandomForestClassifier, IsolationForest
from sklearn.model_selection import train_test_split
from sklearn.metrics import accuracy_score, precision_score, recall_score, f1_score
from sklearn.pipeline import make_pipeline
from sklearn.impute import SimpleImputer
from sklearn.preprocessing import StandardScaler
from sklearn.linear_model import LogisticRegression
FEATURES=["temperature","vibration","pressure","current","rpm"]
def synthetic_training_data(n=1800, seed=42):
    rng=np.random.default_rng(seed)
    X=np.column_stack([rng.normal(68,12,n),rng.normal(3.2,1.1,n),rng.normal(6,1.2,n),rng.normal(12,2.4,n),rng.normal(1450,100,n)])
    risk=(X[:,0]>85)*1.2+(X[:,1]>5.3)*1.5+(X[:,2]<3.4)*.8+(X[:,3]>16)*.9+(X[:,4]<1200)*.6+rng.normal(0,.35,n)
    y=(risk>2.1).astype(int)
    return X,y
class PredictionService:
    def __init__(self):
        X,y=synthetic_training_data(); a,b,c,d=train_test_split(X,y,test_size=.25,random_state=42,stratify=y)
        self.model=make_pipeline(SimpleImputer(),StandardScaler(),RandomForestClassifier(n_estimators=180,max_depth=8,class_weight="balanced",random_state=42))
        self.model.fit(a,c); p=self.model.predict(b)
        self.metrics={"accuracy":accuracy_score(d,p),"precision":precision_score(d,p,zero_division=0),"recall":recall_score(d,p,zero_division=0),"f1":f1_score(d,p,zero_division=0)}
        self.anomaly=make_pipeline(SimpleImputer(),StandardScaler(),IsolationForest(contamination=.06,random_state=42))
        self.anomaly.fit(X)
    def predict(self, values):
        arr=np.array([[values.get(k,np.nan) for k in FEATURES]],dtype=float)
        risk=float(self.model.predict_proba(arr)[0][1])
        return risk, self.model
    def anomaly_score(self, values):
        arr=np.array([[values.get(k,np.nan) for k in FEATURES]],dtype=float)
        return float(-self.anomaly.decision_function(arr)[0]), int(self.anomaly.predict(arr)[0])
ml=PredictionService()
