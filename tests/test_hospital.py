from helpers import login_register

def test_health_ready(client):
    assert client.get("/healthz").json == {"status":"ok"}
    assert client.get("/readyz").status_code == 200

def test_patient_create_and_api(client):
    login_register(client)
    response = client.post("/patients/new", data={"patient_code":"TEST-01","full_name":"Synthetic Person","age":"29","gender":"Other","phone":"0000000000"}, follow_redirects=True)
    assert response.status_code == 200 and b"Synthetic Person" in response.data
    assert client.get("/api/patients").json[0]["patient_code"] == "TEST-01"

def test_doctor_appointment(client):
    login_register(client)
    client.post("/doctors/new", data={"full_name":"Dr Demo","specialization":"Cardiology"})
    client.post("/patients/new", data={"patient_code":"TEST-02","full_name":"Patient Two","age":"45","gender":"Female","phone":"0000000001"})
    response = client.post("/appointments", data={"patient_id":"1","doctor_id":"1","appointment_at":"2030-01-01T10:30","reason":"Routine visit"}, follow_redirects=True)
    assert response.status_code == 200 and b"Routine visit" in response.data
