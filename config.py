# config.py
import os

# Настройки приложения
class Config:
    # После создания приложения в Bitrix24 впиши сюда
    CLIENT_ID = "local.6978be25e95755.75152738"  # Получишь после создания
    CLIENT_SECRET = "1TrMF8llg46DjbvFV0PCVxevyvu4HxGqHUx7yPnKqOpzBkBY8s"  # Получишь после создания

    # База данных
    DATABASE = "barcode.db"

    # Flask
    SECRET_KEY = "your-secret-key-change-this"
    DEBUG = False

    BARCODE_PROPERTY = "PROPERTY_148" # Barcode պարունակող տողի ID
