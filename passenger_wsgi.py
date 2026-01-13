import sys
import os

# Добавляем путь к приложению
sys.path.insert(0, os.path.dirname(__file__) + '/public_html')

# Импортируем Flask-приложение
from app import app

# Создаем объект для Passenger
application = app