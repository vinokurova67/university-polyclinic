"""Единая точка входа информационной системы университетской поликлиники.

Запуск из корня репозитория:
    python projects/src/app.py

Файл только связывает модули: каждый пункт меню вызывает функции своего модуля
из modules/<имя-модуля>/. Логика модулей здесь не дублируется.

Общее хранилище записей на приём — STORAGE (создаётся при первом обращении).
Формат записи (dict): appointment_id, patient_id, doctor_id (int), date "ГГГГ-ММ-ДД",
time "ЧЧ:ММ", status "created". Модули истории и расписания читают STORAGE.all().
"""

import importlib.util
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
_loaded = {}


def load_module(folder, filename):
    """Подключить файл модуля из modules/<folder>/ (имена папок содержат дефис)."""
    key = (folder, filename)
    if key not in _loaded:
        path = ROOT / "modules" / folder / filename
        if str(path.parent) not in sys.path:
            sys.path.insert(0, str(path.parent))
        name = (folder + "_" + path.stem).replace("-", "_")
        spec = importlib.util.spec_from_file_location(name, path)
        module = importlib.util.module_from_spec(spec)
        sys.modules[name] = module  # нужно для dataclass и повторных импортов
        spec.loader.exec_module(module)
        _loaded[key] = module
    return _loaded[key]


_storage = None


def get_storage():
    """Общее хранилище записей, создаётся один раз."""
    global _storage
    if _storage is None:
        _storage = load_module("appointment-creation", "appointment_service.py").AppointmentStorage()
    return _storage


def read_id(prompt):
    """Целое вводится как текст; нечисловой ввод передаётся как есть и отклоняется модулем."""
    raw = input(prompt).strip()
    return int(raw) if raw.lstrip("-").isdigit() else raw


# ---------- обработчики пунктов меню ----------

def handle_appointment():
    """Запись на приём к врачу (модуль appointment-creation, UC-02)."""
    service = load_module("appointment-creation", "appointment_service.py")
    storage = get_storage()
    print("Врачи:")
    for doctor in service.get_doctors():
        print(f"  {doctor['doctor_id']}. {doctor['name']} — {doctor['speciality']}")
    patient_id = read_id("patient_id: ")
    doctor_id = read_id("doctor_id: ")
    date = input("Дата (ГГГГ-ММ-ДД): ").strip()
    try:
        free = service.get_free_slots(doctor_id, date, storage)
        print("Свободное время:", ", ".join(free) or "нет")
    except service.AppointmentError:
        pass  # ошибки данных будут показаны при создании записи
    time = input("Время (ЧЧ:ММ): ").strip()
    try:
        result = service.create_appointment(patient_id, doctor_id, date, time, storage)
    except service.AppointmentError as error:
        print(f"Запись не создана [{error.code}]: {error.message}")
        return
    print("Запись создана:", result["appointment"])
    print("Уведомление:", result["notification"]["message"])


def handle_history():
    """Просмотр истории обращений (модуль history-view, UC-03)."""
    module = load_module("history-view", "history_service.py")
    service = module.HistoryService(module.InMemoryHistoryRepository())
    try:
        patient_id, visits = service.get_history(input("ID пациента: "))
    except (module.HistoryInputError, module.HistoryRetrievalError) as error:
        print(f"Ошибка: {error}")
        return

    if visits:
        print("История обращений:")
        for visit in visits:
            print(f"  {visit.visit_id}. {visit.date} — {visit.title}")
    else:
        print("История обращений отсутствует.")

    # Новые записи берутся из того же хранилища, что и пункт 1.
    # Запланированный приём не считается состоявшимся обращением.
    appointments = [
        appointment for appointment in get_storage().all()
        if appointment["patient_id"] == patient_id
    ]
    if appointments:
        print("Записи на приём:")
        for appointment in appointments:
            print(
                f"  №{appointment['appointment_id']}: "
                f"{appointment['date']} {appointment['time']} — "
                f"врач ID {appointment['doctor_id']}, "
                f"статус: {appointment['status']}"
            )
    else:
        print("Записи на приём отсутствуют.")

    if visits:
        choice = input("Номер обращения для подробностей (Enter — назад): ").strip()
        if choice:
            try:
                _, visit = service.get_visit(patient_id, choice)
                print(f"{visit.date} — {visit.title}: {visit.details}")
            except module.HistoryInputError as error:
                print(f"Ошибка: {error}")


def handle_schedule():
    """Расписание врача (модуль doctor-schedule, UC-05)."""
    module = load_module("doctor-schedule", "doctor_schedule.py")
    doctor_id = read_id("doctor_id врача: ")
    date = input("Дата (ГГГГ-ММ-ДД): ").strip()
    actor = {"role": "doctor", "doctor_id": doctor_id}  # контекст врача передаёт вызывающая программа
    appointments = get_storage().all()
    try:
        rows = module.get_schedule(doctor_id, date, appointments, actor)
    except module.ScheduleError as error:
        print(f"Ошибка [{error.code}]: {error.message}")
        return
    if not rows:
        print("На выбранную дату записей нет.")
        return
    for row in rows:
        print(f"  {row['time']} — пациент {row['patient_id']} (запись {row['appointment_id']})")
    raw = input("patient_id для карточки (Enter — назад): ").strip()
    if raw:
        patient_id = int(raw) if raw.isdigit() else raw
        try:
            card = module.get_patient_card(doctor_id, patient_id, date, appointments, module.PATIENTS, actor)
            print("Карточка пациента:", card)
        except module.ScheduleError as error:
            print(f"Ошибка [{error.code}]: {error.message}")


ACTIONS = {
    "1": ("Запись на приём к врачу", handle_appointment),
    "2": ("История обращений", handle_history),
    "3": ("Расписание врача", handle_schedule),
}


def main():
    while True:
        print("\nГлавное меню системы поликлиники")
        for key, (title, _) in ACTIONS.items():
            print(f"{key}. {title}")
        print("0. Выход")
        choice = input("Выберите пункт: ").strip()
        if choice == "0":
            break
        if choice not in ACTIONS:
            print("Нет такого пункта меню.")
            continue
        try:
            ACTIONS[choice][1]()
        except Exception as error:  # ошибка одного модуля не завершает приложение
            print(f"Ошибка модуля: {error}")


if __name__ == "__main__":
    main()
