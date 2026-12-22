"""Модуль appointment-creation: создание записи пациента на приём к врачу.

ФТ 5.2.1 «Запись на приём», ФТ 5.5 «Уведомления о записи», UC-02.
Данные передаются как словари Python (JSON-совместимые), идентификаторы — int.
"""

import re
from datetime import datetime, timedelta

DATE_PATTERN = re.compile(r"^\d{4}-\d{2}-\d{2}$")
TIME_PATTERN = re.compile(r"^\d{2}:\d{2}$")
SLOT_MINUTES = 30

# Учебные данные: врачи и часы их приёма. Реальной базы данных пока нет.
DOCTORS = {
    1: {"doctor_id": 1, "name": "Петров И. А.", "speciality": "терапевт",
        "work_start": "09:00", "work_end": "13:00"},
    2: {"doctor_id": 2, "name": "Сидорова Е. В.", "speciality": "офтальмолог",
        "work_start": "10:00", "work_end": "14:00"},
    3: {"doctor_id": 3, "name": "Кузнецов Д. П.", "speciality": "хирург",
        "work_start": "12:00", "work_end": "16:00"},
}


class AppointmentError(Exception):
    """Ошибка создания записи: code — машинное имя, message — текст для пользователя."""

    def __init__(self, code, message):
        super().__init__(message)
        self.code = code
        self.message = message


class AppointmentStorage:
    """Хранилище записей в памяти. fail_on_save имитирует ошибку сохранения (А2 в UC-02)."""

    def __init__(self, fail_on_save=False):
        self.fail_on_save = fail_on_save
        self._appointments = []
        self._next_id = 1

    def is_slot_taken(self, doctor_id, date, time):
        return any(a["doctor_id"] == doctor_id and a["date"] == date and a["time"] == time
                   for a in self._appointments)

    def save(self, patient_id, doctor_id, date, time):
        if self.fail_on_save:
            raise OSError("хранилище недоступно")
        appointment = {
            "appointment_id": self._next_id,
            "patient_id": patient_id,
            "doctor_id": doctor_id,
            "date": date,
            "time": time,
            "status": "created",
        }
        self._next_id += 1
        self._appointments.append(appointment)
        return dict(appointment)

    def all(self):
        return [dict(a) for a in self._appointments]


def _is_int(value):
    return isinstance(value, int) and not isinstance(value, bool)


def _check_id(value, field):
    if value is None or value == "":
        raise AppointmentError("missing_" + field, f"Не указан {field}.")
    if not _is_int(value):
        raise AppointmentError("invalid_" + field, f"{field} должен быть целым числом.")
    if value <= 0:
        raise AppointmentError("invalid_" + field, f"{field} должен быть больше нуля.")


def _parse_date(date):
    if date is None or str(date).strip() == "":
        raise AppointmentError("missing_date", "Не указана дата приёма.")
    if not isinstance(date, str) or not DATE_PATTERN.match(date):
        raise AppointmentError("invalid_date", "Дата должна быть в формате ГГГГ-ММ-ДД.")
    try:
        return datetime.strptime(date, "%Y-%m-%d").date()
    except ValueError:
        raise AppointmentError("invalid_date", "Такой даты не существует.")


def _parse_time(time):
    if time is None or str(time).strip() == "":
        raise AppointmentError("missing_time", "Не указано время приёма.")
    if not isinstance(time, str) or not TIME_PATTERN.match(time):
        raise AppointmentError("invalid_time", "Время должно быть в формате ЧЧ:ММ.")
    try:
        return datetime.strptime(time, "%H:%M").time()
    except ValueError:
        raise AppointmentError("invalid_time", "Такого времени не существует.")


def _all_slots(doctor):
    start = datetime.strptime(doctor["work_start"], "%H:%M")
    end = datetime.strptime(doctor["work_end"], "%H:%M")
    slots = []
    current = start
    while current < end:
        slots.append(current.strftime("%H:%M"))
        current += timedelta(minutes=SLOT_MINUTES)
    return slots


def get_doctors():
    """Список врачей (шаг 2 основного потока UC-02)."""
    return [dict(d) for d in DOCTORS.values()]


def get_free_slots(doctor_id, date, storage):
    """Свободное время врача на дату (шаги 4–5 основного потока UC-02)."""
    _check_id(doctor_id, "doctor_id")
    doctor = DOCTORS.get(doctor_id)
    if doctor is None:
        raise AppointmentError("doctor_not_found", f"Врач с doctor_id={doctor_id} не найден.")
    _parse_date(date)
    return [t for t in _all_slots(doctor) if not storage.is_slot_taken(doctor_id, date, t)]


def build_notification(appointment):
    """Уведомление о записи (ФТ 5.5). Пока формируется текст; отправка имитируется."""
    doctor = DOCTORS[appointment["doctor_id"]]
    text = (f"Вы записаны к врачу {doctor['name']} ({doctor['speciality']}) "
            f"на {appointment['date']} в {appointment['time']}.")
    return {"patient_id": appointment["patient_id"], "message": text, "status": "sent"}


def create_appointment(patient_id, doctor_id, date, time, storage, now=None):
    """Создать запись пациента на приём.

    Возвращает {"appointment": {...}, "notification": {...}}.
    При ошибке бросает AppointmentError; запись при этом не создаётся.
    """
    now = now or datetime.now()

    _check_id(patient_id, "patient_id")
    _check_id(doctor_id, "doctor_id")
    day = _parse_date(date)
    moment = _parse_time(time)

    doctor = DOCTORS.get(doctor_id)
    if doctor is None:
        raise AppointmentError("doctor_not_found", f"Врач с doctor_id={doctor_id} не найден.")

    if datetime.combine(day, moment) <= now:
        raise AppointmentError("date_in_past", "Нельзя записаться на прошедшие дату и время.")

    if time not in _all_slots(doctor):
        raise AppointmentError(
            "time_not_in_schedule",
            f"Врач принимает с {doctor['work_start']} до {doctor['work_end']}, "
            f"шаг {SLOT_MINUTES} минут.")

    if storage.is_slot_taken(doctor_id, date, time):
        raise AppointmentError("slot_taken", "Выбранное время уже занято. Выберите другое.")

    try:
        appointment = storage.save(patient_id, doctor_id, date, time)
    except OSError:
        raise AppointmentError("save_failed", "Ошибка сохранения записи. Запись не подтверждена.")

    return {"appointment": appointment, "notification": build_notification(appointment)}
