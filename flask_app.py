from flask import Flask, request, jsonify, render_template, send_from_directory
from flask_cors import CORS
import sqlite3
import json
from datetime import datetime, timedelta
import random
import string
import os

app = Flask(__name__, template_folder='templates', static_folder='static')
CORS(app)  # Разрешаем CORS для всех доменов

# Определяем базовую директорию
BASE_DIR = os.path.dirname(os.path.abspath(__file__))

# Конфигурация - используем абсолютный путь к базе данных
DATABASE = os.path.join(BASE_DIR, 'hotelka.db')
PRICES = {
    'Эконом': 2500,
    'Джуниор': 4200,
    'Люкс': 7800
}

def init_database():
    """Инициализация базы данных"""
    conn = sqlite3.connect(DATABASE)
    cursor = conn.cursor()
    
    # Создаем таблицу бронирований
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS bookings (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        booking_number TEXT UNIQUE NOT NULL,
        room_type TEXT NOT NULL,
        price_per_night REAL NOT NULL,
        checkin_date DATE NOT NULL,
        checkout_date DATE NOT NULL,
        nights_count INTEGER NOT NULL,
        total_price REAL NOT NULL,
        guest_name TEXT NOT NULL,
        guest_phone TEXT NOT NULL,
        guest_email TEXT,
        guest_count INTEGER NOT NULL,
        status TEXT DEFAULT 'pending',
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )
    ''')
    
    # Создаем таблицу номеров
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS rooms (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        description TEXT,
        price REAL NOT NULL,
        capacity INTEGER DEFAULT 2,
        features TEXT,
        image_url TEXT
    )
    ''')
    
    # Добавляем тестовые номера, если их нет
    cursor.execute("SELECT COUNT(*) FROM rooms")
    if cursor.fetchone()[0] == 0:
        rooms = [
            ('Эконом', 'Уютный номер с современным дизайном', 2500.0, 2, 
             '["Wi-Fi", "Телевизор", "Душ", "Двуспальная кровать"]', '/static/img/econom_room.jpg'),
            ('Джуниор', 'Просторный номер с рабочей зоной', 4200.0, 2,
             '["Wi-Fi", "Телевизор", "Ванна", "Чайник", "Кондиционер"]', '/static/img/junior_room.jpg'),
            ('Люкс', 'Роскошный номер с панорамными окнами', 7800.0, 3,
             '["Wi-Fi премиум", "Панорамный TV", "Джакузи", "Мини-бар"]', '/static/img/lux_room.jpg')
        ]
        
        cursor.executemany('''
        INSERT INTO rooms (name, description, price, capacity, features, image_url)
        VALUES (?, ?, ?, ?, ?, ?)
        ''', rooms)
    
    conn.commit()
    conn.close()
    print("База данных инициализирована")

def get_db_connection():
    """Получение соединения с базой данных"""
    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row  # Для доступа к столбцам по имени
    return conn

def generate_booking_number():
    """Генерация уникального номера бронирования"""
    prefix = "HK"
    year = datetime.now().strftime('%y')
    month = datetime.now().strftime('%m')
    random_part = ''.join(random.choices(string.ascii_uppercase + string.digits, k=6))
    return f"{prefix}{year}{month}{random_part}"

@app.route('/')
def index():
    """Главная страница"""
    return render_template('index.html')

@app.route('/econom_room')
def econom_room():
    """Страница номера Эконом"""
    return render_template('econom_room.html')

@app.route('/junior_room')
def junior_room():
    """Страница номера Джуниор"""
    return render_template('junior_room.html')

@app.route('/lux_room')
def lux_room():
    """Страница номера Люкс"""
    return render_template('lux_room.html')

@app.route('/confirm_booking')
def confirm_booking():
    """Страница подтверждения бронирования"""
    return render_template('confirm_booking.html')

# Статические файлы
@app.route('/static/<path:path>')
def serve_static(path):
    """Обслуживание статических файлов"""
    return send_from_directory('static', path)

@app.route('/img/<path:filename>')
def serve_image(filename):
    """Обслуживание изображений"""
    return send_from_directory('static/img', filename)

@app.route('/api/rooms', methods=['GET'])
def get_rooms():
    """Получение списка номеров"""
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        
        cursor.execute("SELECT * FROM rooms ORDER BY price")
        rooms = cursor.fetchall()
        
        result = []
        for room in rooms:
            result.append({
                'id': room['id'],
                'name': room['name'],
                'description': room['description'],
                'price': room['price'],
                'capacity': room['capacity'],
                'features': json.loads(room['features']) if room['features'] else [],
                'image_url': room['image_url']
            })
        
        conn.close()
        return jsonify({'success': True, 'rooms': result})
        
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/room/<string:room_name>', methods=['GET'])
def get_room(room_name):
    """Получение информации о конкретном номере"""
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        
        cursor.execute("SELECT * FROM rooms WHERE name = ?", (room_name,))
        room = cursor.fetchone()
        
        if not room:
            conn.close()
            return jsonify({'success': False, 'error': 'Номер не найден'}), 404
        
        result = {
            'id': room['id'],
            'name': room['name'],
            'description': room['description'],
            'price': room['price'],
            'capacity': room['capacity'],
            'features': json.loads(room['features']) if room['features'] else [],
            'image_url': room['image_url']
        }
        
        conn.close()
        return jsonify({'success': True, 'room': result})
        
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/calculate_price', methods=['POST'])
def calculate_price():
    """Расчет стоимости без создания бронирования"""
    try:
        data = request.get_json()
        
        required_fields = ['roomType', 'checkinDate', 'checkoutDate']
        for field in required_fields:
            if field not in data or not data[field]:
                return jsonify({'success': False, 'error': f'Поле {field} обязательно'}), 400
        
        room_type = data['roomType']
        if room_type not in PRICES:
            return jsonify({'success': False, 'error': 'Неверный тип номера'}), 400
        
        try:
            checkin_date = datetime.fromisoformat(data['checkinDate'].replace('Z', '+00:00'))
            checkout_date = datetime.fromisoformat(data['checkoutDate'].replace('Z', '+00:00'))
        except ValueError:
            return jsonify({'success': False, 'error': 'Неверный формат даты'}), 400
        
        if checkout_date <= checkin_date:
            return jsonify({'success': False, 'error': 'Дата выезда должна быть позже даты заезда'}), 400
        
        nights = (checkout_date - checkin_date).days
        if nights < 1:
            return jsonify({'success': False, 'error': 'Минимальное бронирование - 1 ночь'}), 400
        if nights > 30:
            return jsonify({'success': False, 'error': 'Максимальное бронирование - 30 ночей'}), 400
        
        price_per_night = PRICES[room_type]
        total_price = price_per_night * nights
        
        return jsonify({
            'success': True,
            'room_type': room_type,
            'checkin_date': data['checkinDate'],
            'checkout_date': data['checkoutDate'],
            'nights': nights,
            'price_per_night': price_per_night,
            'total_price': total_price
        })
        
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/create_booking', methods=['POST'])
def create_booking():
    """Создание нового бронирования"""
    try:
        data = request.get_json()
        
        # Валидация данных
        required_fields = ['fullName', 'phone', 'checkinDate', 'checkoutDate', 'guests', 'roomType']
        for field in required_fields:
            if field not in data or not data[field]:
                return jsonify({'success': False, 'error': f'Поле {field} обязательно'}), 400
        
        # Проверка комнаты
        room_type = data['roomType']
        if room_type not in PRICES:
            return jsonify({'success': False, 'error': 'Неверный тип номера'}), 400
        
        # Проверка дат
        try:
            checkin_date = datetime.fromisoformat(data['checkinDate'].replace('Z', '+00:00'))
            checkout_date = datetime.fromisoformat(data['checkoutDate'].replace('Z', '+00:00'))
        except ValueError:
            return jsonify({'success': False, 'error': 'Неверный формат даты'}), 400
        
        if checkout_date <= checkin_date:
            return jsonify({'success': False, 'error': 'Дата выезда должна быть позже даты заезда'}), 400
        
        # Проверка максимального срока
        nights = (checkout_date - checkin_date).days
        if nights < 1:
            return jsonify({'success': False, 'error': 'Минимальное бронирование - 1 ночь'}), 400
        if nights > 30:
            return jsonify({'success': False, 'error': 'Максимальное бронирование - 30 ночей'}), 400
        
        # Проверка количества гостей
        guests = int(data['guests'])
        if guests < 1 or guests > 4:
            return jsonify({'success': False, 'error': 'Количество гостей должно быть от 1 до 4'}), 400
        
        # Проверка доступности номера
        if not check_room_availability(room_type, checkin_date.date(), checkout_date.date()):
            return jsonify({'success': False, 'error': 'Номер уже забронирован на выбранные даты'}), 409
        
        # Расчет стоимости
        price_per_night = PRICES[room_type]
        total_price = price_per_night * nights
        
        # Генерация номера бронирования
        booking_number = generate_booking_number()
        
        # Сохранение в базу данных
        conn = get_db_connection()
        cursor = conn.cursor()
        
        cursor.execute('''
        INSERT INTO bookings 
        (booking_number, room_type, price_per_night, checkin_date, checkout_date, 
         nights_count, total_price, guest_name, guest_phone, guest_email, guest_count, status)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', (
            booking_number,
            room_type,
            price_per_night,
            data['checkinDate'],
            data['checkoutDate'],
            nights,
            total_price,
            data['fullName'],
            data['phone'],
            data.get('email'),
            guests,
            'confirmed'
        ))
        
        booking_id = cursor.lastrowid
        conn.commit()
        conn.close()
        
        # В реальном приложении здесь можно отправить email/SMS подтверждение
        
        return jsonify({
            'success': True,
            'message': 'Бронирование успешно создано',
            'booking_id': booking_id,
            'booking_number': booking_number,
            'room_type': room_type,
            'checkin_date': data['checkinDate'],
            'checkout_date': data['checkoutDate'],
            'nights': nights,
            'total_price': total_price
        })
        
    except Exception as e:
        print(f"Ошибка при создании бронирования: {str(e)}")
        return jsonify({'success': False, 'error': str(e)}), 500

def check_room_availability(room_type, checkin_date, checkout_date):
    """Проверка доступности номера на указанные даты"""
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        
        cursor.execute('''
        SELECT COUNT(*) FROM bookings 
        WHERE room_type = ? 
        AND status = 'confirmed'
        AND (
            (checkin_date <= ? AND checkout_date > ?) OR
            (checkin_date < ? AND checkout_date >= ?) OR
            (checkin_date >= ? AND checkout_date <= ?)
        )
        ''', (
            room_type,
            checkout_date.strftime('%Y-%m-%d'),
            checkin_date.strftime('%Y-%m-%d'),
            checkout_date.strftime('%Y-%m-%d'),
            checkin_date.strftime('%Y-%m-%d'),
            checkin_date.strftime('%Y-%m-%d'),
            checkout_date.strftime('%Y-%m-%d')
        ))
        
        count = cursor.fetchone()[0]
        conn.close()
        
        return count == 0
        
    except Exception as e:
        print(f"Ошибка при проверке доступности: {str(e)}")
        return False

@app.route('/api/bookings', methods=['GET'])
def get_all_bookings():
    """Получение всех бронирований (для админки)"""
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        
        cursor.execute('''
        SELECT * FROM bookings 
        ORDER BY created_at DESC
        ''')
        
        bookings = cursor.fetchall()
        
        result = []
        for booking in bookings:
            result.append({
                'id': booking['id'],
                'booking_number': booking['booking_number'],
                'room_type': booking['room_type'],
                'price_per_night': booking['price_per_night'],
                'checkin_date': booking['checkin_date'],
                'checkout_date': booking['checkout_date'],
                'nights_count': booking['nights_count'],
                'total_price': booking['total_price'],
                'guest_name': booking['guest_name'],
                'guest_phone': booking['guest_phone'],
                'guest_email': booking['guest_email'],
                'guest_count': booking['guest_count'],
                'status': booking['status'],
                'created_at': booking['created_at']
            })
        
        conn.close()
        return jsonify({'success': True, 'bookings': result})
        
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/booking/<string:booking_number>', methods=['GET'])
def get_booking(booking_number):
    """Получение информации о бронировании по номеру"""
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        
        cursor.execute("SELECT * FROM bookings WHERE booking_number = ?", (booking_number,))
        booking = cursor.fetchone()
        
        if not booking:
            conn.close()
            return jsonify({'success': False, 'error': 'Бронирование не найдено'}), 404
        
        result = {
            'id': booking['id'],
            'booking_number': booking['booking_number'],
            'room_type': booking['room_type'],
            'price_per_night': booking['price_per_night'],
            'checkin_date': booking['checkin_date'],
            'checkout_date': booking['checkout_date'],
            'nights_count': booking['nights_count'],
            'total_price': booking['total_price'],
            'guest_name': booking['guest_name'],
            'guest_phone': booking['guest_phone'],
            'guest_email': booking['guest_email'],
            'guest_count': booking['guest_count'],
            'status': booking['status'],
            'created_at': booking['created_at']
        }
        
        conn.close()
        return jsonify({'success': True, 'booking': result})
        
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/stats', methods=['GET'])
def get_stats():
    """Получение статистики"""
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        
        # Общее количество бронирований
        cursor.execute("SELECT COUNT(*) FROM bookings")
        total_bookings = cursor.fetchone()[0]
        
        # Общий доход
        cursor.execute("SELECT SUM(total_price) FROM bookings WHERE status = 'confirmed'")
        total_revenue = cursor.fetchone()[0] or 0
        
        # Количество бронирований по типам номеров
        cursor.execute('''
        SELECT room_type, COUNT(*) as count 
        FROM bookings 
        WHERE status = 'confirmed'
        GROUP BY room_type
        ''')
        bookings_by_room = cursor.fetchall()
        
        # Среднее количество ночей
        cursor.execute("SELECT AVG(nights_count) FROM bookings WHERE status = 'confirmed'")
        avg_nights = cursor.fetchone()[0] or 0
        
        conn.close()
        
        return jsonify({
            'success': True,
            'stats': {
                'total_bookings': total_bookings,
                'total_revenue': total_revenue,
                'avg_nights': round(avg_nights, 1),
                'bookings_by_room': {row['room_type']: row['count'] for row in bookings_by_room}
            }
        })
        
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

# Создаем папки если их нет
def create_folders():
    folders = ['templates', 'static', 'static/img', 'static/css', 'static/js']
    for folder in folders:
        if not os.path.exists(folder):
            os.makedirs(folder)
            print(f"Создана папка: {folder}")

# Инициализация при импорте приложения
create_folders()
init_database()

print("=" * 50)
print("Приложение HOTELKA инициализировано!")
print(f"База данных: {DATABASE}")
print(f"Корневая директория: {BASE_DIR}")
print("=" * 50)
print("Доступные страницы:")
print("1. Главная: /")
print("2. Номер Эконом: /econom_room")
print("3. Номер Джуниор: /junior_room")
print("4. Номер Люкс: /lux_room")
print("5. Подтверждение бронирования: /confirm_booking")
print("\nAPI endpoints:")
print("- Получить номера: GET /api/rooms")
print("- Расчет стоимости: POST /api/calculate_price")
print("- Создать бронирование: POST /api/create_booking")
print("- Получить бронирование: GET /api/booking/<номер>")
print("=" * 50)

if __name__ == 'main':
    app.run(debug=True, host='0.0.0.0', port=5000)