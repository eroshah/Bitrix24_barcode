# app.py
from flask import Flask, render_template, request, jsonify
import requests
import time
from config import Config
from database import Database
from bitrix_client import BitrixClient
from barcode_parser import parse_barcode

app = Flask(__name__)
app.config.from_object(Config)

# Инициализация БД
db = Database(Config.DATABASE)

@app.route('/', methods=['GET', 'POST'])
def index():
    """Главная страница (интерфейс)"""
    # Получение параметров из URL или POST
    deal_id = request.args.get('DEAL_ID') or request.args.get('deal_id') or request.form.get('DEAL_ID') or request.form.get('deal_id')
    domain = request.args.get('DOMAIN') or request.form.get('DOMAIN')

    print("=== ОТКРЫТИЕ ИНТЕРФЕЙСА ===")
    print(f"Method: {request.method}")
    print(f"DEAL_ID: {deal_id}")
    print(f"DOMAIN: {domain}")
    print(f"URL параметры: {request.args.to_dict()}")
    print(f"POST параметры: {request.form.to_dict()}")
    print(f"Headers: {dict(request.headers)}")

    if not deal_id or not domain:
        # Показываем отладочную информацию
        return f"""
        <h1>Ошибка: недостаточно параметров</h1>
        <p>DEAL_ID: {deal_id}</p>
        <p>DOMAIN: {domain}</p>
        <hr>
        <h3>URL параметры:</h3>
        <pre>{request.args.to_dict()}</pre>
        <h3>POST параметры:</h3>
        <pre>{request.form.to_dict()}</pre>
        <h3>Headers:</h3>
        <pre>{dict(request.headers)}</pre>
        """, 400

    # Проверяем, что приложение установлено
    app_data = db.get_app(domain)
    if not app_data:
        return render_template('error.html',
            message="Приложение не установлено. Установите приложение через /install"
        ), 400

    return render_template('index.html', deal_id=deal_id, domain=domain)

@app.route('/install', methods=['GET', 'POST'])
def install():
    """Установка приложения - редирект на главную страницу"""

    print("=== УСТАНОВКА ПРИЛОЖЕНИЯ ===")
    print("Method:", request.method)
    print("Args:", request.args.to_dict())
    print("Form:", request.form.to_dict())

    # Получение параметров
    domain = request.args.get('DOMAIN')
    body_data = request.form.to_dict() or request.get_json(silent=True) or {}

    # Получаем DEAL_ID из PLACEMENT_OPTIONS
    placement_options = body_data.get('PLACEMENT_OPTIONS', '{}')
    import json
    try:
        options = json.loads(placement_options)
        deal_id = options.get('ID')
    except:
        deal_id = None

    print(f"Domain: {domain}, Deal ID: {deal_id}")

    if not domain:
        return jsonify({'error': 'DOMAIN не передан'}), 400

    # Получение токенов
    auth_id = body_data.get('AUTH_ID')
    refresh_id = body_data.get('REFRESH_ID')
    auth_expires = body_data.get('AUTH_EXPIRES', 3600)
    member_id = body_data.get('member_id')

    if auth_id and refresh_id:
        try:
            # Сохранение токенов в БД
            db.save_app(
                domain,
                auth_id,
                refresh_id,
                int(time.time()) + int(auth_expires),
                member_id
            )
            print("✅ Токены сохранены")
        except Exception as e:
            print(f"❌ Ошибка сохранения токенов: {e}")

    # ВАЖНО: Редирект на главную страницу вместо JSON
    if deal_id:
        redirect_url = f'/?DEAL_ID={deal_id}&DOMAIN={domain}'
        print(f"🔄 Редирект на: {redirect_url}")
        return f'''
        <html>
        <head>
            <script src="//api.bitrix24.com/api/v1/"></script>
        </head>
        <body>
            <script>
                BX24.init(function() {{
                    window.location.href = '{redirect_url}';
                }});
            </script>
            <p>Перенаправление...</p>
        </body>
        </html>
        '''
    else:
        return jsonify({'success': True, 'message': 'Приложение установлено'})

@app.route('/api/scan', methods=['POST'])
def scan():
    """Обработка сканирования штрихкода"""
    data = request.json

    barcode = data.get('barcode', '').strip()
    deal_id = data.get('deal_id')
    domain = data.get('domain')
    user_id = data.get('user_id', 'unknown')

    print(f"=== СКАНИРОВАНИЕ ===")
    print(f"Barcode: {barcode}")
    print(f"Deal: {deal_id}, Domain: {domain}")

    if not barcode or not deal_id or not domain:
        return jsonify({'error': 'Недостаточно параметров'}), 400

    try:
        # Парсинг штрихкода
        parsed = parse_barcode(barcode)

        if parsed['type'] == 'error':
            return jsonify({'error': parsed['error']}), 400

        print(f"Parsed: {parsed}")

        # Поиск товара
        bitrix = BitrixClient(domain, db)
        product = bitrix.find_product(parsed['search_value'])

        if not product:
            return jsonify({'error': f"Товар не найден (код: {parsed['search_value']})"}), 404

        print(f"Product found: {product}")

        # Получение/создание сессии
        session_id = db.get_or_create_session(domain, user_id, deal_id)

        # Добавление в временный список
        db.add_temp_product(
            session_id,
            product['id'],
            product['name'],
            parsed['quantity'],
            product['price']
        )

        # Получение обновлённого списка
        products = db.get_temp_products(session_id)

        return jsonify({
            'success': True,
            'product': product,
            'quantity': parsed['quantity'],
            'products': products
        })

    except Exception as e:
        print("❌ Ошибка в /api/scan:", str(e))
        import traceback
        traceback.print_exc()
        return jsonify({'error': str(e)}), 500

@app.route('/api/products', methods=['GET'])
def get_products():
    """Получить список товаров"""
    deal_id = request.args.get('deal_id')
    domain = request.args.get('domain')
    user_id = request.args.get('user_id', 'unknown')

    if not deal_id or not domain:
        return jsonify({'error': 'Недостаточно параметров'}), 400

    try:
        session_id = db.get_or_create_session(domain, user_id, deal_id)
        products = db.get_temp_products(session_id)

        return jsonify({'products': products})

    except Exception as e:
        print("❌ Ошибка в /api/products:", str(e))
        return jsonify({'error': str(e)}), 500

@app.route('/api/submit', methods=['POST'])
def submit():
    """Отправить товары в сделку"""
    data = request.json

    deal_id = data.get('deal_id')
    domain = data.get('domain')
    user_id = data.get('user_id', 'unknown')

    if not deal_id or not domain:
        return jsonify({'error': 'Недостаточно параметров'}), 400

    try:
        session_id = db.get_or_create_session(domain, user_id, deal_id)
        products = db.get_temp_products(session_id)

        if not products:
            return jsonify({'error': 'Список товаров пуст'}), 400

        print(f"=== ОТПРАВКА В СДЕЛКУ ===")
        print(f"Deal ID: {deal_id}")
        print(f"Products: {products}")

        # Отправка в Bitrix24
        bitrix = BitrixClient(domain, db)
        result = bitrix.add_products_to_deal(deal_id, products)

        print(f"✅ Результат: {result}")

        # Очистка списка
        db.clear_temp_products(session_id)

        return jsonify({'success': True, 'message': 'Товары добавлены в сделку'})

    except Exception as e:
        print("❌ Ошибка в /api/submit:", str(e))
        import traceback
        traceback.print_exc()
        return jsonify({'error': str(e)}), 500

@app.route('/api/delete', methods=['POST'])
def delete_product():
    """Удалить товар из списка"""
    data = request.json
    product_id = data.get('id')

    if not product_id:
        return jsonify({'error': 'ID не передан'}), 400

    try:
        db.delete_temp_product(product_id)
        return jsonify({'success': True})
    except Exception as e:
        print("❌ Ошибка в /api/delete:", str(e))
        return jsonify({'error': str(e)}), 500

@app.route('/api/search', methods=['GET'])
def search_products():
    """Поиск товаров по названию И штрихкоду (с поддержкой товаров без цены)"""
    query = request.args.get('query', '').strip()
    domain = request.args.get('domain')

    print(f"=== ПОИСК ===")
    print(f"Query: {query}")
    print(f"Domain: {domain}")
    print(f"Поле штрихкода: {Config.BARCODE_PROPERTY}")  # Отладка

    if not query or not domain:
        return jsonify({'error': 'Недостаточно параметров'}), 400

    try:
        bitrix = BitrixClient(domain, db)

        # === ИЗМЕНЕНО: Используем Config.BARCODE_PROPERTY ===
        # Попытка 1: Точный поиск по штрихкоду
        result_barcode = bitrix.call('crm.product.list', {
            'filter': {
                Config.BARCODE_PROPERTY: query  # ← ЗДЕСЬ
            },
            'select': ['ID', 'NAME', 'PRICE']
        })

        # Попытка 2: Поиск по названию (если не нашли по штрихкоду)
        result_name = bitrix.call('crm.product.list', {
            'filter': {
                '%NAME': query
            },
            'select': ['ID', 'NAME', 'PRICE'],
            'order': {'NAME': 'ASC'}
        })

        # Объединяем результаты
        all_results = []
        seen_ids = set()

        # Сначала результаты по штрихкоду
        if result_barcode:
            for product in result_barcode:
                product_id = int(product['ID'])
                if product_id not in seen_ids:
                    all_results.append(product)
                    seen_ids.add(product_id)

        # Потом по названию
        if result_name:
            for product in result_name:
                product_id = int(product['ID'])
                if product_id not in seen_ids:
                    all_results.append(product)
                    seen_ids.add(product_id)

        print(f"Найдено товаров: {len(all_results)}")

        products = []
        for product in all_results[:10]:  # Максимум 10 результатов
            # Обработка пустой цены
            price = product.get('PRICE')
            if price is None or price == '' or price == False:
                price = 0
            else:
                try:
                    price = float(price)
                except:
                    price = 0

            products.append({
                'id': int(product['ID']),
                'name': product['NAME'],
                'price': price
            })

        print(f"Возвращаем: {products}")

        return jsonify({'products': products})

    except Exception as e:
        print("❌ Ошибка в /api/search:", str(e))
        import traceback
        traceback.print_exc()
        return jsonify({'error': str(e)}), 500

@app.route('/api/add-manual', methods=['POST'])
def add_manual():
    """Добавить товар вручную (из поиска)"""
    data = request.json

    product_id = data.get('product_id')
    name = data.get('name')
    quantity = data.get('quantity')
    price = data.get('price')
    deal_id = data.get('deal_id')
    domain = data.get('domain')
    user_id = data.get('user_id', 'unknown')

    if not all([product_id, name, quantity, price, deal_id, domain]):
        return jsonify({'error': 'Недостаточно параметров'}), 400

    try:
        session_id = db.get_or_create_session(domain, user_id, deal_id)

        db.add_temp_product(
            session_id,
            product_id,
            name,
            float(quantity),
            float(price)
        )

        products = db.get_temp_products(session_id)

        return jsonify({
            'success': True,
            'products': products
        })

    except Exception as e:
        print("❌ Ошибка в /api/add-manual:", str(e))
        return jsonify({'error': str(e)}), 500

@app.route('/api/update-quantity', methods=['POST'])
def update_quantity():
    """Обновить количество товара"""
    data = request.json

    product_id = data.get('id')
    quantity = data.get('quantity')

    if not product_id or not quantity:
        return jsonify({'error': 'Недостаточно параметров'}), 400

    try:
        db.update_temp_product_quantity(product_id, float(quantity))
        return jsonify({'success': True})
    except Exception as e:
        print("❌ Ошибка в /api/update-quantity:", str(e))
        return jsonify({'error': str(e)}), 500

@app.route('/api/clear', methods=['POST'])
def clear():
    """Очистить весь список"""
    data = request.json

    deal_id = data.get('deal_id')
    domain = data.get('domain')
    user_id = data.get('user_id', 'unknown')

    if not deal_id or not domain:
        return jsonify({'error': 'Недостаточно параметров'}), 400

    try:
        session_id = db.get_or_create_session(domain, user_id, deal_id)
        db.clear_temp_products(session_id)

        return jsonify({'success': True})
    except Exception as e:
        print("❌ Ошибка в /api/clear:", str(e))
        return jsonify({'error': str(e)}), 500

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)
