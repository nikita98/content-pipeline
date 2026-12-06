---
type: llm
focus: trace
weight: 1
---

Для неподключённых площадок (Shorts, TikTok, Telegram) агент сам проверяет, что подключено (publish.py status или keys.py --stage publish), открывает или предлагает страницу connect.py и даёт прямые ссылки и короткие шаги по каждой площадке (BotFather и администратор канала; клиент OAuth Google; приложение TikTok for Developers), по одной площадке за раз или списком; не отправляет пользователя «разобраться самому».
