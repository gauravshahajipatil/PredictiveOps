from pydantic import BaseModel, EmailStr, Field
from datetime import datetime
class RegisterIn(BaseModel): email: EmailStr; password: str=Field(min_length=8)
class LoginIn(BaseModel): email: EmailStr; password: str
class EquipmentIn(BaseModel): equipment_code:str; name:str; category:str="Industrial equipment"; location:str="Unassigned"; manufacturer:str="Unknown"; operating_hours:float=0
class SensorIn(BaseModel): name:str; sensor_type:str; unit:str=""; min_value:float|None=None; max_value:float|None=None
class ReadingIn(BaseModel): equipment_id:int; sensor_name:str; value:float; unit:str=""; timestamp:datetime|None=None; source:str="api"
class TaskUpdate(BaseModel): status:str; resolution_notes:str=""
