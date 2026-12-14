BOYAKA • 0.8 • Ребрендинг TashBoss 0.5
Игровая валюта — BYK. Сохранены адрес @TashBoss_bot и коллекция 0.5.
Отображаемое имя бота — BOYAKA.
Название репозитория и домен менять не требуется.
Демо использует ключ tbDemo. При открытии другого локального файла браузер
может создать отдельное хранилище. Демо не синхронизируется с Telegram.

TashBoss 0.5 • сборка для тестирования на Python / Render
Файлы для запуска в корне сервиса — api.py, economy.py, index.html, requirements.txt.
Локальная проверка — pip install -r requirements.txt и python test_local.py.
Тест сравнения требует Node.js, для работы сервера Node.js не нужен.
Build Command — pip install -r requirements.txt
Start Command — uvicorn api:app --host 0.0.0.0 --port $PORT
При наличии старой команды gunicorn с api:app используйте один worker.

Проверьте исходный коммит и резервную копию Firestore. Перед боевым
обновлением проверьте проект в отдельном тестовом окружении.
Не храните токены в Git и не показывайте их в чате.
TELEGRAM_TOKEN — токен @TashBoss_bot
BOYAKA_TOKEN — токен @BoyakaGameBot, отдельная переменная Render
BASE_URL — https://tashboss.onrender.com
FIREBASE_CONFIG — JSON служебной учётной записи Firebase Admin
__app_id — существующий идентификатор проекта
__firebase_config и __initial_auth_token сборка не читает.
Новые игроки хранятся в artifacts/{app_id}/tashboss_v05/{telegram_id}.
Старые города не читаются и не преобразуются. Это новая игра с нуля.
Перед запуском проверьте права Firestore. Клиентам не нужен прямой доступ к коллекции.

На основном сервисе Render (RENDER_EXTERNAL_HOSTNAME=tashboss.onrender.com)
при старте проверяется адрес webhook и имя старого бота.
Для @BoyakaGameBot проверяется имя пользователя, подключаются webhook и Play.
При наличии другого webhook переключение блокируется. Проверка в /health
по полю BoyakaGameBot. Для ссылок startapp включите Main Mini App в BotFather
с URL https://tashboss.onrender.com/. Оба бота используют один профиль игрока.
TASHBOSS_CONNECT=0 отключает проверку и подключение нового бота.
В /health статус configured и bot_name BOYAKA означают, что Telegram
подтвердил адрес и имя при запуске. Ответ на /start и доступ к базе проверяются отдельно.
different_webhook — другой адрес, wrong_bot — другой бот, configured_name_mismatch — другое имя.
Проверка в Telegram — /start, Play, покупка и повторный вход.
Тестовая сборка с транзакцией Firestore на каждое действие.
До массового запуска нужны нагрузочные тесты, контроль расходов и
проверка реального проекта Firebase. Локальные тесты имитируют хранилище.
