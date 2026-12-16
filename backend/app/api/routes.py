from fastapi import APIRouter, Depends, HTTPException, UploadFile, File
from sqlalchemy.orm import Session
from sqlalchemy import desc, func
from datetime import datetime, timezone
import pandas as pd, io
from app.db.session import get_db
from app.models.entities import *
from app.schemas.api import *
from app.core.security import *
from app.services.ml import ml, FEATURES
router=APIRouter(prefix="/api")
@router.post('/auth/register')
def register(data:RegisterIn,db:Session=Depends(get_db)):
    if db.query(User).filter_by(email=data.email).first(): raise HTTPException(409,"Email already registered")
    user=User(email=data.email,password_hash=hash_password(data.password),role="admin" if db.query(User).count()==0 else "engineer"); db.add(user); db.commit(); db.refresh(user)
    return {"access_token":token_for(user),"token_type":"bearer","user":{"id":user.id,"email":user.email,"role":user.role}}
@router.post('/auth/login')
def login(data:LoginIn,db:Session=Depends(get_db)):
    u=db.query(User).filter_by(email=data.email).first()
    if not u or not verify_password(data.password,u.password_hash): raise HTTPException(401,"Incorrect email or password")
    return {"access_token":token_for(u),"token_type":"bearer","user":{"id":u.id,"email":u.email,"role":u.role}}
@router.get('/auth/me')
def me(u=Depends(current_user)): return {"id":u.id,"email":u.email,"role":u.role}
@router.get('/health')
def health(): return {"status":"ok","service":"predictiveops-api"}
@router.get('/dashboard')
def dashboard(db:Session=Depends(get_db),u=Depends(current_user)):
    total=db.query(Equipment).count(); online=db.query(Equipment).filter_by(status="online").count(); active=db.query(MaintenanceTask).filter(MaintenanceTask.status!="completed").count()
    return {"total_equipment":total,"online_equipment":online,"active_alerts":db.query(Anomaly).count(),"open_maintenance":active,"predictions":db.query(Prediction).count(),"anomalies":db.query(Anomaly).count(),"recent_predictions":[{"id":p.id,"equipment_id":p.equipment_id,"risk":p.risk,"label":p.label,"created_at":p.created_at} for p in db.query(Prediction).order_by(desc(Prediction.created_at)).limit(8)]}
@router.get('/equipment')
def equipment(db:Session=Depends(get_db),u=Depends(current_user)):
    out=[]
    for e in db.query(Equipment).all():
        p=db.query(Prediction).filter_by(equipment_id=e.id).order_by(desc(Prediction.created_at)).first()
        out.append({"id":e.id,"equipment_code":e.equipment_code,"name":e.name,"category":e.category,"location":e.location,"manufacturer":e.manufacturer,"operating_hours":e.operating_hours,"status":e.status,"sensor_count":len(e.sensors),"risk":p.risk if p else None,"health":round(max(0,100-(p.risk*65 if p else 0)),1) if p else None})
    return out
@router.post('/equipment')
def add_equipment(data:EquipmentIn,db:Session=Depends(get_db),u=Depends(current_user)):
    if db.query(Equipment).filter_by(equipment_code=data.equipment_code).first(): raise HTTPException(409,"Equipment code already exists")
    e=Equipment(**data.model_dump()); db.add(e); db.commit(); db.refresh(e); return {"id":e.id,"equipment_code":e.equipment_code}
@router.get('/equipment/{eid}')
def equipment_detail(eid:int,db:Session=Depends(get_db),u=Depends(current_user)):
    e=db.get(Equipment,eid)
    if not e: raise HTTPException(404,"Equipment not found")
    return {"id":e.id,"equipment_code":e.equipment_code,"name":e.name,"category":e.category,"location":e.location,"status":e.status,"sensors":[{"id":s.id,"name":s.name,"sensor_type":s.sensor_type,"unit":s.unit} for s in e.sensors]}
@router.post('/equipment/{eid}/sensors')
def add_sensor(eid:int,data:SensorIn,db:Session=Depends(get_db),u=Depends(current_user)):
    if not db.get(Equipment,eid): raise HTTPException(404,"Equipment not found")
    s=Sensor(equipment_id=eid,**data.model_dump()); db.add(s); db.commit(); db.refresh(s); return {"id":s.id}
@router.post('/readings')
def add_reading(data:ReadingIn,db:Session=Depends(get_db),u=Depends(current_user)):
    if not db.get(Equipment,data.equipment_id): raise HTTPException(404,"Equipment not found")
    sensor=db.query(Sensor).filter_by(equipment_id=data.equipment_id,name=data.sensor_name).first()
    quality="valid"
    if sensor and ((sensor.min_value is not None and data.value<sensor.min_value) or (sensor.max_value is not None and data.value>sensor.max_value)): quality="out_of_range"
    r=Reading(**data.model_dump(exclude={"timestamp"}),timestamp=data.timestamp or datetime.now(timezone.utc),quality=quality); db.add(r); db.commit(); db.refresh(r); return {"id":r.id,"quality":r.quality}
@router.get('/readings')
def readings(equipment_id:int,limit:int=300,db:Session=Depends(get_db),u=Depends(current_user)):
    rows=db.query(Reading).filter_by(equipment_id=equipment_id).order_by(desc(Reading.timestamp)).limit(min(limit,2000)).all()
    return [{"id":r.id,"sensor_name":r.sensor_name,"value":r.value,"unit":r.unit,"timestamp":r.timestamp,"quality":r.quality,"source":r.source} for r in reversed(rows)]
@router.post('/ingestion/upload')
def upload(file:UploadFile=File(...),equipment_id:int=0,db:Session=Depends(get_db),u=Depends(current_user)):
    if not db.get(Equipment,equipment_id): raise HTTPException(404,"Equipment not found")
    if not file.filename.lower().endswith(('.csv','.xlsx')): raise HTTPException(400,"Upload a CSV or XLSX file")
    raw=file.file.read(); df=pd.read_excel(io.BytesIO(raw)) if file.filename.lower().endswith('.xlsx') else pd.read_csv(io.BytesIO(raw))
    required={"timestamp","sensor_name","value"}
    if not required.issubset(df.columns): raise HTTPException(400,"Required columns: timestamp, sensor_name, value")
    inserted=0; rejected=0
    for row in df.to_dict('records'):
        try:
            ts=pd.to_datetime(row['timestamp'],utc=True).to_pydatetime(); val=float(row['value'])
            if not pd.notna(val): raise ValueError()
            db.add(Reading(equipment_id=equipment_id,sensor_name=str(row['sensor_name']),value=val,unit=str(row.get('unit','')),timestamp=ts,source='upload')); inserted+=1
        except Exception: rejected+=1
    db.commit(); return {"inserted":inserted,"rejected":rejected,"data_quality":{"rows":len(df),"valid":inserted,"rejected":rejected}}
@router.post('/equipment/{eid}/predict')
def predict(eid:int,db:Session=Depends(get_db),u=Depends(current_user)):
    e=db.get(Equipment,eid)
    if not e: raise HTTPException(404,"Equipment not found")
    vals={k:None for k in FEATURES}; mapping={"temperature":"temperature","vibration":"vibration","pressure":"pressure","current":"current","rpm":"rpm"}
    for sensor in mapping:
        r=db.query(Reading).filter(Reading.equipment_id==eid,func.lower(Reading.sensor_name).contains(sensor)).order_by(desc(Reading.timestamp)).first()
        if r: vals[sensor]=r.value
    defaults={"temperature":68,"vibration":3.2,"pressure":6,"current":12,"rpm":1450}
    used={k:(vals[k] if vals[k] is not None else defaults[k]) for k in FEATURES}
    risk,_=ml.predict(used); label="failure risk elevated" if risk>=.65 else "monitor" if risk>=.35 else "normal"
    why=sorted(used.items(),key=lambda kv:abs(kv[1]-defaults[kv[0]])/max(abs(defaults[kv[0]]),1),reverse=True)[:3]
    explanation="Largest deviations from synthetic training reference: "+", ".join(f"{k}={v:g}" for k,v in why)+". These are model signals, not causal diagnoses."
    p=Prediction(equipment_id=eid,risk=risk,label=label,explanation=explanation); db.add(p)
    if risk>=.65 and not db.query(MaintenanceTask).filter(MaintenanceTask.equipment_id==eid,MaintenanceTask.status!="completed",MaintenanceTask.title=="Inspect equipment condition").first(): db.add(MaintenanceTask(equipment_id=eid,title="Inspect equipment condition",priority="high",rationale=explanation))
    db.commit(); db.refresh(p)
    return {"id":p.id,"equipment_id":eid,"failure_risk":risk,"label":label,"prediction_horizon":"Not configured","model_version":"synthetic-baseline-v1","explanation":explanation,"features":used,"training_metrics":ml.metrics}
@router.post('/equipment/{eid}/analyze-anomalies')
def analyze(eid:int,db:Session=Depends(get_db),u=Depends(current_user)):
    if not db.get(Equipment,eid): raise HTTPException(404,"Equipment not found")
    rows=db.query(Reading).filter_by(equipment_id=eid).order_by(desc(Reading.timestamp)).limit(5).all()
    created=[]
    for r in rows:
        score,is_normal=ml.anomaly_score({r.sensor_name.lower():r.value})
        if is_normal<0:
            severity="high" if score>.25 else "medium"
            a=Anomaly(equipment_id=eid,sensor_name=r.sensor_name,score=score,severity=severity,observed_value=r.value,details="Unusual reading relative to synthetic reference distribution; investigate before diagnosing."); db.add(a); created.append({"sensor":r.sensor_name,"score":score,"severity":severity})
    db.commit(); return {"created":created,"message":"Anomaly screening completed; statistical abnormality is not confirmed failure."}
@router.get('/predictions')
def predictions(db:Session=Depends(get_db),u=Depends(current_user)):
    return [{"id":p.id,"equipment_id":p.equipment_id,"risk":p.risk,"label":p.label,"model_version":p.model_version,"explanation":p.explanation,"created_at":p.created_at} for p in db.query(Prediction).order_by(desc(Prediction.created_at)).limit(200)]
@router.get('/anomalies')
def anomalies(db:Session=Depends(get_db),u=Depends(current_user)):
    return [{"id":a.id,"equipment_id":a.equipment_id,"sensor_name":a.sensor_name,"score":a.score,"severity":a.severity,"observed_value":a.observed_value,"details":a.details,"created_at":a.created_at} for a in db.query(Anomaly).order_by(desc(Anomaly.created_at)).limit(200)]
@router.get('/maintenance')
def maintenance(db:Session=Depends(get_db),u=Depends(current_user)):
    return [{"id":t.id,"equipment_id":t.equipment_id,"title":t.title,"priority":t.priority,"status":t.status,"rationale":t.rationale,"created_at":t.created_at} for t in db.query(MaintenanceTask).order_by(desc(MaintenanceTask.created_at)).all()]
@router.patch('/maintenance/{tid}')
def update_task(tid:int,data:TaskUpdate,db:Session=Depends(get_db),u=Depends(current_user)):
    t=db.get(MaintenanceTask,tid)
    if not t: raise HTTPException(404,"Task not found")
    if data.status not in ["open","in_progress","completed","rejected"]: raise HTTPException(400,"Invalid status")
    t.status=data.status;t.resolution_notes=data.resolution_notes;db.commit();return {"id":t.id,"status":t.status}
@router.get('/models')
def models(db:Session=Depends(get_db),u=Depends(current_user)):
    return [{"id":m.id,"name":m.name,"algorithm":m.algorithm,"dataset":m.dataset,"accuracy":m.accuracy,"precision":m.precision,"recall":m.recall,"f1":m.f1,"status":m.status,"created_at":m.created_at} for m in db.query(ModelRun).order_by(desc(ModelRun.created_at)).all()]
@router.post('/models/train-baseline')
def train_baseline(db:Session=Depends(get_db),u=Depends(current_user)):
    m=ModelRun(name="PredictiveOps baseline",algorithm="RandomForestClassifier",dataset="Synthetic demonstration data",**ml.metrics,status="candidate"); db.add(m);db.commit();db.refresh(m);return {"id":m.id,"metrics":ml.metrics,"status":"candidate","note":"Synthetic demonstration data only; validate on representative labeled plant data before operational use."}

@router.post('/demo/seed')
def seed_demo(db:Session=Depends(get_db),u=Depends(current_user)):
    """Create a clearly-labelled demo asset and synthetic sensor observations."""
    code='DEMO-MOTOR-001'
    e=db.query(Equipment).filter_by(equipment_code=code).first()
    if not e:
        e=Equipment(equipment_code=code,name='Demo production motor',category='Electric motor',location='Demo plant',manufacturer='Synthetic demo asset',operating_hours=1250)
        db.add(e);db.commit();db.refresh(e)
        for name,kind,unit,lo,hi in [('temperature','temperature','C',0,120),('vibration','vibration','mm/s',0,20),('pressure','pressure','bar',0,20),('current','current','A',0,50),('rpm','speed','rpm',0,5000)]:
            db.add(Sensor(equipment_id=e.id,name=name,sensor_type=kind,unit=unit,min_value=lo,max_value=hi))
        db.commit()
        import numpy as np
        rng=np.random.default_rng(7); now=datetime.now(timezone.utc)
        for i in range(48):
            ts=now-pd.Timedelta(minutes=(47-i)*15)
            vals={'temperature':68+0.18*i+rng.normal(0,2),'vibration':2.8+0.025*i+rng.normal(0,.25),'pressure':6+rng.normal(0,.3),'current':12+0.04*i+rng.normal(0,.5),'rpm':1450+rng.normal(0,18)}
            for name,value in vals.items(): db.add(Reading(equipment_id=e.id,sensor_name=name,value=float(value),unit={'temperature':'C','vibration':'mm/s','pressure':'bar','current':'A','rpm':'rpm'}[name],timestamp=ts.to_pydatetime(),source='simulated',quality='valid'))
        db.commit()
    return {'equipment_id':e.id,'equipment_code':code,'source':'simulated','message':'Demo asset and synthetic readings are clearly labelled; not physical telemetry.'}
