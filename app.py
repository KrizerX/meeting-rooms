from flask import Flask, render_template, request, jsonify
from datetime import datetime, date
import database
from rooms_config import ROOMS

app = Flask(__name__)

@app.route('/')
def index():
    """Просто отдаем нашу главную HTML-страницу."""
    return render_template('index.html', rooms=ROOMS)

@app.route('/api/bookings', methods=['GET'])
def get_bookings():
    """Отдает JSON со всеми бронями на конкретную дату."""
    date_str = request.args.get('date')
    if not date_str:
        return jsonify({"error": "Укажите дату"}), 400

    conn = database.get_db()
    bookings = conn.execute(
        "SELECT id, room_id, start_time, end_time, user_name FROM bookings WHERE date = ? ORDER BY start_time",
        (date_str,)
    ).fetchall()
    conn.close()

    return jsonify([dict(booking) for booking in bookings])

@app.route('/api/book', methods=['POST'])
def create_booking():
    """Создает бронь после всех проверок."""
    data = request.get_json()
    
    required_fields = ['room_id', 'date', 'start_time', 'end_time', 'user_name']
    if not all(field in data for field in required_fields):
        return jsonify({"error": "Не все поля заполнены"}), 400

    room_id = data['room_id']
    date_str = data['date']
    start_time_str = data['start_time']
    end_time_str = data['end_time']
    user_name = data['user_name'].strip()

    try:
        datetime.strptime(start_time_str, '%H:%M')
        datetime.strptime(end_time_str, '%H:%M')
    except ValueError:
        return jsonify({"error": "Неверный формат времени. Используйте ЧЧ:ММ"}), 400

    if start_time_str >= end_time_str:
        return jsonify({"error": "Время начала должно быть раньше времени окончания"}), 400

    try:
        booking_date = datetime.strptime(date_str, '%Y-%m-%d').date()
        if booking_date < date.today():
            return jsonify({"error": "Нельзя забронировать комнату на прошедшую дату"}), 400
    except ValueError:
        return jsonify({"error": "Неверный формат даты. Используйте ГГГГ-ММ-ДД"}), 400

    if room_id not in [room['id'] for room in ROOMS]:
        return jsonify({"error": "Такой переговорной комнаты не существует"}), 400

    conn = database.get_db()
    conflict = conn.execute('''
        SELECT user_name FROM bookings
        WHERE room_id = ?
        AND date = ?
        AND start_time < ?
        AND end_time > ?
        LIMIT 1
    ''', (room_id, date_str, end_time_str, start_time_str)).fetchone()
    
    if conflict:
        conn.close()
        return jsonify({
            "error": f"Время уже занято. Эта комната забронирована пользователем {conflict['user_name']}."
        }), 409

    try:
        conn.execute(
            "INSERT INTO bookings (room_id, date, start_time, end_time, user_name) VALUES (?, ?, ?, ?, ?)",
            (room_id, date_str, start_time_str, end_time_str, user_name)
        )
        conn.commit()
    except Exception as e:
        conn.rollback()
        return jsonify({"error": "Не удалось создать бронь. Попробуйте позже."}), 500
    finally:
        conn.close()

    return jsonify({
        "message": "Комната успешно забронирована!",
        "booking": {
            "room_id": room_id,
            "date": date_str,
            "start_time": start_time_str,
            "end_time": end_time_str,
            "user_name": user_name
        }
    }), 201


@app.route('/api/bookings/<int:booking_id>', methods=['DELETE'])
def delete_booking(booking_id):
    """Удаляет бронь по ID."""
    conn = database.get_db()

    # Проверяем, существует ли бронь
    booking = conn.execute(
        "SELECT * FROM bookings WHERE id = ?", (booking_id,)
    ).fetchone()

    if not booking:
        conn.close()
        return jsonify({"error": "Бронь не найдена"}), 404

    # Удаляем бронь
    conn.execute("DELETE FROM bookings WHERE id = ?", (booking_id,))
    conn.commit()
    conn.close()

    return jsonify({"message": "Бронь успешно удалена"}), 200

if __name__ == '__main__':
    app.run(debug=True)