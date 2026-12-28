"""Просмотр расписания и карточки пациента, ФТ 5.3.1-5.3.3, UC-05"""

from datetime import datetime


DOCTORS = {1: "Петров И А", 2: "Сидорова Е В", 3: "Кузнецов Д П"}
PATIENTS = {
    5: {"patient_id": 5, "name": "Учебный пациент 5", "group": "ДЭ 22-24",
        "notes": "Плановый осмотр"},
    6: {"patient_id": 6, "name": "Учебный пациент 6", "group": "ДЭ 21-24",
        "notes": "Повторный приём"},
}
DEMO_APPOINTMENTS = [
    {"appointment_id": 1, "patient_id": 5, "doctor_id": 1,
     "date": "2027-01-12", "time": "09:30", "status": "created"},
    {"appointment_id": 2, "patient_id": 6, "doctor_id": 1,
     "date": "2027-01-12", "time": "10:00", "status": "created"},
    {"appointment_id": 3, "patient_id": 5, "doctor_id": 2,
     "date": "2027-01-12", "time": "10:30", "status": "created"},
]


class ScheduleError(ValueError):
    """Ошибка входных данных или доступа к расписанию"""

    def __init__(self, code, message):
        super().__init__(message)
        self.code = code
        self.message = message


def check_id(value, field):
    if type(value) is not int or value <= 0:
        raise ScheduleError("invalid_" + field, field + " должен быть целым числом больше нуля")


def check_date(date):
    if not isinstance(date, str):
        raise ScheduleError("invalid_date", "Введите дату в формате ГГГГ-ММ-ДД")
    try:
        parsed = datetime.strptime(date, "%Y-%m-%d")
    except ValueError:
        raise ScheduleError("invalid_date", "Введите существующую дату в формате ГГГГ-ММ-ДД")
    if parsed.strftime("%Y-%m-%d") != date:
        raise ScheduleError("invalid_date", "Введите дату в формате ГГГГ-ММ-ДД")


def check_access(actor, doctor_id):
    check_id(doctor_id, "doctor_id")
    if doctor_id not in DOCTORS:
        raise ScheduleError("doctor_not_found", "Врач не найден")
    if not isinstance(actor, dict) or actor.get("role") != "doctor":
        raise ScheduleError("access_denied", "Расписание доступно врачу")
    if type(actor.get("doctor_id")) is not int or actor["doctor_id"] != doctor_id:
        raise ScheduleError("access_denied", "Врач может просматривать только своё расписание")


def get_schedule(doctor_id, date, appointments, actor):
    """Вернуть записи своего врача на выбранную дату"""
    check_access(actor, doctor_id)
    check_date(date)
    if not isinstance(appointments, list):
        raise ScheduleError("data_unavailable", "Не удалось получить список записей")
    result = []
    for row in appointments:
        if not isinstance(row, dict):
            raise ScheduleError("data_unavailable", "Некорректный формат записи")
        fields = ("appointment_id", "patient_id", "doctor_id", "date", "time", "status")
        if any(field not in row for field in fields):
            raise ScheduleError("data_unavailable", "В записи отсутствуют обязательные поля")
        for field in ("appointment_id", "patient_id", "doctor_id"):
            if type(row[field]) is not int or row[field] <= 0:
                raise ScheduleError("data_unavailable", "Некорректный идентификатор в записи")
        if not isinstance(row["time"], str):
            raise ScheduleError("data_unavailable", "Некорректное время в записи")
        try:
            time = datetime.strptime(row["time"], "%H:%M").strftime("%H:%M")
        except ValueError:
            raise ScheduleError("data_unavailable", "Некорректное время в записи")
        if time != row["time"]:
            raise ScheduleError("data_unavailable", "Некорректный формат времени")
        if row["doctor_id"] == doctor_id and row["date"] == date and row["status"] == "created":
            result.append(dict(row))
    return sorted(result, key=lambda row: row["time"])


def get_patient_card(doctor_id, patient_id, date, appointments, patients, actor):
    """Вернуть карточку пациента из собственного списка приёма"""
    check_id(patient_id, "patient_id")
    rows = get_schedule(doctor_id, date, appointments, actor)
    if not any(row["patient_id"] == patient_id for row in rows):
        raise ScheduleError("patient_not_in_schedule", "Пациент отсутствует в списке приёма на выбранную дату")
    if not isinstance(patients, dict) or patient_id not in patients:
        raise ScheduleError("card_unavailable", "Информация о пациенте недоступна")
    card = patients[patient_id]
    if not isinstance(card, dict) or card.get("patient_id") != patient_id:
        raise ScheduleError("card_unavailable", "Информация о пациенте недоступна")
    return dict(card)
