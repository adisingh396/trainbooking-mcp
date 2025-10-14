import requests
import json
import os
import random
from datetime import datetime
from fastapi import FastAPI, Query
from pydantic import BaseModel
SESSION_FILE = "railyatri_session.json"
BASE_HEADERS = {
    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/108.0.0.0 Safari/537.36',
    'Accept': 'application/json, text/plain, */*',
    'Accept-Language': 'en-US,en;q=0.9',
    'Origin': 'https://www.railyatri.in',
    'Referer': 'https://www.railyatri.in/',
    'lang': 'English',
}

def get_initial_session():
    try:
        session = requests.Session()
        session.head("https://www.railyatri.in", headers=BASE_HEADERS)
        guest_user_id = -random.randint(100000000, 999999999)
        return session, guest_user_id
    except requests.exceptions.RequestException as e:
        print(f"An error occurred while getting initial session: {e}")
        return None, None

def send_otp(session, phone_number, user_id):
    url = "https://www.railyatri.in/send-login-otp"
    params = {'logInNumber': phone_number, 'user_id': user_id}
    try:
        response = session.get(url, headers=BASE_HEADERS, params=params)
        response.raise_for_status()
        data = response.json()
        if data.get("success"):
            print("OTP sent successfully. Please check your phone.")
            return True
        else:
            print(f"Failed to send OTP: {data.get('msg', 'Unknown error')}")
            return False
    except requests.exceptions.RequestException as e:
        print(f"An error occurred while sending OTP: {e}")
        return False

def verify_otp_and_get_session(session, phone_number, otp):
    url = f"https://www.railyatri.in/validate-login-otp/{otp}/{phone_number}"
    try:
        response = session.get(url, headers=BASE_HEADERS)
        response.raise_for_status()
        data = response.json()
        
        if data.get("success"):
            user_details = data.get("user_details", {})
            auth_token = user_details.get("authentication_token") 
            user_id = user_details.get("user_id")

            if not auth_token or not user_id:
                print("OTP verification successful, but failed to retrieve necessary tokens.")
                return None

            cookie_dict = requests.utils.dict_from_cookiejar(session.cookies)
            cookie_string = "; ".join([f"{k}={v}" for k, v in cookie_dict.items()])
            
            session_data = {
                "cookie": cookie_string,
                "auth_token": auth_token,
                "user_id": user_id
            }
            save_session(session_data)
            
            print("\nLogin successful. Session data saved.")
            return session_data
        else:
            print(f"OTP verification failed: {data.get('msg', 'Invalid OTP or other error')}")
            return None
    except requests.exceptions.RequestException as e:
        print(f"An error occurred during OTP verification: {e}")
        return None

def save_session(session_data):
    """Saves the entire session data to a file."""
    with open(SESSION_FILE, 'w') as f:
        json.dump(session_data, f, indent=2)

def load_session():
    """Loads the session data from a file."""
    if os.path.exists(SESSION_FILE):
        with open(SESSION_FILE, 'r') as f:
            try:
                return json.load(f)
            except json.JSONDecodeError:
                return None
    return None

def search_trains(from_station, to_station, date_of_journey, session_data):
    """Searches for trains using the full set of parameters."""
    endpoint = "https://trainticketapi.railyatri.in/api/trains-between-station-with-sa.json"
    
    params = {
        "from": from_station,
        "to": to_station,
        "dateOfJourney": date_of_journey,
        "action": "train_between_station",
        "controller": "train_ticket_tbs",
        "device_type_id": "6",
        "from_code": from_station,
        "from_name": from_station,
        "journey_date": date_of_journey,
        "journey_quota": "GN",
        "to_code": to_station,
        "to_name": to_station,
        "authentication_token": session_data['auth_token'],
        "v_code": "null",
        "user_id": session_data['user_id'],
    }

    headers = {**BASE_HEADERS, 'Cookie': session_data['cookie']}
    
    print("\nSending request to server...")
    try:
        response = requests.get(endpoint, headers=headers, params=params)
        response.raise_for_status()
        return response.json()
    except requests.exceptions.RequestException as e:
        print(f"An error occurred while searching for trains: {e}")
        return None

def send_train_info(train_data):
    """Displays the train information in a user-friendly format."""
    data = {"data":[]}
    if not train_data or not train_data.get("success"):
        print("Could not retrieve train information.")
        return

    trains = train_data.get("train_between_stations", []) 
    if not trains:
        return "No trains found for the given route and date."
    for train in trains:
        data_entry = {}
        data_entry["train_name"] = train.get("train_name", 'N/A')
        data_entry["train_number"] = train.get("train_number", 'N/A')
        data_entry["departure_station"] = train.get("from_station_name", 'N/A')
        data_entry["departure_timing"] = train.get("from_std", 'N/A')
        data_entry["arrival_station"] = train.get("to_station_name", 'N/A')
        data_entry["arrival_timing"] = train.get("to_sta", 'N/A')
        data_entry["duration"] = train.get("duration", 'N/A')
        data_entry["train_date"] = train.get("train_date", 'N/A')
        availability = train.get("sa_data", [])
        if availability:
            for seat_class in availability:
                status = seat_class.get('availibility', "N/A")
                print(status)
                if status:
                    try:
                        data_entry['class'].append({"booking_class":seat_class.get('booking_class', "N/A"), "status":status})
                    except:
                        data_entry['class'] = [{"booking_class":seat_class.get('booking_class', "N/A"), "status":status}]
        data['data'].append(data_entry)
    return data

app = FastAPI()
otp_store = {}
class OTPRequest(BaseModel):
    phone: str
    otp: str | None = None
    action: str  
@app.get('/')
def root():
    return "sup bitch!!"
@app.post('/loadsession/')
def loadsesion(req:OTPRequest):
    session, user_id = get_initial_session()
    if req.action == "send":
        if send_otp(session, req.phone, user_id):
            return {"Success":"OTP Send!"}
        else:
            return {"Error": "Can't send OTP"}
    if req.action == "receive":
        session_data = verify_otp_and_get_session(session, req.phone, req.otp)
        if session_data:
            return {"Success": "Session Saved!"}
        else:
            return {"Error": "Can't save session!"}
@app.get("/trainsearch/", summary="Search for trains")
def trainSearch(from_stn:str=Query(..., description="Source station code", examples="LKO"), to_stn:str=Query(..., description="Destination station code", examples="GZB"), date:str=Query(..., description="Date in dd-mm-yyyy", examples="29-09-2025")):
    session_data = load_session()
    if not session_data:
        return "OTP"
    else:
        print("Using saved session.")
    from_stn = from_stn
    to_stn =to_stn
    formatted_date = "" 
    try:
        date_obj = datetime.strptime(date, "%d-%m-%Y")
        formatted_date = f"{date_obj.day}-{date_obj.month}-{date_obj.year}"
    except ValueError:
        return "Invalid date format. Please use DD-MM-YYYY."

    trains_info = search_trains(from_stn, to_stn, formatted_date, session_data)
    
    if trains_info:
        data = send_train_info(trains_info)
        return data
    else:
        return "Can't find much info!"