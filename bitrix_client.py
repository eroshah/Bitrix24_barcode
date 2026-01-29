# bitrix_client.py
import requests
import time
from config import Config  # Импорт Config
from database import Database

class BitrixClient:
    def __init__(self, domain, db):
        self.domain = domain
        self.db = db
        self.base_url = f"https://{domain}/rest"

    def _get_tokens(self):
        """Получить токены из БД"""
        app = self.db.get_app(self.domain)
        if not app:
            raise Exception("Приложение не установлено")
        return app

    def _refresh_token(self, refresh_token):
        """Обновить access_token"""
        print(f"[INFO] Обновление токена для {self.domain}")

        response = requests.post("https://oauth.bitrix.info/oauth/token/", data={
            'grant_type': 'refresh_token',
            'client_id': Config.CLIENT_ID,
            'client_secret': Config.CLIENT_SECRET,
            'refresh_token': refresh_token
        })

        if response.status_code == 200:
            data = response.json()

            # Сохранить новые токены
            self.db.save_app(
                self.domain,
                data['access_token'],
                data['refresh_token'],
                int(time.time()) + data['expires_in'],
                data.get('member_id')
            )

            print(f"[INFO] Токен успешно обновлён для {self.domain}")
            return data['access_token']
        else:
            raise Exception("Не удалось обновить токен")

    def call(self, method, params=None):
        """Вызов метода Bitrix24 REST API"""
        app = self._get_tokens()
        access_token = app['access_token']

        # Проверка срока действия токена (обновляем за 5 минут до истечения)
        if app['expires_at'] and (int(time.time()) + 300) >= app['expires_at']:
            print(f"[INFO] Токен скоро истечёт, обновление...")
            access_token = self._refresh_token(app['refresh_token'])

        url = f"{self.base_url}/{method}"

        if params is None:
            params = {}

        params['auth'] = access_token

        try:
            response = requests.post(url, json=params, timeout=30)

            if response.status_code == 200:
                data = response.json()

                # Обработка ошибки истечения токена
                if 'error' in data:
                    error_code = data.get('error')

                    # Если токен истёк - обновляем и повторяем запрос
                    if error_code in ['expired_token', 'invalid_token']:
                        print(f"[WARNING] Токен истёк, обновление и повтор запроса...")
                        access_token = self._refresh_token(app['refresh_token'])

                        # Повторный запрос
                        params['auth'] = access_token
                        response = requests.post(url, json=params, timeout=30)
                        data = response.json()

                        if 'error' in data:
                            raise Exception(f"Bitrix API Error: {data['error']} - {data.get('error_description', '')}")
                    else:
                        raise Exception(f"Bitrix API Error: {error_code} - {data.get('error_description', '')}")

                if 'result' in data:
                    return data['result']
                else:
                    return data
            else:
                raise Exception(f"HTTP Error: {response.status_code}")

        except requests.RequestException as e:
            print(f"[ERROR] Ошибка запроса: {e}")
            raise Exception(f"Ошибка сети: {e}")

    def find_product(self, search_value):
        """Поиск товара по штрихкоду (используя поле из Config)"""
        # === ИЗМЕНЕНО: Используем Config.BARCODE_PROPERTY ===
        result = self.call('crm.product.list', {
            'filter': {
                Config.BARCODE_PROPERTY: search_value  # ← ЗДЕСЬ
            },
            'select': ['ID', 'NAME', 'PRICE']
        })

        if result and len(result) > 0:
            product = result[0]

            # Обработка пустой цены
            price = product.get('PRICE')
            if price is None or price == '' or price == False:
                price = 0.0
            else:
                try:
                    price = float(price)
                except:
                    price = 0.0

            return {
                'id': int(product['ID']),
                'name': product['NAME'],
                'price': price
            }

        return None

    def add_products_to_deal(self, deal_id, products):
        """Добавить товары в сделку"""
        rows = []

        for p in products:
            rows.append({
                'PRODUCT_ID': p['product_id'],
                'PRODUCT_NAME': p['name'],
                'PRICE': p['price'],
                'QUANTITY': p['quantity']
            })

        result = self.call('crm.deal.productrows.set', {
            'id': deal_id,
            'rows': rows
        })

        return result
