"""Small Flask page for the history-view coursework module."""

from __future__ import annotations

from flask import Flask, render_template_string, request

from history_service import (
    HistoryInputError,
    HistoryRetrievalError,
    HistoryService,
    InMemoryHistoryRepository,
)

app = Flask(__name__)
service = HistoryService(InMemoryHistoryRepository())

PAGE = """<!doctype html>
<html lang="ru">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>История обращений</title>
  <style>
    body { font-family: Arial, sans-serif; max-width: 760px; margin: 36px auto; padding: 0 18px; color: #172033; background: #f5f7fb; }
    main { background: white; border: 1px solid #dce3ee; border-radius: 12px; padding: 26px; }
    h1 { margin-top: 0; } label { display: block; margin: 14px 0 6px; font-weight: 600; }
    input[type=number] { width: 100%; box-sizing: border-box; padding: 10px; border: 1px solid #aeb9ca; border-radius: 6px; }
    button { margin-top: 12px; padding: 9px 14px; border: 0; border-radius: 6px; color: white; background: #245bd6; cursor: pointer; }
    .notice { margin: 16px 0; padding: 12px; border-radius: 6px; background: #e8f4eb; }
    .error { background: #fff0ef; } .hint { color: #536176; font-size: .95rem; }
    li { margin: 12px 0; } .visit-form { display: inline; }
  </style>
</head>
<body><main>
  <h1>История обращений</h1>
  <p class="hint">Учебный пример. Используются только вымышленные ID и записи, без реальных медицинских данных.</p>
  <p class="hint">Для демонстрации: у пациента 101 есть два обращения; у пациента 102 истории нет.</p>
  {% if error %}<div class="notice error" role="alert">{{ error }}</div>{% endif %}
  {% if message %}<div class="notice" role="status">{{ message }}</div>{% endif %}
  <form method="post">
    <input type="hidden" name="action" value="history">
    <label for="patient_id">ID пациента</label>
    <input id="patient_id" name="patient_id" type="number" min="1" step="1" required value="{{ patient_id or '101' }}">
    <p><label><input type="checkbox" name="simulate_error" value="on" {% if simulate_error %}checked{% endif %}> Сымитировать ошибку получения данных</label></p>
    <button type="submit">Показать историю</button>
  </form>
  {% if visits %}
    <h2>Обращения пациента {{ patient_id }}</h2>
    <ul>{% for visit in visits %}
      <li><strong>{{ visit.date }}</strong> — {{ visit.title }}
        <form class="visit-form" method="post">
          <input type="hidden" name="action" value="detail">
          <input type="hidden" name="patient_id" value="{{ patient_id }}">
          <input type="hidden" name="visit_id" value="{{ visit.visit_id }}">
          <button type="submit">Подробнее</button>
        </form>
      </li>
    {% endfor %}</ul>
  {% endif %}
  {% if selected_visit %}
    <h2>Подробности обращения</h2>
    <p><strong>{{ selected_visit.date }} — {{ selected_visit.title }}</strong></p>
    <p>{{ selected_visit.details }}</p>
  {% endif %}
</main></body></html>"""


@app.route("/", methods=["GET", "POST"])
def index():
    patient_id = ""
    visits = []
    selected_visit = None
    message = ""
    error = ""
    simulate_error = False

    if request.method == "POST":
        action = request.form.get("action", "history")
        patient_id = request.form.get("patient_id", "").strip()
        if action == "detail":
            try:
                _, selected_visit = service.get_visit(patient_id, request.form.get("visit_id"))
            except HistoryInputError as exc:
                error = str(exc)
        else:
            simulate_error = request.form.get("simulate_error") == "on"
            try:
                patient_id, visits = service.get_history(patient_id, simulate_error=simulate_error)
                if not visits:
                    message = "История обращений отсутствует."
            except HistoryInputError as exc:
                error = str(exc)
            except HistoryRetrievalError as exc:
                error = str(exc)

    return render_template_string(
        PAGE,
        patient_id=patient_id,
        visits=visits,
        selected_visit=selected_visit,
        message=message,
        error=error,
        simulate_error=simulate_error,
    )


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=False)
