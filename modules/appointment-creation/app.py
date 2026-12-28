"""Веб-интерфейс модуля (Flask).

Запуск из корня репозитория:
    flask --app modules/appointment-creation/app.py run
"""

from flask import Flask, jsonify, request

from appointment_service import (AppointmentError, AppointmentStorage,
                                 create_appointment, get_doctors, get_free_slots)

app = Flask(__name__)
app.json.ensure_ascii = False
storage = AppointmentStorage()

STATUS_BY_CODE = {"doctor_not_found": 404, "slot_taken": 409, "save_failed": 500}

PAGE = """<!doctype html>
<html lang="ru"><head><meta charset="utf-8"><title>Запись на приём</title></head>
<body style="font-family:sans-serif;max-width:480px;margin:2em auto">
<h1>Запись на приём к врачу</h1>
<form id="f">
  <p><label>patient_id <input name="patient_id"></label></p>
  <p><label>doctor_id <input name="doctor_id"></label></p>
  <p><label>Дата (ГГГГ-ММ-ДД) <input name="date"></label></p>
  <p><label>Время (ЧЧ:ММ) <input name="time"></label></p>
  <button>Записаться</button>
</form>
<pre id="out"></pre>
<script>
document.getElementById("f").addEventListener("submit", async e => {
  e.preventDefault();
  const d = Object.fromEntries(new FormData(e.target));
  for (const k of ["patient_id", "doctor_id"]) {
    if (/^-?\\d+$/.test(d[k])) d[k] = parseInt(d[k], 10);
  }
  const r = await fetch("/appointments", {method: "POST",
    headers: {"Content-Type": "application/json"}, body: JSON.stringify(d)});
  document.getElementById("out").textContent = JSON.stringify(await r.json(), null, 2);
});
</script></body></html>"""


@app.get("/")
def index():
    return PAGE


@app.get("/doctors")
def doctors():
    return jsonify(get_doctors())


@app.get("/doctors/<int:doctor_id>/slots")
def slots(doctor_id):
    try:
        free = get_free_slots(doctor_id, request.args.get("date"), storage)
    except AppointmentError as error:
        return error_response(error)
    return jsonify({"doctor_id": doctor_id, "date": request.args.get("date"), "free_slots": free})


@app.post("/appointments")
def appointments():
    data = request.get_json(silent=True) or {}
    try:
        result = create_appointment(data.get("patient_id"), data.get("doctor_id"),
                                    data.get("date"), data.get("time"), storage)
    except AppointmentError as error:
        return error_response(error)
    return jsonify(result), 201


def error_response(error):
    status = STATUS_BY_CODE.get(error.code, 400)
    return jsonify({"error": {"code": error.code, "message": error.message}}), status


if __name__ == "__main__":
    app.run(debug=False)
