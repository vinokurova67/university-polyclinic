"""Консольный запуск модуля: python cli.py"""

from appointment_service import (AppointmentError, AppointmentStorage,
                                 create_appointment, get_doctors, get_free_slots)


def read_id(prompt):
    """Целое число вводится как текст; нечисловой ввод передаётся как есть и будет отклонён модулем."""
    raw = input(prompt).strip()
    if raw.lstrip("-").isdigit():
        return int(raw)
    return raw


def main():
    storage = AppointmentStorage()
    print("Запись на приём к врачу. Пустой ввод patient_id завершает работу.")
    print("Врачи:")
    for d in get_doctors():
        print(f"  {d['doctor_id']}. {d['name']} — {d['speciality']} "
              f"({d['work_start']}–{d['work_end']})")

    while True:
        patient_id = read_id("\nВведите patient_id: ")
        if patient_id == "":
            break
        doctor_id = read_id("Введите doctor_id: ")
        date = input("Введите дату (ГГГГ-ММ-ДД): ").strip()
        try:
            print("Свободное время:", ", ".join(get_free_slots(doctor_id, date, storage)) or "нет")
        except AppointmentError:
            pass  # ошибки в данных будут показаны ниже при создании записи
        time = input("Введите время (ЧЧ:ММ): ").strip()

        try:
            result = create_appointment(patient_id, doctor_id, date, time, storage)
        except AppointmentError as error:
            print(f"ОШИБКА [{error.code}]: {error.message}")
            continue
        print("Запись создана:", result["appointment"])
        print("Уведомление:", result["notification"]["message"])


if __name__ == "__main__":
    main()
