// static/script.js

// Глобальные переменные
let enterCount = 0;
let lastInputTime = 0;
let products = [];
let searchTimeout = null;
let isScanning = false;

// Элементы DOM
const mainInput = document.getElementById('main-input');
const searchResults = document.getElementById('search-results');
const statusMessage = document.getElementById('status-message');
const productsList = document.getElementById('products-list');
const submitBtn = document.getElementById('submit-btn');
const clearBtn = document.getElementById('clear-btn');
const uninstallBtn = document.getElementById('uninstall-btn');

// Инициализация
document.addEventListener('DOMContentLoaded', function() {
    console.log('DOM բեռնված է');
    console.log('DEAL_ID:', DEAL_ID);
    console.log('DOMAIN:', DOMAIN);

    if (!DEAL_ID || !DOMAIN) {
        showStatus('❌ Սխալ: DEAL_ID կամ DOMAIN չեն փոխանցվել', 'error');
        return;
    }

    loadProducts();
    mainInput.focus();
});

// === ИСПРАВЛЕНО: Умный возврат фокуса ===
// Проверка что элемент НЕ интерактивный
function isInteractiveElement(element) {
    if (!element) return false;

    const interactiveSelectors = [
        'input',
        'button',
        'select',
        'textarea',
        '.quantity-input',
        '.search-result-item',
        '.btn'
    ];

    return interactiveSelectors.some(selector =>
        element.matches(selector) || element.closest(selector)
    );
}

// Умное поле ввода: сканирование или поиск
let inputBuffer = '';
let scanStartTime = 0;

mainInput.addEventListener('input', function(e) {
    const value = e.target.value.trim();
    const now = Date.now();

    // Определяем режим: быстрый ввод = сканер
    if (scanStartTime === 0) {
        scanStartTime = now;
        inputBuffer = value;
    } else {
        const timeDiff = now - scanStartTime;
        inputBuffer = value;

        // Если весь ввод занял < 200ms = это сканер
        if (value.length > 5 && timeDiff < 200) {
            isScanning = true;
            searchResults.style.display = 'none';
            clearTimeout(searchTimeout);
            return;
        }
    }

    // Ручной ввод - показываем поиск
    isScanning = false;
    clearTimeout(searchTimeout);

    if (value.length < 2) {
        searchResults.innerHTML = '';
        searchResults.style.display = 'none';
        return;
    }

    // Задержка перед поиском
    searchTimeout = setTimeout(() => {
        if (!isScanning) {
            searchProducts(value);
        }
    }, 400);
});

// Обработка Enter
mainInput.addEventListener('keypress', function(e) {
    if (e.key === 'Enter') {
        e.preventDefault();
        handleEnter();
    }
});

function handleEnter() {
    const value = mainInput.value.trim();
    const now = Date.now();

    // Скрыть результаты поиска
    searchResults.style.display = 'none';

    if (value !== '') {
        // Если есть значение - пробуем обработать как штрихкод
        scanBarcode(value);
        enterCount = 1;
        mainInput.value = '';
        isScanning = false;
        scanStartTime = 0;
        inputBuffer = '';
    } else {
        // Пустое поле - двойной Enter для отправки
        const timeDiff = now - lastInputTime;

        if (timeDiff < 2000) {
            enterCount++;
        } else {
            enterCount = 1;
        }

        if (enterCount === 2) {
            submitProducts();
            enterCount = 0;
        } else {
            showStatus('Սեղմեք Enter ևս մեկ անգամ ապրանքները գործարքին ուղարկելու համար', 'info');
        }

        lastInputTime = now;
    }

    setTimeout(() => mainInput.focus(), 100);
}

// Поиск товаров (по названию И штрихкоду)
async function searchProducts(query) {
    console.log('Поиск:', query);

    try {
        const response = await fetch(`/api/search?query=${encodeURIComponent(query)}&domain=${DOMAIN}`);
        const data = await response.json();

        console.log('Результаты поиска:', data);

        if (response.ok && data.products && data.products.length > 0) {
            searchResults.innerHTML = data.products.map(p => {
                const price = p.price || 0;
                const escapedName = p.name.replace(/'/g, "\\'").replace(/"/g, '&quot;');
                return `
                <div class="search-result-item" onclick="addProductFromSearch(${p.id}, '${escapedName}', ${price})">
                    <div class="search-result-name">${p.name}</div>
                    <div class="search-result-price">${price} դրամ</div>
                </div>
                `;
            }).join('');
            searchResults.style.display = 'block';
        } else {
            searchResults.innerHTML = '<div class="search-result-item" style="cursor: default;">Ապրանք չի գտնվել</div>';
            searchResults.style.display = 'block';
        }
    } catch (error) {
        console.error('Փնտրման սխալ:', error);
        searchResults.innerHTML = '<div class="search-result-item" style="cursor: default;">Սխալ</div>';
        searchResults.style.display = 'block';
    }
}

function addProductFromSearch(productId, productName, price) {
    // Скрыть результаты поиска
    searchResults.style.display = 'none';
    mainInput.value = '';

    // Показать диалог ввода количества
    const quantity = prompt('Մուտքագրեք քանակը (կգ կամ հատ):', '1');

    if (!quantity) {
        // Если отменили - вернуть фокус
        setTimeout(() => mainInput.focus(), 100);
        return;
    }

    const parsedQuantity = parseQuantity(quantity);
    if (parsedQuantity === null) {
        showStatus('❌ Սխալ քանակ', 'error');
        setTimeout(() => mainInput.focus(), 100);
        return;
    }

    addProductToList(productId, productName, parsedQuantity, price);
}

async function addProductToList(productId, productName, quantity, price) {
    try {
        const response = await fetch('/api/add-manual', {
            method: 'POST',
            headers: {'Content-Type': 'application/json'},
            body: JSON.stringify({
                product_id: productId,
                name: productName,
                quantity: quantity,
                price: price,
                deal_id: DEAL_ID,
                domain: DOMAIN,
                user_id: 'current_user'
            })
        });

        const data = await response.json();

        if (response.ok) {
            showStatus(`✓ Ավելացվեց: ${productName}`, 'success');
            products = data.products;
            renderProducts();
        } else {
            showStatus(`✗ ${data.error}`, 'error');
        }
    } catch (error) {
        showStatus(`✗ Սխալ: ${error.message}`, 'error');
    }

    setTimeout(() => mainInput.focus(), 100);
}

// Парсинг количества (поддержка запятой и точки)
function parseQuantity(value) {
    if (!value) return null;

    const normalized = value.toString().replace(',', '.');
    const parsed = parseFloat(normalized);

    return isNaN(parsed) || parsed <= 0 ? null : parsed;
}

// Сканирование штрихкода
async function scanBarcode(barcode) {
    showStatus('Ապրանքի որոնում...', 'info');

    try {
        const response = await fetch('/api/scan', {
            method: 'POST',
            headers: {'Content-Type': 'application/json'},
            body: JSON.stringify({
                barcode: barcode,
                deal_id: DEAL_ID,
                domain: DOMAIN,
                user_id: 'current_user'
            })
        });

        const data = await response.json();

        if (response.ok) {
            const unit = data.quantity === 1 ? 'հատ' : 'կգ';
            showStatus(`✓ Ավելացվեց: ${data.product.name} (${data.quantity} ${unit})`, 'success');
            products = data.products;
            renderProducts();
        } else {
            showStatus(`✗ ${data.error}`, 'error');
        }
    } catch (error) {
        showStatus(`✗ Սխալ: ${error.message}`, 'error');
    }
}

// Загрузка списка товаров
async function loadProducts() {
    try {
        const response = await fetch(`/api/products?deal_id=${DEAL_ID}&domain=${DOMAIN}&user_id=current_user`);
        const data = await response.json();

        if (response.ok) {
            products = data.products;
            renderProducts();
        }
    } catch (error) {
        console.error('Ապրանքների բեռնման սխալ:', error);
    }
}

// Отображение списка товаров
function renderProducts() {
    if (products.length === 0) {
        productsList.innerHTML = '<p class="empty-message">Ցանկը դատարկ է։ Սկանավորեք շտրիխ կոդը։</p>';
        submitBtn.disabled = true;
        clearBtn.disabled = true;
        submitBtn.textContent = 'Ուղարկել';
        return;
    }

    submitBtn.disabled = false;
    clearBtn.disabled = false;

    productsList.innerHTML = products.map((p, index) => {
        const unit = p.quantity === 1 ? 'հատ' : 'կգ';
        return `
        <div class="product-item">
            <div class="product-info">
                <div class="product-name">${index + 1}. ${p.name}</div>
                <div class="product-details">
                    <span>Քանակ:
                        <input
                            type="text"
                            class="quantity-input"
                            value="${p.quantity}"
                            onchange="updateQuantity(${p.id}, this.value)"
                            onkeypress="handleQuantityEnter(event, ${p.id}, this)"
                            onclick="this.select()"
                        > ${unit}
                    </span>
                    <span class="product-price">Գին: ${p.price} դրամ</span>
                    <span>Գումար: <strong>${(p.quantity * p.price).toFixed(2)} դրամ</strong></span>
                </div>
            </div>
            <button class="btn btn-delete" onclick="deleteProduct(${p.id})">Հեռացնել</button>
        </div>
        `;
    }).join('');

    const total = products.reduce((sum, p) => sum + (p.quantity * p.price), 0);
    submitBtn.textContent = `Ուղարկել (${products.length} ապրանք ${total.toFixed(2)} դրամ)`;
}

// === ДОБАВЛЕНО: Обработка Enter в поле количества ===
function handleQuantityEnter(event, productId, inputElement) {
    if (event.key === 'Enter') {
        event.preventDefault();

        const newValue = inputElement.value;
        const quantity = parseQuantity(newValue);

        // Валидация
        if (quantity === null) {
            showStatus('❌ Սխալ քանակ', 'error');
            inputElement.select();
            return;
        }

        // Визуальная индикация сохранения
        inputElement.style.background = '#d4edda';

        // Обновление количества
        updateQuantity(productId, newValue);

        // Возврат фокуса на главное поле
        setTimeout(() => {
            inputElement.style.background = '';
            mainInput.focus();
            mainInput.select();
            showStatus('✓ Քանակը թարմացվել է', 'success');
        }, 200);
    }
}

// Обновление количества
async function updateQuantity(productId, newValue) {
    const quantity = parseQuantity(newValue);

    if (quantity === null) {
        showStatus('❌ Սխալ քանակ', 'error');
        loadProducts();
        return;
    }

    try {
        const response = await fetch('/api/update-quantity', {
            method: 'POST',
            headers: {'Content-Type': 'application/json'},
            body: JSON.stringify({
                id: productId,
                quantity: quantity
            })
        });

        if (response.ok) {
            loadProducts();
        } else {
            showStatus('✗ Սխալ', 'error');
            loadProducts();
        }
    } catch (error) {
        showStatus(`✗ Սխալ: ${error.message}`, 'error');
        loadProducts();
    }
}

// Удаление товара
async function deleteProduct(productId) {
    try {
        const response = await fetch('/api/delete', {
            method: 'POST',
            headers: {'Content-Type': 'application/json'},
            body: JSON.stringify({ id: productId })
        });

        if (response.ok) {
            showStatus('Ապրանքը հեռացվել է', 'success');
            loadProducts();
        }
    } catch (error) {
        showStatus(`Սխալ: ${error.message}`, 'error');
    }
}

// Отправка товаров в сделку
async function submitProducts() {
    if (products.length === 0) {
        showStatus('Ապրանքների ցանկը դատարկ է', 'error');
        return;
    }

    showStatus('Ապրանքների ուղարկում գործարքին...', 'info');

    try {
        const response = await fetch('/api/submit', {
            method: 'POST',
            headers: {'Content-Type': 'application/json'},
            body: JSON.stringify({
                deal_id: DEAL_ID,
                domain: DOMAIN,
                user_id: 'current_user'
            })
        });

        const data = await response.json();

        if (response.ok) {
            showStatus('✓ Ապրանքները հաջողությամբ ավելացվել են գործարքին!', 'success');
            products = [];
            renderProducts();
            enterCount = 0;
        } else {
            showStatus(`✗ ${data.error}`, 'error');
        }
    } catch (error) {
        showStatus(`✗ Սխալ: ${error.message}`, 'error');
    }
}

// Очистка списка
clearBtn.addEventListener('click', async function() {
    if (!confirm('Մաքրե՞լ ապրանքների ցանկը։')) {
        setTimeout(() => mainInput.focus(), 100);
        return;
    }

    try {
        const response = await fetch('/api/clear', {
            method: 'POST',
            headers: {'Content-Type': 'application/json'},
            body: JSON.stringify({
                deal_id: DEAL_ID,
                domain: DOMAIN,
                user_id: 'current_user'
            })
        });

        if (response.ok) {
            showStatus('Ցանկը մաքրվել է', 'success');
            products = [];
            renderProducts();
        }
    } catch (error) {
        showStatus(`Սխալ: ${error.message}`, 'error');
    }

    setTimeout(() => mainInput.focus(), 100);
});

// Отправка по кнопке
submitBtn.addEventListener('click', function() {
    submitProducts();
});

// Отображение статусного сообщения
function showStatus(message, type) {
    statusMessage.textContent = message;
    statusMessage.className = `status-message ${type}`;
    statusMessage.style.display = 'block';

    setTimeout(() => {
        statusMessage.style.display = 'none';
    }, 3000);
}

// === ИСПРАВЛЕНО: Умный возврат фокуса ===

// Возврат фокуса при клике на пустую область
document.addEventListener('click', function(e) {
    // НЕ возвращать фокус если кликнули на интерактивный элемент
    if (!isInteractiveElement(e.target)) {
        setTimeout(() => mainInput.focus(), 50);
    }
});

// Возврат фокуса по клавише Escape
document.addEventListener('keydown', function(e) {
    if (e.key === 'Escape') {
        searchResults.style.display = 'none';
        mainInput.focus();
        mainInput.select();
        showStatus('💡 Фокус на поле штрихкода', 'info');
    }
});

// Скрыть результаты поиска при клике вне их
document.addEventListener('click', function(e) {
    if (!e.target.closest('.input-section') &&
        !e.target.closest('.search-results')) {
        searchResults.style.display = 'none';
    }
});
